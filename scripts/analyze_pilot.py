"""Tables, hypothesis labels and the mechanical conclusion of P1-pilot (research/experiments/P1-pilot/protocol.md).

    python -X utf8 scripts/analyze_pilot.py groups                       # static: which entities got text / a reference photo
    python -X utf8 scripts/analyze_pilot.py run --runs runs/p1 --metrics runs/p1/metrics_multi -o runs/p1/analysis
        # -> analysis_tables.md / .json; refuses without both sets of hand labels (scripts/judge_check.py) unless --allow-unlabeled

Aggregation everywhere: mean over seeds inside a prompt, then bootstrap over prompts (2000 resamples, 95% interval), per generator.
Differences are paired on the same prompt, seed and generator. Scores are in [0, 100].
  *-cond     BIND / LEAK over the questions whose entities are all present (presence not NO) in BOTH arms of the pair.
  REG_seed   REG between two seeds of I0, over all ordered seed pairs.
  H1a, H1b   inside each prompt that has both entity groups: mean gain of the "yes" group - mean gain of the "no" group.
             Reference only (*_pooled): group means over all prompts, which mixes in how hard the prompts are.
  H3         REG_confirmed = REG(I0 -> I1) x share of the regressions in which a person picked the I0 image (judge_check.py pairs-*).
             The interval is that of REG times the share; the uncertainty of the share is not in it.
  no-op      I1_text_only is not generated and equals I0.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from itertools import permutations
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
INPUTS = ROOT / "research/experiments/P1-pilot/inputs"      # prompts, photo map and pages as the pilot used them (C008, C019 changed later)
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

import judge_check  # noqa: E402
from savier.agents import Transcript, curator  # noqa: E402
from savier.pipeline import load_prompts  # noqa: E402
from savier_m import contracts as C  # noqa: E402
from savier_m.staged import MAX_ERROR_SHARE, has_error  # noqa: E402

# Registered in the protocol (approved 2026-12-31). A change after pilot images exist is a deviation, to be written in analysis.md.
MIN_ESR, MIN_ALLENT, MIN_DELTA, MIN_REG = 75.0, 50.0, -5.0, 20.0
GENS = ("sdxl", "flux")
ARMS = ("A", "I0", "refs_only", "I1_text_only", "I1")
PAIRS = (("I1", "I0"), ("I1", "refs_only"), ("refs_only", "I0"), ("I1_text_only", "I0"), ("I0", "A"))      # (X, Y): X - Y
LEVELS = ("E-VCFS", "ESR", "AllEnt", "REL", "CCR", "SCENE", "E-VCFS-sv", "ESR-sv", "AllEnt-sv")
N_REFS = {"sdxl": 2, "flux": 1}                                    # photos the generator really uses (savier/generators.py)
N_BOOT = 2000
YES, MAYBE, NO, NA = "ủng hộ", "gợi ý", "không ủng hộ", "không tính được"
HYPS = {"H1a": "Evidence card riêng cho từng thực thể (M0)", "H1b": "Ngân hàng ảnh theo thực thể (M0)",
        "H2": "Ảnh tham chiếu có mặt nạ vùng (E-global)", "H3": "Sửa cục bộ, giữ nguyên thực thể đúng (E-local)"}


def _json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


# ------------------------------------------------------------------------------------------------ entity groups
class _Spy:
    """Stands in for the LLM: keeps what the Curator is given."""

    def __init__(self): self.users = []

    def complete_json(self, system, user, schema, images=None, max_new_tokens=None):
        self.users.append(user); return {}


def passage_chars(prompt: dict, pages: list[dict]) -> dict[str, int]:
    """url -> characters of that page in the Curator's prompt, measured by running curator() itself with a spy LLM."""
    spy = _Spy()
    kw = list(prompt.get("gold_entities") or prompt.get("entities") or []) + [w for w in prompt["text_vi"].split() if len(w) > 3]   # as in run()
    curator(spy, Transcript(), prompt["id"], prompt["text_vi"], prompt["text_en"].strip(), pages, kw, log=lambda *a: None)
    got = {m[1]: len(m[2]) for m in re.finditer(r"^=== PASSAGE \[\w+\] .*? — (\S+) ===\n(.*)$", spy.users[1], re.M)}
    return {p["url"]: got.get(p["url"], 0) for p in pages}


