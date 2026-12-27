"""A guideline's applicable_elements and the review profiles say the same thing from two sides.

Validation checks both directions, so a profile cannot apply a guideline to
an element the guideline does not list, and a guideline cannot list an
element whose review never applies it.
"""
from __future__ import annotations

import copy
from typing import Any

from sccg_common import load_content_model
from validate import _validate_cross_references, _validate_tool_contract

MODEL = load_content_model()


def _guideline(model: dict[str, Any], guideline_id: str) -> dict[str, Any]:
    return next(guideline for guideline in model["guidelines"] if guideline["id"] == guideline_id)


def _profile(model: dict[str, Any], profile_id: str) -> dict[str, Any]:
    return next(profile for profile in model["review_profiles"] if profile["id"] == profile_id)


def test_the_catalogue_agrees_with_itself() -> None:
    assert not [error for error in _validate_tool_contract(copy.deepcopy(MODEL)) if "applicable_elements" in error]


def test_a_profile_applying_a_guideline_to_an_unlisted_element_is_rejected() -> None:
    model = copy.deepcopy(MODEL)
    _profile(model, "context_review")["guideline_ids"].append("SU.2")
    errors = _validate_tool_contract(model)
    assert any("SU.2: the profile for 'GSN Context' applies it" in error for error in errors), errors


def test_a_guideline_listing_an_element_its_profile_does_not_apply_is_rejected() -> None:
    model = copy.deepcopy(MODEL)
    _guideline(model, "AR.2")["tool"]["applicable_elements"].append("CAE Warrant")
    errors = _validate_tool_contract(model)
    assert any("AR.2: applicable_elements lists 'CAE Warrant'" in error for error in errors), errors


def test_packet_only_types_cannot_enter_profiles_or_guideline_scope() -> None:
    model = copy.deepcopy(MODEL)
    _profile(model, "claim_review")["applies_to"].append("GSN Choice")
    _guideline(model, "AR.2")["tool"]["applicable_elements"].append("GSN Choice")
    assert any("'GSN Choice' has no review role" in e for e in _validate_cross_references(model))
    assert any("'GSN Choice' is not a declared selectable element" in e for e in _validate_tool_contract(model))


def test_vocabulary_requires_both_fallbacks_and_unique_names() -> None:
    model = copy.deepcopy(MODEL)
    model["element_types"] = [t for t in model["element_types"] if "notation" in t]
    model["element_types"].append(next(t for t in model["element_types"] if t["element"] == "GSN Choice"))
    errors = _validate_cross_references(model)
    for problem in ("missing fallback 'Other'", "missing fallback 'Unknown'", "duplicate element 'GSN Choice'"):
        assert any(problem in e for e in errors), errors
