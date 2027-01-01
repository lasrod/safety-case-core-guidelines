"""A literal reading of the catalogue's pre-checks and packages, for testing fixtures only.

This is not a review engine and is not published. Tools implement the checks
themselves; the conformance fixtures in conformance/ say what they must find.
This module exists so that the fixtures cannot drift from the catalogue: it
reads each pre-check's `fires_when` and each structural package's description
as literally as possible, using the catalogue's own marker lists, and the
tests require it to agree with every expectation a fixture states. Where it
cannot decide, because the catalogue does not say, the fixture records the
case as ambiguous or as a contract gap instead of asserting an answer.

Every walk is iterative and visits each node once, so a cycle ends and a deep
case does not exhaust the stack.
"""
from __future__ import annotations

import re
import unicodedata
from collections import deque
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

CONTROL_FIELDS = ["owner", "version", "status", "date", "location"]
SUPPORT, CONTEXT, CHALLENGE = "supported_by", "in_context_of", "challenges"


class Gap(Exception):
    """The contract gives this package no carrier for the case (for example #29)."""

    def __init__(self, issue: str, reason: str) -> None:
        super().__init__(reason)
        self.issue = issue


def _populated(value: Any) -> bool:
    return value not in (None, "", [], {})


DOCUMENT_EXTENSIONS = {"pdf", "doc", "docx", "odt", "rtf", "md", "txt", "html", "htm", "ppt", "pptx"}
_TOKEN_EDGE = "()[]{}<>\"'`,;:"
_EXTENSION = re.compile(r"\.([A-Za-z][A-Za-z0-9]{0,4})$")
_IDENTIFIER = re.compile(r"(?<![A-Za-z0-9-])[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*-[0-9]+(?![A-Za-z0-9-])")
_NUMBER = re.compile(r"(?<![A-Za-z0-9-])[0-9]+(?:[.,][0-9]+)*(?![A-Za-z0-9-])")


def tokens(text: str) -> list[str]:
    """check-evidence-restated's tokens: split on spaces, edge punctuation and a final full stop removed."""
    found = []
    for raw in text.split():
        token = raw.strip(_TOKEN_EDGE)
        if token.endswith("."):
            token = token[:-1].strip(_TOKEN_EDGE)
        if token:
            found.append(token)
    return found


HOST_ENDINGS = {"com", "org", "net", "edu", "gov", "int", "mil"}


def _after_host(path: str) -> str:
    """What follows a URL's host: after '//', the host up to the next slash or backslash is no part of the path."""
    if "//" not in path:
        return path
    rest = path.split("//", 1)[1]
    cut = min((at for at in (rest.find("/"), rest.find("\\")) if at >= 0), default=-1)
    return rest[cut:] if cut >= 0 else ""


def file_extension(path: str, need_separator: bool = True) -> tuple[str, bool] | None:
    """(lower-case extension, has a fragment) when `path` is a file path, else None."""
    path = _after_host(path)
    if "/" not in path and "\\" not in path:
        if need_separator:
            return None
        labels = path.partition("#")[0].lower().split(".")
        if len(labels) > 1 and (labels[0] == "www" or labels[-1] in HOST_ENDINGS):
            return None  # a bare host name, such as intranet.example.com, names no file
    body, _, fragment = path.partition("#")
    match = _EXTENSION.search(re.split(r"[/\\]", body)[-1])
    return (match.group(1).lower(), bool(fragment)) if match else None


def locates_portion(path: str, need_separator: bool = True) -> bool:
    """A non-document file, or a document with a fragment, is the supporting portion (EV.4)."""
    found = file_extension(path, need_separator)
    return found is not None and (found[0] not in DOCUMENT_EXTENSIONS or found[1])


def matches_any(terms: list[str], text: str) -> bool:
    """English terms as marker_matching says: whole words, where Japanese characters are not letters."""
    return any(re.search(rf"(?<!{_LETTER}){re.escape(term)}(?!{_LETTER})", text, flags=re.IGNORECASE) for term in terms)


_HAN = "\u3005-\u3007\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\U00020000-\U0003ffff"
_LETTER = rf"[^\W{_HAN}\u3040-\u30ff\u31f0-\u31ff\uff66-\uff9f\U0001aff0-\U0001b16f]"
_LOCALIZED = {
    "substring": "{term}",
    "after_number": r"(?:[0-9]|第[一二三四五六七八九十百]+)\s*{term}",
    "before_number": rf"(?<![{_HAN}]){{term}}\s*(?:[0-9]|[A-Z](?![A-Za-z]))",
}


def matches_localized(groups: list[dict[str, Any]], text: str) -> bool:
    text = unicodedata.normalize("NFKC", text)
    return any(
        re.search(_LOCALIZED[group["match"]].replace("{term}", re.escape(term)), text)
        for group in groups for term in group["terms"]
    )