def entity_groups(contracts: dict, data: Path = INPUTS) -> dict[str, dict[str, dict]]:
    """pid -> eid -> {name, text: bool, chars, images: [files that show it]} for the direct entities."""
    prompts = load_prompts(data / "multi/prompts_complex.json"); curated = _json(data / "wiki_curated/complex_dev15.json")
    pages, refs = _json(data / "multi/wiki_pages_dev15.json")["pages"], _json(data / "multi/ref_entity_map.json")["prompts"]
    out = {}
    for pid, c in contracts.items():
        chars = passage_chars(prompts[pid], curated[pid])
        out[pid] = {}
        for e in c["entities"]:
            if e["evaluable"] != "direct":
                continue
            url = pages[pid][e["name_vi"]]["url"]; n = chars[url] if url else 0
            out[pid][e["eid"]] = {"name": e["name_vi"], "url": url, "chars": n, "text": n > 0,
                                  "images": [f for f, names in refs[pid]["images"].items() if e["name_vi"] in names]}
    return out


def used_refs(files: list[str], gen: str) -> list[str]:
    """File names the generator conditions on, given the refs list of a unit (reference_images order)."""
    return [Path(f.replace("\\", "/")).name for f in files][:N_REFS[gen]]


def static_refs(contracts: dict, data: Path = INPUTS) -> dict[str, list[str]]:
    """What reference_images() picks: the first two files by name (the map lists every file of the frozen selected/ folder)."""
    m = _json(data / "multi/ref_entity_map.json")["prompts"]
    return {pid: sorted(m[pid]["images"])[:2] for pid in contracts}


def groups_table(groups: dict, refs: dict[str, list[str]]) -> str:
    y = lambda b: "có" if b else "–"  # noqa: E731
    md, tot = ["| prompt | thực thể | ký tự Curator nhận | có văn bản | phủ SDXL | phủ FLUX |\n|---|---|---:|---|---|---|\n"], defaultdict(int)
    for pid, es in groups.items():
        for e in es.values():
            cov = {g: bool(set(e["images"]) & set(used_refs(refs[pid], g))) for g in GENS}
            md.append(f"| {pid} | {e['name']} | {e['chars'] if e['url'] else 'không có trang'} | {y(e['text'])} | {y(cov['sdxl'])} | {y(cov['flux'])} |\n")
            tot["n"] += 1; tot["text"] += e["text"]; tot["sdxl"] += cov["sdxl"]; tot["flux"] += cov["flux"]
    md.append(f"| **tổng** | {tot['n']} | | {tot['text']}/{tot['n']} | {tot['sdxl']}/{tot['n']} | {tot['flux']}/{tot['n']} |\n")
    return "".join(md)


# ------------------------------------------------------------------------------------------------ data
class Pilot:
    """score[(gen, pid, seed, arm)] = score_image() output; ans = its raw answers; unit[(gen, pid, seed)] = flags of the run."""

    def __init__(self, contracts, score, ans, unit, groups):
        self.contracts, self.score, self.ans, self.unit, self.groups = contracts, score, ans, unit, groups
        for (g, p, s), u in unit.items():
            if u["noop"]:
                score[(g, p, s, "I1_text_only")] = score[(g, p, s, "I0")]; ans[(g, p, s, "I1_text_only")] = ans[(g, p, s, "I0")]


