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
from .paths import default_dist_dir, default_home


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


CONFIG_DIR = Path(__file__).resolve().parents[2] / "configs"
DEFAULT_EMBEDDING = "fastembed-all-minilm-l6-v2"


def _home(args: argparse.Namespace) -> Path:
    return Path(args.home) if getattr(args, "home", None) else default_home()


def _embedding_config(name_or_path: str):
    from .embedding import EmbeddingConfig

    path = Path(name_or_path)
    if not path.is_file():
        path = CONFIG_DIR / "embedding" / f"{name_or_path}.json"
    return EmbeddingConfig.load(path)


def _cmd_fetch_model(args: argparse.Namespace) -> int:
    from .embedding import fetch_model

    config = _embedding_config(args.embedding_config)
    directory = fetch_model(config, _home(args))
    _print({"status": "ok", "model_dir": str(directory), "revision": config.data["artifact"]["revision"],
            "identity": config.identity, "files_verified": sorted(config.data["artifact"]["files"])})
    return 0


def _cmd_build(args: argparse.Namespace) -> int:
    from .chunking import ChunkingConfig
    from .embedding import create_embedder
    from .index import build_index

    home = _home(args)
    catalog = _catalog(args)
    config = _embedding_config(args.embedding_config)
    embedder = create_embedder(config, home)
    handle = build_index(catalog, embedder, ChunkingConfig(args.chunking), home, promote_after=args.promote)
    manifest = handle.manifest
    _print({"status": "ok", "index_id": handle.index_id, "directory": str(handle.directory),
            "promoted": args.promote, "build_fingerprint": manifest["build_fingerprint"],
            "counts": manifest["counts"], "timings": manifest["provenance"]["timings"]})
    return 0


def _cmd_validate(args: argparse.Namespace) -> int:
    from .embedding import EmbeddingConfig, create_embedder
    from .index import IndexHandle, resolve_index, validate_index

    home = _home(args)
    directory = resolve_index(home, args.index)
    embedder = None
    if args.with_embedder:
        manifest = IndexHandle.open(directory).manifest
        config = EmbeddingConfig.from_dict({k: v for k, v in manifest["embedding"].items() if k != "identity"})
        embedder = create_embedder(config, home)
    report = validate_index(directory, embedder=embedder)
    _print(report)
    return 0 if report["ok"] else 1


def _cmd_export(args: argparse.Namespace) -> int:
    from .index import export_bundle, resolve_index

    home = _home(args)
    archive, digest = export_bundle(resolve_index(home, args.index), Path(args.out) if args.out else home / "bundles")
    _print({"status": "ok", "bundle": str(archive), "sha256": digest, "checksum_file": str(archive) + ".sha256"})
    return 0


def _cmd_load(args: argparse.Namespace) -> int:
    from .index import load_bundle

    handle, record = load_bundle(Path(args.bundle), _home(args), expected_sha256=args.sha256,
                                 allow_unverified_archive=args.allow_unverified_archive, promote_after=args.promote)
    _print({"status": "ok", "index_id": handle.index_id, "directory": str(handle.directory),
            "promoted": args.promote, **record})
    return 0


def _cmd_promote(args: argparse.Namespace) -> int:
    from .index import promote

    _print({"status": "ok", **promote(_home(args), args.index_id)})
    return 0


def _cmd_rollback(args: argparse.Namespace) -> int:
    from .index import pointer_path, promote

    home = _home(args)
    if not pointer_path(home).is_file():
        raise IntegrityError("nothing has been promoted, so there is nothing to roll back")
    previous = json.loads(pointer_path(home).read_text(encoding="utf-8")).get("previous_index_id")
    if not previous:
        raise IntegrityError("the current index has no previous index to roll back to")
    _print({"status": "ok", **promote(home, previous)})
    return 0


def _cmd_list(args: argparse.Namespace) -> int:
    from .index import list_indexes

    _print({"home": str(_home(args)), "indexes": list_indexes(_home(args))})
    return 0


