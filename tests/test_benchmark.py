"""Offline checks for the benchmark. Synthetic results test scoring, never review quality."""
import copy
import json
import subprocess
import sys
from collections import Counter

import pytest

import benchmark as bench
from sccg_common import DIST, load_json, load_yaml, review_passes_of

CAT = load_json(DIST / "sccg.full.json")
SCHEMA = load_json(DIST / "review_result.schema.json")
PAIRS = load_yaml(bench.PROBES)
INPUTS, KEY = bench.prepare(CAT, PAIRS)


def case_id(target="CL.1", variant="defect"):
    return next(uid for uid, entry in KEY.items()
                if entry["guideline"] == target and entry["variant"] == variant)


def review(uid):
    source = INPUTS[uid]
    result = {k: source[k] for k in ("element_id", "element_type", "profile_id", "sccg_version")}
    profile = next(p for p in CAT["review_profiles"] if p["id"] == result["profile_id"])
    result.update(status="complete", passes=[])
    result["package_availability"] = {
        name: {"state": "available"} for name in profile["required_data"] + profile["optional_data"]
    }
    for pid, targets in review_passes_of(profile):
        assessments = []
        for target in targets:
            assessment = {"guideline_id": target, "code": "no_finding"}
            if target == KEY[uid]["guideline"] and KEY[uid]["variant"] == "defect":
                assessment.update(code="finding", findings=[{"problem": "Synthetic", "why_it_matters": "Test"}])
            assessments.append(assessment)
        result["passes"].append(dict(profile_id=profile["id"], pass_id=pid,
                                     assessments=assessments, status="completed"))
    return result


def read(tmp_path, *records):
    path = tmp_path / "run.jsonl"
    path.write_text(bench.jsonl_text(records), encoding="utf-8")
    return bench.read_results(path, SCHEMA, INPUTS, KEY)[0]


def test_current_catalogue_is_covered_and_inputs_have_no_answer_key():
    assert Counter(entry["guideline"] for entry in KEY.values()) == {g["id"]: 2 for g in CAT["guidelines"]}
    assert len(INPUTS) == 92
    assert {row["profile_id"] for row in INPUTS.values()} == {p["id"] for p in CAT["review_profiles"]}
    assert INPUTS[case_id("EV.10")]["profile_id"] == "evidence_review"
    for row in INPUTS.values():
        assert set(row) == {"text", "context", "element_id", "element_type", "profile_id",
                            "sccg_version", "schema_version"}
    assert bench.prepare(CAT, dict(reversed(list(PAIRS.items())))) == (INPUTS, KEY)


@pytest.mark.parametrize("edit", [
    lambda p: p.pop("EV.10"),
    lambda p: p.update({"AR.3": p["AR.1"]}),
    lambda p: p["CL.1"].update(profile="evidence_review", type="GSN Solution"),
    lambda p: p["CL.1"].update(type="GSN Solution"),
    lambda p: p["CL.1"].update(control=p["CL.1"]["defect"]),
    lambda p: p["CL.1"].update(context=" "),
    lambda p: p.update({"CL.1": p["CL.2"]}),
    lambda p: p["CL.1"].update(also={"CL.1": "Itself."}),
    lambda p: p["CL.1"].update(also={"EV.2": "Not in this profile."}),
    lambda p: p["CL.1"].update(also={"AR.4": " "}),
    lambda p: p["CL.1"].update(also=["AR.4"]),
])
def test_bad_probes_fail(edit):
    pairs = copy.deepcopy(PAIRS)
    edit(pairs)
    with pytest.raises(ValueError):
        bench.prepare(CAT, pairs)


def test_duplicate_yaml_keys_fail(tmp_path):
    path = tmp_path / "probes.yaml"
    path.write_text("CL.1: {}\nCL.1: {}\n")
    with pytest.raises(bench.yaml.constructor.ConstructorError):
        load_yaml(path)


def test_pass_routing_must_be_unique():
    cat = copy.deepcopy(CAT)
    claim = next(p for p in cat["review_profiles"] if p["id"] == "claim_review")
    claim["review_passes"][1]["guideline_ids"].append("CL.1")
    with pytest.raises(ValueError, match="matching pass"):
        bench.prepare(cat, PAIRS)


def test_all_inputs_score_through_the_published_schema(tmp_path):
    results = read(tmp_path, *(review(uid) for uid in INPUTS))
    report = bench.report(CAT, INPUTS, KEY, results, "fixture")
    assert report["counts"] == {"hit": 46, "correct_rejection": 46}
    assert report["sccg_version"] == CAT["sccg_version"]
    assert report["schema_version"] == CAT["schema_version"]


