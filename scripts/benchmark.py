"""Prepare and score paired SCCG review probes offline. See benchmark/README.md."""
from __future__ import annotations

import argparse
import csv
import hashlib
from collections import Counter
from pathlib import Path

import yaml
from jsonschema import Draft7Validator

from sccg_common import DIST, ROOT, json_text, jsonl_text, load_json, load_yaml, parse_json, review_passes_of

PROBES = ROOT / "benchmark" / "probes.yaml"
FORMAT = "sccg-benchmark/1"
EXPECTED = {"defect": "finding", "control": "no_finding"}
INCONCLUSIVE = {"missing", "incomplete", "not_performed", "cannot_judge", "not_applicable"}


def digest(value):
    return hashlib.sha256(json_text(value).encode()).hexdigest()


def prepare(catalogue, pairs):
    """Check the answer key and return separate reviewer inputs and scoring labels."""
    active = {g["id"] for g in catalogue["guidelines"]}
    profiles = {p["id"]: p for p in catalogue["review_profiles"]}
    if active != set(pairs):
        raise ValueError(f"missing probes {sorted(active - pairs.keys())}, unexpected {sorted(pairs.keys() - active)}")
    inputs, key = {}, {}
    for target, pair in pairs.items():
        vary = pair.get("vary", "element")
        fields = {"profile", "type", "defect", "control"}
        fields.update({"element", "vary"} if vary == "context" else {"context"})
        if set(pair) != fields or not all(isinstance(v, str) and v.strip() for v in pair.values()):
            raise ValueError(f"{target}: invalid probe fields")
        if pair["defect"].strip() == pair["control"].strip():
            raise ValueError(f"{target}: identical variants")
        profile = profiles.get(pair["profile"])
        if not profile or pair["type"] not in profile["applies_to"] or target not in profile["guideline_ids"]:
            raise ValueError(f"{target}: incompatible profile or element type")
        passes = [name for name, ids in review_passes_of(profile) if target in ids]
        if len(passes) != 1:
            raise ValueError(f"{target}: expected exactly one matching pass")
        for variant in EXPECTED:
            item = {"profile_id": profile["id"], "element_type": pair["type"],
                    "text": pair.get("element", pair[variant]), "context": pair.get("context", pair[variant])}
            # Input identity survives catalogue upgrades but changes whenever the reviewer sees a new case.
            uid = digest(item)[:24]
            if uid in inputs:
                raise ValueError(f"{target}: duplicate reviewer input")
            inputs[uid] = dict(item, element_id=uid, sccg_version=catalogue["sccg_version"],
                               schema_version=catalogue["schema_version"])
            key[uid] = {"guideline": target, "variant": variant, "pass_id": passes[0]}
    unused = profiles.keys() - {row["profile_id"] for row in inputs.values()}
    if unused:
        raise ValueError(f"profiles without probes: {sorted(unused)}")
    return inputs, key


def read_results(path, schema, inputs, key):
    """One file per repetition. Only a complete review supplies a scorable assessment."""
    validator = Draft7Validator(schema)
    outcomes = {}
    with path.open(encoding="utf-8") as stream:
        for line, text in enumerate(stream, 1):
            where = f"{path}:{line}"
            result = parse_json(text, where)
            error = next(validator.iter_errors(result), None)
            if error:
                raise ValueError(f"{where}: {error.json_path}: {error.message}")
            uid = result["element_id"]
            if uid not in inputs or uid in outcomes:
                raise ValueError(f"{where}: unknown or repeated element {uid}")
            if "schema_version" in result and result["schema_version"] != inputs[uid]["schema_version"]:
                raise ValueError(f"{where}: contract version does not match probe {uid}")
            if any(result[k] != inputs[uid][k] for k in ("profile_id", "element_type", "sccg_version")):
                raise ValueError(f"{where}: result does not match probe {uid}")
            code = result["status"]
            if code == "complete":
                target = key[uid]
                codes = [a["code"] for p in result["passes"] if p["pass_id"] == target["pass_id"]
                         for a in p["assessments"] if a["guideline_id"] == target["guideline"]]
                if len(codes) != 1:
                    raise ValueError(f"{where}: expected one target assessment")
                code = codes[0]
            outcomes[uid] = code
    if not outcomes:
        raise ValueError("empty result file")
    return outcomes


