"""Pure D2 request-builder tests.  No Docker, process, socket, or filesystem use."""

import unittest
from dataclasses import replace

from runner.docker_qa_backend_v1 import (
    AttemptId, AuthorizationId, AuthorizedContainerSpec, BackendId, CommandId,
    ContainerHandle, ContainerId, DaemonEpoch, Digest, DurableCommitRef,
    DurableIntent, EffectiveConfigurationObservation, EnvironmentProfile,
    ExecutionPurpose, ExternalOutcome, ImageIdentity, MountObservation,
    OperationId, OperationKind, OutputProfile, PolicyProfileId, PolicyReferences,
    ProfileBinding, ProfileState, ResourceProfile, SecurityProfile, StagedInput,
    StagedInputId, WorkloadId,
)
from runner.docker_qa_engine_v2 import (
    CommandBinding, EngineApiVersion, EngineRequestError, EnvironmentMechanism,
    ExactEnvironmentEvidence, FakeEngineTransport, MountBinding, RemovalReadiness,
    WireCaptureBudgetBinding, wire_capture_budget_identity,
    TrustedBindings, build_create_request, build_dispatch_plan,
    build_inspect_request, build_remove_request, build_terminate_request,
    build_wait_request, command_binding_identity, dispatch_payload_identity,
    handle_operation_identity, prepare_create,
)


def d(ch):
    return Digest(ch * 64)


def fixture():
    backend, workload = BackendId("docker-desktop-linux-arm64"), WorkloadId("f03-fixed")
    refs = tuple(PolicyProfileId(x) for x in ("sec", "res", "out", "env"))
    spec = AuthorizedContainerSpec(
        AttemptId("d2-attempt-1"), workload, AuthorizationId("d2-auth-1"), backend,
        DaemonEpoch("d2-epoch-1"), ImageIdentity(d("1"), d("2"), d("3"), "linux/arm64/v8"),
        (StagedInput(StagedInputId("fixture"), d("4"), "fixture-mount"),),
        CommandId("fixed-python-tests"), PolicyReferences(*refs))
    binding = lambda pid: ProfileBinding(pid, ProfileState.SYNTHETIC_RESOLVED, backend, workload)
    policies = (
        SecurityProfile(binding(refs[0]), "none", True, 65532, 65532, ("ALL",), True,
                        d("5"), False, "none", False, "no"),
        ResourceProfile(binding(refs[1]), 500, 536870912, 8, 16777216, 1048576),
        OutputProfile(binding(refs[2]), 4096, 4096, 6144, 1024),
        EnvironmentProfile(binding(refs[3]), True, ("LANG=C", "PYTHONDONTWRITEBYTECODE=1")),
    )
    command = CommandBinding(spec.command_id, ("/usr/local/bin/python3",),
                             ("-I", "-m", "unittest"),
                             command_binding_identity(spec.command_id,
                                                      ("/usr/local/bin/python3",),
                                                      ("-I", "-m", "unittest")))
    trusted = TrustedBindings(
        EngineApiVersion("1.57"), "docker.io/library/python", spec.image, command,
        (MountBinding(spec.staged_inputs[0].input_id, d("4"),
                      "/synthetic/input.json", "/inputs/input.json", True),),
        "/synthetic/seccomp.json", d("5"), "/tmp", EnvironmentMechanism.SYNTHETIC_ONLY,
        None,
        WireCaptureBudgetBinding(binding(refs[2]), 2048), d("6"))
    prepared = prepare_create(spec, policies, trusted, ExecutionPurpose.SYNTHETIC_MODEL)
    prep_id = OperationId("d2-prepare")
    handle = ContainerHandle(ContainerId("a" * 64), spec.attempt_id, spec.backend_id,
                             spec.daemon_epoch, prep_id)
    observed = EffectiveConfigurationObservation(
        True, handle.container_id, spec.attempt_id, spec.backend_id, spec.daemon_epoch,
        spec.image, spec.command_id, 65532, 65532,
        ("LANG=C", "PYTHONDONTWRITEBYTECODE=1"),
        (MountObservation(spec.staged_inputs[0].input_id, d("4"), "fixture-mount", True),),
        "none", True, ("ALL",), True, d("5"), False, "none", False, "no",
        500, 536870912, 8, 16777216)
    return spec, policies, trusted, prepared, handle, prep_id, observed


