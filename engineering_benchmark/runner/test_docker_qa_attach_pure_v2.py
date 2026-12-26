"""Pure D2 attach ordering and Docker frame tests; fake inputs only."""

import unittest
from dataclasses import replace

from runner.docker_qa_backend_v1 import (
    AttemptId, AuthorizationId, BackendId, ContainerHandle, ContainerId,
    DaemonEpoch, Digest, OperationId, PolicyProfileId,
    ProfileBinding, ProfileState, WorkloadId, ExecutionPurpose,
)
from runner.docker_qa_capture_v1 import OutputBudget, OutputState, Stream
from runner.docker_qa_engine_v2 import (
    DispatchPlan, EngineApiVersion, EngineRequest, WireCaptureBudgetBinding,
    wire_capture_budget_identity,
)
from runner.docker_qa_attach_v2 import (
    AttachPhase, AttachProtocolError, CapturedSegment, FakeAttachTransport,
    CaptureAction, ParserLimits, acknowledge_attach, authorize_start, begin_attach, feed_attach,
    finish_attach, mark_started, observe_terminal,
    next_capture_action,
)


def fixture(output_budget=None, wire_max=4096, max_frame=1024, max_feed=4096):
    handle = ContainerHandle(ContainerId("b" * 64), AttemptId("attach-attempt"),
                             BackendId("docker-synthetic"), DaemonEpoch("daemon-epoch-1"),
                             OperationId("prepare-1"))
    api = EngineApiVersion("1.57")
    workload = WorkloadId("f03-attach-synthetic")
    base = f"/v{api.value}/containers/{handle.container_id.value}"
    envelope = (api, handle.backend_id, handle.daemon_epoch, handle.attempt_id, workload,
                AuthorizationId("attach-auth"), OperationId("dispatch-1"), handle.container_id,
                Digest("c" * 64), True)
    attach = EngineRequest("POST", base + "/attach",
                           (("logs", "0"), ("stderr", "1"), ("stdin", "0"),
                            ("stdout", "1"), ("stream", "1")),
                           None, *envelope)
    start = EngineRequest("POST", base + "/start", (), None, *envelope)
    output_budget = output_budget or OutputBudget(64, 64, 96, 16)
    binding = ProfileBinding(PolicyProfileId("attach-output-synthetic"),
                             ProfileState.SYNTHETIC_RESOLVED,
                             handle.backend_id, workload)
    wire = WireCaptureBudgetBinding(binding, wire_max)
    plan = DispatchPlan(attach, start, Digest("c" * 64), binding.profile_id,
                        binding.profile_id, wire_max, wire_capture_budget_identity(wire))
    limits = ParserLimits(binding, ExecutionPurpose.SYNTHETIC_MODEL,
                          max_frame, max_feed, wire, output_budget)
    session = begin_attach(plan, handle, limits)
    budget = output_budget
    return handle, plan, session, limits, budget


def parser_limits_for(session, budget, max_frame=1024, max_feed=4096):
    request = session.plan.attach
    binding = ProfileBinding(PolicyProfileId("attach-output-synthetic"),
                             ProfileState.SYNTHETIC_RESOLVED,
                             request.backend_id, request.workload_id)
    wire = session.limits.wire_budget
    return ParserLimits(binding, ExecutionPurpose.SYNTHETIC_MODEL,
                        max_frame, max_feed, wire, budget)


def frame(stream_id, payload, reserved=b"\x00\x00\x00", declared=None):
    length = len(payload) if declared is None else declared
    return bytes((stream_id,)) + reserved + length.to_bytes(4, "big") + payload


def running_session(output_budget=None, wire_max=4096, max_frame=1024, max_feed=4096):
    handle, plan, session, limits, budget = fixture(output_budget, wire_max, max_frame, max_feed)
    attached = FakeAttachTransport().acknowledge(session)
    start_session, start_request = authorize_start(attached, handle.container_id, handle.daemon_epoch)
    running = mark_started(start_session, start_request, handle.container_id, handle.daemon_epoch)
    return handle, plan, running, limits, budget