def load(runs: Path, metrics: Path, contracts_path: Path) -> Pilot:
    contracts, m = C.load(contracts_path), _json(metrics / "metrics_multi.json")
    score = {(r["run"], r["pid"], r["seed"], r["arm"]): r for r in m["per_image"].values()}
    ans = defaultdict(dict)
    for q in _json(metrics / "raw_judge.json"):
        g, p, arm, s = q["key"].split("|"); ans[(g, p, int(s), arm)][q["qid"]] = q["y"]
    unit, seeds, problems = {}, defaultdict(set), []
    for f in sorted(runs.glob("*/run.json")):
        cfg = _json(f); seeds[cfg["backend"]].add(cfg["seed"])
        if set(cfg["ids"]) != set(contracts):
            problems.append(f"{f.parent.name}: prompts differ from the contracts")
        for pid in cfg["ids"]:
            u, s1 = _json(f.parent / pid / "unit.json"), _json(f.parent / pid / "stage1.json")
            flags = {x["flag"] for x in s1["llm_flags"]}; t5 = u.get("t5", {}).get("P1")
            unit[(cfg["backend"], pid, cfg["seed"])] = {
                "noop": u["noop"], "error": has_error(s1), "truncated": "_truncated" in flags, "refs": used_refs(u["refs"], cfg["backend"]),
                "t5_over": None if t5 is None else t5["tokens"] > t5["limit"], "cut": bool(t5 and t5["actions_cut"]), "lost": bool(t5 and t5["actions_lost"])}
            problems += [f"{f.parent.name}/{pid}: no scores for {a}" for a in ARMS
                         if (cfg["backend"], pid, cfg["seed"], a) not in score and not (a == "I1_text_only" and u["noop"])]
            if cfg["backend"] == "flux" and t5 is None:
                problems.append(f"{f.parent.name}/{pid}: no T5 count")
    if set(seeds) != set(GENS) or seeds["sdxl"] != seeds["flux"] or len(seeds["sdxl"]) < 2:
        problems.append(f"need both generators with the same seeds, found { {g: sorted(s) for g, s in seeds.items()} }")
    if problems:
        sys.exit("INCOMPLETE PILOT, not analysed:\n  " + "\n  ".join(problems[:20]) + (f"\n  … {len(problems)} in total" if len(problems) > 20 else ""))
    return Pilot(contracts, score, ans, unit, entity_groups(contracts))


# ------------------------------------------------------------------------------------------------ statistics
def _mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def _idx(n: int) -> np.ndarray:
    return np.random.default_rng(0).integers(0, n, (N_BOOT, n))


def boot(by_prompt: dict[str, float | None]) -> dict | None:
    """Mean over prompts with a 95% bootstrap interval; prompts without a value are left out."""
    v = np.array([x for x in by_prompt.values() if x is not None], dtype=float)
    if not len(v):
        return None
    m = v[_idx(len(v))].mean(axis=1)
    return {"mean": float(v.mean()), "lo": float(np.percentile(m, 2.5)), "hi": float(np.percentile(m, 97.5)), "n": len(v)}


def boot_groups(yes: dict[str, float | None], no: dict[str, float | None]) -> dict | None:
    """mean(yes) - mean(no), each over the prompts that have the group; whole prompts are resampled, also those with one group.
    Resamples in which a group is empty are left out (count in "empty")."""
    pids = [p for p in yes if yes[p] is not None or no[p] is not None]
    a, b = (np.array([np.nan if d[p] is None else d[p] for p in pids], dtype=float) for d in (yes, no))
    if not pids or np.isnan(a).all() or np.isnan(b).all():
        return None

    def diff(x, y):
        nx, ny = (~np.isnan(x)).sum(-1), (~np.isnan(y)).sum(-1)
        with np.errstate(invalid="ignore", divide="ignore"):
            return np.nansum(x, -1) / nx - np.nansum(y, -1) / ny
    i = _idx(len(pids)); m = diff(a[i], b[i]); ok = m[np.isfinite(m)]
    return {"mean": float(diff(a, b)), "lo": float(np.percentile(ok, 2.5)), "hi": float(np.percentile(ok, 97.5)), "n": len(pids),
            "n_yes": int((~np.isnan(a)).sum()), "n_no": int((~np.isnan(b)).sum()), "empty": int(len(m) - len(ok))}


def reg_confirmed(reg: dict | None, confirm: dict | None) -> dict | None:
    """REG x share of regressions where the person picked I0; 0 when there was no regression to look at. "control_ok": the person
    picks I0 less often in the control pairs (without any control pair this cannot be shown, so False)."""
    if reg is None or confirm is None:
        return None
    share, control = confirm["regression"]["i0"], confirm["control"]["i0"]
    k = share or 0.0
    return {**reg, **{x: reg[x] * k for x in ("mean", "lo", "hi")}, "share": share, "control": control,
            "control_ok": share is not None and control is not None and control < share}


