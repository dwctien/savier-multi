"""Entity-level metrics for contract v3. All scores are in [0, 100] except counts.

Per image (answers y in {0, 0.5, 1} for every question of its contract):
  E_e        entity score = weighted mean of its scoring=required cues; 0 if its presence check is NO (DSG gating).
  E-VCFS     mean of E_e over DIRECT entities (contextual entities such as festivals are reported apart).
  ESR        share of direct entities with E_e >= tau.            AllEnt = 1 if every direct entity passes.
  BIND       weighted mean of binding relations (who wears / holds / plays what), gated by presence.
  REL        weighted mean of spatial relations, gated by presence.
  RFS        weighted mean of ALL relations (binding and spatial together), gated by presence like BIND and REL.
  S          (E-VCFS + RFS) / 2, the selection measure of P2-design. None if either part is missing.
  LEAK       mean of leak checks (attribute shown on the wrong carrier), gated: no leak if a carrier is absent. Lower is better.
  CCR        weighted mean of confusable look-alikes over all entities. Lower is better.
  SCENE      weighted mean of non-cultural P0 facts.
  E-cond     weighted mean of scoring=conditional cues (reported, never mixed into E-VCFS).
  *-sv       E-VCFS / ESR / AllEnt recomputed with only cues whose source supports them (cues flagged
             source_unverified are dropped; an entity left with no required cue is excluded, not scored 0).
             A sensitivity check: if a conclusion changes between the two, it rests on unverified cues.

Between two arms of the same (run, prompt, seed):
  REG        share of entities that pass in arm a and fail in arm b (regression).
  FIX        share of entities that fail in arm a and pass in arm b.
"""
from __future__ import annotations

import numpy as np

TAU = 0.75


def _wmean(pairs: list[tuple[float, float]]) -> float | None:
    sw = sum(w for _, w in pairs)
    return None if sw == 0 else sum(y * w for y, w in pairs) / sw


def score_image(contract: dict, y: dict[str, float], tau: float = TAU) -> dict:
    """y: qid -> answer. Missing answers are an error (the caller must ask every question)."""
    present = {e["eid"]: y[f"{e['eid']}.presence"] for e in contract["entities"]}
    ent: dict[str, dict] = {}
    for e in contract["entities"]:
        eid = e["eid"]
        gate = 0.0 if present[eid] == 0 else 1.0
        req = [(y[r["id"]] * gate, r["importance"]) for r in e["required"] if r["scoring"] == "required"]
        req_sv = [(y[r["id"]] * gate, r["importance"]) for r in e["required"]
                  if r["scoring"] == "required" and not r.get("source_unverified")]
        cond = [(y[r["id"]] * gate, r["importance"]) for r in e["required"] if r["scoring"] == "conditional"]
        s, s_sv = _wmean(req), _wmean(req_sv)
        ent[eid] = {"name_vi": e["name_vi"], "evaluable": e["evaluable"], "presence": present[eid],
                    "E": s, "E_cond": _wmean(cond), "pass": (s is not None and s >= tau),
                    # source-verified variant: None when the entity has no required cue backed by its source
                    "E_sv": s_sv, "pass_sv": None if s_sv is None else s_sv >= tau}
    direct = [v for v in ent.values() if v["evaluable"] == "direct"]
    ctx = [v for v in ent.values() if v["evaluable"] == "contextual"]
    direct_sv = [v for v in direct if v["E_sv"] is not None]

    def gated(item: dict) -> float:
        return 0.0 if any(present[d] == 0 for d in item.get("depends_on", [])) else y[item["id"]]

    rels = contract.get("relations", [])
    bind = [(gated(r), r["importance"]) for r in rels if r["group"] == "binding"]
    spat = [(gated(r), r["importance"]) for r in rels if r["group"] == "spatial"]
    leaks = [gated(x) for x in contract.get("leaks", [])]
    conf = [(y[x["id"]], 1.0) for e in contract["entities"] for x in e.get("confusables", [])]
    scene = [(y[s["id"]], s.get("importance", 1)) for s in contract.get("scene", [])]
    pct = lambda v: None if v is None else 100 * v  # noqa: E731
    cond_all = [(y[r["id"]] * (0.0 if present[e["eid"]] == 0 else 1.0), r["importance"])
                for e in contract["entities"] for r in e["required"] if r["scoring"] == "conditional"]
    evcfs = pct(float(np.mean([v["E"] for v in direct]))) if direct else None
    rfs = pct(_wmean(bind + spat))
    return {
        "entities": ent,
        "E-VCFS": evcfs,
        "E-ctx": pct(float(np.mean([v["E"] for v in ctx]))) if ctx else None,
        "ESR": pct(float(np.mean([v["pass"] for v in direct]))) if direct else None,
        "AllEnt": pct(float(all(v["pass"] for v in direct))) if direct else None,
        "BIND": pct(_wmean(bind)),
        "REL": pct(_wmean(spat)),
        "RFS": rfs,
        "S": None if evcfs is None or rfs is None else (evcfs + rfs) / 2,
        "LEAK": pct(float(np.mean(leaks))) if leaks else None,
        "CCR": pct(_wmean(conf)),
        "SCENE": pct(_wmean(scene)),
        "E-cond": pct(_wmean(cond_all)),
        "E-VCFS-sv": pct(float(np.mean([v["E_sv"] for v in direct_sv]))) if direct_sv else None,
        "ESR-sv": pct(float(np.mean([v["pass_sv"] for v in direct_sv]))) if direct_sv else None,
        "AllEnt-sv": pct(float(all(v["pass_sv"] for v in direct_sv))) if direct_sv else None,
        "n_ent_sv": len(direct_sv), "n_ent": len(direct),
    }


def reg_fix(a: dict, b: dict) -> dict:
    """Entity regression / fix from arm a to arm b (outputs of score_image for the same prompt and seed)."""
    ea, eb = a["entities"], b["entities"]
    keys = [k for k, v in ea.items() if v["evaluable"] == "direct"]
    pa = [k for k in keys if ea[k]["pass"]]
    fa = [k for k in keys if not ea[k]["pass"]]
    lost = [k for k in pa if not eb[k]["pass"]]
    won = [k for k in fa if eb[k]["pass"]]
    return {"REG": 100 * len(lost) / len(pa) if pa else None, "FIX": 100 * len(won) / len(fa) if fa else None,
            "n_pass_a": len(pa), "n_fail_a": len(fa), "lost": lost, "won": won}


def bootstrap(vals: list, n: int = 2000, seed: int = 0) -> dict | None:
    v = np.array([x for x in vals if x is not None], dtype=float)
    if len(v) == 0:
        return None
    rng = np.random.default_rng(seed)
    m = [rng.choice(v, len(v), replace=True).mean() for _ in range(n)]
    return {"mean": round(float(v.mean()), 2), "lo": round(float(np.percentile(m, 2.5)), 2),
            "hi": round(float(np.percentile(m, 97.5)), 2), "n": int(len(v))}
