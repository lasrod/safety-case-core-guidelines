"""Generate the large conformance cases, with defects planted at known nodes.

Each shape stresses what grows with a case: depth (inherited context, evidence
paths), width (children), shared nodes (several parents), cycles and modules.
The expected results come from how the case is built: a defect is planted at a
known node, and every other node is built so that no pre-check fires on it.

    python conformance/generate.py            # write conformance/generated/
    python conformance/generate.py --check    # fail if a written case is out of date
    python conformance/generate.py --shape deep_chain --size 10000 --out /tmp/cases

The tests also build much larger cases in memory with the same functions.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Callable

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = HERE / "generated"

GOAL, STRATEGY, SOLUTION, CONTEXT = "GSN Goal", "GSN Strategy", "GSN Solution", "GSN Context"
AR2, EV1, EV4 = "check-explicit-strategy", "check-evidence-trace", "check-evidence-citation-precision"
# A citation that fires no evidence check: located, versioned, fixed.
QUIET = {"location": "docs/TR.pdf", "version": "1", "cited_section": "Table 1"}


class Builder:
    def __init__(self) -> None:
        self.nodes: list[dict[str, Any]] = []
        self.links: list[dict[str, str]] = []

    def node(self, node_id: str, kind: str, text: str, **extra: Any) -> str:
        self.nodes.append({"id": node_id, "type": kind, "text": text, **extra})
        return node_id

    def goal(self, node_id: str, text: str, **extra: Any) -> str:
        return self.node(node_id, GOAL, text, **extra)

    def evidence(self, node_id: str, text: str, item: dict[str, str] | None = None) -> str:
        return self.node(node_id, SOLUTION, text, evidence_item=dict(item or QUIET))

    def support(self, parent: str, child: str) -> None:
        self.links.append({"from": parent, "to": child, "type": "supported_by"})

    def context(self, element: str, context: str) -> None:
        self.links.append({"from": element, "to": context, "type": "in_context_of"})

    def fixture(self, fixture_id: str, description: str, covers: list[str], **expect: Any) -> dict[str, Any]:
        return {
            "$schema": "../fixture.schema.json",
            "id": fixture_id,
            "description": description,
            "covers": covers,
            "tags": ["scale"] + (["contract-gap"] if expect.get("contract_gaps") else []),
            "case": {"nodes": self.nodes, "links": self.links},
            "expect": expect,
        }


def _count(element: str, package: str, state: str, **count: int) -> dict[str, Any]:
    return {"element": element, "package": package, "state": state, "count": count}


# The published max_items, so that a changed limit makes these fixtures out of date.
LIMITS = {
    package["id"]: package.get("max_items", {})
    for package in json.loads((ROOT / "dist" / "sccg.full.json").read_text(encoding="utf-8"))["data_packages"]
}


def _sent(element: str, package: str, **held: int) -> dict[str, Any]:
    """What a tool sends when the case holds `held` items in each field: cut to the limits, and partial if cut."""
    limits = LIMITS[package]
    count = {name: min(total, limits.get(name, total)) for name, total in held.items()}
    omitted = {name: total - count[name] for name, total in held.items() if total > count[name]}
    state = "partial" if omitted else "available" if any(held.values()) else "empty"
    return {"element": element, "package": package, "state": state, "count": count, "omitted": omitted}


def deep_chain(depth: int) -> dict[str, Any]:
    """A chain of claims and strategies `depth` levels deep, each claim with its own context."""
    b = Builder()
    direct_at, orphan_at = depth // 3, 2 * depth // 3
    for level in range(depth + 1):
        b.goal(f"G{level}", f"Function F{level} is acceptably safe.")
        b.node(f"C{level}", CONTEXT, f"Function F{level} as defined in specification SP-{level}.")
        b.context(f"G{level}", f"C{level}")
        if level:
            b.support(f"S{level - 1}", f"G{level}")
        if level < depth:
            b.node(f"S{level}", STRATEGY, f"Argument over the sub-functions of F{level}")
            b.support(f"G{level}", f"S{level}")
    b.support(f"G{depth}", b.evidence("SnEnd", "Test report TR-END, table 1"))
    # Planted AR.2: a sub-claim straight under a claim, with its own evidence.
    b.support(f"G{direct_at}", b.goal("GDirect", "The watchdog resets within 10 ms."))
    b.support("GDirect", b.evidence("SnDirect", "Watchdog test report WD-1, table 2"))
    # Planted EV.1: a claim left without support, not marked undeveloped; and
    # one marked undeveloped beside it, which is no candidate.
    b.node("SSide", STRATEGY, f"Argument over the failure modes of F{orphan_at}")
    b.support(f"G{orphan_at}", "SSide")
    b.support("SSide", b.goal("GOrphan", f"Failure mode FM1 of F{orphan_at} is detected."))
    b.support("SSide", b.goal("GLater", f"Failure mode FM2 of F{orphan_at} is detected.", undeveloped=True))
    return b.fixture(
        f"scale-deep-chain-{depth}",
        f"A chain {depth} claims deep. The top claim's evidence path spans the whole chain, and the deepest "
        "claim inherits a context from every ancestor.",
        [AR2, EV1],
        prechecks=[{"check": AR2, "element": f"G{direct_at}"}, {"check": EV1, "element": "GOrphan"}],
        packets=[
            # Every strategy and claim of the chain is on the top claim's path, and the direct sub-claim:
            # past the path limit, the package is partial though its evidence fits.
            _sent("G0", "EVIDENCE_PATH", path_elements=2 * depth + 1, evidence_items=2),
            _sent(f"G{depth}", "INHERITED_CONTEXT", ancestor_context=depth, ancestor_assumptions=0),
            _sent("SnEnd", "INHERITED_CONTEXT", ancestor_context=depth + 1, ancestor_assumptions=0),
            # The nearest are kept: the parent strategy's claim, two links up.
            {
                "element": f"G{depth}",
                "package": "INHERITED_CONTEXT",
                "state": "partial" if depth > LIMITS["INHERITED_CONTEXT"]["ancestor_context"] else "available",
                "details": {"ancestor_context": {f"C{depth - 1}": {"distance": 2, "through": [f"S{depth - 1}"]}}},
            },
            _count(f"S{depth - 1}", "CHILDREN", "available", child_elements=1),
        ],
    )


def wide(width: int) -> dict[str, Any]:
    """One strategy over `width` sub-claims, each with its own evidence."""
    b = Builder()
    orphan, broad = width // 2, width // 4
    b.goal("G0", "Every identified hazard is mitigated.")
    b.node("S0", STRATEGY, "Argument over each identified hazard")
    b.support("G0", "S0")
    for index in range(1, width + 1):
        b.support("S0", b.goal(f"G{index}", f"Hazard H{index} is mitigated."))
        if index == orphan:
            continue  # planted EV.1
        if index == broad:
            # Planted EV.4: a report named, nothing located within it.
            item = {"location": f"docs/TR-{index}.pdf", "version": "1"}
            b.support(f"G{index}", b.evidence(f"Sn{index}", f"Test report TR-{index}", item))
        else:
            b.support(f"G{index}", b.evidence(f"Sn{index}", f"Test report TR-{index}, table 1"))
    # Planted AR.2: the top claim is also supported straight by a sub-claim.
    b.support("G0", b.goal("GDirect", "The hazard list is complete."))
    b.support("GDirect", b.evidence("SnDirect", "HAZOP record HZ-1, table 3"))
    return b.fixture(
        f"scale-wide-{width}",
        f"One strategy over {width} sub-claims. Its children, and the top claim's evidence path, grow with the width.",
        [AR2, EV1, EV4],
        prechecks=[
            {"check": AR2, "element": "G0"},
            {"check": EV1, "element": f"G{orphan}"},
            {"check": EV4, "element": f"Sn{broad}"},
        ],
        packets=[
            # relationship_types runs beside child_elements and is cut with it.
            _sent("S0", "CHILDREN", child_elements=width, relationship_types=width),
            # On the path: the strategy, each sub-claim that reaches evidence, and the direct sub-claim.
            _sent("G0", "EVIDENCE_PATH", path_elements=width + 1, evidence_items=width),
            # The nearest evidence comes first: the direct sub-claim's report, two links down.
            {"element": "G0", "package": "EVIDENCE_PATH", "state": "partial" if width > LIMITS["EVIDENCE_PATH"]["evidence_items"] else "available",
             "ids": {"evidence_items": ["SnDirect"] + [f"Sn{index}" for index in range(1, width + 1) if index != orphan][: LIMITS["EVIDENCE_PATH"]["evidence_items"] - 1]},
             "order": "exact"},
        ],
    )


def shared(claims: int) -> dict[str, Any]:
    """One report supporting `claims` claims, each with its own scope, and a sub-claim under two strategies."""
    b = Builder()
    b.goal("G0", "The vehicle stops within the required distance on every surface.")
    b.node("S0", STRATEGY, "Argument over road surface")
    b.support("G0", "S0")
    b.evidence("SnShared", "Braking test report BT-7, tables 1 to N")
    for index in range(1, claims + 1):
        b.support("S0", b.goal(f"G{index}", f"The vehicle stops within the required distance on surface {index}."))
        b.node(f"C{index}", CONTEXT, f"Surface {index}: friction at least 0.{index % 9 + 1}.")
        b.context(f"G{index}", f"C{index}")
        b.support(f"G{index}", "SnShared")
    # A sub-claim shared by two strategies.
    for name in ("SA", "SB"):
        b.node(name, STRATEGY, f"Argument {name}")
        b.support("G0", name)
        b.support(name, "GShared")
    b.goal("GShared", "The brake actuator responds within 100 ms.")
    b.support("GShared", b.evidence("SnActuator", "Actuator test report AT-1, table 1"))
    return b.fixture(
        f"scale-shared-{claims}",
        f"One report supports {claims} claims with different scopes, and one sub-claim sits under two strategies. "
        "Every claim reaches evidence; the report lists every claim as a parent, and each claim's context comes through that claim alone (#28).",
        [AR2, EV1],
        prechecks=[],
        packets=[
            # On the path: S0, every surface claim, SA, SB and the shared sub-claim.
            _sent("G0", "EVIDENCE_PATH", path_elements=claims + 4, evidence_items=2),
            _sent("SnShared", "PARENT", parent_elements=claims),
            _sent("SnShared", "INHERITED_CONTEXT", ancestor_context=claims, ancestor_assumptions=0),
            {"element": "GShared", "package": "PARENT", "state": "available", "ids": {"parent_elements": ["SA", "SB"]}, "order": "exact"},
            {"element": "G0", "package": "STRATEGY", "state": "available", "ids": {"strategy_elements": ["S0", "SA", "SB"]}, "order": "exact"},
            {
                "element": "SnShared",
                "package": "INHERITED_CONTEXT",
                "state": "partial" if claims > LIMITS["INHERITED_CONTEXT"]["ancestor_context"] else "available",
                "details": {
                    "ancestor_context": {
                        f"C{index}": {"distance": 1, "through": [f"G{index}"]}
                        for index in (1, min(claims, LIMITS["INHERITED_CONTEXT"]["ancestor_context"]))
                    }
                },
            },
        ],
    )


def cycles(length: int) -> dict[str, Any]:
    """Two rings of `length` claims: one reaches evidence, the other does not."""
    b = Builder()
    for ring, with_evidence in (("A", True), ("B", False)):
        for index in range(length):
            b.goal(f"{ring}G{index}", f"Ring {ring} property P{index} holds.")
            b.node(f"{ring}S{index}", STRATEGY, f"Argument from P{index} to P{(index + 1) % length}")
            b.support(f"{ring}G{index}", f"{ring}S{index}")
        for index in range(length):
            b.support(f"{ring}S{index}", f"{ring}G{(index + 1) % length}")
        if with_evidence:
            b.support(f"{ring}G{length // 2}", b.evidence(f"{ring}Sn", "Proof record PR-1, lemma 3"))
    return b.fixture(
        f"scale-cycles-{length}",
        f"Two rings of {length} claims each. Every walk must end; the ring with evidence has no EV.1 candidate, "
        "and every claim of the other ring is one.",
        [AR2, EV1],
        prechecks=[{"check": EV1, "element": f"BG{index}"} for index in range(length)],
        # Every other claim and every strategy of ring A is on AG0's path, which ends at the ring's evidence.
        packets=[_sent("AG0", "EVIDENCE_PATH", path_elements=2 * length - 1, evidence_items=1)],
    )


def modules(count: int) -> dict[str, Any]:
    """A system argument over `count` modules, reached by away goals and module references (#29)."""
    b = Builder()
    b.goal("G0", "The system is acceptably safe.", module="system")
    b.node("S0", STRATEGY, "Argument over each subsystem", module="system")
    b.support("G0", "S0")
    bare, by_reference = count // 2, count // 3 or 1
    for index in range(1, count + 1):
        module = f"subsystem-{index}"
        if index == by_reference:
            # Reached by a reference to the whole module, under a goal as GSN allows: the trace enters at its top claim.
            b.support("S0", b.goal(f"G{index}", f"Subsystem {index} is acceptably safe.", module="system"))
            b.support(f"G{index}", b.node(f"R{index}", "GSN Module Reference", f"Subsystem {index} module", module="system", cites_module=module))
        else:
            b.support("S0", b.goal(f"AG{index}", f"Subsystem {index} is acceptably safe.", module="system", cites=f"M{index}G"))
        b.goal(f"M{index}G", f"Subsystem {index} is acceptably safe.", module=module)
        if index == bare:
            continue  # planted EV.1: the cited goal reaches no evidence
        b.support(f"M{index}G", b.evidence(f"M{index}Sn", f"Subsystem {index} test report, table 1"))
        b.nodes[-1]["module"] = module
    # An away goal citing a module the tool does not have: its trace is not completed.
    b.node("SMissing", STRATEGY, "Argument over the supplier's part", module="system")
    b.support("G0", "SMissing")
    b.support("SMissing", b.goal("GSupplier", "The supplier's part meets its safety requirements.", module="system"))
    b.support("GSupplier", b.goal("AGMissing", "The supplier's part is acceptably safe.", module="system", cites="SupplierG1"))
    evidence = count - 1
    # On the path: S0, then for each subsystem with evidence its away goal (or goal and reference) and cited goal.
    path = 1 + 2 * evidence + (1 if by_reference != bare else 0)
    path += 3  # SMissing, GSupplier and AGMissing lead to the unavailable supplier citation.
    return b.fixture(
        f"scale-modules-{count}",
        f"A system argument over {count} modules, through away goals and one module reference. The trace follows "
        "each across modules: the top claim reaches evidence, the one cited goal without evidence is a candidate, "
        "and a claim resting on a module the tool does not have is not, because its trace cannot be completed.",
        [AR2, EV1],
        prechecks=[{"check": EV1, "element": f"M{bare}G"}],
        packets=[_sent("G0", "EVIDENCE_PATH", path_elements=path, evidence_items=evidence)],
    )


SHAPES: dict[str, Callable[[int], dict[str, Any]]] = {
    "deep_chain": deep_chain,
    "wide": wide,
    "shared": shared,
    "cycles": cycles,
    "modules": modules,
}
# The sizes written to conformance/generated/: large enough to show growth,
# small enough to keep in the repository. Tests build far larger ones.
WRITTEN = [("deep_chain", 200), ("wide", 300), ("shared", 50), ("cycles", 50), ("modules", 10)]


def outputs() -> dict[Path, str]:
    result = {}
    for shape, size in WRITTEN:
        fixture = SHAPES[shape](size)
        result[OUT / f"{fixture['id']}.json"] = json.dumps(fixture, indent=1, ensure_ascii=False) + "\n"
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="fail if a written case is missing or out of date")
    parser.add_argument("--shape", choices=sorted(SHAPES), help="write one case of this shape instead")
    parser.add_argument("--size", type=int, help="its size: depth, width, number of claims, ring length or modules")
    parser.add_argument("--out", type=Path, help="the folder to write it to")
    args = parser.parse_args(argv)
    if args.shape:
        if not args.size or not args.out:
            parser.error("--shape needs --size and --out")
        fixture = SHAPES[args.shape](args.size)
        args.out.mkdir(parents=True, exist_ok=True)
        path = args.out / f"{fixture['id']}.json"
        path.write_text(json.dumps(fixture, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
        print(f"Wrote {path} ({len(fixture['case']['nodes'])} nodes)")
        return 0
    stale = []
    for path, text in outputs().items():
        current = path.read_text(encoding="utf-8") if path.exists() else None
        if current == text:
            continue
        if args.check:
            stale.append(path.name)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")
            print(f"Updated {path.relative_to(HERE.parent)}")
    if stale:
        sys.stderr.write(f"Out of date: {', '.join(stale)}. Run python conformance/generate.py\n")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