class View:
    """One generator, a subset of its units, main or source-verified (*-sv) scores."""

    def __init__(self, data: Pilot, gen: str, keep=lambda u: True, sv: bool = False):
        self.d, self.gen, self.sv = data, gen, sv
        self.units = [(p, s) for (g, p, s), u in data.unit.items() if g == gen and keep(u)]

    def per_prompt(self, f) -> dict[str, float | None]:
        by = defaultdict(list)
        for p, s in self.units:
            by[p].append(f(p, s))
        return {p: _mean(v) for p, v in by.items()}

    def _s(self, p, s, arm): return self.d.score[(self.gen, p, s, arm)]
    def _name(self, m): return m + "-sv" if self.sv and m in ("E-VCFS", "ESR", "AllEnt") else m

    def level(self, arm, m): return boot(self.per_prompt(lambda p, s: self._s(p, s, arm)[self._name(m)]))

    def _diff(self, x, y, m):
        def f(p, s):
            a, b = self._s(p, s, x)[self._name(m)], self._s(p, s, y)[self._name(m)]
            return None if a is None or b is None else a - b
        return f

    def delta(self, x, y, m): return boot(self.per_prompt(self._diff(x, y, m)))

    # ---- BIND-cond / LEAK-cond
    def _qs(self, p, what):
        c = self.d.contracts[p]
        return [r for r in c["relations"] if r["group"] == "binding"] if what == "BIND" else c.get("leaks", [])

    def cond(self, p, s, x, y, what) -> tuple[float, float, int, int] | None:
        """(score in x, score in y, questions kept, questions asked), or None when no question is kept."""
        ax, ay = self.d.ans[(self.gen, p, s, x)], self.d.ans[(self.gen, p, s, y)]
        qs = self._qs(p, what)
        keep = [q for q in qs if all(a[f"{e}.presence"] != 0 for e in q.get("depends_on", []) for a in (ax, ay))]
        if not keep:
            return None
        w = [q["importance"] if what == "BIND" else 1 for q in keep]
        sc = lambda a: 100 * sum(a[q["id"]] * k for q, k in zip(keep, w)) / sum(w)  # noqa: E731
        return sc(ax), sc(ay), len(keep), len(qs)

    def cond_delta(self, x, y, what):
        r = {(p, s): self.cond(p, s, x, y, what) for p, s in self.units}
        out = boot(self.per_prompt(lambda p, s: None if r[(p, s)] is None else r[(p, s)][0] - r[(p, s)][1]))
        if out:
            asked = sum(len(self._qs(p, what)) for p, _ in self.units)
            out.update(kept=sum(v[2] for v in r.values() if v), asked=asked)
        return out

    # ---- entities
    def ents(self, p, s, arm) -> dict[str, tuple[float, bool]]:
        """eid -> (E_e in 0-100, pass) of the direct entities; with sv, those that keep a cue backed by its source."""
        e, ps = ("E_sv", "pass_sv") if self.sv else ("E", "pass")
        return {k: (100 * v[e], v[ps]) for k, v in self._s(p, s, arm)["entities"].items() if v["evaluable"] == "direct" and v[e] is not None}

    @staticmethod
    def _switch(a, b, start: bool) -> float | None:
        base = [k for k, v in a.items() if v[1] == start]
        return 100 * sum(b[k][1] != start for k in base) / len(base) if base else None

    def reg(self, a, b): return self.per_prompt(lambda p, s: self._switch(self.ents(p, s, a), self.ents(p, s, b), True))
    def fix(self, a, b): return self.per_prompt(lambda p, s: self._switch(self.ents(p, s, a), self.ents(p, s, b), False))

    def reg_seed(self, arm="I0"):
        seeds = defaultdict(list)
        for p, s in self.units:
            seeds[p].append(s)
        return {p: _mean([self._switch(self.ents(p, a, arm), self.ents(p, b, arm), True) for a, b in permutations(ss, 2)]) for p, ss in seeds.items()}

    def by_group(self, x, y, member) -> tuple[dict | None, dict | None]:
        """Gain E_e(x) - E_e(y) of the entities with member(pid, seed, eid) true, minus the gain of the others:
        (inside the prompts that have both groups, pooled over all prompts)."""
        side = {}
        for want in (True, False):
            def f(p, s, want=want):
                a, b = self.ents(p, s, x), self.ents(p, s, y)
                return _mean([a[e][0] - b[e][0] for e in a if member(p, s, e) == want])
            side[want] = self.per_prompt(f)
        a, b = side[True], side[False]
        pooled = boot_groups(a, b)
        return (boot({p: None if a[p] is None or b[p] is None else a[p] - b[p] for p in a}),
                pooled and {**pooled, "yes": _mean(a.values()), "no": _mean(b.values())})

    def h1a(self): return self.by_group("I1", "refs_only", lambda p, s, e: self.d.groups[p][e]["text"])

    def h1b(self):
        return self.by_group("refs_only", "I0", lambda p, s, e: bool(set(self.d.groups[p][e]["images"]) & set(self.d.unit[(self.gen, p, s)]["refs"])))

    def core(self, confirm: dict | None) -> dict:
        """Every number the decision rules use. confirm: judge_check.pairs_compare()["generators"][gen], None = not labelled."""
        (h1a, h1a_pooled), (h1b, h1b_pooled), reg = self.h1a(), self.h1b(), boot(self.reg("I0", "I1"))
        return {"units": len(self.units), "ESR": self.level("I1", "ESR"), "AllEnt": self.level("I1", "AllEnt"), "dE": self.delta("I1", "refs_only", "E-VCFS"),
                "H1a": h1a, "H1b": h1b, "H1a_pooled": h1a_pooled, "H1b_pooled": h1b_pooled,
                "H2": self.cond_delta("refs_only", "I0", "BIND"), "REG": reg, "H3": reg_confirmed(reg, confirm)}