class DockerQAAttachPureTests(unittest.TestCase):
    def test_start_is_rejected_before_attach_acknowledgement(self):
        handle, _, session, _, _ = fixture()
        with self.assertRaises(AttachProtocolError):
            authorize_start(session, handle.container_id, handle.daemon_epoch)

    def test_attach_acknowledgement_binds_full_container_and_daemon_epoch(self):
        handle, _, session, _, _ = fixture()
        with self.assertRaises(AttachProtocolError):
            acknowledge_attach(session, ContainerId("d" * 64), handle.daemon_epoch, "stream-1")
        with self.assertRaises(AttachProtocolError):
            acknowledge_attach(session, handle.container_id, DaemonEpoch("other-epoch"), "stream-1")

    def test_start_requires_opaque_established_stream_identity(self):
        handle, _, session, _, _ = fixture()
        with self.assertRaises(AttachProtocolError):
            acknowledge_attach(session, handle.container_id, handle.daemon_epoch, "")

    def test_unresolved_parser_policy_fails_closed(self):
        handle, _, session, _, budget = fixture()
        binding = ProfileBinding(PolicyProfileId("attach-output-unresolved"),
                                 ProfileState.UNRESOLVED, handle.backend_id,
                                 session.plan.attach.workload_id)
        with self.assertRaises(ValueError):
            ParserLimits(binding, ExecutionPurpose.SYNTHETIC_MODEL, 1024, 4096,
                         WireCaptureBudgetBinding(binding, 4096), budget)

    def test_synthetic_parser_policy_cannot_claim_real_backend(self):
        handle, _, session, _, budget = fixture()
        binding = ProfileBinding(PolicyProfileId("attach-output-synthetic"),
                                 ProfileState.SYNTHETIC_RESOLVED, handle.backend_id,
                                 session.plan.attach.workload_id)
        with self.assertRaises(ValueError):
            ParserLimits(binding, ExecutionPurpose.REAL_BACKEND, 1024, 4096,
                         WireCaptureBudgetBinding(binding, 4096), budget)

    def test_attach_ack_then_start_enforces_order(self):
        handle, plan, session, _, _ = fixture()
        attached = FakeAttachTransport().acknowledge(session)
        started, request = authorize_start(attached, handle.container_id, handle.daemon_epoch)
        running = mark_started(started, request, handle.container_id, handle.daemon_epoch)
        self.assertEqual(attached.phase, AttachPhase.ATTACHED)
        self.assertEqual(request, plan.start)
        self.assertEqual(running.phase, AttachPhase.RUNNING)

    def test_wrong_start_request_cannot_advance_session(self):
        handle, plan, session, _, _ = fixture()
        attached = FakeAttachTransport().acknowledge(session)
        authorized, _ = authorize_start(attached, handle.container_id, handle.daemon_epoch)
        other = EngineRequest("POST", plan.start.path, (), None,
                              plan.start.api_version, plan.start.backend_id,
                              plan.start.daemon_epoch, plan.start.attempt_id, plan.start.workload_id,
                              plan.start.authorization_id, OperationId("dispatch-other"),
                              plan.start.container_id, plan.start.payload_digest, True)
        with self.assertRaises(ValueError):
            mark_started(authorized, other, handle.container_id, handle.daemon_epoch)

    def test_fragmented_header_is_retained_only_as_bounded_header(self):
        _, _, running, limits, budget = running_session()
        first = feed_attach(running, b"\x01\x00", limits, budget)
        self.assertEqual(first.session.pending_header, b"\x01\x00")
        second = feed_attach(first.session, b"\x00\x00\x00\x00\x00\x03abc", limits, budget)
        self.assertEqual(b"".join(x.data for x in second.captured), b"abc")

    def test_fragmented_payload_is_accounted_without_losing_bytes(self):
        _, _, running, limits, budget = running_session()
        first = feed_attach(running, frame(1, b"ab")[:-1], limits, budget)
        self.assertEqual(first.session.frame_remaining, 1)
        second = feed_attach(first.session, b"b", limits, budget)
        self.assertEqual(b"".join(x.data for x in first.captured + second.captured), b"ab")

    def test_multiple_frames_in_one_feed_keep_stream_identity(self):
        _, _, running, limits, budget = running_session()
        result = feed_attach(running, frame(1, b"out") + frame(2, b"err"), limits, budget)
        self.assertEqual([(x.stream, x.data) for x in result.captured],
                         [(Stream.STDOUT, b"out"), (Stream.STDERR, b"err")])

    def test_zero_length_frame_is_valid(self):
        _, _, running, limits, budget = running_session()
        result = feed_attach(running, frame(1, b""), limits, budget)
        self.assertEqual(result.captured, ())
        self.assertTrue(result.capture_complete)

    def test_invalid_stream_identifier_is_rejected(self):
        handle, _, running, _, _ = running_session()
        malformed_frame = frame(3, b"x")
        result = feed_attach(running, malformed_frame)
        self.assertEqual(result.protocol_failure, "UNSUPPORTED_STREAM_IDENTIFIER")
        self.assertEqual(result.session.pending_header, b"")
        self.assertIsNone(result.session.frame_stream)
        self.assertEqual(result.session.pre_terminal_wire_bytes_seen, len(malformed_frame))
        self.assertEqual(result.session.pre_terminal_wire_bytes_rejected, 0)
        self.assertEqual(result.captured, ())
        self.assertTrue(result.termination_required)
        self.assertFalse(result.session.output.termination_confirmed)
        self.assertFalse(result.capture_complete)
        self.assertEqual(next_capture_action(result.session),
                         CaptureAction.REQUEST_EXACT_CONTAINER_TERMINATION_AND_QUARANTINE)
        with self.assertRaises(AttachProtocolError):
            feed_attach(result.session, b"ignored")

        handle, _, running, _, _ = running_session(wire_max=8)
        malformed_header = frame(3, b"")
        first = feed_attach(running, malformed_header[:3])
        self.assertEqual(first.session.pending_header, malformed_header[:3])
        second = feed_attach(first.session, malformed_header[3:])
        self.assertEqual(second.protocol_failure, "UNSUPPORTED_STREAM_IDENTIFIER")
        self.assertEqual(second.session.pending_header, b"")
        self.assertEqual(second.session.pre_terminal_wire_bytes_seen, 8)
        self.assertEqual(second.wire_bytes_accepted, 5)
        self.assertEqual(second.wire_bytes_rejected, 0)
        self.assertTrue(second.termination_required)
        self.assertFalse(second.session.output.termination_confirmed)
        self.assertFalse(second.capture_complete)
        terminal = observe_terminal(second.session, handle.container_id, handle.daemon_epoch)
        drained = feed_attach(terminal, b"ignored!")
        self.assertEqual(drained.session.post_terminal_drain_seen, 8)
        self.assertEqual(drained.session.pre_terminal_wire_bytes_seen, 8)
        self.assertEqual(drained.captured, ())
        self.assertFalse(drained.capture_complete)
        self.assertEqual(next_capture_action(drained.session),
                         CaptureAction.CLOSE_AFTER_TERMINAL_DRAIN_AND_QUARANTINE)

    def test_nonzero_reserved_header_is_rejected(self):
        _, _, running, _, _ = running_session()
        malformed_frame = frame(1, b"x", b"\x00\x01\x00")
        result = feed_attach(running, malformed_frame)
        self.assertEqual(result.protocol_failure, "NONZERO_RESERVED_HEADER")
        self.assertEqual(result.session.pending_header, b"")
        self.assertIsNone(result.session.frame_stream)
        self.assertEqual(result.session.pre_terminal_wire_bytes_seen, len(malformed_frame))
        self.assertEqual(result.session.pre_terminal_wire_bytes_rejected, 0)
        self.assertEqual(result.captured, ())
        self.assertTrue(result.termination_required)
        self.assertFalse(result.session.output.termination_confirmed)
        self.assertFalse(result.capture_complete)

        handle, _, running, _, _ = running_session(wire_max=8)
        malformed_header = frame(1, b"", b"\x00\x01\x00")
        first = feed_attach(running, malformed_header[:4])
        self.assertEqual(first.session.pending_header, malformed_header[:4])
        second = feed_attach(first.session, malformed_header[4:])
        self.assertEqual(second.protocol_failure, "NONZERO_RESERVED_HEADER")
        self.assertEqual(second.session.pending_header, b"")
        self.assertEqual(second.session.pre_terminal_wire_bytes_seen, 8)
        self.assertEqual(second.wire_bytes_accepted, 4)
        self.assertEqual(second.wire_bytes_rejected, 0)
        self.assertTrue(second.termination_required)
        self.assertFalse(second.session.output.termination_confirmed)
        self.assertFalse(second.capture_complete)
        self.assertEqual(next_capture_action(second.session),
                         CaptureAction.REQUEST_EXACT_CONTAINER_TERMINATION_AND_QUARANTINE)

    def test_oversized_declared_length_is_rejected_before_payload(self):
        _, _, running, _, budget = running_session(max_frame=4)
        limits = running.limits
        malicious = b"\x01\x00\x00\x00" + (0xffffffff).to_bytes(4, "big")
        result = feed_attach(running, malicious, limits, budget)
        self.assertEqual(result.protocol_failure, "DECLARED_FRAME_TOO_LARGE")

    def test_transport_feed_bound_is_enforced(self):
        _, _, running, _, budget = running_session()
        limits = parser_limits_for(running, budget, max_feed=4096)
        with self.assertRaises(AttachProtocolError):
            feed_attach(running, b"x" * 4097, limits, budget)

    def test_feed_rejects_policy_scope_or_budget_mismatch(self):
        handle, _, running, limits, budget = running_session()
        wrong_limits = replace(limits, max_frame_bytes=limits.max_frame_bytes - 1)
        with self.assertRaises(AttachProtocolError):
            feed_attach(running, frame(1, b"x"), wrong_limits, budget)
        with self.assertRaises(AttachProtocolError):
            feed_attach(running, frame(1, b"x"), limits, OutputBudget(1, 1, 1, 1))

    def test_feed_rejects_policy_purpose_mismatched_with_request_class(self):
        _, _, running, _, budget = running_session()
        with self.assertRaises(ValueError):
            real_limits = replace(running.limits, purpose=ExecutionPurpose.REAL_BACKEND)
            feed_attach(running, frame(1, b"x"), real_limits, budget)

    def test_exact_output_budget_boundary_does_not_overflow(self):
        budget = OutputBudget(3, 3, 4, 8)
        _, _, running, _, _ = running_session(budget)
        limits = parser_limits_for(running, budget)
        result = feed_attach(running, frame(1, b"abc"), limits, budget)
        self.assertEqual(result.captured[0].data, b"abc")
        self.assertFalse(result.termination_required)

    def test_one_byte_overflow_retains_only_prefix_and_requires_termination(self):
        budget = OutputBudget(3, 3, 4, 8)
        _, _, running, _, _ = running_session(budget)
        limits = parser_limits_for(running, budget)
        result = feed_attach(running, frame(1, b"abcd"), limits, budget)
        self.assertEqual(result.captured[0].data, b"abc")
        self.assertTrue(result.captured[0].truncated)
        self.assertTrue(result.termination_required)
        self.assertFalse(result.session.output.termination_confirmed)

    def test_combined_budget_is_shared_across_stdout_and_stderr(self):
        budget = OutputBudget(8, 8, 4, 8)
        _, _, running, _, _ = running_session(budget)
        limits = parser_limits_for(running, budget)
        first = feed_attach(running, frame(1, b"abc"), limits, budget)
        second = feed_attach(first.session, frame(2, b"xy"), limits, budget)
        self.assertEqual(second.captured[-1].data, b"x")
        self.assertTrue(second.termination_required)

    def test_output_overflow_does_not_claim_termination(self):
        budget = OutputBudget(8, 8, 8, 8)
        _, _, running, _, _ = running_session(budget)
        limits = parser_limits_for(running, budget)
        result = feed_attach(running, frame(1, b"x" * 65), limits, budget)
        self.assertTrue(result.termination_required)
        self.assertFalse(result.session.output.termination_confirmed)
        self.assertEqual(next_capture_action(result.session),
                         CaptureAction.REQUEST_EXACT_CONTAINER_TERMINATION_AND_DRAIN)

    def test_post_terminal_drain_budget_marks_capture_incomplete(self):
        handle, _, running, _, _ = running_session()
        drain_budget = OutputBudget(8, 8, 8, 4)
        _, _, running, _, _ = running_session(drain_budget)
        overflow = feed_attach(running, frame(1, b"x" * 65))
        terminal = observe_terminal(overflow.session, handle.container_id, handle.daemon_epoch)
        result = feed_attach(terminal, frame(2, b"") + frame(2, b""))
        self.assertTrue(result.session.drain_exhausted)
        self.assertFalse(result.capture_complete)
        with self.assertRaises(AttachProtocolError):
            feed_attach(result.session, frame(2, b"x"))

    def test_zero_length_frames_consume_cumulative_wire_budget_across_feeds(self):
        _, _, running, _, _ = running_session(wire_max=16)
        first = feed_attach(running, frame(1, b""))
        self.assertEqual(first.session.pre_terminal_wire_bytes_seen, 8)
        second = feed_attach(first.session, frame(2, b""))
        self.assertEqual(second.session.pre_terminal_wire_bytes_seen, 16)
        self.assertFalse(second.session.pre_terminal_wire_exhausted)
        third = feed_attach(second.session, frame(1, b""))
        self.assertEqual(third.wire_bytes_accepted, 0)
        self.assertEqual(third.wire_bytes_rejected, 8)
        self.assertTrue(third.termination_required)
        self.assertFalse(third.session.output.termination_confirmed)

    def test_multiple_zero_length_frames_in_one_feed_hit_exact_boundary(self):
        _, _, running, _, _ = running_session(wire_max=16)
        result = feed_attach(running, frame(1, b"") + frame(2, b""))
        self.assertEqual(result.session.pre_terminal_wire_bytes_seen, 16)
        self.assertEqual(result.wire_bytes_rejected, 0)
        self.assertTrue(result.capture_complete)

    def test_fragmented_header_and_payload_cannot_cross_wire_budget(self):
        _, _, running, _, _ = running_session(wire_max=7)
        first = feed_attach(running, b"\x01\x00\x00\x00")
        second = feed_attach(first.session, b"\x00\x00\x00\x01")
        self.assertEqual(second.session.pre_terminal_wire_bytes_seen, 7)
        self.assertEqual(second.session.pre_terminal_wire_bytes_rejected, 1)
        self.assertEqual(second.session.pending_header, b"\x01\x00\x00\x00\x00\x00\x00")
        self.assertEqual(next_capture_action(second.session),
                         CaptureAction.REQUEST_EXACT_CONTAINER_TERMINATION_AND_DRAIN)

        _, _, running, _, _ = running_session(wire_max=10)
        frame_bytes = frame(1, b"abc")
        first = feed_attach(running, frame_bytes[:9])
        second = feed_attach(first.session, frame_bytes[9:])
        self.assertEqual(second.wire_bytes_accepted, 1)
        self.assertEqual(second.wire_bytes_rejected, 1)
        self.assertTrue(second.session.pre_terminal_wire_exhausted)

    def test_mixed_frames_and_zero_wire_budget_fail_closed(self):
        _, _, running, _, _ = running_session(wire_max=27)
        payload = frame(1, b"") + frame(2, b"abc") + frame(1, b"")
        result = feed_attach(running, payload)
        self.assertEqual(len(frame(1, b"")), 8)
        self.assertEqual(len(frame(2, b"abc")), 11)
        self.assertEqual(len(frame(1, b"")), 8)
        self.assertEqual(len(payload), 27)
        self.assertEqual(result.session.pre_terminal_wire_bytes_seen, 27)
        self.assertEqual(result.wire_bytes_accepted, 27)
        self.assertEqual(result.session.pre_terminal_wire_bytes_rejected, 0)

        _, _, zero, _, _ = running_session(wire_max=0)
        empty = feed_attach(zero, b"")
        self.assertFalse(empty.session.pre_terminal_wire_exhausted)
        rejected = feed_attach(empty.session, frame(1, b""))
        self.assertEqual(rejected.wire_bytes_accepted, 0)
        self.assertEqual(rejected.wire_bytes_rejected, 8)
        self.assertFalse(rejected.capture_complete)

    def test_terminal_drain_does_not_replenish_preterminal_budget(self):
        handle, _, running, _, _ = running_session(wire_max=8)
        exhausted = feed_attach(running, frame(1, b"") + b"x")
        self.assertTrue(exhausted.session.pre_terminal_wire_exhausted)
        terminal = observe_terminal(exhausted.session, handle.container_id, handle.daemon_epoch)
        drained = feed_attach(terminal, frame(2, b""))
        self.assertEqual(drained.session.pre_terminal_wire_bytes_seen, 8)
        self.assertEqual(drained.session.pre_terminal_wire_bytes_rejected, 1)
        self.assertEqual(drained.session.post_terminal_drain_seen, 8)
        with self.assertRaises(AttachProtocolError):
            observe_terminal(terminal, handle.container_id, handle.daemon_epoch)

    def test_invalid_wire_budget_and_session_policy_replacement_fail_closed(self):
        handle, _, running, limits, budget = running_session()
        with self.assertRaises(ValueError):
            WireCaptureBudgetBinding(limits.binding, -1)
        with self.assertRaises(ValueError):
            WireCaptureBudgetBinding(limits.binding, True)
        with self.assertRaises(AttachProtocolError):
            feed_attach(running, b"", replace(limits, max_frame_bytes=limits.max_frame_bytes - 1), budget)

    def test_terminal_observation_rejects_unrelated_epoch(self):
        handle, _, running, _, _ = running_session()
        with self.assertRaises(AttachProtocolError):
            observe_terminal(running, handle.container_id, DaemonEpoch("unrelated"))

    def test_disconnect_before_terminal_is_incomplete(self):
        _, _, running, _, _ = running_session()
        disconnected, disposition = finish_attach(running, True)
        self.assertFalse(disposition.complete)
        self.assertEqual(disposition.reason, "disconnect before terminal observation")
        self.assertEqual(next_capture_action(disconnected),
                         CaptureAction.QUARANTINE_DISCONNECTED_UNKNOWN_CONTAINMENT)

    def test_truncated_frame_at_disconnect_is_incomplete(self):
        _, _, running, limits, budget = running_session()
        partial = feed_attach(running, frame(1, b"abc")[:-1], limits, budget).session
        _, disposition = finish_attach(partial, True)
        self.assertFalse(disposition.complete)
        self.assertEqual(disposition.reason, "truncated Docker frame")

    def test_terminal_clean_disconnect_can_be_complete(self):
        handle, _, running, limits, budget = running_session()
        result = feed_attach(running, frame(1, b"ok"), limits, budget)
        terminal = observe_terminal(result.session, handle.container_id, handle.daemon_epoch)
        _, disposition = finish_attach(terminal, True)
        self.assertTrue(disposition.complete)


if __name__ == "__main__":
    unittest.main()
