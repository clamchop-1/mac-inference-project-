"""Pure lifecycle/policy tests. No Docker, socket, process, or filesystem use."""

import unittest
from dataclasses import replace

from runner.docker_qa_backend_v1 import (
    AttemptId, AttemptPhase, AttemptState, AuthorizationId, AuthorizedContainerSpec,
    BackendId, CommandId, ConfigComparison, ConfigStatus, ContainmentState,
    ContainerHandle, ContainerId,
    DaemonEpoch, Digest, DurableCommitRef,
    DurableIntent, EffectiveConfigurationObservation, EnvironmentProfile, EvidenceState,
    ExecutionOutcome, ExecutionPurpose, ExternalOutcome, FakeDockerBackend,
    ImageIdentity, IndependentQADisposition,
    MountObservation, OperationId, OperationKind, OutputProfile, PolicyError,
    PolicyProfileId, PolicyReferences, ProfileBinding, ProfileState, RemovalObservation,
    ResourceProfile,
    SecurityProfile, StagedInput, StagedInputId, TransitionError,
    apply_config_result, apply_disposal_result, apply_dispatch_reconciliation,
    apply_dispatch_result, apply_prepare_reconciliation, apply_prepare_result,
    apply_termination_result, compare_configuration, mark_client_interrupted,
    mark_evidence, observe_container,
    record_intent, release_reservation, request_termination, resolve_policy,
    resolve_quarantine, WorkloadId,
)


def digest(ch: str = "a") -> Digest:
    return Digest(ch * 64)


def fixture_spec():
    backend = BackendId("docker-desktop-linux-arm64")
    workload = WorkloadId("f03-fixed")
    refs = tuple(PolicyProfileId(x) for x in ("security", "resources", "output", "environment"))
    spec = AuthorizedContainerSpec(
        AttemptId("attempt-1"), workload, AuthorizationId("auth-1"), backend,
        DaemonEpoch("epoch-1"), ImageIdentity(digest("1"), digest("2"), digest("3"), "linux/arm64/v8"),
        (StagedInput(StagedInputId("input-schema"), digest("4"), "mount-schema"),),
        CommandId("fixed-test-command"),
        PolicyReferences(*refs))
    b = lambda pid: ProfileBinding(pid, ProfileState.SYNTHETIC_RESOLVED, backend, workload)
    policies = (
        SecurityProfile(b(refs[0]), "none", True, 65532, 65532, ("ALL",), True,
                        digest("5"), False, "none", False, "no"),
        ResourceProfile(b(refs[1]), 500, 536870912, 8, 16777216, 1048576),
        OutputProfile(b(refs[2]), 4096, 4096, 6144, 1024),
        EnvironmentProfile(b(refs[3]), True, ("LANG=C", "PYTHONDONTWRITEBYTECODE=1")),
    )
    return spec, policies


def intent(state, kind, seq, name=None):
    return DurableIntent(OperationId(name or f"op-{kind.value.lower()}-{seq}"),
                         state.attempt_id, state.authorization_id, state.backend_id,
                         state.daemon_epoch, kind,
                         digest("6"), seq, DurableCommitRef(f"commit-{seq}"), True, True)


def prepared_state():
    spec, profiles = fixture_spec()
    policy = resolve_policy(spec, profiles, ExecutionPurpose.SYNTHETIC_MODEL)
    state = AttemptState(spec.attempt_id, spec.backend_id, spec.daemon_epoch,
                         spec.authorization_id)
    prep = intent(state, OperationKind.PREPARE, 1)
    state = record_intent(state, prep)
    fake = FakeDockerBackend({prep.operation_id: ExternalOutcome.PERFORMED})
    outcome, handle = fake.invoke(state, prep)
    state = apply_prepare_result(state, prep.operation_id, outcome, handle)
    expected = EffectiveConfigurationObservation(
        True, handle.container_id, spec.attempt_id, spec.backend_id, spec.daemon_epoch,
        spec.image, spec.command_id, 65532, 65532, ("LANG=C", "PYTHONDONTWRITEBYTECODE=1"),
        (MountObservation(spec.staged_inputs[0].input_id, spec.staged_inputs[0].digest,
                          spec.staged_inputs[0].mount_token, True),),
        "none", True, ("ALL",), True, digest("5"), False, "none", False, "no",
        500, 536870912, 8, 16777216)
    comparison = compare_configuration(spec, policy, handle, expected)
    state = apply_config_result(state, handle, comparison)
    return spec, policy, state, handle, fake