# ------------------------------------------------------------------------------------------------ rules of the protocol
def label(h: str, core: dict[str, dict]) -> str:
    r = [core[g][h] for g in GENS]
    if any(x is None for x in r):
        return NA
    if h == "H3":
        return (NO, MAYBE, YES)[sum(x["mean"] >= MIN_REG and x["control_ok"] for x in r)]
    sign = -1 if h == "H2" else 1
    if not all(sign * x["mean"] > 0 for x in r):
        return NO
    if h == "H1b":                                                  # 7 and 8 prompts have both groups: never more than "suggested"
        return MAYBE
    return YES if any(x["lo"] > 0 or x["hi"] < 0 for x in r) else MAYBE


def good_enough(core: dict[str, dict]) -> bool | None:
    vals = [(core[g][k], t) for g in GENS for k, t in (("ESR", MIN_ESR), ("AllEnt", MIN_ALLENT), ("dE", MIN_DELTA))]
    return None if any(v is None for v, _ in vals) else all(v["mean"] >= t for v, t in vals)


def variants(data: Pilot, confirm: dict | None) -> dict[str, dict]:
    cut = {p for (g, p, _), u in data.unit.items() if g == "flux" and u["cut"]}
    make = lambda keep=lambda u: True, sv=False: {g: View(data, g, keep, sv).core(confirm and confirm[g]) for g in GENS}  # noqa: E731
    out = {"chính": make(), "*-sv": make(sv=True), "bỏ no-op": make(lambda u: not u["noop"]), "bỏ _error": make(lambda u: not u["error"])}
    flux = View(data, "flux"); flux.units = [(p, s) for p, s in flux.units if p not in cut]
    out["FLUX bỏ prompt bị cắt action"] = {"sdxl": out["chính"]["sdxl"], "flux": flux.core(confirm and confirm["flux"])}
    return out


CHECKED = ("*-sv", "bỏ no-op", "bỏ _error")                         # variants under which a conclusion must hold (criterion 4)


