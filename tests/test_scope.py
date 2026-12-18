"""A guideline's applicable_elements and the review profiles say the same thing from two sides.

Validation checks both directions, so a profile cannot apply a guideline to
an element the guideline does not list, and a guideline cannot list an
element whose review never applies it.
"""
from __future__ import annotations

import copy
from typing import Any

from sccg_common import load_content_model
from validate import _validate_tool_contract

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