class DockerQAPolicyAndLifecyclePureTests(unittest.TestCase):
    def test_synthetic_policy_bundle_resolves_only_for_synthetic_purpose(self):
        spec, policies = fixture_spec()
        result = resolve_policy(spec, policies, ExecutionPurpose.SYNTHETIC_MODEL)
        self.assertEqual(result.purpose, ExecutionPurpose.SYNTHETIC_MODEL)
        self.assertEqual(result.security.auto_remove, False)

    def test_missing_policy_category_fails_closed(self):
        spec, policies = fixture_spec()
        with self.assertRaises(PolicyError):
            resolve_policy(spec, policies[:3], ExecutionPurpose.SYNTHETIC_MODEL)

    def test_unresolved_policy_profile_fails_closed(self):
        spec, policies = fixture_spec()
        unresolved = tuple(
            SecurityProfile(replace_binding(p.binding, state=ProfileState.UNRESOLVED),
                            p.network_mode, p.read_only_root, p.uid, p.gid,
                            p.dropped_capabilities, p.no_new_privileges, p.seccomp_identity,
                            p.tty, p.log_driver, p.auto_remove, p.restart_policy)
            if isinstance(p, SecurityProfile) else p for p in policies)
        with self.assertRaises(PolicyError):
            resolve_policy(spec, unresolved, ExecutionPurpose.SYNTHETIC_MODEL)

    def test_synthetic_profiles_cannot_qualify_real_backend(self):
        spec, policies = fixture_spec()
        with self.assertRaises(PolicyError):
            resolve_policy(spec, policies, ExecutionPurpose.REAL_BACKEND)

    def test_policy_identity_mismatch_fails_closed(self):
        spec, policies = fixture_spec()
        bad = list(policies)
        p = bad[0]
        bad[0] = SecurityProfile(replace_binding(p.binding, profile_id=PolicyProfileId("other")),
                                 p.network_mode, p.read_only_root, p.uid, p.gid,
                                 p.dropped_capabilities, p.no_new_privileges, p.seccomp_identity,
                                 p.tty, p.log_driver, p.auto_remove, p.restart_policy)
        with self.assertRaises(PolicyError):
            resolve_policy(spec, bad, ExecutionPurpose.SYNTHETIC_MODEL)

    def test_backend_or_workload_inapplicable_policy_fails_closed(self):
        spec, policies = fixture_spec()
        bad = list(policies)
        p = bad[1]
        bad[1] = ResourceProfile(replace_binding(p.binding, backend_id=BackendId("other-backend")),
                                 p.cpu_millis, p.memory_bytes, p.pids_limit,
                                 p.tmpfs_bytes, p.evidence_bytes)
        with self.assertRaises(PolicyError):
            resolve_policy(spec, bad, ExecutionPurpose.SYNTHETIC_MODEL)

    def test_auto_remove_enabled_is_rejected(self):
        spec, policies = fixture_spec()
        bad = list(policies)
        p = bad[0]
        bad[0] = SecurityProfile(p.binding, p.network_mode, p.read_only_root, p.uid, p.gid,
                                 p.dropped_capabilities, p.no_new_privileges, p.seccomp_identity,
                                 p.tty, p.log_driver, True, p.restart_policy)
        with self.assertRaises(PolicyError):
            resolve_policy(spec, bad, ExecutionPurpose.SYNTHETIC_MODEL)

    def test_exact_configuration_accepts_exact_environment_and_mounts(self):
        _spec, _policy, state, _handle, _fake = prepared_state()
        self.assertEqual(state.config_status, ConfigStatus.MATCH)
        self.assertEqual(state.phase, AttemptPhase.PREPARED)

    def test_missing_inherited_environment_entry_is_definite_mismatch(self):
        spec, policy, state, handle, _fake = prepared_state()
        observation = exact_observation(spec, handle, environment=("LANG=C",))
        result = compare_configuration(spec, policy, handle, observation)
        self.assertEqual(result.status, ConfigStatus.MISMATCH)
        self.assertIn("environment", result.mismatches)

    def test_unexpected_inherited_environment_entry_is_definite_mismatch(self):
        spec, policy, _state, handle, _fake = prepared_state()
        observation = exact_observation(
            spec, handle, environment=("LANG=C", "PYTHONDONTWRITEBYTECODE=1", "GPG_KEY=synthetic"))
        result = compare_configuration(spec, policy, handle, observation)
        self.assertEqual(result.status, ConfigStatus.MISMATCH)
        self.assertIn("environment", result.mismatches)

    def test_empty_environment_value_is_not_absent_variable(self):
        spec, policy, state, handle, _fake = prepared_state()
        observation = exact_observation(spec, handle, environment=("LANG=C", "PYTHONDONTWRITEBYTECODE="))
        result = compare_configuration(spec, policy, handle, observation)
        self.assertEqual(result.status, ConfigStatus.MISMATCH)

    def test_duplicate_effective_environment_is_rejected(self):
        spec, policy, _state, handle, _fake = prepared_state()
        observation = exact_observation(spec, handle,
                                        environment=("LANG=C", "LANG=C", "PYTHONDONTWRITEBYTECODE=1"))
        self.assertEqual(compare_configuration(spec, policy, handle, observation).status,
                         ConfigStatus.MISMATCH)

    def test_effective_network_configuration_mismatch_quarantines_before_start(self):
        spec, policy, state, handle, _fake = prepared_state()
        observation = exact_observation(spec, handle, network="bridge")
        state = apply_config_result(state, handle, compare_configuration(spec, policy, handle, observation))
        self.assertEqual(state.phase, AttemptPhase.QUARANTINED)
        self.assertEqual(state.container, handle)
        self.assertTrue(state.reservation_held)
        self.assertEqual(len(state.expected_config_identity), 64)
        self.assertEqual(len(state.observed_config_identity), 64)

    def test_incomplete_effective_configuration_quarantines_before_start(self):
        spec, policy, state, handle, _fake = prepared_state()
        observation = replace(exact_observation(spec, handle), complete=False, image=None)
        comparison = compare_configuration(spec, policy, handle, observation)
        self.assertEqual(comparison.status, ConfigStatus.INCOMPLETE)
        state = apply_config_result(state, handle, comparison)
        self.assertEqual(state.phase, AttemptPhase.QUARANTINED)
        self.assertEqual(state.container, handle)
        self.assertTrue(state.reservation_held)
        self.assertEqual(len(state.expected_config_identity), 64)
        self.assertEqual(len(state.observed_config_identity), 64)

    def test_side_effect_requires_committed_durable_intent(self):
        state = AttemptState(AttemptId("a1"), BackendId("b1"), DaemonEpoch("e1"), AuthorizationId("auth-1"))
        uncommitted = DurableIntent(OperationId("op1"), state.attempt_id, state.authorization_id,
                                    state.backend_id,
                                    state.daemon_epoch, OperationKind.PREPARE, digest(), 1,
                                    DurableCommitRef("c1"), True, False)
        fake = FakeDockerBackend()
        with self.assertRaises(TransitionError):
            record_intent(state, uncommitted)
        committed_but_unrecorded = replace(uncommitted, committed=True)
        with self.assertRaises(TransitionError):
            fake.invoke(state, committed_but_unrecorded)
        self.assertEqual(fake.calls, ())

    def test_full_container_identity_is_retained_before_dispatch(self):
        spec, _policy, state, handle, _fake = prepared_state()
        self.assertEqual(state.container, handle)
        self.assertEqual(len(handle.container_id.value), 64)
        dispatch = intent(state, OperationKind.DISPATCH, 2)
        state = record_intent(state, dispatch)
        state = apply_dispatch_result(state, dispatch.operation_id, handle, ExternalOutcome.PERFORMED)
        self.assertEqual(state.phase, AttemptPhase.RUNNING)

    def test_ambiguous_create_quarantines_and_never_replays(self):
        state = AttemptState(AttemptId("a2"), BackendId("b1"), DaemonEpoch("e1"), AuthorizationId("auth-2"))
        prep = intent(state, OperationKind.PREPARE, 1, "create-ambiguous")
        state = record_intent(state, prep)
        fake = FakeDockerBackend({prep.operation_id: ExternalOutcome.UNKNOWN})
        outcome, handle = fake.invoke(state, prep)
        state = apply_prepare_result(state, prep.operation_id, outcome, handle)
        with self.assertRaises(TransitionError):
            fake.invoke(state, prep)
        self.assertEqual(fake.reconcile(prep.operation_id), ExternalOutcome.UNKNOWN)
        self.assertEqual(state.phase, AttemptPhase.QUARANTINED)
        self.assertTrue(state.reservation_held)
        self.assertEqual(len(fake.calls), 1)

    def test_ambiguous_create_reconciles_exact_handle_without_second_create(self):
        state = AttemptState(AttemptId("a4"), BackendId("b1"), DaemonEpoch("e1"), AuthorizationId("auth-4"))
        prep = intent(state, OperationKind.PREPARE, 1, "create-reconcile")
        state = record_intent(state, prep)
        fake = FakeDockerBackend({prep.operation_id: ExternalOutcome.UNKNOWN})
        outcome, _ = fake.invoke(state, prep)
        state = apply_prepare_result(state, prep.operation_id, outcome, None)
        reconciled_handle = ContainerHandle(ContainerId("d" * 64), state.attempt_id,
                                            state.backend_id, state.daemon_epoch,
                                            prep.operation_id)
        state = apply_prepare_reconciliation(state, prep.operation_id,
                                             ExternalOutcome.PERFORMED, reconciled_handle)
        self.assertEqual(state.phase, AttemptPhase.PREPARED)
        self.assertEqual(state.container, reconciled_handle)
        self.assertEqual(len(fake.calls), 1)

    def test_ambiguous_start_quarantines_and_never_replays(self):
        _spec, _policy, state, handle, _fake = prepared_state()
        dispatch = intent(state, OperationKind.DISPATCH, 2, "start-ambiguous")
        state = record_intent(state, dispatch)
        fake = FakeDockerBackend({dispatch.operation_id: ExternalOutcome.UNKNOWN})
        outcome, _ = fake.invoke(state, dispatch)
        state = apply_dispatch_result(state, dispatch.operation_id, handle, outcome)
        with self.assertRaises(TransitionError):
            fake.invoke(state, dispatch)
        self.assertEqual(state.phase, AttemptPhase.QUARANTINED)
        self.assertTrue(state.reservation_held)
        self.assertEqual(len(fake.calls), 1)

    def test_ambiguous_start_reconciles_exact_id_without_second_start(self):
        _spec, _policy, state, handle, _fake = prepared_state()
        dispatch = intent(state, OperationKind.DISPATCH, 2, "start-reconcile")
        state = record_intent(state, dispatch)
        fake = FakeDockerBackend({dispatch.operation_id: ExternalOutcome.UNKNOWN})
        outcome, _ = fake.invoke(state, dispatch)
        state = apply_dispatch_result(state, dispatch.operation_id, handle, outcome)
        state = apply_dispatch_reconciliation(state, dispatch.operation_id, handle,
                                              ExternalOutcome.PERFORMED)
        self.assertEqual(state.phase, AttemptPhase.RUNNING)
        self.assertEqual(len(fake.calls), 1)

    def test_unrelated_container_identity_is_rejected_without_rebinding(self):
        _spec, _policy, state, handle, _fake = prepared_state()
        dispatch = intent(state, OperationKind.DISPATCH, 2)
        state = record_intent(state, dispatch)
        unrelated = ContainerHandle(ContainerId("f" * 64), handle.attempt_id,
                                    handle.backend_id, handle.daemon_epoch, handle.prepare_operation_id)
        state = apply_dispatch_result(state, dispatch.operation_id, unrelated, ExternalOutcome.PERFORMED)
        self.assertEqual(state.phase, AttemptPhase.QUARANTINED)
        self.assertEqual(state.container, handle)
        self.assertTrue(state.reservation_held)

    def test_deadline_or_cancel_request_does_not_imply_terminal_state(self):
        _spec, _policy, state, handle, _fake = prepared_state()
        dispatch = intent(state, OperationKind.DISPATCH, 2)
        state = record_intent(state, dispatch)
        state = apply_dispatch_result(state, dispatch.operation_id, handle, ExternalOutcome.PERFORMED)
        term = intent(state, OperationKind.TERMINATE, 3)
        state = record_intent(state, term)
        state = request_termination(state, term.operation_id, handle)
        self.assertEqual(state.termination_state.value, "REQUESTED")
        self.assertFalse(state.container_terminal_observed)
        self.assertTrue(state.reservation_held)

    def test_client_interruption_does_not_imply_container_termination(self):
        _spec, _policy, state, _handle, _fake = prepared_state()
        dispatch = intent(state, OperationKind.DISPATCH, 2)
        state = record_intent(state, dispatch)
        state = apply_dispatch_result(state, dispatch.operation_id, state.container,
                                      ExternalOutcome.PERFORMED)
        state = mark_client_interrupted(state)
        self.assertEqual(state.phase, AttemptPhase.RUNNING)
        self.assertFalse(state.container_terminal_observed)
        self.assertTrue(state.client_interrupted)
        self.assertTrue(state.reservation_held)

    def test_failed_termination_quarantines_and_keeps_reservation(self):
        _spec, _policy, state, handle, _fake = prepared_state()
        dispatch = intent(state, OperationKind.DISPATCH, 2)
        state = record_intent(state, dispatch)
        state = apply_dispatch_result(state, dispatch.operation_id, handle,
                                      ExternalOutcome.PERFORMED)
        term = intent(state, OperationKind.TERMINATE, 3)
        state = record_intent(state, term)
        state = request_termination(state, term.operation_id, handle)
        state = apply_termination_result(state, term.operation_id, handle,
                                         ExternalOutcome.UNKNOWN)
        self.assertEqual(state.phase, AttemptPhase.QUARANTINED)
        self.assertEqual(state.termination_state.value, "UNKNOWN")
        self.assertTrue(state.reservation_held)

    def test_terminal_observation_is_separate_from_exit_outcome(self):
        _spec, _policy, state, handle, _fake = prepared_state()
        dispatch = intent(state, OperationKind.DISPATCH, 2)
        state = record_intent(state, dispatch)
        state = apply_dispatch_result(state, dispatch.operation_id, handle, ExternalOutcome.PERFORMED)
        term = intent(state, OperationKind.TERMINATE, 3)
        state = record_intent(state, term)
        state = request_termination(state, term.operation_id, handle)
        state = observe_container(state, handle, handle.daemon_epoch, True, 143)
        self.assertEqual(state.execution_outcome, ExecutionOutcome.EXITED_NONZERO)
        self.assertTrue(state.container_terminal_observed)
        self.assertEqual(state.termination_state.value, "CONFIRMED")

    def test_execution_containment_evidence_qa_cleanup_and_reservation_are_distinct(self):
        _spec, _policy, state, _handle, _fake = running_terminal()
        self.assertEqual(state.execution_outcome, ExecutionOutcome.EXITED_ZERO)
        self.assertEqual(state.containment_state, ContainmentState.TERMINAL_CONTAINER_OBSERVED)
        self.assertEqual(state.evidence_state, EvidenceState.PENDING)
        self.assertIsNone(state.evidence_complete)
        self.assertIsNone(state.evidence_valid)
        self.assertFalse(state.evidence_sealed)
        self.assertEqual(state.independent_qa_disposition, IndependentQADisposition.NOT_REVIEWED)
        self.assertFalse(state.cleanup_verified)
        self.assertTrue(state.reservation_held)

    def test_invalid_evidence_can_be_sealed_as_explicit_invalid_disposition(self):
        _spec, _policy, state, _handle, _fake = running_terminal()
        state = mark_evidence(state, True, False, True)
        self.assertEqual(state.evidence_state, EvidenceState.SEALED_INVALID)
        self.assertTrue(state.evidence_complete)
        self.assertFalse(state.evidence_valid)
        self.assertTrue(state.evidence_sealed)

    def test_evidence_must_be_sealed_before_disposal(self):
        _spec, _policy, state, handle, _fake = running_terminal()
        dispose = intent(state, OperationKind.DISPOSE, 4)
        state = record_intent(state, dispose)
        observation = removal(dispose, handle)
        with self.assertRaises(TransitionError):
            apply_disposal_result(state, dispose.operation_id, handle, observation)
        state = mark_evidence(state, True, True, True)
        state = apply_disposal_result(state, dispose.operation_id, handle, observation)
        self.assertEqual(state.phase, AttemptPhase.DISPOSED)
        self.assertTrue(state.cleanup_verified)
        self.assertTrue(state.reservation_held)

    def test_failed_evidence_collection_blocks_disposal(self):
        _spec, _policy, state, handle, _fake = running_terminal()
        state = mark_evidence(state, False, None, False)
        dispose = intent(state, OperationKind.DISPOSE, 4)
        state = record_intent(state, dispose)
        with self.assertRaises(TransitionError):
            apply_disposal_result(state, dispose.operation_id, handle, removal(dispose, handle))

    def test_ambiguous_removal_quarantines_and_retains_reservation(self):
        _spec, _policy, state, handle, _fake = running_terminal()
        state = mark_evidence(state, True, True, True)
        dispose = intent(state, OperationKind.DISPOSE, 4)
        state = record_intent(state, dispose)
        obs = RemovalObservation(dispose.operation_id, handle.container_id, handle.backend_id,
                                 handle.daemon_epoch, ExternalOutcome.UNKNOWN, False)
        state = apply_disposal_result(state, dispose.operation_id, handle, obs)
        self.assertEqual(state.phase, AttemptPhase.QUARANTINED)
        self.assertTrue(state.reservation_held)
        self.assertFalse(state.cleanup_verified)

    def test_container_absence_without_exact_operation_identity_is_not_cleanup(self):
        _spec, _policy, state, handle, _fake = running_terminal()
        state = mark_evidence(state, True, True, True)
        dispose = intent(state, OperationKind.DISPOSE, 4)
        state = record_intent(state, dispose)
        wrong = RemovalObservation(OperationId("other-op"), handle.container_id, handle.backend_id,
                                   handle.daemon_epoch, ExternalOutcome.PERFORMED, True)
        state = apply_disposal_result(state, dispose.operation_id, handle, wrong)
        self.assertEqual(state.phase, AttemptPhase.QUARANTINED)
        self.assertFalse(state.cleanup_verified)
        self.assertTrue(state.reservation_held)

    def test_unrelated_daemon_epoch_cannot_confirm_terminal_state(self):
        _spec, _policy, state, handle, _fake = running_state()
        state = observe_container(state, handle, DaemonEpoch("other-epoch"), True, 0)
        self.assertEqual(state.phase, AttemptPhase.QUARANTINED)
        self.assertFalse(state.container_terminal_observed)
        self.assertEqual(state.container, handle)
        self.assertTrue(state.reservation_held)
        self.assertIn("daemon epoch mismatch", state.quarantine_reasons[-1])

    def test_missing_daemon_epoch_quarantines_without_terminal_fact(self):
        _spec, _policy, state, handle, _fake = running_state()
        state = observe_container(state, handle, None, True, 0)
        self.assertEqual(state.phase, AttemptPhase.QUARANTINED)
        self.assertFalse(state.container_terminal_observed)
        self.assertEqual(state.container, handle)
        self.assertTrue(state.reservation_held)

    def test_unrelated_daemon_epoch_preserves_established_terminal_fact(self):
        _spec, _policy, state, handle, _fake = running_terminal()
        previous_outcome = state.execution_outcome
        previous_containment = state.containment_state
        state = observe_container(state, handle, DaemonEpoch("other-epoch"), False, None)
        self.assertEqual(state.phase, AttemptPhase.QUARANTINED)
        self.assertTrue(state.container_terminal_observed)
        self.assertEqual(state.execution_outcome, previous_outcome)
        self.assertEqual(state.containment_state, previous_containment)
        self.assertEqual(state.container, handle)
        self.assertTrue(state.reservation_held)

    def test_unrelated_daemon_epoch_cannot_authorize_cleanup_or_release(self):
        _spec, _policy, state, handle, _fake = running_terminal()
        state = mark_evidence(state, True, True, True)
        dispose = intent(state, OperationKind.DISPOSE, 4)
        state = record_intent(state, dispose)
        wrong_epoch = RemovalObservation(dispose.operation_id, handle.container_id,
                                         handle.backend_id, DaemonEpoch("other-epoch"),
                                         ExternalOutcome.PERFORMED, True)
        state = apply_disposal_result(state, dispose.operation_id, handle, wrong_epoch)
        self.assertEqual(state.phase, AttemptPhase.QUARANTINED)
        self.assertTrue(state.container_terminal_observed)
        self.assertFalse(state.cleanup_verified)
        self.assertTrue(state.reservation_held)
        with self.assertRaises(TransitionError):
            release_reservation(state, "T28", True)

    def test_quarantine_resolution_requires_separate_authority_and_reconciler(self):
        _spec, _policy, state, handle, _fake = prepared_state()
        state = replace(state, phase=AttemptPhase.QUARANTINED,
                        quarantine_reasons=("synthetic fault",))
        state = observe_container(state, handle, handle.daemon_epoch, True, 0)
        with self.assertRaises(TransitionError):
            resolve_quarantine(state, False, True, True)
        state = resolve_quarantine(state, True, True, True)
        self.assertTrue(state.reservation_held)
        self.assertEqual(state.phase, AttemptPhase.TERMINAL)

    def test_resource_release_is_separate_authorized_t28_transition(self):
        _spec, _policy, state, handle, _fake = running_terminal()
        state = mark_evidence(state, True, True, True)
        dispose = intent(state, OperationKind.DISPOSE, 4)
        state = record_intent(state, dispose)
        state = apply_disposal_result(state, dispose.operation_id, handle, removal(dispose, handle))
        with self.assertRaises(TransitionError):
            release_reservation(state, "T28", False)
        released = release_reservation(state, "T28", True)
        self.assertFalse(released.reservation_held)

    def test_same_kind_operation_replay_is_rejected(self):
        state = AttemptState(AttemptId("a3"), BackendId("b1"), DaemonEpoch("e1"), AuthorizationId("auth-3"))
        state = record_intent(state, intent(state, OperationKind.PREPARE, 1))
        with self.assertRaises(TransitionError):
            record_intent(state, intent(state, OperationKind.PREPARE, 2, "prepare-again"))


