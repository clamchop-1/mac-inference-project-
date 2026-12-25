"""Pure deadline and output accounting tests; no transport or file access."""

import unittest

from runner.docker_qa_backend_v1 import ContainerId, OperationId
from runner.docker_qa_capture_v1 import (
    ClockObservation, DeadlineStatus, DispatchStartEvent, OutputBudget, OutputState,
    Stream, account_chunk, evaluate_deadline, observe_termination, start_deadline,
)

CONTAINER = ContainerId("c" * 64)


class DockerQACapturePureTests(unittest.TestCase):
    def test_deadline_requires_committed_dispatch_intent(self):
        with self.assertRaises(ValueError):
            DispatchStartEvent(OperationId("dispatch-1"), 7, False, "boot-1", 100)

    def test_deadline_uses_injected_monotonic_clock_and_boot_identity(self):
        event = DispatchStartEvent(OperationId("dispatch-1"), 7, True, "boot-1", 100)
        deadline = start_deadline(event, 50)
        self.assertEqual(evaluate_deadline(deadline, ClockObservation("boot-1", 149)).status,
                         DeadlineStatus.ACTIVE)
        self.assertEqual(evaluate_deadline(deadline, ClockObservation("boot-1", 150)).status,
                         DeadlineStatus.EXPIRED)

    def test_expiration_requests_termination_without_confirming_it(self):
        deadline = start_deadline(DispatchStartEvent(OperationId("dispatch-2"), 8, True,
                                                      "boot-1", 200), 10)
        result = evaluate_deadline(deadline, ClockObservation("boot-1", 210))
        self.assertTrue(result.termination_required)
        self.assertFalse(result.termination_confirmed)

    def test_host_boot_identity_mismatch_is_unknown(self):
        deadline = start_deadline(DispatchStartEvent(OperationId("dispatch-3"), 9, True,
                                                      "boot-1", 200), 10)
        result = evaluate_deadline(deadline, ClockObservation("boot-2", 220))
        self.assertEqual(result.status, DeadlineStatus.UNKNOWN)
        self.assertFalse(result.termination_required)

    def test_monotonic_clock_regression_is_unknown(self):
        deadline = start_deadline(DispatchStartEvent(OperationId("dispatch-4"), 10, True,
                                                      "boot-1", 200), 10)
        self.assertEqual(evaluate_deadline(deadline, ClockObservation("boot-1", 199)).status,
                         DeadlineStatus.UNKNOWN)

    def test_zero_byte_chunk_changes_no_byte_counts(self):
        state = account_chunk(OutputState(), OutputBudget(2, 2, 4, 2), Stream.STDOUT, b"", 1, CONTAINER)
        self.assertEqual((state.stdout_seen, state.stderr_seen, state.combined_retained), (0, 0, 0))
        self.assertFalse(state.overflow)

    def test_exact_stream_and_combined_budget_boundary_is_complete(self):
        budget = OutputBudget(3, 2, 5, 2)
        state = account_chunk(OutputState(), budget, Stream.STDOUT, b"abc", 1, CONTAINER)
        state = account_chunk(state, budget, Stream.STDERR, b"de", 2, CONTAINER)
        self.assertEqual(state.combined_retained, 5)
        self.assertFalse(state.overflow)
        self.assertTrue(state.capture_complete)

    def test_one_byte_overflow_requires_termination(self):
        state = account_chunk(OutputState(), OutputBudget(3, 3, 5, 2),
                              Stream.STDOUT, b"abcd", 1, CONTAINER)
        self.assertTrue(state.overflow)
        self.assertTrue(state.termination_required)
        self.assertFalse(state.termination_confirmed)
        self.assertEqual(state.termination_target, CONTAINER)
        self.assertEqual(state.stdout_retained, 3)
        self.assertEqual(state.combined_retained, 3)

    def test_multiple_chunks_are_counted_as_bytes(self):
        budget = OutputBudget(5, 5, 7, 2)
        state = account_chunk(OutputState(), budget, Stream.STDOUT, b"12", 1, CONTAINER)
        state = account_chunk(state, budget, Stream.STDOUT, b"345", 2, CONTAINER)
        self.assertEqual(state.stdout_seen, 5)
        self.assertEqual(state.stdout_retained, 5)
        self.assertFalse(state.overflow)

    def test_mixed_streams_enforce_combined_budget(self):
        budget = OutputBudget(5, 5, 4, 2)
        state = account_chunk(OutputState(), budget, Stream.STDOUT, b"abc", 1, CONTAINER)
        state = account_chunk(state, budget, Stream.STDERR, b"de", 2, CONTAINER)
        self.assertEqual(state.stdout_retained, 3)
        self.assertEqual(state.stderr_retained, 1)
        self.assertEqual(state.combined_retained, 4)
        self.assertTrue(state.overflow)
        self.assertTrue(state.termination_required)

    def test_zero_budget_with_nonempty_chunk_overflows_without_retention(self):
        state = account_chunk(OutputState(), OutputBudget(0, 0, 0, 0),
                              Stream.STDERR, b"x", 1, CONTAINER)
        self.assertEqual(state.stderr_retained, 0)
        self.assertTrue(state.overflow)
        self.assertTrue(state.termination_required)

    def test_oversized_chunk_never_increases_retention_past_budget(self):
        state = account_chunk(OutputState(), OutputBudget(4, 4, 4, 1),
                              Stream.STDOUT, b"x" * 100, 1, CONTAINER)
        self.assertEqual(state.stdout_retained, 4)
        self.assertLessEqual(state.combined_retained, 4)
        self.assertEqual(state.stdout_seen, 100)

    def test_repeated_identical_observation_is_idempotent(self):
        budget = OutputBudget(10, 10, 20, 2)
        state = account_chunk(OutputState(), budget, Stream.STDOUT, b"abc", 1, CONTAINER)
        self.assertIs(account_chunk(state, budget, Stream.STDOUT, b"abc", 1, CONTAINER), state)

    def test_repeated_sequence_with_different_bytes_is_rejected(self):
        state = account_chunk(OutputState(), OutputBudget(10, 10, 20, 2),
                              Stream.STDOUT, b"abc", 1, CONTAINER)
        with self.assertRaises(ValueError):
            account_chunk(state, OutputBudget(10, 10, 20, 2), Stream.STDOUT, b"abd", 1, CONTAINER)

    def test_out_of_order_observation_is_rejected(self):
        with self.assertRaises(ValueError):
            account_chunk(OutputState(), OutputBudget(10, 10, 20, 2),
                          Stream.STDOUT, b"abc", 2, CONTAINER)

    def test_invalid_chunk_type_is_rejected(self):
        with self.assertRaises(ValueError):
            account_chunk(OutputState(), OutputBudget(10, 10, 20, 2),
                          Stream.STDOUT, "not bytes", 1, CONTAINER)

    def test_output_after_overflow_is_not_retained(self):
        budget = OutputBudget(2, 2, 3, 3)
        state = account_chunk(OutputState(), budget, Stream.STDOUT, b"abcd", 1, CONTAINER)
        before = state.combined_retained
        state = account_chunk(state, budget, Stream.STDERR, b"z" * 50, 2, CONTAINER)
        self.assertEqual(state.combined_retained, before)
        self.assertEqual(state.stderr_retained, 0)
        self.assertEqual(state.stderr_seen, 50)
        self.assertTrue(state.termination_required)

    def test_stream_identity_cannot_switch_to_an_unrelated_container(self):
        budget = OutputBudget(10, 10, 20, 2)
        state = account_chunk(OutputState(), budget, Stream.STDOUT, b"a", 1, CONTAINER)
        with self.assertRaises(ValueError):
            account_chunk(state, budget, Stream.STDERR, b"b", 2, ContainerId("d" * 64))

    def test_post_termination_drain_is_separately_bounded(self):
        budget = OutputBudget(1, 1, 1, 2)
        state = account_chunk(OutputState(), budget, Stream.STDOUT, b"xx", 1, CONTAINER)
        state = observe_termination(state, True)
        state = account_chunk(state, budget, Stream.STDERR, b"abc", 2, CONTAINER)
        self.assertEqual(state.post_termination_drain_seen, 2)
        self.assertFalse(state.drain_complete)

    def test_termination_observation_must_be_explicit_boolean(self):
        with self.assertRaises(ValueError):
            observe_termination(OutputState(), None)


if __name__ == "__main__":
    unittest.main()