def test_comparison_excludes_missing_inconclusive_and_changed_inputs():
    a, b = case_id(), case_id(variant="control")
    c, d = case_id("EV.10"), case_id("EV.10", "control")
    previous = bench.report(CAT, INPUTS, KEY, {a: "finding", b: "no_finding", c: "no_finding", d: "finding"}, "a")
    current = bench.report(CAT, INPUTS, KEY, {a: "no_finding", b: "finding", c: "finding", d: "no_finding"}, "b")
    assert current["counts"] == {"miss": 1, "false_alarm": 1, "hit": 1, "correct_rejection": 1, "unscored": 88}
    assert bench.compare(current, previous)["counts"] == {"regression": 2, "improvement": 2, "unscored": 88}
    pairs = copy.deepcopy(PAIRS)
    pairs["CL.1"]["control"] += " Revised."
    inputs, key = bench.prepare(CAT, pairs)
    changed = bench.report(CAT, inputs, key, {}, "c")
    diff = bench.compare(changed, previous)
    assert diff["counts"]["unmatched"] == 2  # the control, and the defect whose alternative is checked against it
    assert diff["baseline_only"] == [b]


@pytest.mark.parametrize("code", ["cannot_judge", "not_applicable", "incomplete", "not_performed", "missing"])
def test_no_credit_for_inconclusive_reviews(code):
    assert bench.outcome("control", code) == bench.outcome("defect", code) == "unscored"


def test_failed_pass_does_not_count_as_detection(tmp_path):
    uid = case_id()
    result = review(uid)
    result["status"] = "incomplete"
    result["passes"][-1].update(status="failed", reason="Timeout", assessments=[])
    assert read(tmp_path, result) == {uid: "incomplete"}


@pytest.mark.parametrize("edit", [
    lambda r: r.update(element_id="unknown"),
    lambda r: r.update(sccg_version="0.0.0"),
    lambda r: r.update(schema_version="3.0.0"),
    lambda r: r["passes"].pop(),
    lambda r: r.update(element_id=case_id("EV.10")),
])
def test_rejects_bad_results(tmp_path, edit):
    result = review(case_id())
    edit(result)
    with pytest.raises(ValueError):
        read(tmp_path, result)


def test_explicit_matching_contract_version_is_allowed(tmp_path):
    uid = case_id()
    assert read(tmp_path, dict(review(uid), schema_version=CAT["schema_version"])) == {uid: "finding"}


def test_rejects_multiple_votes_and_empty_file(tmp_path):
    result = review(case_id())
    with pytest.raises(ValueError, match="repeated"):
        read(tmp_path, result, result)
    with pytest.raises(ValueError, match="empty"):
        read(tmp_path)


def test_cli_historical_citations_are_separate_and_missing_is_not_zero(tmp_path):
    history = tmp_path / "reference.csv"
    history.write_text("guideline,retired,v0100_cited\nCL.1,False,3/5\nAR.3,True,0/5\n")
    records = tmp_path / "results.jsonl"
    records.write_text(json.dumps(review(case_id())))
    command = [sys.executable, bench.__file__, "score", records, "--run", "fixture", "--history", history]
    result = json.loads(subprocess.check_output(command))
    assert result["historical_citations_0.10.0"]["CL.1"] == {"citations": 3, "runs": 5}
    assert result["historical_citations_0.10.0"]["EV.10"] is None
    assert result["counts"] == {"hit": 1, "unscored": 91}
    assert "comparison" not in result


@pytest.mark.parametrize("guideline", ["LF.5", "LF.7"])
def test_coverage_probes_score_the_sufficiency_pass(guideline):
    for variant in ("defect", "control"):
        assert KEY[case_id(guideline, variant)]["pass_id"] == "sufficiency"


def alternative_report(tmp_path, *, target="no_finding", defect=(), control=(), with_control=True):
    """AR.1's pair, which accepts AR.2, with the given alternatives reported on each variant."""
    records = []
    for variant, cited in (("defect", defect), ("control", control))[:2 if with_control else 1]:
        result = review(case_id("AR.1", variant))
        for assessment in result["passes"][0]["assessments"]:
            code = target if variant == "defect" and assessment["guideline_id"] == "AR.1" else (
                "finding" if assessment["guideline_id"] in cited else "no_finding")
            assessment.pop("findings", None)
            assessment["code"] = code
            if code == "finding":
                assessment["findings"] = [{"problem": "Synthetic", "why_it_matters": "Test"}]
        records.append(result)
    path = tmp_path / "pair.jsonl"
    path.write_text(bench.jsonl_text(records), encoding="utf-8")
    outcomes, alternatives = bench.read_results(path, SCHEMA, INPUTS, KEY)
    return bench.report(CAT, INPUTS, KEY, outcomes, "a", alternatives)["cases"]


def test_an_accepted_alternative_is_a_hit_and_says_what_was_cited(tmp_path):
    row = alternative_report(tmp_path, defect=["AR.2"])[case_id("AR.1")]
    assert (row["outcome"], row["code"], row["accepted"]) == ("hit", "no_finding", ["AR.2"])
    row = alternative_report(tmp_path, target="finding", defect=["AR.2"])[case_id("AR.1")]
    assert row["outcome"] == "hit" and "accepted" not in row


