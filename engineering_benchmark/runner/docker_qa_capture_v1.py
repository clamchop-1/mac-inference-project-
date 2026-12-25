"""Pure deadline and byte-budget accounting for the fixed Docker QA workload.

No stream transport, Docker API, file, process, or timer is used here.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from enum import Enum
import hashlib

from runner.docker_qa_backend_v1 import ContainerId, OperationId


class DeadlineStatus(str, Enum):
    ACTIVE = "ACTIVE"
    EXPIRED = "EXPIRED"
    UNKNOWN = "UNKNOWN"


@dataclass(frozen=True, slots=True)
class DispatchStartEvent:
    operation_id: OperationId
    intent_sequence: int
    committed: bool
    host_boot_id: str
    monotonic_ns: int

    def __post_init__(self) -> None:
        if not self.committed:
            raise ValueError("deadline start requires committed dispatch intent")
        if not self.host_boot_id or not isinstance(self.host_boot_id, str):
            raise ValueError("host boot identity is required")
        if (not isinstance(self.intent_sequence, int) or isinstance(self.intent_sequence, bool) or
                self.intent_sequence < 1 or not isinstance(self.monotonic_ns, int) or
                isinstance(self.monotonic_ns, bool) or self.monotonic_ns < 0):
            raise ValueError("invalid dispatch start clock facts")


@dataclass(frozen=True, slots=True)
class PersistedDeadline:
    operation_id: OperationId
    intent_sequence: int
    host_boot_id: str
    start_monotonic_ns: int
    budget_ns: int

    def __post_init__(self) -> None:
        if (not isinstance(self.operation_id, OperationId) or not self.host_boot_id or
                not isinstance(self.host_boot_id, str) or
                not isinstance(self.intent_sequence, int) or isinstance(self.intent_sequence, bool) or
                self.intent_sequence < 1 or not isinstance(self.start_monotonic_ns, int) or
                isinstance(self.start_monotonic_ns, bool) or self.start_monotonic_ns < 0):
            raise ValueError("persisted deadline identity/clock facts are invalid")
        if not isinstance(self.budget_ns, int) or isinstance(self.budget_ns, bool) or self.budget_ns < 1:
            raise ValueError("deadline budget must be positive integer nanoseconds")


def start_deadline(event: DispatchStartEvent, budget_ns: int) -> PersistedDeadline:
    return PersistedDeadline(event.operation_id, event.intent_sequence, event.host_boot_id,
                             event.monotonic_ns, budget_ns)


@dataclass(frozen=True, slots=True)
class ClockObservation:
    host_boot_id: str
    monotonic_ns: int


@dataclass(frozen=True, slots=True)
class DeadlineDecision:
    status: DeadlineStatus
    termination_required: bool
    termination_confirmed: bool
    reason: str


def evaluate_deadline(deadline: PersistedDeadline, clock: ClockObservation,
                      container_terminal_observed: bool = False) -> DeadlineDecision:
    if (clock.host_boot_id != deadline.host_boot_id or
            not isinstance(clock.monotonic_ns, int) or isinstance(clock.monotonic_ns, bool) or
            clock.monotonic_ns < deadline.start_monotonic_ns):
        return DeadlineDecision(DeadlineStatus.UNKNOWN, False, container_terminal_observed,
                                "clock or host boot identity ambiguous")
    expired = clock.monotonic_ns >= deadline.start_monotonic_ns + deadline.budget_ns
    if container_terminal_observed:
        return DeadlineDecision(DeadlineStatus.EXPIRED if expired else DeadlineStatus.ACTIVE,
                                False, True, "terminal state separately observed")
    if expired:
        return DeadlineDecision(DeadlineStatus.EXPIRED, True, False,
                                "deadline expired; termination request required")
    return DeadlineDecision(DeadlineStatus.ACTIVE, False, False, "deadline remains active")


class Stream(str, Enum):
    STDOUT = "stdout"
    STDERR = "stderr"


@dataclass(frozen=True, slots=True)
class OutputBudget:
    stdout_bytes: int
    stderr_bytes: int
    combined_bytes: int
    post_termination_drain_bytes: int

    def __post_init__(self) -> None:
        for value in (self.stdout_bytes, self.stderr_bytes, self.combined_bytes,
                      self.post_termination_drain_bytes):
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                raise ValueError("output budgets must be nonnegative integer byte counts")


@dataclass(frozen=True, slots=True)
class OutputState:
    owner_container_id: ContainerId | None = None
    stdout_seen: int = 0
    stderr_seen: int = 0
    stdout_retained: int = 0
    stderr_retained: int = 0
    combined_retained: int = 0
    overflow: bool = False
    capture_complete: bool = True
    termination_required: bool = False
    termination_confirmed: bool = False
    post_termination_drain_seen: int = 0
    drain_complete: bool = True
    next_sequence: int = 1
    last_sequence: int | None = None
    last_stream: Stream | None = None
    last_chunk_bytes: int | None = None
    last_chunk_sha256: str | None = None

    def __post_init__(self) -> None:
        counters = (self.stdout_seen, self.stderr_seen, self.stdout_retained,
                    self.stderr_retained, self.combined_retained,
                    self.post_termination_drain_seen, self.next_sequence)
        if any(not isinstance(value, int) or isinstance(value, bool) or value < 0 for value in counters):
            raise ValueError("output counters must be nonnegative integer byte counts")
        if self.next_sequence < 1 or self.stdout_retained > self.stdout_seen or self.stderr_retained > self.stderr_seen:
            raise ValueError("output counters are inconsistent")
        if self.combined_retained != self.stdout_retained + self.stderr_retained:
            raise ValueError("combined retained bytes must equal stream retained bytes")
        for flag in (self.overflow, self.capture_complete, self.termination_required,
                     self.termination_confirmed, self.drain_complete):
            if not isinstance(flag, bool):
                raise ValueError("output state flags must be explicit booleans")
        if self.owner_container_id is not None and not isinstance(self.owner_container_id, ContainerId):
            raise ValueError("output accounting requires a typed container identity")
        if self.last_sequence is None:
            if any(value is not None for value in (self.last_stream, self.last_chunk_bytes,
                                                    self.last_chunk_sha256)):
                raise ValueError("last observation facts must be all present or all absent")
        elif (not isinstance(self.last_sequence, int) or self.last_sequence < 1 or
              self.last_sequence >= self.next_sequence or not isinstance(self.last_stream, Stream) or
              not isinstance(self.last_chunk_bytes, int) or self.last_chunk_bytes < 0 or
              not isinstance(self.last_chunk_sha256, str) or len(self.last_chunk_sha256) != 64):
            raise ValueError("last observation identity is inconsistent")

    @property
    def termination_target(self) -> ContainerId | None:
        return self.owner_container_id if self.termination_required else None


def account_chunk(state: OutputState, budget: OutputBudget, stream: Stream,
                  chunk: bytes, sequence: int, container_id: ContainerId) -> OutputState:
    """Account exact bytes; retain counters only, never chunk contents."""
    if not isinstance(chunk, bytes):
        raise ValueError("stream chunk must be bytes")
    if not isinstance(container_id, ContainerId):
        raise ValueError("exact owned container identity is required")
    if state.owner_container_id is not None and state.owner_container_id != container_id:
        raise ValueError("output observations cannot change container identity")
    if not isinstance(sequence, int) or isinstance(sequence, bool) or sequence < 1:
        raise ValueError("stream sequence must be a positive integer")
    digest = hashlib.sha256(chunk).hexdigest()
    if sequence == state.last_sequence:
        if (state.last_stream == stream and state.last_chunk_bytes == len(chunk) and
                state.last_chunk_sha256 == digest):
            return state
        raise ValueError("repeated stream sequence has conflicting content")
    if sequence != state.next_sequence:
        raise ValueError("stream observations must be contiguous and ordered")
    if not isinstance(stream, Stream):
        raise ValueError("unknown output stream")

    seen_out = state.stdout_seen + (len(chunk) if stream == Stream.STDOUT else 0)
    seen_err = state.stderr_seen + (len(chunk) if stream == Stream.STDERR else 0)
    out_retained, err_retained = state.stdout_retained, state.stderr_retained
    combined_retained = state.combined_retained
    overflow = state.overflow
    capture_complete = state.capture_complete
    terminate = state.termination_required
    drain_seen = state.post_termination_drain_seen
    drain_complete = state.drain_complete

    if state.overflow:
        # Keep consuming/accounting without retaining bytes while termination
        # is outstanding; this avoids turning capture backpressure into safety.
        if state.termination_confirmed:
            remaining = max(0, budget.post_termination_drain_bytes - drain_seen)
            accepted = min(remaining, len(chunk))
            drain_seen += accepted
            if accepted < len(chunk):
                drain_complete = False
        capture_complete = False
    else:
        stream_limit = budget.stdout_bytes if stream == Stream.STDOUT else budget.stderr_bytes
        stream_retained = out_retained if stream == Stream.STDOUT else err_retained
        accepted = min(len(chunk), max(0, stream_limit - stream_retained),
                       max(0, budget.combined_bytes - combined_retained))
        if stream == Stream.STDOUT:
            out_retained += accepted
        else:
            err_retained += accepted
        combined_retained += accepted
        if accepted < len(chunk):
            overflow = True
            capture_complete = False
            terminate = True

    return replace(state, owner_container_id=container_id,
                   stdout_seen=seen_out, stderr_seen=seen_err,
                   stdout_retained=out_retained, stderr_retained=err_retained,
                   combined_retained=combined_retained, overflow=overflow,
                   capture_complete=capture_complete, termination_required=terminate,
                   post_termination_drain_seen=drain_seen, drain_complete=drain_complete,
                   next_sequence=sequence + 1, last_sequence=sequence,
                   last_stream=stream, last_chunk_bytes=len(chunk), last_chunk_sha256=digest)


def observe_termination(state: OutputState, terminal: bool) -> OutputState:
    if not isinstance(terminal, bool):
        raise ValueError("terminal observation must be explicit boolean")
    if not terminal:
        return state
    return replace(state, termination_confirmed=True)