# Mask complete, non-nested spans with punctuation so words cannot join
# across a quote. Any delimiter left over makes the whole input suspect.
_QUOTED = re.compile(r'"[^"“”「」]*"|“[^"“”「」]*”|「[^"“”「」]*」')


def requirement_phrasing(terms: list[str], groups: list[dict[str, Any]], text: str) -> bool:
    outside = _QUOTED.sub("|", text)
    if not any(c in outside for c in '"“”「」') and any(c.isalnum() for c in outside):
        text = outside
    text = " ".join(text.split())
    return matches_any(terms, text) or matches_localized(groups, text)


# What evidence is used to establish, so where SUPPORTED_CLAIMS stops: a claim, a counter claim or
# defeater, or a confidence argument, warrant or side-claim.
ESTABLISHED_ROLES = ("claim", "challenge", "justification")


# How a challenge to a relationship is attached: scope reaches the relationship through the end it leaves.
REL_FROM, REL_TO = "relationship_from", "relationship_to"


@dataclass
class Case:
    nodes: dict[str, dict[str, Any]]
    links: list[dict[str, str]]
    roles: dict[str, str]
    markers: dict[tuple[str, str], list[str]]
    localized: dict[tuple[str, str], list[dict[str, Any]]] = field(default_factory=dict)
    thresholds: dict[tuple[str, str], float] = field(default_factory=dict)
    children: dict[str, list[str]] = field(default_factory=dict)
    parents: dict[str, list[tuple[str, str]]] = field(default_factory=dict)
    away_evidence: dict[str, list[str]] = field(default_factory=dict)
    copies: dict[str, list[str]] = field(default_factory=dict)
    copied: dict[str, list[tuple[str, str]]] = field(default_factory=dict)
    attached: dict[str, list[str]] = field(default_factory=dict)
    order: dict[str, int] = field(default_factory=dict)  # argument order: as the case lists its nodes
    limits: dict[str, dict[str, int]] = field(default_factory=dict)  # max_items by package or item type and field
    interfaces: dict[str, list[str]] = field(default_factory=dict)  # module: the claims its interface publishes
    acps: list[dict[str, str]] = field(default_factory=list)  # assurance claim points: argument, to, and from for a relationship

    challenged: dict[str, list[dict[str, Any]]] = field(default_factory=dict)  # CHALLENGES rows by target element

    @classmethod
    def load(cls, case: dict[str, Any], catalogue: dict[str, Any]) -> "Case":
        roles = {
            entry["element"]: entry["element_role"]
            for entry in catalogue["element_types"] if "element_role" in entry
        }
        markers = {
            (guideline["id"], marker["kind"]): marker["terms"]
            for guideline in catalogue["guidelines"]
            for marker in guideline.get("tool", {}).get("markers", [])
        }
        built = cls({node["id"]: node for node in case["nodes"]}, case["links"], roles, markers)
        built.localized = {
            (guideline["id"], marker["kind"]): marker["localized_terms"]
            for guideline in catalogue["guidelines"]
            for marker in guideline.get("tool", {}).get("markers", []) if "localized_terms" in marker
        }
        built.thresholds = {
            (guideline["id"], threshold["id"]): threshold["value"]
            for guideline in catalogue["guidelines"]
            for threshold in guideline.get("tool", {}).get("thresholds", [])
        }
        built.order = {node["id"]: index for index, node in enumerate(case["nodes"])}
        built.limits = {package["id"]: package.get("max_items", {}) for package in catalogue["data_packages"]}
        built.limits.update({item["id"]: {name: spec["max_items"] for name, spec in item["fields"].items()
                                          if "max_items" in spec} for item in catalogue["item_types"]})
        built.interfaces = {module["id"]: module["interface"] for module in case.get("modules", []) if "interface" in module}
        built.acps = list(case.get("acps", []))
        for name, node in built.nodes.items():
            if node.get("cites") and built.base_role(name) == "evidence":
                built.away_evidence.setdefault(node["cites"], []).append(name)
        for link in case["links"]:
            if link["type"] == SUPPORT:
                built.children.setdefault(link["from"], []).append(link["to"])
            if link["type"] == CONTEXT:
                built.attached.setdefault(link["from"], []).append(link["to"])
            if link["type"] in (SUPPORT, CONTEXT):
                built.parents.setdefault(link["to"], []).append((link["from"], link["type"]))
            if link["type"] == CHALLENGE:  # a challenge's parent is the element it challenges
                built.parents.setdefault(link["from"], []).append((link["to"], link["type"]))
                built._add_challenge(link["to"], link["from"], None, link.get("resolution"))
        for entry in case.get("relationship_challenges", []):
            if "to_id" not in entry:  # a challenge to another challenge's link to a relationship: listed as one to that challenge
                built.parents.setdefault(entry["challenge"], []).append((entry["from_id"], CHALLENGE))
                built._add_challenge(entry["from_id"], entry["challenge"], None, entry.get("resolution"))
                continue
            ends = {name: entry[name] for name in ("relationship_type", "from_id", "to_id")}
            built.parents.setdefault(entry["challenge"], []).extend([(entry["from_id"], REL_FROM), (entry["to_id"], REL_TO)])
            for end in dict.fromkeys((entry["from_id"], entry["to_id"])):
                built._add_challenge(end, entry["challenge"], ends, entry.get("resolution"))
        for rows in built.challenged.values():
            rows.sort(key=lambda row: (built.order[row["id"]],) + (
                (1, built.order[row["relationship"]["from_id"]], built.order[row["relationship"]["to_id"]])
                if row["relationship"] else (0, 0, 0)))
            for row in rows:
                if not row["recorded"] and case.get("reads_defeat_marks"):
                    row["resolution"] = "open"  # the tool reads the marks, and nothing is marked
        for index in (built.children, built.attached):
            for key, values in index.items():
                index[key] = sorted(dict.fromkeys(values), key=built.order.__getitem__)
        # An away element has no review of its own, so what it challenges is a parent of the element it repeats,
        # and for evidence what it supports is too. Kept apart from `parents`, which is what each node itself is under.
        for away in built.nodes:
            original, seen = built.nodes[away].get("cites"), {away}
            while original in built.nodes and original not in seen:
                seen.add(original)
                built.copies.setdefault(original, []).append(away)
                carried = (CHALLENGE, REL_FROM, REL_TO) + ((SUPPORT,) if built.base_role(original) == "evidence" else ())
                built.copied.setdefault(original, []).extend(p for p in built.parents.get(away, []) if p[1] in carried)
                original = built.nodes[original].get("cites")
        return built

    def _add_challenge(self, target: str, by: str, relationship: dict[str, str] | None, resolution: str | None) -> None:
        """One row per challenging element and target, however often the source records it."""
        rows = self.challenged.setdefault(target, [])
        row = next((row for row in rows if row["id"] == by and row["relationship"] == relationship), None)
        if row is None:
            row = {"id": by, "relationship": relationship, "recorded": set()}
            rows.append(row)
        if resolution:
            row["recorded"].add(resolution)
        # A record without a resolution adds nothing. Records that disagree leave it unknown.
        row["resolution"] = next(iter(row["recorded"])) if len(row["recorded"]) == 1 else None

    def challenges_to(self, node_id: str) -> list[dict[str, Any]]:
        """CHALLENGES rows: to the element, then those recorded on away elements that repeat it."""
        rows = list(self.challenged.get(node_id, []))
        for away in self.copies.get(node_id, []):
            rows += [{**row, "recorded_on": away} for row in self.challenged.get(away, [])]
        return sorted(rows, key=lambda row: self.order[row["id"]])  # stable: keeps the order above for each challenger

    def disputed(self, node_id: str, end: str) -> list[dict[str, str]]:
        """The relationships with this end that the node challenges, itself or through an away element repeating it."""
        ends = {tuple(row["relationship"].items()): row["relationship"] for row in self.made_by(node_id, end) if row["relationship"]}
        found = []
        for relationship in sorted(ends.values(), key=lambda each: (self.order[each["from_id"]], self.order[each["to_id"]])):
            resolution = self.agreed(row for row in self.made_by(node_id, end) if row["relationship"] == relationship)
            found.append({**relationship, **({"resolution": resolution} if resolution else {})})
        return found

    def standing(self, node_id: str, target: str) -> str | None:
        """Where the node's challenge to the target itself stands."""
        return self.agreed(row for row in self.made_by(node_id, target) if not row["relationship"])

    def made_by(self, node_id: str, target: str) -> list[dict[str, Any]]:
        """The challenges to the target that the node makes, itself or through an away element repeating it."""
        makers = {node_id, *self.copies.get(node_id, [])}
        return [row for row in self.challenged.get(target, []) if row["id"] in makers]

    @staticmethod
    def agreed(rows: Iterable[dict[str, Any]]) -> str | None:
        """The one standing these challenges share, or None when they stand differently or one is unknown."""
        standings = {row["resolution"] for row in rows}
        return standings.pop() if len(standings) == 1 else None

    def role(self, node_id: str) -> str | None:
        node = self.nodes[node_id]
        if node.get("cites"):
            return None  # an away element stands for one in another module
        return self.roles.get(node["type"])

    def text(self, node_id: str) -> str:
        return self.nodes[node_id].get("text", "")

    def marked(self, guideline: str, kind: str, text: str) -> bool:
        key = (guideline, kind)
        return matches_any(self.markers[key], text) or matches_localized(self.localized.get(key, []), text)

    # Pre-checks ---------------------------------------------------------

    def explicit_strategy(self, node_id: str) -> bool:
        """At least one supporting child claim, with no strategy between."""
        return self.role(node_id) == "claim" and any(
            self.role(child) == "claim" for child in self.children.get(node_id, [])
        )

    def base_role(self, node_id: str) -> str | None:
        """The role of the element's type, away or not; None for types without a review role."""
        return self.roles.get(self.nodes[node_id]["type"])

    def module_entries(self, module: str) -> list[str] | None:
        """Where support continues in a module: the claims its interface publishes, or else its top claims."""
        if module in self.interfaces:
            return list(self.interfaces[module])
        members = [n for n in self.nodes if self.nodes[n].get("module") == module]
        if not members:
            return None  # a module the tool does not have
        supported = {child for n in members for child in self.children.get(n, []) if self.nodes[child].get("module") == module}
        return [n for n in members if self.base_role(n) == "claim" and n not in supported]

    def onward(self, node_id: str) -> list[str] | None:
        """Where support goes on in another module, or None when the tool cannot follow it.

        An away claim leads to the claim it repeats; a module or contract
        reference to the module's entry claims. Away evidence is evidence
        reached, and leads nowhere further.
        """
        node = self.nodes[node_id]
        if self.base_role(node_id) == "evidence":
            return []
        if node.get("cites"):
            return [node["cites"]] if node["cites"] in self.nodes else None
        if node.get("cites_module"):
            return self.module_entries(node["cites_module"])
        return []

    def below(self, node_id: str) -> list[str]:
        """The next elements down: supporting children, then where a citation leads."""
        return list(self.children.get(node_id, [])) + (self.onward(node_id) or [])

    def _trace_sets(self) -> tuple[set[str], set[str]]:
        """In one walk up each: the elements that reach evidence, and those that reach a citation not followed."""
        if not hasattr(self, "_traced"):
            up: dict[str, list[str]] = {}
            for node_id in self.nodes:
                for each in self.below(node_id):
                    up.setdefault(each, []).append(node_id)

            def upward(starts: list[str]) -> set[str]:
                reached, stack = set(starts), list(starts)
                while stack:
                    for parent in up.get(stack.pop(), []):
                        if parent not in reached:
                            reached.add(parent)
                            stack.append(parent)
                return reached

            evidence = [n for n in self.nodes if self.base_role(n) == "evidence"]
            unresolved = [n for n in self.nodes if self.onward(n) is None]
            self._traced = (upward(evidence), upward(unresolved))
        return self._traced

    def evidence_trace(self, node_id: str) -> bool:
        """No descendant is an evidence element, and the claim is not marked undeveloped."""
        if self.role(node_id) != "claim" or self.nodes[node_id].get("undeveloped"):
            return False
        reaches_evidence, reaches_unresolved = self._trace_sets()
        # A trace that needs a module the tool does not have is not completed, so not a candidate.
        return node_id not in reaches_evidence and node_id not in reaches_unresolved

    def _item(self, node_id: str) -> dict[str, Any] | None:
        """The evidence item's optional fields, empty when the element cites nothing; None for any other element."""
        if self.role(node_id) != "evidence":
            return None
        return self.nodes[node_id].get("evidence_item") or {}

    def citation_precision(self, node_id: str) -> bool:
        """Every evidence element names an artifact; neither its text nor cited_section locates the support within it."""
        item = self._item(node_id)
        if item is None:
            return False
        if _populated(item.get("cited_section")) or self.marked("EV.4", "citation_precision_marker", self.text(node_id)):
            return False
        if any(locates_portion(token) for token in tokens(self.text(node_id))):
            return False
        location = item.get("location")
        return not (_populated(location) and locates_portion(str(location).strip(), need_separator=False))

    def restated(self, node_id: str) -> bool:
        """At least signal_count of: identifiers, a file path, numbers (EV.10's thresholds)."""
        if self.role(node_id) != "evidence":
            return False
        # Classify whole tokens so a shorter path cannot expose a longer one's fragment.
        words = tokens(self.text(node_id))
        outside = [word for word in words if file_extension(word) is None]
        has_path = len(outside) < len(words)
        rest = " ".join(outside)
        identifiers = set(_IDENTIFIER.findall(rest))
        rest = _IDENTIFIER.sub(" ", rest)
        numbers = _NUMBER.findall(rest)
        limit = lambda name: self.thresholds[("EV.10", name)]  # noqa: E731
        signals = [
            len(identifiers) >= limit("requirement_identifier_count"),
            has_path,
            len(numbers) >= limit("number_count"),
        ]
        return sum(signals) >= limit("signal_count")

    def control_attributes(self, node_id: str) -> list[str] | None:
        """None of the five carried or stated, citing nothing included: the fields missing, or None when it does not fire."""
        item = self._item(node_id)
        if item is None:
            return None
        if any(_populated(item.get(name)) for name in CONTROL_FIELDS):
            return None
        if self.marked("EV.7", "control_attribute_marker", self.text(node_id)):
            return None
        return list(CONTROL_FIELDS)

    def state_fixed(self, node_id: str) -> bool:
        """A mutable-source marker in the reference, no fixing marker, and no version or date in the item."""
        item = self._item(node_id)
        if item is None:
            return False
        reference = " ".join([self.text(node_id), str(item.get("location", ""))])
        mutable = self.marked("EV.8", "mutable_source_marker", reference)
        fixed = self.marked("EV.8", "fixing_marker", reference)
        return mutable and not fixed and not _populated(item.get("version")) and not _populated(item.get("date"))

    def prechecks(self) -> list[dict[str, Any]]:
        """The candidates. Results the contract cannot decide are left out and listed in self.gaps."""
        self.gaps: list[dict[str, str]] = []
        found: list[dict[str, Any]] = []
        for node_id in self.nodes:
            role = self.role(node_id)
            if role in ("claim", "challenge") and requirement_phrasing(
                self.markers[("CL.1", "requirement_phrasing")], self.localized.get(("CL.1", "requirement_phrasing"), []), self.text(node_id)
            ):
                found.append({"check": f"check-{role}-requirement-phrasing", "element": node_id})
            if self.explicit_strategy(node_id):
                found.append({"check": "check-explicit-strategy", "element": node_id})
            try:
                if self.evidence_trace(node_id):
                    found.append({"check": "check-evidence-trace", "element": node_id})
            except Gap as gap:
                self.gaps.append({"issue": gap.issue, "check": "check-evidence-trace", "element": node_id})
            if self.citation_precision(node_id):
                found.append({"check": "check-evidence-citation-precision", "element": node_id})
            missing = self.control_attributes(node_id)
            if missing is not None:
                found.append({"check": "check-evidence-control-attributes", "element": node_id, "missing": missing})
            if self.state_fixed(node_id):
                found.append({"check": "check-evidence-state-fixed", "element": node_id})
            if self.restated(node_id):
                found.append({"check": "check-evidence-restated", "element": node_id})
        return found

    # Structural packages ------------------------------------------------

    def attachments(self, node_id: str) -> list[tuple[str, str]]:
        """What the node is attached to, itself or through the away elements PARENT counts for it."""
        return self.parents.get(node_id, []) + self.copied.get(node_id, [])

    def parent_ids(self, node_id: str) -> list[str]:
        """PARENT's parent_elements: each element the node is attached to, once, in argument order."""
        return sorted(dict.fromkeys(parent for parent, _ in self.attachments(node_id)), key=self.order.__getitem__)

    def points_naming(self, node_id: str) -> list[dict[str, str]]:
        """CONFIDENCE_OF: the assurance claim points naming the node as their confidence argument, in argument order."""
        named = [acp for acp in self.acps if acp["argument"] == node_id]
        return sorted(named, key=lambda acp: (self.order[acp.get("from", acp["to"])], self.order[acp["to"]]))

    def upward(self, node_id: str) -> list[str]:
        """Parents, and at the top of a confidence argument the elements standing in for them, after any it challenges."""
        attached = self.attachments(node_id)
        parents = sorted({parent for parent, link in attached if link != REL_TO}, key=self.order.__getitem__)
        if any(link in (SUPPORT, CONTEXT) for _, link in attached):
            return parents
        return list(dict.fromkeys(parents + [acp.get("from", acp["to"]) for acp in self.points_naming(node_id)]))

    def inherited(self, node_id: str) -> dict[str, list[dict[str, Any]]]:
        """INHERITED_CONTEXT with each item's distance and the parents it comes through."""
        parents = [parent for parent in self.upward(node_id) if parent != node_id]  # exclude self-loops
        distance: dict[str, int] = {}
        through: dict[str, set[str]] = {}
        for parent in parents:
            seen, frontier, level = {node_id, parent}, [parent], 1
            while frontier:  # breadth first, so each ancestor is met at its fewest links
                following = []
                for at in frontier:
                    distance[at] = min(distance.get(at, level), level)
                    through.setdefault(at, set()).add(parent)
                    for up in self.upward(at):
                        if up not in seen:
                            seen.add(up)
                            following.append(up)
                frontier, level = following, level + 1
        items: dict[str, dict[str, dict[str, Any]]] = {"ancestor_context": {}, "ancestor_assumptions": {}}
        for ancestor in distance:
            contexts, assumptions, _ = self._context_of(ancestor)
            for field_name, found in (("ancestor_context", contexts), ("ancestor_assumptions", assumptions)):
                for each in found:
                    if each == node_id:
                        continue
                    item = items[field_name].setdefault(each, {"id": each, "distance": distance[ancestor], "through": set()})
                    item["distance"] = min(item["distance"], distance[ancestor])
                    item["through"] |= through[ancestor]
        return {
            field_name: [
                {"id": item["id"], "distance": item["distance"], "through": [p for p in parents if p in item["through"]]}
                for item in sorted(found.values(), key=lambda item: (item["distance"], self.order[item["id"]]))
            ]
            for field_name, found in items.items()
        }

    def _context_of(self, node_id: str) -> tuple[list[str], list[str], list[str]]:
        contexts, assumptions, justifications = [], [], []
        for target in self.attached.get(node_id, []):
            role = self.role(target)
            if role == "assumption":
                assumptions.append(target)
            elif role == "justification":
                justifications.append(target)
            else:
                contexts.append(target)
        return contexts, assumptions, justifications

    def siblings(self, node_id: str) -> list[tuple[str, str]]:
        if self.base_role(node_id) != "claim":
            return []
        strategies = {p for p, link in self.parents.get(node_id, [])
                      if link == SUPPORT and self.base_role(p) == "strategy"}
        return [(p, child) for p in sorted(strategies, key=self.order.__getitem__)
                for child in self.children[p] if child != node_id and self.base_role(child) == "claim"]

    def package(self, node_id: str, package: str) -> dict[str, list[str]]:
        """The ids each field of a structural package carries for the selected node."""
        if package.startswith("SELECTED_"):
            return {"element_id": [node_id]}
        if package == "PARENT":
            return {"parent_elements": self.parent_ids(node_id)}
        if package == "CHALLENGES":
            return {"challenges": [row["id"] for row in self.challenges_to(node_id)]}
        if package == "SIBLING_CLAIMS":
            return {"siblings": [child for _, child in self.siblings(node_id)]}
        if package == "CHILDREN":  # supported-by children only: context and challenges are not children
            children = list(self.children.get(node_id, []))
            return {"child_elements": children, "relationship_types": [SUPPORT] * len(children)}
        if package == "DIRECT_CONTEXT":
            contexts, assumptions, justifications = self._context_of(node_id)
            return {"context_elements": contexts, "assumptions": assumptions, "justifications": justifications}
        if package == "INHERITED_CONTEXT":
            return {name: [item["id"] for item in items] for name, items in self.inherited(node_id).items()}
        if package == "STRATEGY":
            if self.role(node_id) in ("claim", "challenge"):
                candidates = [child for child in self.children.get(node_id, []) if self.role(child) == "strategy"]
            else:
                candidates = [parent for parent, link in self.parents.get(node_id, [])
                              if link in (SUPPORT, CONTEXT) and self.role(parent) == "strategy"]
            return {"strategy_elements": sorted(dict.fromkeys(candidates), key=self.order.__getitem__)}
        if package == "SUPPORTED_CLAIMS":
            return self.supported_claims(node_id)[0]
        if package == "EVIDENCE_PATH":
            return self.evidence_path(node_id)[0]
        if package == "EVIDENCE_ITEM":
            return {"element_id": [node_id] if self.role(node_id) == "evidence" else []}
        if package == "CONFIDENCE_OF":
            return {"assurance_claim_points": [acp["to"] for acp in self.points_naming(node_id)]}
        raise KeyError(f"{package} is not a structural package the oracle builds")

    def supported_claims(self, evidence: str) -> tuple[dict[str, list[str]], dict[str, list[str]]]:
        """Trace uses of evidence up to the first element it establishes on each branch, keeping shared links."""
        result = {"supported_claims": [], "intermediates": [], "unresolved_references": []}
        if self.base_role(evidence) != "evidence":
            return result, {}
        target = self.nodes[evidence].get("cites")
        if target and target not in self.nodes:
            result["unresolved_references"].append(evidence)

        depth = {evidence: 0}
        via: dict[str, set[str]] = {}
        queue = deque([evidence])
        while queue:
            child = queue.popleft()
            parents = [n for n, link in self.parents.get(child, [])
                       if link == SUPPORT and self.base_role(n) in ("strategy", *ESTABLISHED_ROLES)]
            for parent in parents + self.away_evidence.get(child, []):
                if parent == evidence:
                    continue
                via.setdefault(parent, set()).add(child)
                if parent not in depth:
                    depth[parent] = depth[child] + 1
                    if self.base_role(parent) not in ESTABLISHED_ROLES:
                        queue.append(parent)

        # Remove dangling strategy branches without enumerating paths through diamonds.
        stack = [n for n in via if self.base_role(n) in ESTABLISHED_ROLES]
        kept = {}
        while stack:
            name = stack.pop()
            if name == evidence or name in kept:
                continue
            kept[name] = sorted(via[name], key=self.order.__getitem__)
            stack.extend(kept[name])
        for name in sorted(kept, key=lambda n: (depth[n], self.order[n])):
            field_name = "supported_claims" if self.base_role(name) in ESTABLISHED_ROLES else "intermediates"
            result[field_name].append(name)
        return result, kept

    def evidence_path(self, node_id: str) -> tuple[dict[str, list[str]], dict[str, list[str]]]:
        """Trace the selection itself and, for justifications, each qualified starting point."""
        justification = self.base_role(node_id) == "justification"
        roots = {node_id}
        if justification:
            roots.update(n for n, link in self.parents.get(node_id, []) if link == CONTEXT)
            roots.update(point.get("from", point["to"]) for point in self.points_naming(node_id))
        reaches_evidence, reaches_unresolved = self._trace_sets()
        depth: dict[str, int] = {}
        undeveloped: dict[str, int] = {}
        origins: dict[str, list[str]] = {}
        for root in sorted(roots, key=self.order.__getitem__):
            for name, distance in self._depths_below(root).items():
                marked = (name not in roots and self.nodes[name].get("undeveloped")
                          and self.base_role(name) in ("claim", "strategy"))
                if marked:
                    undeveloped[name] = min(distance, undeveloped.get(name, distance))
                if name == root and not (justification and (
                    self.base_role(root) == "evidence" or self.onward(root) is None
                )):
                    continue
                if name in reaches_evidence or name in reaches_unresolved:
                    depth[name] = min(distance, depth.get(name, distance))
                if justification and (marked or name in depth) and root not in origins.setdefault(name, []):
                    origins[name].append(root)
        nearest = sorted(depth, key=lambda n: (depth[n], self.order[n]))
        return {
            "path_elements": [n for n in nearest if self.base_role(n) != "evidence"],
            "evidence_items": [n for n in nearest if self.base_role(n) == "evidence"],
            "undeveloped_elements": sorted(undeveloped, key=lambda n: (undeveloped[n], self.order[n])),
        }, origins

    def _depths_below(self, node_id: str) -> dict[str, int]:
        """Each element below, across modules, at its fewest links down (breadth first)."""
        depth, frontier, level = {node_id: 0}, [node_id], 0
        while frontier:
            level += 1
            following = []
            for at in frontier:
                for each in self.below(at):
                    if each not in depth:
                        depth[each] = level
                        following.append(each)
            frontier = following
        return depth

    def sent(self, node_id: str, package: str) -> tuple[dict[str, list[str]], dict[str, int]]:
        """What a tool sends: each limited field cut to its max_items, and how many items each cut left out."""
        if package == "SUPPORTED_CLAIMS":
            sent, omitted, _, _ = self._sent_support(node_id)
            return sent, omitted
        return self._cut(package, self.package(node_id, package))

    def _sent_support(self, evidence: str):
        """Cut the route lists first, then count other evidence only for targets actually sent."""
        built, links = self.supported_claims(evidence)
        sent, omitted = self._cut("SUPPORTED_CLAIMS", built)
        limit = self.limits["support_node"]["other_evidence_ids"]
        inventories = {}
        total = 0
        for target in sent["supported_claims"]:
            if self.nodes[target].get("direct_evidence_unknown"):
                continue
            # Use uncut via links, including local away references to the selected evidence.
            route = set(links[target])
            others = [child for child in self.children.get(target, [])
                      if child not in route and self.base_role(child) == "evidence"]
            inventories[target] = {"other_evidence_ids": others[:limit]}
            if len(others) > limit:
                inventories[target]["other_evidence_omitted"] = len(others) - limit
                total += len(others) - limit
        if total:
            omitted["other_evidence_ids"] = total
        return sent, omitted, links, inventories

    def _cut(self, package: str, built: dict[str, list[str]]) -> tuple[dict[str, list[str]], dict[str, int]]:
        limits = self.limits.get(package, {})
        omitted = {name: len(ids) - limits[name] for name, ids in built.items() if name in limits and len(ids) > limits[name]}
        return {name: ids[: limits[name]] if name in limits else ids for name, ids in built.items()}, omitted

    def element(self, node_id: str) -> dict[str, Any]:
        node = self.nodes[node_id]
        item = {"element_id": node_id, "element_type": node["type"], "text": node.get("text", "")}
        if "source_type" in node:
            item["source_type"] = node["source_type"]
        if "name" in node:
            item["name"] = node["name"]
        return item

    def _with_location(self, node_id: str) -> dict[str, Any]:
        node = self.nodes[node_id]
        item = self.element(node_id)
        if node.get("module"):
            item["module"] = node["module"]
        if node.get("cites") or node.get("cites_module"):
            item["cites"] = node.get("cites") or node["cites_module"]
            if self.onward(node_id) is None:
                item["citation_unavailable"] = True
        return item

    def payload(self, node_id: str, package: str) -> dict[str, Any]:
        """A structural package's content as a tool sends it, typed as the catalogue's field_types say.

        Built from what sent() keeps, so it is cut at the same limits.
        """
        if package in ("EVIDENCE_PATH", "SUPPORTED_CLAIMS"):
            if package == "SUPPORTED_CLAIMS":
                sent, _, links, inventories = self._sent_support(node_id)
                key = "via"
            else:
                built, links = self.evidence_path(node_id)
                key = "support_origins"
                sent, _ = self._cut(package, built)
            payload = {}
            for name, ids in sent.items():
                items = []
                for each in ids:
                    item = self._with_location(each)
                    if each in links:
                        item[key] = links[each]
                    if name == "supported_claims":
                        item.update(inventories.get(each, {}))
                    if name == "unresolved_references":
                        item["citation_unavailable"] = True
                    items.append(item)
                payload[name] = items
            return payload
        if package == "SIBLING_CLAIMS":
            rows = self.siblings(node_id)[:self.limits[package]["siblings"]]
            return {"siblings": [{"strategy_id": p, "element_id": c, "text": self.text(c)} for p, c in rows]}
        if package == "CHALLENGES":
            rows = self.challenges_to(node_id)[:self.limits[package]["challenges"]]
            return {"challenges": [
                {**self.element(row["id"]), **{name: row[name] for name in ("relationship", "recorded_on", "resolution") if row.get(name)}}
                for row in rows
            ]}
        sent, _ = self.sent(node_id, package)
        node = self.nodes[node_id]
        if package.startswith("SELECTED_"):
            selected = self.element(node_id)
            if "undeveloped" in node:
                selected["undeveloped"] = bool(node["undeveloped"])
            return selected
        if package == "PARENT":
            strongest = (CHALLENGE, SUPPORT, CONTEXT, REL_FROM, REL_TO)
            kinds = dict(sorted(self.attachments(node_id), key=lambda pair: strongest.index(pair[1]), reverse=True))
            parents = []
            for parent in sent["parent_elements"]:
                item = self.element(parent)
                kind = kinds[parent]
                item["relationship_type"] = "challenged_relationship_end" if kind in (REL_FROM, REL_TO) else kind
                disputed = self.disputed(node_id, parent)
                if self.standing(node_id, parent):
                    item["resolution"] = self.standing(node_id, parent)
                if disputed:
                    item["challenged_relationships"] = disputed
                if self.nodes[parent].get("module"):
                    item["module"] = self.nodes[parent]["module"]
                parents.append(item)
            return {"parent_elements": parents}
        if package == "CHILDREN":
            children = []
            for child in sent["child_elements"]:
                item = self.element(child)
                if self.nodes[child].get("cites") or self.nodes[child].get("cites_module"):
                    item["cites"] = self.nodes[child].get("cites") or self.nodes[child]["cites_module"]
                children.append(item)
            return {"child_elements": children, "relationship_types": sent["relationship_types"]}
        if package == "DIRECT_CONTEXT":
            return {name: [self.element(each) for each in ids] for name, ids in sent.items()}
        if package == "INHERITED_CONTEXT":
            details = {name: {item["id"]: item for item in items} for name, items in self.inherited(node_id).items()}
            return {
                name: [
                    {**self.element(each), "distance": details[name][each]["distance"], "through": details[name][each]["through"]}
                    for each in ids
                ]
                for name, ids in sent.items()
            }
        if package == "STRATEGY":
            return {
                "strategy_elements": [
                    {**self.element(each), "strategy_context": [self.element(c) for c in self.attached.get(each, [])]}
                    for each in sent["strategy_elements"]
                ]
            }
        if package == "CONFIDENCE_OF":
            points = []
            for acp in self.points_naming(node_id)[: len(sent["assurance_claim_points"])]:
                item: dict[str, Any] = {"to": self.element(acp["to"])}
                if "from" in acp:
                    item["from"] = self.element(acp["from"])
                    item["relationship_type"] = acp["relationship_type"]
                points.append(item)
            return {"assurance_claim_points": points}
        if package == "EVIDENCE_ITEM":
            if not sent["element_id"]:
                return {}
            fields = {key: str(value) for key, value in node.get("evidence_item", {}).items()}
            element = {key: value for key, value in self.element(node_id).items() if key != "name"}  # SELECTED_EVIDENCE has it
            return {**element, **fields}
        raise KeyError(f"{package} is not a structural package the oracle builds")

    def state(self, node_id: str, package: str) -> str:
        """partial when a field was cut, else available when any field is populated, else empty."""
        built, omitted = self.sent(node_id, package)
        return "partial" if omitted else "available" if any(built.values()) else "empty"