@pytest.mark.parametrize("given", [
    {"defect": ["LF.1"]},  # a guideline the case does not accept
    {"defect": ["AR.2"], "control": ["AR.2"]},  # reported on the clean case too, so it says nothing about the defect
    {"defect": ["AR.2"], "with_control": False},  # not known to be silent on the clean case
])
def test_an_alternative_earns_no_free_hit(tmp_path, given):
    assert alternative_report(tmp_path, **given)[case_id("AR.1")]["outcome"] == "miss"


def runs(*codes, target="CL.1", variant="defect", name="r"):
    uid = case_id(target, variant)
    return [bench.report(CAT, INPUTS, KEY, {uid: code}, f"{name}{i}") for i, code in enumerate(codes)]


@pytest.mark.parametrize("before, after, change", [
    (["finding"] * 3, ["no_finding"] * 3, "regression"),
    (["no_finding"] * 3, ["finding"] * 3, "improvement"),
    (["finding"] * 2, ["no_finding"] * 2, "varies"),  # too few runs
    (["finding"] * 3, ["finding", "no_finding", "no_finding"], "varies"),
    (["finding"] * 3, ["no_finding", "no_finding", "cannot_judge"], "varies"),  # an unscored run does not count
    (["finding"] * 3, ["cannot_judge"] * 3, "unscored"),
    (["finding", "no_finding"] * 2, ["finding", "no_finding"], None),
])
def test_only_a_consistent_change_over_repeated_runs_is_a_regression(before, after, change):
    result = bench.compare_runs(runs(*before), runs(*after))["cases"].get(case_id())
    assert (result and result["change"]) == change


def test_repeated_runs_must_be_distinct_runs_of_one_catalogue():
    one = runs("finding")
    with pytest.raises(ValueError, match="given twice"):
        bench.compare_runs(one * 2, one)
    with pytest.raises(ValueError, match="different catalogues"):
        bench.compare_runs(one + [dict(one[0], run="x", catalogue_digest="0")], one)


def test_a_case_scored_with_other_alternatives_is_not_compared():
    now = runs("finding")
    before = copy.deepcopy(now)
    before[0]["cases"][case_id()]["also"] = []
    assert bench.compare_runs(before, now)["cases"][case_id()]["change"] == "unmatched"
    assert bench.compare(now[0], before[0])["cases"][case_id()] == "unmatched"


def test_a_review_of_the_scored_passes_alone_counts_only_when_asked(tmp_path):
    uid = case_id("CL.1")
    needed = {u: bench.scored_passes(CAT, KEY[u], INPUTS[u]["profile_id"]) for u in KEY}
    assert needed[uid] == ["wording", "structure"]  # CL.1, and AR.4, which the case also accepts
    assert needed[case_id("EV.10")] == [None]

    def scored(*not_run):
        result = review(uid)
        for each in result["passes"]:
            if each["pass_id"] in not_run:
                each.update(status="failed", reason="Not run: not scored", assessments=[])
        result["status"] = "incomplete"
        path = tmp_path / "run.jsonl"
        path.write_text(bench.jsonl_text([result]), encoding="utf-8")
        return [bench.read_results(path, SCHEMA, INPUTS, KEY, given)[0][uid] for given in (None, needed)]

    assert scored("sufficiency", "reasoning") == ["incomplete", "finding"]
    assert scored("structure", "sufficiency") == ["incomplete", "incomplete"]  # an alternative's pass is missing


@pytest.mark.parametrize("code, expected", [
    ("no_finding", "hit"), ("finding", "miss"), ("cannot_judge", "miss"), ("not_applicable", "miss")])
def test_an_alternative_counts_only_if_the_clean_case_was_judged_to_have_no_finding(code, expected):
    defect, control = case_id("AR.1"), case_id("AR.1", "control")
    row = bench.report(CAT, INPUTS, KEY, {defect: "no_finding", control: "no_finding"}, "r",
                       {defect: {"AR.2": {"finding"}}, control: {"AR.2": {code}}})["cases"][defect]
    assert row["outcome"] == expected


def test_a_defect_with_alternatives_is_not_compared_when_its_control_changed():
    now, before = runs("finding", target="AR.1"), runs("finding", target="AR.1", name="b")
    uid = case_id("AR.1")
    assert before[0]["cases"][uid]["control"] == case_id("AR.1", "control")
    assert "control" not in before[0]["cases"][case_id("CL.2")]  # no alternatives, so scored on its own
    before[0]["cases"][uid]["control"] = "another"
    assert bench.compare_runs(before, now)["cases"][uid]["change"] == "unmatched"
    assert bench.compare(now[0], before[0])["cases"][uid] == "unmatched"


def test_repeated_runs_list_the_cases_that_only_the_earlier_runs_had():
    now, before = runs("finding"), runs("finding", name="b")
    before[0]["cases"]["gone"] = copy.deepcopy(before[0]["cases"][case_id()])
    result = bench.compare_runs(before, now)
    assert result["before_only"] == ["gone"] and "gone" not in result["cases"]
