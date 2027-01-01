"""Generate tool integration documentation and review profile diagrams."""
from __future__ import annotations

import re
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from build_dist import build_authoring_guidance
from profile_diagrams import render_profile_svg
from sccg_common import ROOT, TEMPLATES, item_type_fields, load_content_model, write_if_changed


TOOL_PAGE = ROOT / "tool-integration.md"
DIAGRAM_DIR = ROOT / "assets" / "profiles"
OVERVIEW_BEGIN = "<!-- BEGIN GENERATED: tool-overview -->"
OVERVIEW_END = "<!-- END GENERATED: tool-overview -->"
PROFILE_BEGIN = "<!-- BEGIN GENERATED: review-profiles -->"
PROFILE_END = "<!-- END GENERATED: review-profiles -->"
PRECHECK_BEGIN = "<!-- BEGIN GENERATED: prechecks -->"
PRECHECK_END = "<!-- END GENERATED: prechecks -->"
AUTHORING_BEGIN = "<!-- BEGIN GENERATED: authoring-guidance -->"
AUTHORING_END = "<!-- END GENERATED: authoring-guidance -->"

class MarkerError(ValueError):
    pass


def _environment() -> Environment:
    return Environment(
        loader=FileSystemLoader(str(TEMPLATES)),
        undefined=StrictUndefined,
        keep_trailing_newline=False,
        trim_blocks=False,
        lstrip_blocks=False,
    )


def _splice_between_markers(original: str, begin_mark: str, end_mark: str, generated: str) -> str:
    pattern = re.compile(rf"({re.escape(begin_mark)})(.*?)({re.escape(end_mark)})", re.DOTALL)
    if not pattern.search(original):
        raise MarkerError(f"tool-integration.md does not contain generation markers {begin_mark} ... {end_mark}")
    block = f"{begin_mark}\n{generated.rstrip()}\n{end_mark}"
    return pattern.sub(lambda _match: block, original, count=1)


def _tool_assets() -> list[dict[str, str]]:
    return [
        {"path": "dist/sccg.full.json", "description": "The catalogue: guidelines, retired guidelines, review profiles and the pass instruction and merge rule, data packages with their field and item types, pre-checks, and the resolved authoring guidance. It is the one file a tool loads, for review, authoring and retirement alike. Each section's keys sit at its root, except authoring guidance, which sits under authoring_guidance. schemas/sccg.full.schema.json validates it."},
        {"path": "dist/data_package_payloads.schema.json", "description": "JSON Schema, generated from the catalogue, for the content a tool sends in each data package: definitions/<package id> for a package, such as definitions/PARENT, and definitions/<item type> for an item. A tool can check what it sends against it."},
        {"path": "dist/review_result.schema.json", "description": "JSON Schema, generated from the catalogue's review_result and review profiles, for what a review returns: one assessment for every guideline of each pass, with its code, findings that cite one guideline each, and the pass and review states. A completed pass is checked to assess each of its guidelines exactly once."},
        {"path": "schemas/sccg.full.schema.json", "description": "JSON Schema contract for dist/sccg.full.json. It reuses the authored files' schemas below, section by section."},
        {"path": "schemas/sccg.schema.json", "description": "JSON Schema contract for the canonical document metadata model."},
        {"path": "schemas/guideline_category.schema.json", "description": "JSON Schema contract for authored guideline category files."},
        {"path": "schemas/references.schema.json", "description": "JSON Schema contract for the reference source registry."},
        {"path": "schemas/review_profiles.schema.json", "description": "JSON Schema contract for authored review profiles."},
        {"path": "schemas/data_packages.schema.json", "description": "JSON Schema contract for data package metadata."},
        {"path": "schemas/prechecks.schema.json", "description": "JSON Schema contract for deterministic pre-check metadata."},
        {"path": "schemas/authoring_guidance.schema.json", "description": "JSON Schema contract for the authoring-time guidance set."},
    ]