def decide(cores: dict[str, dict], error_share: float, judge_ok: bool | None, confirmed: bool = True) -> dict:
    """Mechanical reading of "Tiêu chí quyết định". judge_ok None or confirmed False = hand
    labels missing (--allow-unlabeled)."""
    main, notes, final = cores["chính"], [], {}
    labels = {v: {h: label(h, c) for h in HYPS} for v, c in cores.items()}
    for h in HYPS:
        base = labels["chính"][h]; moved = [v for v in CHECKED if labels[v][h] != base]
        final[h] = MAYBE if moved and base == YES else base
        if moved:
            notes.append(f"{h}: \"{base}\" ở bản chính, khác ở " + ", ".join(f"{v} ({labels[v][h]})" for v in moved)
                         + (f" → hạ xuống \"{MAYBE}\"" if final[h] != base else ""))
    good = {v: good_enough(c) for v, c in cores.items()}
    unsure = any(good[v] != good["chính"] for v in CHECKED)
    if unsure:
        notes.append("\"Đủ tốt\" đổi giữa các bản: " + ", ".join(f"{v} = {'có' if good[v] else 'không' if good[v] is False else NA}" for v in ("chính", *CHECKED))
                     + ".")
    order = [h for want in (YES, MAYBE) for h in HYPS if final[h] == want]
    if error_share > MAX_ERROR_SHARE:
        text = f"DỪNG: {100 * error_share:.0f}% unit có _error (> {100 * MAX_ERROR_SHARE:.0f}%)."
    elif judge_ok is False:
        text = "KHÔNG QUYẾT: judge không đạt mức dùng được; chấm tay thêm hoặc thử judge khác trước."
    elif good["chính"] is None:
        text = "KHÔNG QUYẾT: thiếu số liệu cho tiêu chí \"đủ tốt\"."
    elif unsure:
        text = "KHÔNG CHẮC, người phụ trách quyết: kết luận \"đủ tốt\" đổi giữa bản chính và các bản độ nhạy."
    elif good["chính"]:
        text = "SAVIER-naive ĐỦ TỐT → nhánh dự phòng: đánh giá mở rộng + RQ1."
    elif order:
        text = "KHÔNG ĐỦ TỐT → làm SAVIER-M, thứ tự: " + " → ".join(f"{HYPS[h]} [{h}, {final[h]}]" for h in order) + "."
    else:
        text = "KHÔNG ĐỦ TỐT và không giả thuyết nào có bằng chứng → dừng, xem ảnh lỗi, lập giả thuyết mới."
    if judge_ok is None or not confirmed:
        text = "(TẠM, chưa đủ nhãn tay: không dùng để quyết nhánh) " + text
    return {"text": text, "labels": labels, "final": final, "good": good, "notes": notes, "order": [] if unsure or good["chính"] else order}


# ------------------------------------------------------------------------------------------------ report
def _f(b: dict | None) -> str:
    return "–" if b is None else f"{b['mean']:.1f} [{b['lo']:.1f}, {b['hi']:.1f}]"


