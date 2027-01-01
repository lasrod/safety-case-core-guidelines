"""Generate the lookup page and the review profile diagrams."""
from __future__ import annotations

from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

from build_dist import build_authoring_guidance
from profile_diagrams import render_profile_svg
from sccg_common import ROOT, TEMPLATES, item_type_fields, load_content_model, write_if_changed


LOOKUP_PAGE = ROOT / "docs" / "lookup.md"
DIAGRAM_DIR = ROOT / "assets" / "profiles"
# Not in the template: Jekyll builds any file that starts with front matter, the template too.
FRONT_MATTER = """---
title: Lookup
description: Every SCCG review profile, data package, field, element type and pre-check.
---

"""


def _guideline_link(guideline_id: str) -> str:
    return f"[{guideline_id}](../index.md#{guideline_id.lower().replace('.', '')})"


def render_lookup_page(model: dict) -> str:
    environment = Environment(
        loader=FileSystemLoader(str(TEMPLATES)),
        undefined=StrictUndefined,
        keep_trailing_newline=True,
        autoescape=select_autoescape(),  # HTML templates only; this one is Markdown
    )
    environment.filters["guideline"] = _guideline_link
    return FRONT_MATTER + environment.get_template("lookup.md.j2").render(
        profiles=[{**profile, "review_passes": profile.get("review_passes", [])} for profile in model["review_profiles"]],
        data_packages=model["data_packages"],
        value_types=model["value_types"],
        item_types=[{**item, "all_fields": item_type_fields(model, item["id"])} for item in model["item_types"]],
        element_types=model["element_types"],
        prechecks=model["prechecks"],
        marker_matching=model["marker_matching"],
        core_rules=build_authoring_guidance(model)["core_rules"],
    )


def build_outputs(model: dict | None = None) -> dict[Path, str]:
    if model is None:
        model = load_content_model()
    package_by_id = {package["id"]: package for package in model["data_packages"]}
    outputs = {LOOKUP_PAGE: render_lookup_page(model)}
    for profile in model["review_profiles"]:
        outputs[DIAGRAM_DIR / f"{profile['id']}.svg"] = render_profile_svg(profile, package_by_id)
    return outputs


def main() -> int:
    changed = [path for path, text in build_outputs().items() if write_if_changed(path, text)]
    for path in changed:
        print(f"Updated {path.relative_to(ROOT)}")
    if not changed:
        print("No change to tool integration documentation")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