def _service(args: argparse.Namespace):
    from .search import SearchConfig
    from .service import DEFAULT_SEARCH_CONFIG, RetrievalService

    config_path = Path(args.search_config) if args.search_config else DEFAULT_SEARCH_CONFIG
    if not config_path.is_file():
        config_path = CONFIG_DIR / "search" / f"{args.search_config}.json"
    return RetrievalService.open(_home(args), args.index, config=SearchConfig.load(config_path),
                                 deep_validation=getattr(args, "deep_validation", False))


def _cmd_serve(args: argparse.Namespace) -> int:
    from .mcp_server import serve

    service = _service(args)
    sys.stderr.write(f"sccg-retrieval: serving {service.index_id} over stdio (read-only)\n")
    serve(service)
    return 0


def _cmd_search(args: argparse.Namespace) -> int:
    service = _service(args)
    try:
        request = {"index_id": service.index_id, "queries": args.queries, "limit": args.limit}
        if args.profile:
            request["profile_id"] = args.profile
        if args.pass_id:
            request["pass_id"] = args.pass_id
        response = service.search_guidelines(request)
        if args.ids_only and response["status"] == "ok":
            response = {"index_id": service.index_id, "queries": [
                {"query": q["query"], "results": [(r["guideline_id"], r["score"]) for r in q["results"]]}
                for q in response["queries"]], "budget": response["budget"]}
        _print(response)
    finally:
        service.close()
    return 0


def _cmd_get(args: argparse.Namespace) -> int:
    service = _service(args)
    try:
        request = {"index_id": service.index_id, "ids": args.ids, "detail": "core" if args.core else "full"}
        if args.profile:
            request["profile_id"] = args.profile
        if args.pass_id:
            request["pass_id"] = args.pass_id
        _print(service.get_guidelines(request))
    finally:
        service.close()
    return 0


def _cmd_profile(args: argparse.Namespace) -> int:
    service = _service(args)
    try:
        request = {key: value for key, value in (("profile_id", args.profile), ("element", args.element),
                                                  ("element_role", args.element_role)) if value}
        _print(service.get_review_profile(request))
    finally:
        service.close()
    return 0


EVALS_DIR = Path(__file__).resolve().parents[4] / "evals" / "retrieval"


def _suite_path(name_or_path: str) -> Path:
    path = Path(name_or_path)
    return path if path.is_file() else EVALS_DIR / "suites" / f"{name_or_path}.json"