def op(spec, kind, op_id, payload):
    return DurableIntent(OperationId(op_id), spec.attempt_id, spec.authorization_id,
                         spec.backend_id, spec.daemon_epoch, kind, payload, 1,
                         DurableCommitRef("d2-commit-1"), True, True)


class DockerQAEngineRequestPureTests(unittest.TestCase):
    def test_wire_budget_is_typed_scope_bound_and_dispatch_bound(self):
        spec, policies, trusted, prepared, handle, prep_id, observed = fixture()
        self.assertIn('"inspectai.preterminal-wire-budget":"2048"', prepared.body_json)
        payload = dispatch_payload_identity(prepared, handle, prep_id, observed)
        plan = build_dispatch_plan(prepared, handle,
                                   op(spec, OperationKind.DISPATCH, "d2-wire-dispatch", payload),
                                   prep_id, observed, True)
        self.assertEqual(plan.max_pre_terminal_wire_bytes, 2048)
        self.assertEqual(plan.wire_budget_identity,
                         wire_capture_budget_identity(trusted.wire_capture_budget))
        wrong = replace(trusted, wire_capture_budget=WireCaptureBudgetBinding(
            ProfileBinding(PolicyProfileId("other-output"), ProfileState.SYNTHETIC_RESOLVED,
                           spec.backend_id, spec.workload_id), 2048))
        with self.assertRaises(EngineRequestError):
            prepare_create(spec, policies, wrong, ExecutionPurpose.SYNTHETIC_MODEL)

    def test_create_request_is_canonical_and_digest_bound(self):
        spec, _, _, prepared, _, _, _ = fixture()
        request = build_create_request(prepared, op(spec, OperationKind.PREPARE,
                                                    "d2-prepare", prepared.operation_payload_digest))
        self.assertEqual(request.path, "/v1.57/containers/create")
        self.assertEqual(request.payload_digest, prepared.operation_payload_digest)
        self.assertTrue(request.synthetic_only)

    def test_create_config_pins_platform_manifest_not_tag(self):
        _, _, _, prepared, _, _, _ = fixture()
        self.assertIn("docker.io/library/python@sha256:" + "2" * 64, prepared.body_json)
        self.assertNotIn(":latest", prepared.body_json)

    def test_create_config_disables_network_privilege_auto_remove_and_restart(self):
        _, _, _, prepared, _, _, _ = fixture()
        self.assertIn('"NetworkMode":"none"', prepared.body_json)
        self.assertIn('"Privileged":false', prepared.body_json)
        self.assertIn('"AutoRemove":false', prepared.body_json)
        self.assertIn('"Name":"no"', prepared.body_json)

    def test_create_config_is_non_root_read_only_and_log_driver_none(self):
        _, _, _, prepared, _, _, _ = fixture()
        for token in ('"User":"65532:65532"', '"ReadonlyRootfs":true',
                      '"Type":"none"', '"Tty":false', '"CapDrop":["ALL"]'):
            self.assertIn(token, prepared.body_json)

    def test_create_config_mounts_only_exact_pinned_input_read_only(self):
        _, _, _, prepared, _, _, _ = fixture()
        self.assertIn('"Source":"/synthetic/input.json"', prepared.body_json)
        self.assertIn('"Target":"/inputs/input.json"', prepared.body_json)
        self.assertIn('"ReadOnly":true', prepared.body_json)
        self.assertNotIn("/var/run/docker.sock", prepared.body_json)

    def test_create_request_requires_log_driver_none_and_has_no_logs_fallback(self):
        _, _, _, prepared, _, _, _ = fixture()
        self.assertIn('"LogConfig":{"Config":{},"Type":"none"}', prepared.body_json)
        self.assertNotIn("/logs", prepared.body_json)

    def test_unmatched_mount_identity_is_rejected(self):
        spec, policies, _, _, _, _, _ = fixture()
        _, _, trusted, _, _, _, _ = fixture()
        wrong = replace(trusted, mounts=(replace(trusted.mounts[0], input_digest=d("9")),))
        with self.assertRaises(EngineRequestError):
            prepare_create(spec, policies, wrong, ExecutionPurpose.SYNTHETIC_MODEL)

    def test_extra_mount_is_rejected(self):
        spec, policies, _, _, _, _, _ = fixture()
        _, _, trusted, _, _, _, _ = fixture()
        extra = replace(trusted, mounts=trusted.mounts + (
            MountBinding(StagedInputId("extra"), d("8"), "/synthetic/extra", "/extra", True),))
        with self.assertRaises(EngineRequestError):
            prepare_create(spec, policies, extra, ExecutionPurpose.SYNTHETIC_MODEL)

    def test_writable_staged_input_rejected(self):
        with self.assertRaises(ValueError):
            MountBinding(StagedInputId("input"), d("a"), "/synthetic/x", "/x", False)

    def test_automatic_removal_policy_is_rejected(self):
        spec, policies, trusted, _, _, _, _ = fixture()
        bad = (replace(policies[0], auto_remove=True),) + policies[1:]
        with self.assertRaises(EngineRequestError):
            prepare_create(spec, bad, trusted, ExecutionPurpose.SYNTHETIC_MODEL)

    def test_command_binding_digest_mismatch_rejected(self):
        with self.assertRaises(ValueError):
            CommandBinding(CommandId("fixed"), ("/usr/bin/python3",), ("-I",), d("a"))

    def test_missing_exact_environment_mechanism_fails_real_purpose(self):
        spec, policies, trusted, _, _, _, _ = fixture()
        verified_profiles = tuple(replace(p, binding=replace(p.binding, state=ProfileState.VERIFIED))
                                  for p in policies)
        with self.assertRaises(EngineRequestError):
            prepare_create(spec, verified_profiles, trusted, ExecutionPurpose.REAL_BACKEND)

    def test_exact_environment_evidence_must_bind_image_and_values(self):
        spec, policies, trusted, _, _, _, _ = fixture()
        verified_profiles = tuple(replace(p, binding=replace(p.binding, state=ProfileState.VERIFIED))
                                  for p in policies)
        wrong = replace(trusted, environment_mechanism=EnvironmentMechanism.VERIFIED_EXACT_RESET,
                        environment_evidence=ExactEnvironmentEvidence(
                            ProfileState.VERIFIED, spec.backend_id, spec.workload_id,
                            spec.policy_refs.environment, d("9"), d("a"),
                            "env-reset-v1", True))
        with self.assertRaises(EngineRequestError):
            prepare_create(spec, verified_profiles, wrong, ExecutionPurpose.REAL_BACKEND)

    def test_create_intent_payload_mismatch_fails_closed(self):
        spec, _, _, prepared, _, _, _ = fixture()
        with self.assertRaises(EngineRequestError):
            build_create_request(prepared, op(spec, OperationKind.PREPARE,
                                              "d2-prepare", d("f")))

    def test_uncommitted_create_intent_is_rejected(self):
        spec, _, _, prepared, _, _, _ = fixture()
        intent = replace(op(spec, OperationKind.PREPARE, "d2-prepare", prepared.operation_payload_digest),
                         committed=False)
        with self.assertRaises(EngineRequestError):
            build_create_request(prepared, intent)

    def test_dispatch_requires_exact_effective_configuration(self):
        spec, _, _, prepared, handle, prep_id, observed = fixture()
        bad = replace(observed, network_mode="bridge")
        with self.assertRaises(EngineRequestError):
            dispatch_payload_identity(prepared, handle, prep_id, bad)

    def test_dispatch_rejects_unexpected_or_missing_environment_entries(self):
        _, _, _, prepared, handle, prep_id, observed = fixture()
        for entries in (("LANG=C", "PYTHONDONTWRITEBYTECODE=1", "GPG_KEY=synthetic"),
                        ("LANG=C",)):
            with self.subTest(entries=entries), self.assertRaises(EngineRequestError):
                dispatch_payload_identity(prepared, handle, prep_id,
                                          replace(observed, environment_entries=entries))

    def test_dispatch_binds_daemon_epoch_full_id_and_prepare_operation(self):
        spec, _, _, prepared, handle, prep_id, observed = fixture()
        payload = dispatch_payload_identity(prepared, handle, prep_id, observed)
        intent = op(spec, OperationKind.DISPATCH, "d2-dispatch", payload)
        plan = build_dispatch_plan(prepared, handle, intent, prep_id, observed, True)
        self.assertEqual(plan.attach.container_id, handle.container_id)
        self.assertEqual(plan.start.daemon_epoch, spec.daemon_epoch)
        self.assertTrue(plan.attach.path.endswith("/attach"))
        self.assertTrue(plan.start.path.endswith("/start"))

    def test_dispatch_rejects_wrong_prepare_operation_identity(self):
        _, _, _, prepared, handle, _, observed = fixture()
        with self.assertRaises(EngineRequestError):
            dispatch_payload_identity(prepared, handle, OperationId("other-prepare"), observed)

    def test_dispatch_intent_mismatch_rejected(self):
        spec, _, _, prepared, handle, prep_id, observed = fixture()
        intent = op(spec, OperationKind.DISPATCH, "d2-dispatch", d("f"))
        with self.assertRaises(EngineRequestError):
            build_dispatch_plan(prepared, handle, intent, prep_id, observed, True)

    def test_inspect_and_wait_are_exact_id_requests(self):
        spec, _, trusted, prepared, handle, _, _ = fixture()
        inspect_payload = ("inspect", handle, spec.daemon_epoch)
        inspect = build_inspect_request(prepared, handle, trusted.api_version,
                                        op(spec, OperationKind.DISPATCH, "d2-inspect",
                                           handle_operation_identity(trusted.api_version, handle,
                                                                     "GET", "/json", (),
                                                                     inspect_payload)), True)
        wait_payload = ("wait-terminal", handle, spec.daemon_epoch)
        wait = build_wait_request(prepared, handle, trusted.api_version,
                                  op(spec, OperationKind.DISPATCH, "d2-wait",
                                     handle_operation_identity(trusted.api_version, handle,
                                                               "POST", "/wait",
                                                               (("condition", "not-running"),),
                                                               wait_payload)), True)
        self.assertIn(handle.container_id.value, inspect.path)
        self.assertIn(("condition", "not-running"), wait.query)

    def test_termination_targets_exact_full_container_id(self):
        spec, _, trusted, prepared, handle, _, _ = fixture()
        payload = ("terminate-exact-id", handle, spec.daemon_epoch, "SIGKILL")
        request = build_terminate_request(prepared, handle, trusted.api_version,
                                          op(spec, OperationKind.TERMINATE, "d2-stop",
                                             handle_operation_identity(trusted.api_version, handle,
                                                                       "POST", "/kill",
                                                                       (("signal", "SIGKILL"),),
                                                                       payload)), True)
        self.assertEqual(request.container_id, handle.container_id)
        self.assertEqual(request.query, (("signal", "SIGKILL"),))

    def test_remove_requires_terminal_sealed_evidence_and_authority(self):
        spec, _, trusted, prepared, handle, _, _ = fixture()
        ready = RemovalReadiness(handle, DurableCommitRef("terminal-state-commit"),
                                 OperationId("terminal-observation"), d("e"),
                                 True, True, True, True)
        payload = ("remove-exact-id-after-sealed-evidence", handle, spec.daemon_epoch, ready)
        request = build_remove_request(prepared, handle, trusted.api_version,
                                       op(spec, OperationKind.DISPOSE, "d2-remove",
                                          handle_operation_identity(trusted.api_version, handle,
                                                                    "DELETE", "",
                                                                    (("force", "0"), ("v", "1")),
                                                                    payload)),
                                       ready, True)
        self.assertEqual(request.method, "DELETE")
        self.assertEqual(request.query, (("force", "0"), ("v", "1")))
        for field in ("terminal_observed", "evidence_sealed", "disposal_authorized",
                      "daemon_identity_verified"):
            with self.subTest(field=field), self.assertRaises(EngineRequestError):
                build_remove_request(prepared, handle, trusted.api_version,
                                     op(spec, OperationKind.DISPOSE, "d2-remove",
                                        handle_operation_identity(trusted.api_version, handle,
                                                                  "DELETE", "",
                                                                  (("force", "0"), ("v", "1")),
                                                                  payload)),
                                     replace(ready, **{field: False}), True)

    def test_fake_transport_records_only_typed_request(self):
        spec, _, _, prepared, _, _, _ = fixture()
        request = build_create_request(prepared, op(spec, OperationKind.PREPARE,
                                                    "d2-prepare", prepared.operation_payload_digest))
        transport = FakeEngineTransport()
        after, status = transport.submit(request)
        self.assertEqual(status, 200)
        self.assertEqual(after.calls, (request,))

    def test_fake_transport_has_no_fallback_for_untyped_request(self):
        with self.assertRaises(EngineRequestError):
            FakeEngineTransport().submit("docker create anything")


if __name__ == "__main__":
    unittest.main()
