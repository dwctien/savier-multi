"""Apply a human review file to draft v3 contracts.

The draft (built by scripts/build_contracts_v3.py) is never edited by hand. The reviewer works in the HTML page
from scripts/review_contracts_html.py, which exports data/multi/contracts_v3_dev15_review.json:

{"version": 1, "reviewer": "<name>", "exported_at": "...",
 "prompts": {"C001": {"status": "verified" | "llm_draft",
                      "note": "free text",
                      "review_level": "full" | "marked_items",      # optional; see contracts.REVIEW_LEVELS
                      "changes_vi": ["auto-generated change log"],
                      "presence": {"e1": "new presence sentence"},
                      "edits": {"<item id>": {"statement": "...", "importance": 2, "scoring": "conditional", "deleted": true}},
                      "added": [{"type": "cue", "eid": "e1", "id": "...", "statement": "...", "importance": 2, "scoring": "required"},
                                {"type": "confusable", "eid": "e1", "id": "...", "statement": "...", "name_en": "...", "culture": "..."},
                                {"type": "relation", "id": "...", "statement": "...", "group": "binding", "depends_on": ["e1"], "importance": 2},
                                {"type": "leak", "id": "...", "statement": "...", "depends_on": ["e1", "e2"]},
                                {"type": "scene", "id": "...", "statement": "...", "importance": 1}]}}}

Keeping draft and review apart leaves an audit trail of every human change.
"""
from __future__ import annotations

import copy

EDITABLE = {"cue": {"statement", "importance", "scoring", "source_unverified"}, "confusable": {"statement"},
            "relation": {"statement", "importance"}, "leak": {"statement"}, "scene": {"statement", "importance"}}


def _index(c: dict) -> dict[str, tuple[str, list, dict]]:
    idx = {}
    for e in c["entities"]:
        for r in e["required"]:
            idx[r["id"]] = ("cue", e["required"], r)
        for x in e.get("confusables", []):
            idx[x["id"]] = ("confusable", e["confusables"], x)
    for key, typ in (("relations", "relation"), ("leaks", "leak"), ("scene", "scene")):
        for x in c.get(key, []):
            idx[x["id"]] = (typ, c[key], x)
    return idx


def apply_review(contracts: dict[str, dict], review: dict) -> dict[str, dict]:
    """Return a new contracts dict with the review applied. Unknown prompt / item / entity ids raise ValueError."""
    out = copy.deepcopy(contracts)
    reviewer = review.get("reviewer") or None
    for pid, r in review.get("prompts", {}).items():
        if pid not in out:
            raise ValueError(f"review names unknown prompt {pid}")
        c = out[pid]
        ents = {e["eid"]: e for e in c["entities"]}
        idx = _index(c)
        for eid, text in r.get("presence", {}).items():
            if eid not in ents:
                raise ValueError(f"{pid}: presence for unknown entity {eid}")
            ents[eid]["presence"] = text
        for iid, ch in r.get("edits", {}).items():
            if iid not in idx:
                raise ValueError(f"{pid}: edit for unknown item {iid}")
            typ, lst, item = idx[iid]
            if ch.get("deleted"):
                lst.remove(item)
                continue
            for k, v in ch.items():
                if k not in EDITABLE[typ]:
                    raise ValueError(f"{pid}.{iid}: field '{k}' is not editable for {typ}")
                item[k] = v
            item["reviewed_edit"] = True
        for a in r.get("added", []):
            typ = a["type"]
            base = {"id": a["id"], "statement": a["statement"], "added_by_reviewer": True}
            if typ in ("cue", "confusable"):
                if a.get("eid") not in ents:
                    raise ValueError(f"{pid}: added {typ} for unknown entity {a.get('eid')}")
                e = ents[a["eid"]]
                if typ == "cue":
                    e["required"].append({**base, "importance": int(a["importance"]), "scoring": a["scoring"],
                                          "source": a.get("source") or f"reviewer:{reviewer or 'unknown'}",
                                          # a cue without a cited source is unverified unless the reviewer says otherwise
                                          "source_unverified": bool(a.get("source_unverified", not a.get("source")))})
                else:
                    e.setdefault("confusables", []).append({**base, "name_en": a.get("name_en", ""), "culture": a.get("culture", ""),
                                                            "source": a.get("source") or f"reviewer:{reviewer or 'unknown'}"})
            elif typ == "relation":
                c["relations"].append({**base, "group": a["group"], "depends_on": list(a.get("depends_on", [])),
                                       "importance": int(a["importance"])})
            elif typ == "leak":
                c.setdefault("leaks", []).append({**base, "depends_on": list(a.get("depends_on", []))})
            elif typ == "scene":
                c.setdefault("scene", []).append({**base, "importance": int(a.get("importance", 1))})
            else:
                raise ValueError(f"{pid}: unknown added type {typ}")
        v = c["verification"]
        v["status"] = r.get("status", v["status"])
        v["reviewed_by"] = reviewer if v["status"] == "verified" else v.get("reviewed_by")
        v["changes_vi"] = list(r.get("changes_vi", []))
        if "review_level" in r:
            v["review_level"] = r["review_level"]
        if r.get("note"):
            v["review_note"] = r["note"]
    return out


