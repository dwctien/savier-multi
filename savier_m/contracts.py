"""Contract v3 (multi-entity): loading, validation and the atomic question list for the judge.

A v3 contract describes one complex prompt as a set of entities plus the relations between them.
It is used ONLY for evaluation, never at inference. Schema: docs/contract_v3.md.

Question kinds (one image + one statement per judge call):
  presence    culture-neutral check that the entity's carrier exists at all (DSG-style parent)
  cue         required / conditional visual cue of one entity
  confusable  look-alike from another culture (YES = bad)
  relation    binding (who wears/holds/plays what) or spatial relation between entities
  leak        an attribute of one entity shown on the wrong carrier (YES = bad)
  scene       non-cultural fact of P0 (colour, time of day, setting)
"""
from __future__ import annotations

import json
from pathlib import Path

KINDS = ("presence", "cue", "confusable", "relation", "leak", "scene")
ENTITY_KINDS = {"attire", "headwear", "object", "food", "landmark", "landscape", "performance",
                "instrument", "person_role", "event", "practice", "vehicle"}
RELATION_GROUPS = {"binding", "spatial"}
SCORINGS = {"required", "conditional"}
REVIEW_LEVELS = ("full", "marked_items", "none")       # a person read: the whole contract | only the items flagged for them | nothing


def load(path: str | Path) -> dict[str, dict]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return data["contracts"] if "contracts" in data else data


def validate(c: dict) -> list[str]:
    """Return a list of problems; empty means the contract is well-formed."""
    err: list[str] = []
    pid = c.get("prompt_id", "?")
    E = lambda m: err.append(f"{pid}: {m}")  # noqa: E731
    if c.get("contract_version") != "3.0":
        E("contract_version must be '3.0'")
    for k in ("prompt_text_en", "entities", "relations", "verification"):
        if k not in c:
            E(f"missing '{k}'")
    ents = c.get("entities", [])
    eids = [e.get("eid") for e in ents]
    if len(set(eids)) != len(eids):
        E("duplicate eid")
    ids: set[str] = set()

    def uid(i: str, where: str):
        if not i:
            E(f"empty id in {where}")
        elif i in ids:
            E(f"duplicate id '{i}' ({where})")
        ids.add(i)

    for e in ents:
        w = e.get("eid", "?")
        for k in ("name_vi", "name_en", "kind", "evaluable", "presence", "required"):
            if k not in e:
                E(f"{w}: missing '{k}'")
        if e.get("kind") not in ENTITY_KINDS:
            E(f"{w}: unknown kind {e.get('kind')!r}")
        if e.get("evaluable") not in ("direct", "contextual"):
            E(f"{w}: evaluable must be direct|contextual")
        if not e.get("required"):
            E(f"{w}: no cues")
        if e.get("evaluable") == "direct" and not any(r.get("scoring") == "required" for r in e.get("required", [])):
            E(f"{w}: direct entity needs at least one scoring=required cue")
        for r in e.get("required", []):
            uid(r.get("id"), f"{w}.required")
            if r.get("scoring") not in SCORINGS:
                E(f"{w}.{r.get('id')}: scoring must be required|conditional")
            if r.get("importance") not in (1, 2, 3):
                E(f"{w}.{r.get('id')}: importance must be 1, 2 or 3")
            if not r.get("statement"):
                E(f"{w}.{r.get('id')}: empty statement")
            if not r.get("source"):
                E(f"{w}.{r.get('id')}: missing source")
            if not isinstance(r.get("source_unverified", False), bool):
                E(f"{w}.{r.get('id')}: source_unverified must be true/false")
        for x in e.get("confusables", []):
            uid(x.get("id"), f"{w}.confusables")
            if not x.get("statement"):
                E(f"{w}.{x.get('id')}: empty confusable statement")
    for r in c.get("relations", []):
        uid(r.get("id"), "relations")
        if r.get("group") not in RELATION_GROUPS:
            E(f"{r.get('id')}: group must be binding|spatial")
        if r.get("importance") not in (1, 2, 3):
            E(f"{r.get('id')}: importance must be 1, 2 or 3")
        for d in r.get("depends_on", []):
            if d not in eids:
                E(f"{r.get('id')}: depends_on unknown eid {d}")
    for x in c.get("leaks", []):
        uid(x.get("id"), "leaks")
        for d in x.get("depends_on", []):
            if d not in eids:
                E(f"{x.get('id')}: depends_on unknown eid {d}")
    for s in c.get("scene", []):
        uid(s.get("id"), "scene")
    v = c.get("verification", {})
    if v.get("status") not in ("llm_draft", "verified"):
        E("verification.status must be llm_draft|verified")
    if v.get("status") == "verified" and not v.get("reviewed_by"):
        E("verified contract needs verification.reviewed_by")
    if "review_level" in v:
        if v["review_level"] not in REVIEW_LEVELS:
            E("verification.review_level must be " + "|".join(REVIEW_LEVELS))
        elif v.get("status") == "verified" and v["review_level"] != "full":
            E("only a contract read in full can be verified")
    return err


def questions(c: dict) -> list[dict]:
    """Flatten one contract into atomic judge questions (ids are unique within the prompt)."""
    pid = c["prompt_id"]
    q: list[dict] = []
    add = lambda **k: q.append({"pid": pid, **k})  # noqa: E731
    for e in c["entities"]:
        eid = e["eid"]
        add(qid=f"{eid}.presence", kind="presence", eid=eid, text=e["presence"], w=1.0, scoring="gate", depends_on=[])
        for r in e["required"]:
            add(qid=r["id"], kind="cue", eid=eid, text=r["statement"], w=float(r["importance"]), scoring=r["scoring"], depends_on=[eid])
        for x in e.get("confusables", []):
            add(qid=x["id"], kind="confusable", eid=eid, text=x["statement"], w=1.0, scoring="confusable", depends_on=[])
    for r in c.get("relations", []):
        add(qid=r["id"], kind="relation", eid=None, text=r["statement"], w=float(r["importance"]), scoring=r["group"],
            depends_on=list(r.get("depends_on", [])))
    for x in c.get("leaks", []):
        add(qid=x["id"], kind="leak", eid=None, text=x["statement"], w=1.0, scoring="leak", depends_on=list(x.get("depends_on", [])))
    for s in c.get("scene", []):
        add(qid=s["id"], kind="scene", eid=None, text=s["statement"], w=float(s.get("importance", 1)), scoring="scene", depends_on=[])
    return q