def replace_binding(binding, **changes):
    values = {"profile_id": binding.profile_id, "state": binding.state,
              "backend_id": binding.backend_id, "workload_id": binding.workload_id}
    values.update(changes)
    return ProfileBinding(**values)


def exact_observation(spec, handle, environment=None, network="none"):
    return EffectiveConfigurationObservation(
        True, handle.container_id, spec.attempt_id, spec.backend_id, spec.daemon_epoch,
        spec.image, spec.command_id, 65532, 65532,
        environment or ("LANG=C", "PYTHONDONTWRITEBYTECODE=1"),
        (MountObservation(spec.staged_inputs[0].input_id, spec.staged_inputs[0].digest,
                          spec.staged_inputs[0].mount_token, True),),
        network, True, ("ALL",), True, digest("5"), False, "none", False, "no",
        500, 536870912, 8, 16777216)


def running_state():
    _spec, _policy, state, handle, _fake = prepared_state()
    dispatch = intent(state, OperationKind.DISPATCH, 2)
    state = record_intent(state, dispatch)
    state = apply_dispatch_result(state, dispatch.operation_id, handle, ExternalOutcome.PERFORMED)
    return _spec, _policy, state, handle, _fake


def running_terminal():
    _spec, _policy, state, handle, _fake = running_state()
    state = observe_container(state, handle, handle.daemon_epoch, True, 0)
    return _spec, _policy, state, handle, _fake


def removal(intent_fact, handle):
    return RemovalObservation(intent_fact.operation_id, handle.container_id, handle.backend_id,
                              handle.daemon_epoch, ExternalOutcome.PERFORMED, True)


if __name__ == "__main__":
    unittest.main()
