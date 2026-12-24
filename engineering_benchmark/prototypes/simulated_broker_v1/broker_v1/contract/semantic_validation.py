"""Synthetic-only capability classification consistency checks for P0-B.

These checks validate data claims only. They do not establish trusted
qualification, grant validity, backend eligibility, admission, or authority.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

_REAL_PLATFORM_FAMILIES = frozenset({"MACOS", "LINUX", "WINDOWS"})
_ALL_PLATFORM_FAMILIES = _REAL_PLATFORM_FAMILIES | {"SIMULATED"}
_EXECUTION_CLASSES = frozenset({"SIMULATED", "REAL"})


@dataclass(frozen=True, slots=True)
class SemanticValidationResult:
    valid: bool
    category: str
    classification_consistent: bool
    execution_class_compatible: bool | None
    authority_granted: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "valid": self.valid,
            "category": self.category,
            "classification_consistent": self.classification_consistent,
            "execution_class_compatible": self.execution_class_compatible,
            "authority_granted": False,
        }


def validate_capability_classification(
    capability_record: Mapping[str, Any],
    requested_execution_class: str | None = None,
) -> SemanticValidationResult:
    """Check simulated/platform consistency and an explicit class context.

    ``requested_execution_class`` is the scenario/request-context value. It is
    not an ``ExecutionRequest`` property in schema v2 and is never inferred
    from one. A consistent real-platform record can be checked as data, but
    real execution remains unsupported by this synthetic-only prototype.
    Qualification status, evidence, provenance, and validity are intentionally
    not evaluated here.
    """
    if not isinstance(capability_record, Mapping):
        return SemanticValidationResult(False, "CAPABILITY_RECORD_SHAPE_INVALID", False, None)

    simulated = capability_record.get("simulated")
    platform_identity = capability_record.get("platform_identity")
    if type(simulated) is not bool or not isinstance(platform_identity, Mapping):
        return SemanticValidationResult(False, "CLASSIFICATION_FIELDS_MISSING_OR_INVALID", False, None)

    os_family = platform_identity.get("os_family")
    if not isinstance(os_family, str) or os_family not in _ALL_PLATFORM_FAMILIES:
        return SemanticValidationResult(False, "PLATFORM_FAMILY_UNSUPPORTED", False, None)

    consistent = (simulated and os_family == "SIMULATED") or (
        not simulated and os_family in _REAL_PLATFORM_FAMILIES
    )
    if not consistent:
        return SemanticValidationResult(False, "SIMULATION_PLATFORM_CONTRADICTION", False, None)

    if requested_execution_class is None:
        return SemanticValidationResult(True, "CLASSIFICATION_VALID", True, None)
    if not isinstance(requested_execution_class, str) or requested_execution_class not in _EXECUTION_CLASSES:
        return SemanticValidationResult(False, "EXECUTION_CLASS_UNSUPPORTED", True, False)

    if requested_execution_class == "SIMULATED":
        if simulated:
            return SemanticValidationResult(True, "SIMULATED_CLASSIFICATION_COMPATIBLE", True, True)
        return SemanticValidationResult(False, "EXECUTION_CLASS_MISMATCH", True, False)

    if simulated:
        return SemanticValidationResult(False, "SIMULATED_CANNOT_SATISFY_REAL", True, False)

    # A real platform record may be classification-consistent data, but this
    # prototype has no real execution authority or admission path.
    return SemanticValidationResult(False, "REAL_EXECUTION_UNSUPPORTED", True, True)

