"""A profile diagram shows every package of its profile, or the build fails."""
import copy
from xml.etree import ElementTree

import pytest

from profile_diagrams import CARDS, DiagramError, render_profile_svg
from sccg_common import load_content_model

MODEL = load_content_model()
PACKAGES = {package["id"]: package for package in MODEL["data_packages"]}
PROFILES = {profile["id"]: profile for profile in MODEL["review_profiles"]}


@pytest.mark.parametrize("profile", PROFILES.values(), ids=list(PROFILES))
def test_every_package_is_drawn_once(profile):
    svg = ElementTree.fromstring(render_profile_svg(profile, PACKAGES))
    texts = [node.text for node in svg.iter("{http://www.w3.org/2000/svg}text")]
    for package in profile["required_data"] + profile["optional_data"]:
        # A justification's CONFIDENCE_OF has a card and a note.
        assert texts.count(package) == (2 if (profile["id"], package) == ("justification_review", "CONFIDENCE_OF") else 1)


@pytest.mark.parametrize("first", [True, False])
@pytest.mark.parametrize("field", ["required_data", "optional_data"])
def test_a_package_the_diagram_does_not_know_is_an_error(field, first):
    profile = copy.deepcopy(PROFILES["claim_review"])
    profile[field].insert(0 if first else len(profile[field]), "NEW_PACKAGE")
    with pytest.raises(DiagramError, match="NEW_PACKAGE"):
        render_profile_svg(profile, PACKAGES)


def test_text_that_does_not_fit_is_an_error(monkeypatch):
    monkeypatch.setitem(CARDS, ("DIRECT_CONTEXT", None), ("A heading far too long for its card", "attached to it"))
    with pytest.raises(DiagramError, match="does not fit"):
        render_profile_svg(PROFILES["claim_review"], PACKAGES)
