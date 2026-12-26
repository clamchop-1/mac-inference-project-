"""Bounded Docker multiplexed attach framing against injected fake transport.

No Docker client, socket, process, timer, or file operation is implemented.
The caller must obtain an attach-established acknowledgement for the exact
container and daemon epoch before it may request start.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from enum import Enum

from runner.docker_qa_backend_v1 import (
    ContainerHandle, ContainerId, DaemonEpoch, ExecutionPurpose,
    ProfileBinding, ProfileState,
)
from runner.docker_qa_capture_v1 import (
    OutputBudget, OutputState, Stream, account_chunk, observe_termination,
)
from runner.docker_qa_engine_v2 import (
    DispatchPlan, EngineRequest, WireCaptureBudgetBinding,
    wire_capture_budget_identity,
)


class AttachProtocolError(ValueError):
    """A frame, identity, ordering, or bounded-input invariant was violated."""


class AttachPhase(str, Enum):
    WAITING_FOR_ATTACH = "WAITING_FOR_ATTACH"
    ATTACHED = "ATTACHED"
    START_AUTHORIZED = "START_AUTHORIZED"
    RUNNING = "RUNNING"
    TERMINAL_OBSERVED = "TERMINAL_OBSERVED"
    DISCONNECTED = "DISCONNECTED"


class CaptureAction(str, Enum):
    CONTINUE_READING = "CONTINUE_READING"
    REQUEST_EXACT_CONTAINER_TERMINATION_AND_DRAIN = "REQUEST_EXACT_CONTAINER_TERMINATION_AND_DRAIN"
    REQUEST_EXACT_CONTAINER_TERMINATION_AND_QUARANTINE = "REQUEST_EXACT_CONTAINER_TERMINATION_AND_QUARANTINE"
    CLOSE_AFTER_TERMINAL_DRAIN_AND_QUARANTINE = "CLOSE_AFTER_TERMINAL_DRAIN_AND_QUARANTINE"
    QUARANTINE_DISCONNECTED_UNKNOWN_CONTAINMENT = "QUARANTINE_DISCONNECTED_UNKNOWN_CONTAINMENT"


@dataclass(frozen=True, slots=True)
class ParserLimits:
    binding: ProfileBinding
    purpose: ExecutionPurpose
    max_frame_bytes: int
    max_feed_bytes: int
    wire_budget: WireCaptureBudgetBinding
    output_budget: OutputBudget

    def __post_init__(self) -> None:
        if not isinstance(self.binding, ProfileBinding) or not isinstance(self.purpose, ExecutionPurpose):
            raise ValueError("attach parser policy binding and purpose must be explicit")
        if self.binding.state == ProfileState.UNRESOLVED:
            raise ValueError("unresolved attach output policy cannot be used")
        if (self.purpose == ExecutionPurpose.REAL_BACKEND and
                self.binding.state != ProfileState.VERIFIED):
            raise ValueError("real attach requires independently verified output policy")
        if (self.purpose == ExecutionPurpose.SYNTHETIC_MODEL and self.binding.state not in
                (ProfileState.SYNTHETIC_RESOLVED, ProfileState.VERIFIED)):
            raise ValueError("synthetic parser requires an explicitly resolved test policy")
        if not isinstance(self.wire_budget, WireCaptureBudgetBinding):
            raise ValueError("authorized cumulative pre-terminal wire budget is required")
        if self.wire_budget.binding != self.binding:
            raise ValueError("wire budget must use the exact output policy binding")
        if not isinstance(self.output_budget, OutputBudget):
            raise ValueError("exact stream and combined output budget is required")
        values = (self.max_frame_bytes, self.max_feed_bytes)
        if any(type(x) is not int or x < 0 for x in values):
            raise ValueError("parser limits must be explicit nonnegative byte counts")
        if self.max_frame_bytes < 1 or self.max_feed_bytes < 8:
            raise ValueError("frame and feed limits are too small")


@dataclass(frozen=True, slots=True)
class AttachSession:
    handle: ContainerHandle
    daemon_epoch: DaemonEpoch
    plan: DispatchPlan
    limits: ParserLimits
    phase: AttachPhase
    stream_token: str | None = None
    output: OutputState | None = None
    pending_header: bytes = b""
    frame_stream: Stream | None = None
    frame_remaining: int = 0
    pre_terminal_wire_bytes_seen: int = 0
    pre_terminal_wire_bytes_rejected: int = 0
    pre_terminal_wire_exhausted: bool = False
    parser_failure: str | None = None
    post_terminal_drain_seen: int = 0
    drain_exhausted: bool = False
    disconnect_reason: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.handle, ContainerHandle) or not isinstance(self.daemon_epoch, DaemonEpoch):
            raise ValueError("attach session requires full container and daemon identities")
        if (not isinstance(self.plan, DispatchPlan) or not isinstance(self.limits, ParserLimits) or
                not isinstance(self.phase, AttachPhase)):
            raise ValueError("attach session requires a typed dispatch plan, parser policy, and phase")
        if (self.limits.binding.backend_id != self.plan.attach.backend_id or
                self.limits.binding.workload_id != self.plan.attach.workload_id or
                self.limits.binding.profile_id != self.plan.output_profile_id or
                self.limits.wire_budget.binding.profile_id != self.plan.wire_budget_profile_id or
                self.limits.wire_budget.max_pre_terminal_wire_bytes !=
                self.plan.max_pre_terminal_wire_bytes or
                wire_capture_budget_identity(self.limits.wire_budget) != self.plan.wire_budget_identity or
                (self.limits.purpose == ExecutionPurpose.SYNTHETIC_MODEL) !=
                self.plan.attach.synthetic_only):
            raise ValueError("parser policy is not bound to the exact authorized dispatch plan")
        if not isinstance(self.pending_header, bytes) or len(self.pending_header) > 7:
            raise ValueError("partial frame header exceeds seven bytes")
        if type(self.frame_remaining) is not int or self.frame_remaining < 0:
            raise ValueError("invalid frame remaining count")
        if self.frame_stream is None and self.frame_remaining != 0:
            raise ValueError("payload count requires a validated stream header")
        if self.frame_stream is not None and self.pending_header:
            raise ValueError("header and payload state cannot overlap")
        if (type(self.pre_terminal_wire_bytes_seen) is not int or
                not 0 <= self.pre_terminal_wire_bytes_seen <=
                self.limits.wire_budget.max_pre_terminal_wire_bytes or
                type(self.pre_terminal_wire_bytes_rejected) is not int or
                self.pre_terminal_wire_bytes_rejected < 0 or
                type(self.pre_terminal_wire_exhausted) is not bool):
            raise ValueError("invalid cumulative pre-terminal wire accounting")
        if self.pre_terminal_wire_exhausted != (self.pre_terminal_wire_bytes_rejected > 0):
            raise ValueError("wire exhaustion and rejected-byte facts disagree")
        if self.parser_failure is not None and (not isinstance(self.parser_failure, str) or
                                                not self.parser_failure):
            raise ValueError("parser failure reason must be a nonempty stable code")
        if (type(self.post_terminal_drain_seen) is not int or self.post_terminal_drain_seen < 0 or
                self.post_terminal_drain_seen > self.limits.output_budget.post_termination_drain_bytes or
                type(self.drain_exhausted) is not bool):
            raise ValueError("invalid post-terminal drain facts")
        if self.output is not None and self.output.owner_container_id != self.handle.container_id:
            raise ValueError("output state belongs to a different container")


@dataclass(frozen=True, slots=True)
class CapturedSegment:
    stream: Stream
    data: bytes
    wire_bytes: int
    truncated: bool

    def __post_init__(self) -> None:
        if not isinstance(self.stream, Stream) or not isinstance(self.data, bytes):
            raise ValueError("captured output must retain typed stream bytes")
        if type(self.wire_bytes) is not int or self.wire_bytes < len(self.data):
            raise ValueError("wire byte count must cover retained bytes")
        if type(self.truncated) is not bool:
            raise ValueError("truncation fact must be explicit")


@dataclass(frozen=True, slots=True)
class FeedResult:
    session: AttachSession
    captured: tuple[CapturedSegment, ...]
    termination_required: bool
    capture_complete: bool
    wire_bytes_accepted: int
    wire_bytes_rejected: int
    protocol_failure: str | None = None


@dataclass(frozen=True, slots=True)
class CaptureDisposition:
    complete: bool
    truncated: bool
    termination_required: bool
    termination_confirmed: bool
    drain_exhausted: bool
    pre_terminal_wire_bytes_seen: int
    pre_terminal_wire_bytes_rejected: int
    pre_terminal_wire_exhausted: bool
    parser_failure: str | None
    reason: str


def begin_attach(plan: DispatchPlan, handle: ContainerHandle,
                 limits: ParserLimits) -> AttachSession:
    if not isinstance(plan, DispatchPlan) or not isinstance(handle, ContainerHandle):
        raise AttachProtocolError("typed dispatch plan and container handle required")
    if not isinstance(limits, ParserLimits):
        raise AttachProtocolError("exact typed parser policy is required before attachment")
    if plan.attach.container_id != handle.container_id or plan.start.container_id != handle.container_id:
        raise AttachProtocolError("dispatch requests do not name the exact full container ID")
    if (plan.attach.daemon_epoch != handle.daemon_epoch or
            plan.start.daemon_epoch != handle.daemon_epoch):
        raise AttachProtocolError("dispatch plan daemon epoch differs from owned container")
    base = f"/v{plan.attach.api_version.value}/containers/{handle.container_id.value}"
    if (plan.attach.api_version != plan.start.api_version or
            plan.attach.method != "POST" or plan.start.method != "POST" or
            plan.attach.path != base + "/attach" or plan.start.path != base + "/start" or
            plan.attach.query != (("logs", "0"), ("stderr", "1"), ("stdin", "0"),
                                  ("stdout", "1"), ("stream", "1")) or
            plan.attach.body_json is not None or plan.start.query != () or
            plan.start.body_json is not None or
            plan.attach.operation_id != plan.start.operation_id or
            plan.attach.payload_digest != plan.start.payload_digest or
            plan.attach.synthetic_only != plan.start.synthetic_only or
            plan.attach.backend_id != plan.start.backend_id or
            plan.attach.attempt_id != plan.start.attempt_id or
            plan.attach.workload_id != plan.start.workload_id or
            plan.attach.authorization_id != plan.start.authorization_id):
        raise AttachProtocolError("dispatch request order is not attach then start")
    if (limits.binding.backend_id != plan.attach.backend_id or
            limits.binding.workload_id != plan.attach.workload_id or
            limits.binding.profile_id != plan.output_profile_id or
            limits.wire_budget.binding.profile_id != plan.wire_budget_profile_id or
            limits.wire_budget.max_pre_terminal_wire_bytes != plan.max_pre_terminal_wire_bytes or
            wire_capture_budget_identity(limits.wire_budget) != plan.wire_budget_identity or
            (limits.purpose == ExecutionPurpose.SYNTHETIC_MODEL) != plan.attach.synthetic_only):
        raise AttachProtocolError("parser wire budget is not bound to the authorized dispatch plan")
    return AttachSession(handle, handle.daemon_epoch, plan, limits,
                         AttachPhase.WAITING_FOR_ATTACH,
                         output=OutputState(owner_container_id=handle.container_id))


def acknowledge_attach(session: AttachSession, container_id: ContainerId,
                       daemon_epoch: DaemonEpoch, stream_token: str) -> AttachSession:
    if session.phase != AttachPhase.WAITING_FOR_ATTACH:
        raise AttachProtocolError("attach acknowledgement is not expected in this phase")
    if container_id != session.handle.container_id or daemon_epoch != session.daemon_epoch:
        raise AttachProtocolError("attach acknowledgement ownership or daemon epoch mismatch")
    if not isinstance(stream_token, str) or not stream_token or "\x00" in stream_token:
        raise AttachProtocolError("opaque established stream identity is required")
    return replace(session, phase=AttachPhase.ATTACHED, stream_token=stream_token)


def authorize_start(session: AttachSession, container_id: ContainerId,
                    daemon_epoch: DaemonEpoch) -> tuple[AttachSession, EngineRequest]:
    if session.phase != AttachPhase.ATTACHED or session.stream_token is None:
        raise AttachProtocolError("start is prohibited until exact attach establishment")
    if container_id != session.handle.container_id or daemon_epoch != session.daemon_epoch:
        raise AttachProtocolError("start ownership or daemon epoch mismatch")
    return replace(session, phase=AttachPhase.START_AUTHORIZED), session.plan.start


def mark_started(session: AttachSession, start_request: EngineRequest,
                 container_id: ContainerId, daemon_epoch: DaemonEpoch) -> AttachSession:
    if session.phase != AttachPhase.START_AUTHORIZED or start_request != session.plan.start:
        raise AttachProtocolError("start response is not bound to the authorized attach plan")
    if container_id != session.handle.container_id or daemon_epoch != session.daemon_epoch:
        raise AttachProtocolError("start response ownership or daemon epoch mismatch")
    return replace(session, phase=AttachPhase.RUNNING)


def observe_terminal(session: AttachSession, container_id: ContainerId,
                     daemon_epoch: DaemonEpoch) -> AttachSession:
    if session.phase not in (AttachPhase.RUNNING, AttachPhase.START_AUTHORIZED):
        raise AttachProtocolError("terminal observation is invalid for current attach phase")
    if container_id != session.handle.container_id or daemon_epoch != session.daemon_epoch:
        raise AttachProtocolError("terminal observation ownership or daemon epoch mismatch")
    output = session.output or OutputState(owner_container_id=session.handle.container_id)
    return replace(session, phase=AttachPhase.TERMINAL_OBSERVED,
                   output=observe_termination(output, True))


def next_capture_action(session: AttachSession) -> CaptureAction:
    """Pure backpressure/lifecycle direction; it performs no termination or I/O."""
    output = session.output or OutputState(owner_container_id=session.handle.container_id)
    if session.phase == AttachPhase.DISCONNECTED:
        if not output.termination_confirmed:
            return CaptureAction.QUARANTINE_DISCONNECTED_UNKNOWN_CONTAINMENT
        return CaptureAction.CLOSE_AFTER_TERMINAL_DRAIN_AND_QUARANTINE
    if session.drain_exhausted:
        return CaptureAction.CLOSE_AFTER_TERMINAL_DRAIN_AND_QUARANTINE
    if session.parser_failure is not None and not output.termination_confirmed:
        return CaptureAction.REQUEST_EXACT_CONTAINER_TERMINATION_AND_QUARANTINE
    if session.parser_failure is not None:
        return CaptureAction.CLOSE_AFTER_TERMINAL_DRAIN_AND_QUARANTINE
    if ((output.termination_required or session.pre_terminal_wire_exhausted) and
            not output.termination_confirmed):
        return CaptureAction.REQUEST_EXACT_CONTAINER_TERMINATION_AND_DRAIN
    return CaptureAction.CONTINUE_READING


def _accepted_prefix(output: OutputState, budget: OutputBudget, stream: Stream,
                     length: int) -> int:
    if output.overflow:
        return 0
    per_stream = budget.stdout_bytes if stream == Stream.STDOUT else budget.stderr_bytes
    current = output.stdout_retained if stream == Stream.STDOUT else output.stderr_retained
    return min(length, max(0, per_stream - current),
               max(0, budget.combined_bytes - output.combined_retained))


def feed_attach(session: AttachSession, incoming: bytes,
                limits: ParserLimits | None = None,
                budget: OutputBudget | None = None) -> FeedResult:
    """Incrementally parse Docker's 8-byte multiplex headers.

    Declared payload lengths are checked before payload processing. Every
    admitted header and payload byte is charged once to the session-bound
    cumulative wire budget before parsing; only the in-budget prefix is parsed.
    A separate fixed post-terminal drain allowance is never replenished.
    """
    session_limits = session.limits
    if (limits is not None and limits != session.limits) or (
            budget is not None and budget != session.limits.output_budget):
        raise AttachProtocolError("caller cannot replace the session-bound parser policy")
    limits = session_limits
    budget = session_limits.output_budget
    if session.phase not in (AttachPhase.RUNNING, AttachPhase.TERMINAL_OBSERVED):
        raise AttachProtocolError("attach bytes are only valid after ordered start")
    if session.drain_exhausted or (
            session.phase != AttachPhase.TERMINAL_OBSERVED and
            (session.pre_terminal_wire_exhausted or session.parser_failure)):
        raise AttachProtocolError("post-terminal drain budget exhausted; close as incomplete")
    if not isinstance(incoming, bytes) or len(incoming) > limits.max_feed_bytes:
        raise AttachProtocolError("transport feed is not bytes or exceeds its bound")
    output = session.output or OutputState(owner_container_id=session.handle.container_id)
    header = session.pending_header
    stream = session.frame_stream
    remaining = session.frame_remaining
    drain_seen = session.post_terminal_drain_seen
    drain_exhausted = session.drain_exhausted
    if session.phase == AttachPhase.TERMINAL_OBSERVED:
        drain_remaining = max(0, budget.post_termination_drain_bytes - drain_seen)
        admitted = min(len(incoming), drain_remaining)
        rejected = len(incoming) - admitted
        drain_seen += admitted
        drain_exhausted = rejected > 0
        admitted_input = incoming[:admitted]
        accepted_wire = admitted
        rejected_wire = rejected
    else:
        wire_remaining = max(0, limits.wire_budget.max_pre_terminal_wire_bytes -
                             session.pre_terminal_wire_bytes_seen)
        accepted_wire = min(len(incoming), wire_remaining)
        rejected_wire = len(incoming) - accepted_wire
        admitted_input = incoming[:accepted_wire]
        drain_seen = session.post_terminal_drain_seen
        drain_exhausted = session.drain_exhausted
    pre_seen = session.pre_terminal_wire_bytes_seen
    pre_rejected = session.pre_terminal_wire_bytes_rejected
    pre_exhausted = session.pre_terminal_wire_exhausted
    if session.phase != AttachPhase.TERMINAL_OBSERVED:
        pre_seen += accepted_wire
        pre_rejected += rejected_wire
        pre_exhausted = pre_rejected > 0
    captured: list[CapturedSegment] = []
    offset = 0
    parser_failure = session.parser_failure

    # Once framing has failed or pre-terminal input was rejected, later bytes
    # may no longer begin at a known frame boundary. They may be drained within
    # the separate post-terminal allowance, but are never parsed as fresh frames.
    while (offset < len(admitted_input) and parser_failure is None and
           not session.pre_terminal_wire_exhausted):
        if stream is None:
            needed = 8 - len(header)
            take = min(needed, len(admitted_input) - offset)
            header += admitted_input[offset:offset + take]
            offset += take
            if len(header) < 8:
                continue
            complete_header = header
            header = b""
            stream_id = complete_header[0]
            if complete_header[1:4] != b"\x00\x00\x00":
                parser_failure = "NONZERO_RESERVED_HEADER"
                break
            if stream_id == 1:
                stream = Stream.STDOUT
            elif stream_id == 2:
                stream = Stream.STDERR
            else:
                parser_failure = "UNSUPPORTED_STREAM_IDENTIFIER"
                break
            remaining = int.from_bytes(complete_header[4:8], "big", signed=False)
            if remaining > limits.max_frame_bytes:
                parser_failure = "DECLARED_FRAME_TOO_LARGE"
                break
            if remaining == 0:
                stream = None
                continue

        take = min(remaining, len(admitted_input) - offset)
        if take == 0:
            break
        piece = admitted_input[offset:offset + take]
        accepted = _accepted_prefix(output, budget, stream, take)
        sequence = output.next_sequence
        output = account_chunk(output, budget, stream, piece, sequence,
                               session.handle.container_id)
        if accepted:
            captured.append(CapturedSegment(stream, piece[:accepted], take, accepted < take))
        elif take:
            captured.append(CapturedSegment(stream, b"", take, True))
        offset += take
        remaining -= take
        if remaining == 0:
            stream = None

    updated = replace(session, output=output, pending_header=header,
                      frame_stream=stream, frame_remaining=remaining,
                      pre_terminal_wire_bytes_seen=pre_seen,
                      pre_terminal_wire_bytes_rejected=pre_rejected,
                      pre_terminal_wire_exhausted=pre_exhausted,
                      parser_failure=parser_failure,
                      post_terminal_drain_seen=drain_seen, drain_exhausted=drain_exhausted)
    termination_required = (output.termination_required or pre_exhausted or
                            parser_failure is not None)
    complete = (output.capture_complete and not output.overflow and not drain_exhausted and
                not pre_exhausted and parser_failure is None and
                session.phase != AttachPhase.DISCONNECTED)
    return FeedResult(updated, tuple(captured), termination_required, complete,
                      accepted_wire, rejected_wire, parser_failure)


def finish_attach(session: AttachSession, disconnected: bool) -> tuple[AttachSession, CaptureDisposition]:
    if disconnected is not True:
        raise AttachProtocolError("capture finish requires an observed disconnect/EOF fact")
    if session.phase == AttachPhase.DISCONNECTED:
        raise AttachProtocolError("attach stream already closed")
    output = session.output or OutputState(owner_container_id=session.handle.container_id)
    framing_complete = not session.pending_header and session.frame_stream is None
    terminal = session.phase == AttachPhase.TERMINAL_OBSERVED
    complete = (framing_complete and terminal and not output.overflow and
                output.capture_complete and not session.drain_exhausted and
                not session.pre_terminal_wire_exhausted and session.parser_failure is None)
    reason = ("complete terminal stream" if complete else
              "cumulative pre-terminal wire budget exhausted" if session.pre_terminal_wire_exhausted else
              "attach parser rejected malformed frame" if session.parser_failure is not None else
              "truncated Docker frame" if not framing_complete else
              "disconnect before terminal observation" if not terminal else
              "output overflow or bounded drain incomplete")
    updated = replace(session, phase=AttachPhase.DISCONNECTED,
                      disconnect_reason=reason,
                      output=replace(output, capture_complete=complete))
    disposition = CaptureDisposition(
        complete, output.overflow or session.pre_terminal_wire_exhausted or session.parser_failure is not None,
        output.termination_required or session.pre_terminal_wire_exhausted or session.parser_failure is not None,
        output.termination_confirmed, session.drain_exhausted,
        session.pre_terminal_wire_bytes_seen, session.pre_terminal_wire_bytes_rejected,
        session.pre_terminal_wire_exhausted, session.parser_failure, reason)
    return updated, disposition


@dataclass(frozen=True, slots=True)
class FakeAttachTransport:
    """Pure injected test transport; it never resolves or opens a real endpoint."""
    established_token: str = "fake-stream-1"

    def acknowledge(self, session: AttachSession) -> AttachSession:
        return acknowledge_attach(session, session.handle.container_id,
                                  session.daemon_epoch, self.established_token)