# ---- drafts that change while the review is going on (test35 page) -------------------------------------------------
def signature(c: dict) -> dict[str, list]:
    """What the reviewer saw of one contract: item id -> [kind, statement, *other scored or cited fields]. Drafting notes are left out."""
    sig = {"prompt": ["prompt", c["prompt_text_vi"], c["prompt_text_en"]]}
    for e in c["entities"]:
        sig[f"{e['eid']}.presence"] = ["presence", e["presence"], e["evaluable"]]
    for iid, (typ, _, x) in _index(c).items():
        sig[iid] = [typ, x["statement"], x.get("importance"), x.get("scoring") or x.get("group"), x.get("source", ""), bool(x.get("source_unverified"))]
    return sig


def changed_items(seen: dict[str, list], now: dict[str, list]) -> dict[str, str]:
    """item id -> added | removed | changed, between what was reviewed and the current draft."""
    out = {i: "added" if i not in seen else "changed" for i in now if seen.get(i) != now[i]}
    return {**out, **{i: "removed" for i in seen if i not in now}}


def reconcile(contracts: dict[str, dict], review: dict, base: dict[str, dict]) -> tuple[dict, dict[str, dict]]:
    """Fit a review to drafts that may have changed since. Returns (review for apply_review, report per prompt).

    `seen` in the review is the signature the reviewer worked on; reviews from the first version of the page have none and
    fall back to `base`. Edits of items the draft no longer has are dropped and reported. A prompt ticked "verified" whose
    content changed afterwards goes back to llm_draft until the reviewer confirms the change on the page.
    """
    review, report = copy.deepcopy(review), {}
    for pid, r in review.get("prompts", {}).items():
        if pid not in contracts:
            raise ValueError(f"review names unknown prompt {pid}")
        now, seen = signature(contracts[pid]), r.get("seen") or base.get(pid)
        touched = r.get("status") == "verified" or any(r.get(k) for k in ("edits", "added", "presence", "note"))
        if not touched:
            continue
        if seen is None:
            raise ValueError(f"{pid}: reviewed, but the review does not say which draft it was made on")
        changed = changed_items(seen, now)
        dropped = [i for i in r.get("edits", {}) if i not in now and i in seen]
        r["edits"] = {i: e for i, e in r.get("edits", {}).items() if i not in dropped}
        was = r.get("status", "llm_draft")
        if changed and was == "verified":
            r["status"] = "llm_draft"
        if changed or dropped:
            report[pid] = {"status_on_page": was, "changed": changed, "dropped_edits": dropped}
    return review, report