def _profile_views(model: dict) -> list[dict]:
    """Profiles with the fields the page renders but the registry derives.

    `selected_package` is the package carrying the reviewed element, and
    `when_absent` defaults to empty so the template can test it.
    """
    package_by_id = {package["id"]: package for package in model["data_packages"]}
    views = []
    for profile in model["review_profiles"]:
        view = dict(profile)
        view["selected_package"] = selected_package(profile, package_by_id)["id"]
        view["when_absent"] = profile.get("when_absent", [])
        view["review_passes"] = profile.get("review_passes", [])
        views.append(view)
    return views


def _render_tool_sections(model: dict) -> tuple[str, str, str, str]:
    template = _environment().get_template("tool_integration.md.j2")
    rendered = template.render(
        assets=_tool_assets(),
        profiles=_profile_views(model),
        prechecks=model["prechecks"],
        marker_matching=model["marker_matching"],
        element_types=model["element_types"],
        availability_states=model["availability_states"],
        when_unavailable=model["when_unavailable"],
        when_partial=model["when_partial"],
        data_packages=model["data_packages"],
        value_types=model["value_types"],
        item_types=[
            {**item, "all_fields": item_type_fields(model, item["id"])} for item in model["item_types"]
        ],
        review_pass_instruction=model["review_pass_instruction"],
        review_pass_merge=model["review_pass_merge"],
        review_result=model["review_result"],
        authoring=build_authoring_guidance(model),
    )
    sections = {
        "overview": [],
        "authoring": [],
        "profiles": [],
        "prechecks": [],
    }
    current = None
    for line in rendered.splitlines():
        if line == "## Tool-facing assets":
            current = "overview"
        elif line == "## Authoring-time guidance":
            current = "authoring"
        elif line == "## Review profiles":
            current = "profiles"
        elif line == "## Deterministic pre-checks":
            current = "prechecks"
        if current is not None:
            sections[current].append(line)
    return (
        "\n".join(sections["overview"]).strip(),
        "\n".join(sections["authoring"]).strip(),
        "\n".join(sections["profiles"]).strip(),
        "\n".join(sections["prechecks"]).strip(),
    )


def render_tool_integration_page(original: str, model: dict | None = None) -> str:
    if model is None:
        model = load_content_model()
    overview, authoring, profiles, prechecks = _render_tool_sections(model)
    updated = _splice_between_markers(original, OVERVIEW_BEGIN, OVERVIEW_END, overview)
    updated = _splice_between_markers(updated, AUTHORING_BEGIN, AUTHORING_END, authoring)
    updated = _splice_between_markers(updated, PROFILE_BEGIN, PROFILE_END, profiles)
    return _splice_between_markers(updated, PRECHECK_BEGIN, PRECHECK_END, prechecks)


def selected_package(profile: dict, package_by_id: dict[str, dict]) -> dict:
    """The package carrying the element under review for this profile.

    Each profile requires exactly one package whose role is `selected_element`,
    which validation enforces.
    """
    for package_id in profile.get("required_data", []):
        package = package_by_id.get(package_id, {})
        if package.get("role") == "selected_element":
            return package
    raise KeyError(f"review profile {profile['id']} requires no selected-element package")


def build_outputs(model: dict | None = None) -> dict[Path, str]:
    if model is None:
        model = load_content_model()
    package_by_id = {package["id"]: package for package in model["data_packages"]}
    outputs = {TOOL_PAGE: render_tool_integration_page(TOOL_PAGE.read_text(encoding="utf-8"), model)}
    for profile in model["review_profiles"]:
        outputs[DIAGRAM_DIR / f"{profile['id']}.svg"] = render_profile_svg(profile, package_by_id)
    return outputs


def main() -> int:
    changed = []
    for path, text in build_outputs().items():
        if write_if_changed(path, text):
            changed.append(path)
    if changed:
        for path in changed:
            print(f"Updated {path.relative_to(ROOT)}")
    else:
        print("No change to tool integration documentation")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())