def outcome(variant, code):
    if code in INCONCLUSIVE:
        return "unscored"
    if code not in EXPECTED.values():
        raise ValueError(f"unknown assessment code {code}")
    if code == EXPECTED[variant]:
        return "hit" if variant == "defect" else "correct_rejection"
    return "miss" if variant == "defect" else "false_alarm"


def report(catalogue, inputs, key, outcomes, run):
    counts = Counter()
    rows = {}
    for uid, target in key.items():
        code = outcomes.get(uid, "missing")
        verdict = outcome(target["variant"], code)
        counts[verdict] += 1
        rows[uid] = dict(target, profile_id=inputs[uid]["profile_id"], code=code, outcome=verdict)
    return {"format": FORMAT, "run": run, "catalogue_digest": digest(catalogue),
            "sccg_version": catalogue["sccg_version"], "schema_version": catalogue["schema_version"],
            "counts": dict(counts), "cases": rows}


def compare(current, previous):
    if previous.get("format") != FORMAT:
        raise ValueError("unsupported baseline format")
    changes = {}
    for uid, row in current["cases"].items():
        old = previous["cases"].get(uid)
        if old is None or any(old[k] != row[k] for k in ("variant", "guideline", "profile_id", "pass_id")):
            change = "unmatched"
        elif "unscored" in (outcome(old["variant"], old["code"]), row["outcome"]):
            change = "unscored"
        elif old["code"] == row["code"]:
            change = "unchanged"
        else:
            change = "regression" if row["outcome"] in ("miss", "false_alarm") else "improvement"
        changes[uid] = change
    return {"baseline": {k: previous[k] for k in ("run", "sccg_version", "schema_version", "catalogue_digest")},
            "counts": dict(Counter(changes.values())), "cases": changes,
            "baseline_only": sorted(previous["cases"].keys() - current["cases"].keys())}


def historical_citations(path, key):
    """Read the historical attribution CSV locally. Different inputs preclude a paired delta."""
    reference = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            if row["retired"] == "True":
                continue
            target = row["guideline"]
            hits, runs = map(int, row["v0100_cited"].split("/"))
            if row["retired"] != "False" or target in reference or not 0 <= hits <= runs or runs < 1:
                raise ValueError(f"invalid historical row for {target}")
            reference[target] = {"citations": hits, "runs": runs}
    if not reference:
        raise ValueError("empty historical reference")
    return {entry["guideline"]: reference.get(entry["guideline"]) for entry in key.values()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dist", type=Path, default=DIST)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check")
    commands.add_parser("export")
    score = commands.add_parser("score")
    score.add_argument("results", type=Path, help="one JSON review result per line")
    score.add_argument("--run", required=True, help="reviewer, configuration and repetition identifier")
    score.add_argument("--baseline", type=Path, help="previous SCCG benchmark report")
    score.add_argument("--history", type=Path, help="local 0.10.0 rule_verdicts.csv for context only")
    args = parser.parse_args()
    try:
        catalogue = load_json(args.dist / "sccg.full.json")
        inputs, key = prepare(catalogue, load_yaml(PROBES))
        if args.command == "export":
            print(jsonl_text([inputs[k] for k in sorted(inputs)]), end="")
        elif args.command == "check":
            print(f"SCCG {catalogue['sccg_version']}: {len(key)//2} pairs, {len(inputs)} inputs, "
                  f"{len(catalogue['review_profiles'])} profiles")
        else:
            schema = load_json(args.dist / "review_result.schema.json")
            if any(schema[k] != catalogue[k] for k in ("sccg_version", "schema_version")):
                raise ValueError("catalogue and result schema versions differ")
            outcomes = read_results(args.results, schema, inputs, key)
            result = report(catalogue, inputs, key, outcomes, args.run)
            if args.baseline:
                result["comparison"] = compare(result, load_json(args.baseline))
            if args.history:
                result["historical_citations_0.10.0"] = historical_citations(args.history, key)
            print(json_text(result), end="")
    except (OSError, ValueError, KeyError, TypeError, yaml.YAMLError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
