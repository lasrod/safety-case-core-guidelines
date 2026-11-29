"""Command line for the experimental SCCG retrieval package.

Every command prints JSON on stdout. Ingestion, promotion, and deletion are
CLI-only; the MCP server exposes read-only tools.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .catalog import Catalog
from .errors import IntegrityError, RetrievalError
from .paths import default_dist_dir


def _print(data: Any) -> None:
    sys.stdout.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def _catalog(args: argparse.Namespace) -> Catalog:
    return Catalog.load(Path(args.dist) if args.dist else default_dist_dir())


def _cmd_catalog_verify(args: argparse.Namespace) -> int:
    catalog = _catalog(args)
    _print({
        "status": "ok",
        "directory": str(catalog.directory),
        "catalog_id": catalog.catalog_id,
        "sccg_version": catalog.sccg_version,
        "schema_version": catalog.schema_version,
        "active_guideline_count": len(catalog.records),
        "retired_guideline_ids": sorted(catalog.retired),
        "profiles": list(catalog.profiles),
    })
    return 0


def _cmd_catalog_get(args: argparse.Namespace) -> int:
    catalog = _catalog(args)
    results = []
    for requested in args.ids:
        lookup = catalog.lookup(requested)
        entry: dict[str, Any] = {"requested_id": requested, "outcome": lookup.outcome}
        if lookup.outcome == "found":
            entry["record"] = catalog.core(requested) if args.core else lookup.record
            entry["record_sha256"] = catalog.record_sha256(requested)
            entry["citation_url"] = catalog.citation_url(requested)
        elif lookup.outcome == "retired":
            assert lookup.retirement is not None
            entry["retirement"] = {
                "id": lookup.retirement.id,
                "title": lookup.retirement.title,
                "retired_in": lookup.retirement.retired_in,
                "note": lookup.retirement.note,
                "replaced_by": list(lookup.retirement.replaced_by),
            }
        results.append(entry)
    _print({"catalog_id": catalog.catalog_id, "sccg_version": catalog.sccg_version, "results": results})
    return 0


def _cmd_catalog_profile(args: argparse.Namespace) -> int:
    catalog = _catalog(args)
    profile, resolved = catalog.resolve_profile(args.profile, args.element, args.element_role)
    _print({
        "catalog_id": catalog.catalog_id,
        "resolved_from": resolved,
        "profile_id": profile["id"],
        "expected_guideline_ids": profile["guideline_ids"],
        "passes": [
            {"id": entry["id"], "guideline_ids": entry["guideline_ids"],
             "instruction": catalog.render_pass_instruction(entry["question"])}
            for entry in catalog.passes(profile["id"])
        ],
    })
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="sccg-retrieval", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    catalog = commands.add_parser("catalog", help="Verify and query the canonical catalogue, without an index")
    catalog_commands = catalog.add_subparsers(dest="catalog_command", required=True)
    for name, handler, help_text in [
        ("verify", _cmd_catalog_verify, "Verify the catalogue against its retrieval manifest"),
        ("get", _cmd_catalog_get, "Exact lookup by guideline id"),
        ("profile", _cmd_catalog_profile, "Resolve a review profile"),
    ]:
        sub = catalog_commands.add_parser(name, help=help_text)
        sub.add_argument("--dist", help="Catalogue directory (default: the repository's dist/ or SCCG_DIST)")
        sub.set_defaults(handler=handler)
        if name == "get":
            sub.add_argument("ids", nargs="+")
            sub.add_argument("--core", action="store_true", help="Return the assessment-core projection")
        if name == "profile":
            sub.add_argument("--profile")
            sub.add_argument("--element")
            sub.add_argument("--element-role")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.handler(args)
    except RetrievalError as error:
        _print({"status": "error", "error": error.as_dict()})
        return 2
    except IntegrityError as error:
        _print({"status": "error", "error": {"code": "integrity", "message": str(error)}})
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