def report(data: Pilot, judge: dict | None, pairs: dict | None = None) -> tuple[str, dict]:
    js: dict = {"levels": {}, "deltas": {}}
    err = _mean([float(u["error"]) for u in data.unit.values()]); confirm = pairs and pairs["generators"]; cores = variants(data, confirm)
    dec = decide(cores, err, None if judge is None else judge["pass"], pairs is not None); js.update(cores=cores, decision=dec, judge=judge, pairs=pairs)
    md = ["# P1-pilot: bảng phân tích\n\nSinh bởi `scripts/analyze_pilot.py`; quy tắc ở `protocol.md`. KTC 95% bootstrap theo prompt.\n",
          "\n## Kết luận cơ học\n\n" + dec["text"] + "\n" + "".join(f"- {n}\n" for n in dec["notes"]),
          "\n## Kiểm judge\n\n" + ("Chưa có nhãn tay (`--allow-unlabeled`).\n" if judge is None else judge_check.table(judge))]

    md.append("\n## Kỹ thuật\n\n| generator · seed | unit | no-op | `_error` | `_truncated` | P1 > 512 T5 | có action bị cắt | có action mất hẳn |\n|---|---:|---:|---:|---:|---:|---:|---:|\n")
    js["technical"] = {}
    for g in GENS:
        for s in sorted({s for gg, _, s in data.unit if gg == g}):
            us = [u for (gg, _, ss), u in data.unit.items() if (gg, ss) == (g, s)]
            row = {k: sum(bool(u[k]) for u in us) for k in ("noop", "error", "truncated", "t5_over", "cut", "lost")}
            js["technical"][f"{g}|{s}"] = {"units": len(us), **row}
            t5 = [str(row[k]) if g == "flux" else "–" for k in ("t5_over", "cut", "lost")]
            md.append(f"| {g} · {s} | {len(us)} | {row['noop']} | {row['error']} | {row['truncated']} | " + " | ".join(t5) + " |\n")
    md.append(f"\nTổng unit có `_error`: {100 * err:.0f}% (ngưỡng dừng > {100 * MAX_ERROR_SHARE:.0f}%).\n")

    view = {g: View(data, g) for g in GENS}; sv = {g: View(data, g, sv=True) for g in GENS}
    for g in GENS:
        v = view[g]
        md.append(f"\n## {g}: mức của từng nhánh\n\n| nhánh | " + " | ".join(LEVELS) + " |\n|---|" + "---:|" * len(LEVELS) + "\n")
        for a in ARMS:
            js["levels"][f"{g}|{a}"] = row = {m: v.level(a, m) for m in LEVELS}
            md.append(f"| {a} | " + " | ".join(_f(row[m]) for m in LEVELS) + " |\n")
        cols = [f"Δ({x} − {y})" for x, y in PAIRS]
        md.append(f"\n## {g}: hiệu ghép cặp\n\n| số đo | " + " | ".join(cols) + " |\n|---|" + "---:|" * len(cols) + "\n")
        rows = {m: [v.delta(x, y, m) for x, y in PAIRS] for m in LEVELS}
        rows["BIND-cond"] = [v.cond_delta(x, y, "BIND") for x, y in PAIRS]
        rows["LEAK-cond (mô tả)"] = [v.cond_delta(x, y, "LEAK") for x, y in PAIRS]
        for m, r in rows.items():
            js["deltas"][f"{g}|{m}"] = dict(zip(cols, r))
            md.append(f"| {m} | " + " | ".join(_f(b) + (f" · {b['kept']}/{b['asked']} câu" if b and "kept" in b else "") for b in r) + " |\n")
        for name, w in ((" ", v), ("-sv ", sv[g])):
            r = {"REG": [boot(w.reg(y, x)) for x, y in PAIRS], "FIX": [boot(w.fix(y, x)) for x, y in PAIRS]}
            for m, bs in r.items():
                js["deltas"][f"{g}|{m}{name.strip()}"] = dict(zip(cols, bs))
                md.append(f"| {m}{name}(từ nhánh sau dấu trừ sang nhánh trước) | " + " | ".join(map(_f, bs)) + " |\n")

    md.append("\n## H3: hồi quy, đã được người chấm xác nhận\n\n| generator | REG(I0 → I1) | chọn I0 ở ca hồi quy | REG_confirmed | chọn I0 ở đối chứng | đối chứng thấp hơn? | REG_seed | REG − REG_seed (ghép theo prompt) |\n"
              "|---|---:|---:|---:|---:|---|---:|---:|\n")
    js["reg_seed"] = {}
    for g in GENS:
        r, rs, h3 = view[g].reg("I0", "I1"), view[g].reg_seed(), cores["chính"][g]["H3"]
        d = boot({p: None if r[p] is None or rs[p] is None else r[p] - rs[p] for p in r}); br, bs = boot(r), boot(rs)
        js["reg_seed"][g] = {"REG": br, "REG_seed": bs, "diff": d}
        pick = lambda k: "–" if not confirm or confirm[g][k]["i0"] is None else f"{confirm[g][k]['i0']:.2f} (n = {confirm[g][k]['n']})"  # noqa: E731
        ok = "–" if h3 is None or h3["share"] is None or h3["control"] is None else "có" if h3["control_ok"] else "không"
        md.append(f"| {g} | {_f(br)} | {pick('regression')} | {_f(h3)} | {pick('control')} | {ok} | {_f(bs)} | {_f(d)} |\n")
    md.append("\nKTC của REG_confirmed chỉ là KTC của REG nhân tỉ lệ xác nhận, chưa gồm sai số của tỉ lệ đó. Không có ca hồi quy nào thì REG_confirmed = 0.\n")

    md.append("\n## Giả thuyết và độ nhạy\n\nH1a, H1b: hiệu mức tăng E_e giữa hai nhóm, trong từng prompt có cả hai nhóm (H1b tối đa \"gợi ý\"). H2: Δ BIND-cond (refs_only − I0); không có bản *-sv vì câu binding không gắn nguồn. H3: REG_confirmed(I0 → I1); các bản độ nhạy dùng chung tỉ lệ xác nhận.\n\n"
              "| bản | generator | unit | H1a | H1b | H2 | H3 | ESR(I1) | AllEnt(I1) | Δ E-VCFS (I1 − refs_only) |\n|---|---|---:|---:|---:|---:|---:|---:|---:|---:|\n")
    for name, c in cores.items():
        for g in GENS:
            md.append(f"| {name} | {g} | {c[g]['units']} | " + " | ".join(_f(c[g][k]) for k in ("H1a", "H1b", "H2", "H3", "ESR", "AllEnt", "dE")) + " |\n")
    md.append("\n| bản | " + " | ".join(HYPS) + " | đủ tốt |\n|---|" + "---|" * 5 + "\n")
    show = lambda x: NA if x is None else "có" if x else "không"  # noqa: E731
    for name in cores:
        md.append(f"| {name} | " + " | ".join(dec["labels"][name][h] for h in HYPS) + f" | {show(dec['good'][name])} |\n")
    md.append("| **sau kiểm độ nhạy** | " + " | ".join(f"**{dec['final'][h]}**" for h in HYPS) + " | |\n")
    md.append("\n**Số tham khảo, không dùng để gán nhãn:** cách tính cũ của H1, trung bình nhóm có trừ trung bình nhóm không qua mọi prompt (lẫn độ khó của prompt).\n\n"
              "| generator | | prompt có cả hai nhóm | hiệu gộp | nhóm có | nhóm không | mẫu bootstrap bỏ vì trống một nhóm |\n|---|---|---:|---:|---:|---:|---:|\n")
    for g in GENS:
        for h in ("H1a", "H1b"):
            b, w = cores["chính"][g][h + "_pooled"], cores["chính"][g][h]
            md.append(f"| {g} | {h} | {w['n'] if w else 0} | " + ("– | – | – | – |\n" if b is None else
                      f"{_f(b)} | {b['yes']:.1f} (n = {b['n_yes']}) | {b['no']:.1f} (n = {b['n_no']}) | {b['empty']}/{N_BOOT} |\n"))

    md.append("\n## H5, H6 (mô tả)\n\n")
    js["H5"], js["H6"] = {}, {}
    for g in GENS:
        v, hits, n = view[g], 0, 0
        for p, s in v.units:
            b, e = v.cond(p, s, "I1", "I0", "BIND"), v._diff("I1", "I0", "E-VCFS")(p, s)
            if b is not None and e is not None:
                n += 1; hits += e > 0 and b[0] < b[1]
        pp = v.per_prompt(v._diff("I0", "A", "E-VCFS")); h6 = boot(pp)
        js["H5"][g] = {"hits": hits, "n": n}; js["H6"][g] = {"all": h6, **{p: pp.get(p) for p in ("C008", "C013")}}
        num = lambda x: "–" if x is None else f"{x:.1f}"  # noqa: E731
        md.append(f"- {g} · H5: {hits}/{n} lượt có E-VCFS tăng mà BIND-cond giảm (I0 → I1; n = lượt còn câu binding). "
                  f"H6: Δ E-VCFS (I0 − A) = {_f(h6)}; C008 {num(pp.get('C008'))}, C013 {num(pp.get('C013'))}.\n")
    refs = {p: u["refs"] for (g, p, _), u in data.unit.items() if g == "sdxl"}
    md.append("\n## Phân nhóm thực thể direct\n\n" + groups_table(data.groups, refs))
    return "".join(md), js


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    g, r = sub.add_parser("groups"), sub.add_parser("run")
    for p in (g, r):
        p.add_argument("--contracts", default=str(ROOT / "data/multi/contracts_v3_dev15.json"))
    r.add_argument("--runs", default="runs/p1"); r.add_argument("--metrics", default="runs/p1/metrics_multi")
    r.add_argument("--labels", help="hand labels; default: judge_check/labels.json next to the metrics folder")
    r.add_argument("--pair-labels", help="labels of the regression pairs; default: judge_check/pairs_labels.json")
    r.add_argument("--allow-unlabeled", action="store_true", help="run without hand labels; the conclusion is marked as provisional")
    r.add_argument("-o", "--out", default="runs/p1/analysis")
    a = ap.parse_args(argv)
    if a.cmd == "groups":
        cs = C.load(a.contracts); print(groups_table(entity_groups(cs), static_refs(cs))); return 0
    got = {}
    for name, f, labels in (("judge", judge_check.compare, a.labels), ("pairs", judge_check.pairs_compare, a.pair_labels)):
        try:
            got[name] = f(Path(a.metrics), Path(labels) if labels else None)
        except (FileNotFoundError, ValueError) as e:
            if not a.allow_unlabeled:
                print(f"REFUSED: the hand labels must be complete before anyone sees results per arm ({name}: {e}).\n"
                      "Run scripts/judge_check.py sample, label, compare, pairs-sample, label, pairs-compare; or pass --allow-unlabeled."); return 2
    md, js = report(load(Path(a.runs), Path(a.metrics), Path(a.contracts)), got.get("judge"), got.get("pairs"))
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    (out / "analysis_tables.md").write_text(md, encoding="utf-8")
    (out / "analysis_tables.json").write_text(json.dumps(js, ensure_ascii=False, indent=1), encoding="utf-8")
    print(md); print(f"-> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