def _write_run(home: Path, run: dict[str, Any], summary: str | None) -> dict[str, str]:
    runs = home / "runs"
    runs.mkdir(parents=True, exist_ok=True)
    record = runs / f"{run['run_id']}.json"
    record.write_text(json.dumps(run, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    written = {"run_record": str(record)}
    if summary is not None:
        path = runs / f"{run['run_id']}.md"
        path.write_text(summary, encoding="utf-8")
        written["summary"] = str(path)
    return written


def _cmd_eval_retrieval(args: argparse.Namespace) -> int:
    from .evaluation.cases import load_suite
    from .evaluation.retrieval_eval import run_retrieval_eval, summary_markdown

    home = _home(args)
    suite = load_suite(_suite_path(args.suite), final=args.final)
    run = run_retrieval_eval(suite, home, args.index or ["current"], arms=tuple(args.arms.split(",")),
                             limits=tuple(int(k) for k in args.limits.split(",")))
    written = _write_run(home, run, summary_markdown(run))
    _print({"status": run["status"], "run_id": run["run_id"], **written,
            "selection": run["aggregate"]["selection"],
            "macro_recall": {name: agg["macro_recall"] for name, agg in run["aggregate"]["by_configuration"].items()}})
    return 0


def _cmd_eval_review(args: argparse.Namespace) -> int:
    from .evaluation.cases import load_suite
    from .evaluation.providers import AnthropicProvider, ProviderUnavailable, ScriptedProvider
    from .evaluation.review_eval import (blocked_run, load_pricing, load_settings, preconditions,
                                         run_review_eval, summary_markdown)

    home = _home(args)
    suite = load_suite(_suite_path(args.suite), final=args.final)
    settings = load_settings(Path(args.experiment_config) if args.experiment_config else None)
    arms = args.arms.split(",")
    provider, provider_error = None, None
    if args.provider == "anthropic":
        try:
            provider = AnthropicProvider(settings)
        except ProviderUnavailable as error:
            provider_error = str(error)
    else:
        provider = ScriptedProvider()
    reasons = preconditions(suite, args.provider, provider_error, args.max_spend_usd, args.allow_unadjudicated)
    if reasons:
        run = blocked_run(suite, arms, reasons, settings)
        written = _write_run(home, run, summary_markdown(run))
        _print({"status": "blocked", "run_id": run["run_id"], "blocked_reasons": reasons, **written})
        return 4
    service = _service(args)
    try:
        run = run_review_eval(suite, service, provider, settings, load_pricing(), arms,
                              args.repetitions or 1, args.max_spend_usd)
    finally:
        service.close()
    written = _write_run(home, run, summary_markdown(run))
    _print({"status": run["status"], "run_id": run["run_id"], "conclusion": run["aggregate"]["conclusion"],
            **written})
    return 0


def _cmd_eval_summary(args: argparse.Namespace) -> int:
    from .evaluation.retrieval_eval import reaggregate, summary_markdown

    path = Path(args.run)
    run = reaggregate(json.loads(path.read_text(encoding="utf-8")))
    path.write_text(json.dumps(run, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    summary = path.with_suffix(".md")
    summary.write_text(summary_markdown(run, args.misses_for), encoding="utf-8")
    _print({"status": "ok", "run_record": str(path), "summary": str(summary)})
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="sccg-retrieval", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    def with_home(sub: argparse.ArgumentParser) -> argparse.ArgumentParser:
        sub.add_argument("--home", help="Work directory (default: integrations/retrieval/.work or SCCG_RETRIEVAL_HOME)")
        return sub

    sub = with_home(commands.add_parser("fetch-model", help="Download and verify the pinned model revision"))
    sub.add_argument("--embedding-config", default=DEFAULT_EMBEDDING)
    sub.set_defaults(handler=_cmd_fetch_model)

    sub = with_home(commands.add_parser("build", help="Build an index from the canonical catalogue"))
    sub.add_argument("--dist", help="Catalogue directory (default: the repository's dist/)")
    sub.add_argument("--embedding-config", default=DEFAULT_EMBEDDING, help="Config name or path")
    sub.add_argument("--chunking", default="sccg-sections", choices=["sccg-sections", "sccg-record-windows"])
    sub.add_argument("--promote", action="store_true", help="Make it the current index once validated")
    sub.set_defaults(handler=_cmd_build)

    sub = with_home(commands.add_parser("validate", help="Validate an installed index"))
    sub.add_argument("--index", default="current")
    sub.add_argument("--with-embedder", action="store_true",
                     help="Also re-measure tokens and run smoke queries with the index's own embedder")
    sub.set_defaults(handler=_cmd_validate)

    sub = with_home(commands.add_parser("export", help="Export an index as a portable prepared bundle"))
    sub.add_argument("--index", default="current")
    sub.add_argument("--out", help="Output directory (default: <home>/bundles)")
    sub.set_defaults(handler=_cmd_export)

    sub = with_home(commands.add_parser("load", help="Verify and install a prepared bundle, without embedding"))
    sub.add_argument("bundle")
    sub.add_argument("--sha256", help="Expected archive sha256 (default: the .sha256 file beside it)")
    sub.add_argument("--allow-unverified-archive", action="store_true")
    sub.add_argument("--promote", action="store_true")
    sub.set_defaults(handler=_cmd_load)

    sub = with_home(commands.add_parser("promote", help="Make a validated index current"))
    sub.add_argument("index_id")
    sub.set_defaults(handler=_cmd_promote)

    sub = with_home(commands.add_parser("rollback", help="Make the previous index current again"))
    sub.set_defaults(handler=_cmd_rollback)

    sub = with_home(commands.add_parser("list", help="List installed indexes"))
    sub.set_defaults(handler=_cmd_list)

    def with_service(sub: argparse.ArgumentParser) -> argparse.ArgumentParser:
        with_home(sub)
        sub.add_argument("--index", default="current", help="'current', an index_id, or an index directory")
        sub.add_argument("--search-config", help="Search config name or path (default: configs/search/default.json)")
        return sub

    sub = with_service(commands.add_parser("serve", help="Serve the read-only MCP tools over stdio"))
    sub.add_argument("--deep-validation", action="store_true", help="Also validate Qdrant storage at start-up")
    sub.set_defaults(handler=_cmd_serve)

    sub = with_service(commands.add_parser("search", help="Search an index (the same code path as the MCP tool)"))
    sub.add_argument("queries", nargs="+")
    sub.add_argument("--profile")
    sub.add_argument("--pass", dest="pass_id")
    sub.add_argument("--limit", type=int, default=5)
    sub.add_argument("--ids-only", action="store_true", help="Print ranked ids and scores only")
    sub.set_defaults(handler=_cmd_search)

    sub = with_service(commands.add_parser("get", help="Exact lookup through an index"))
    sub.add_argument("ids", nargs="+")
    sub.add_argument("--core", action="store_true")
    sub.add_argument("--profile")
    sub.add_argument("--pass", dest="pass_id")
    sub.set_defaults(handler=_cmd_get)

    sub = with_home(commands.add_parser("eval-retrieval", help="Retrieval-only evaluation, no reviewing model"))
    sub.add_argument("--suite", default="retrieval-dev", help="Suite name under evals/retrieval/suites, or a path")
    sub.add_argument("--index", action="append", help="Index to evaluate (repeat, one per chunking policy)")
    sub.add_argument("--arms", default="semantic,lexical")
    sub.add_argument("--limits", default="3,5,8")
    sub.add_argument("--final", action="store_true", help="Allow the reserved test split (frozen comparison only)")
    sub.set_defaults(handler=_cmd_eval_retrieval)

    sub = with_service(commands.add_parser("eval-review", help="The controlled review experiment, arms A, B, C"))
    sub.add_argument("--suite", default="review-dev")
    sub.add_argument("--arms", default="A,B,C")
    sub.add_argument("--provider", default="anthropic", choices=["anthropic", "scripted"],
                     help="'scripted' is an offline plumbing check, never a measurement")
    sub.add_argument("--max-spend-usd", type=float, help="Authorised spend cap; required for a paid run")
    sub.add_argument("--repetitions", type=int)
    sub.add_argument("--experiment-config", help="Default: configs/review/experiment.json")
    sub.add_argument("--final", action="store_true", help="Allow the reserved test split")
    sub.add_argument("--allow-unadjudicated", action="store_true",
                     help="Run the test split without adjudicated cases; the conclusion stays inconclusive")
    sub.set_defaults(handler=_cmd_eval_review)

    sub = commands.add_parser("eval-summary", help="Recompute a saved retrieval run's aggregates and summary")
    sub.add_argument("run", help="Path to a run record written by eval-retrieval")
    sub.add_argument("--misses-for", help="Configuration whose misses to list")
    sub.set_defaults(handler=_cmd_eval_summary)

    sub = with_service(commands.add_parser("profile", help="Resolve a review profile through an index"))
    sub.add_argument("--profile")
    sub.add_argument("--element")
    sub.add_argument("--element-role")
    sub.set_defaults(handler=_cmd_profile)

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
