"""SAVIER split into three stages so the LLM and the generators never share a GPU (HPC: A100 40 GB).

    gen0  (1 GPU)   A = G(P0), I0 = G(P_ct), optional refs-only = G(P_ct, refs)      -> <pid>/stage0.json
    llm   (2 GPU)   Curator -> Observer(I0) -> Refiner -> P1   (Mistral bf16, device_map="auto")  -> <pid>/stage1.json
    gen1  (1 GPU)   I1 = G(P1, refs); without actions P1 = P_ct, so I1 = G(P_ct, refs); I0 only if there are
                    neither actions nor refs                                     -> <pid>/unit.json, savier.json

Every stage calls the SAME functions as savier.pipeline.run() in the same order and with the same arguments, so for a
deterministic LLM and generator the units equal those of run() (tests/test_staged.py checks this with fakes).
savier.pipeline is not modified. A stage skips a prompt whose output already exists (resume after a time limit).
"""
from __future__ import annotations

import json
from pathlib import Path

from savier.agents import Transcript, build_P1, curator, observer, refiner
from savier.pipeline import contact_sheet, culture_trip_prompt, reference_images, write_transcript


def _read(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def _write(p: Path, d: dict) -> None:
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(p)                                                   # atomic: a killed job never leaves half a file


def llm_flags(rows: list[dict]) -> list[dict]:
    """Agent calls whose reply was salvaged (_truncated) or failed (_error). A log only: no agent or
    generator sees it; the pilot counts the units with an _error before gen1.
    _truncated is set for every reply that repair_truncated() had to salvage, cut off at the token cap or malformed otherwise."""
    return [{"agent": r["agent"], "step": r["step"], "flag": k, "detail": str(r["reply"][k])[:300]}
            for r in rows if isinstance(r["reply"], dict) for k in ("_truncated", "_error") if k in r["reply"]]


MAX_ERROR_SHARE = 0.20               # P1-pilot protocol: stop when more than this share of the units has a failed agent call


def has_error(stage1: dict) -> bool:
    return any(f["flag"] == "_error" for f in stage1["llm_flags"])


T5_LIMIT = 512                       # FluxGen passes max_sequence_length=512; the last kept token is </s>


def t5_tokens(tokenizer, prompt: str, actions: list[str] | None = None) -> dict:
    """Real T5 length of a FLUX prompt (no truncation, </s> included) and which repair actions the encoder cannot fully read.
    An action is cut when its last token falls after the kept part, lost when its first token does. A log only."""
    n = lambda s: len(tokenizer(s, truncation=False, add_special_tokens=False)["input_ids"])  # noqa: E731
    keep, out = T5_LIMIT - 1, {"tokens": n(prompt) + 1, "limit": T5_LIMIT}
    if actions is not None:
        cut, lost, at = [], [], prompt.rfind("Make these additions clearly visible:") if actions else 0
        for i, a in enumerate(actions):
            line = f"{i + 1}. {a.rstrip('.')}."                       # as written by build_P1
            at = prompt.index(line, at)
            if n(prompt[:at]) >= keep: lost.append(i)
            at += len(line)
            if n(prompt[:at]) > keep: cut.append(i)
        out.update(n_actions=len(actions), actions_cut=cut, actions_lost=lost)
    return out


def stale_expansions(prompts: dict, ids: list[str], ct_dir) -> list[str]:
    """Ids whose Culture-TRIP file is marked as waiting for a rerun or was made from another wording of the prompt. Without this
    check the pipeline would put the new prompt in front of the old expansion, or silently use P0 as I0."""
    out = []
    for pid in ids:
        f = Path(ct_dir) / f"{pid}.json"
        if f.exists():
            d = _read(f)
            if d.get("status") == "pending_rerun" or str(d.get("prompt_en", "")).strip() != prompts[pid]["text_en"].strip():
                out.append(pid)
    return out


def stage_gen0(gen, prompts: dict, ids: list[str], ct_dir, out_dir, seed: int = 5000, refs_dir=None,
               refs_only_arm: bool = False, log=print, t5=None) -> None:
    """t5: the FLUX T5 tokenizer; when given, stage0.json also records the length of P_ct."""
    out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    for pid in ids:
        d = out_dir / pid; d.mkdir(exist_ok=True)
        if (d / "stage0.json").exists():
            log(f"[gen0] {pid} done, skip"); continue
        pr = prompts[pid]
        p0 = pr["text_en"].strip(); p_ct = culture_trip_prompt(ct_dir, pid) or p0       # same as run()
        if not p_ct.startswith(p0): p_ct = f"{p0} {p_ct}"
        log(f"\n===== [gen0] {pid} · {pr['text_vi']} =====")
        images = {"A": gen.generate(p0, seed, d / "A.png"), "I0": gen.generate(p_ct, seed, d / "I0.png")}
        refs = reference_images(refs_dir, pid)
        if refs_only_arm and refs:          # ablation arm of the paper: Culture-TRIP prompt + reference photos, no agent
            images["refs_only"] = gen.generate(p_ct, seed, d / "refs_only.png", refs=refs)
        _write(d / "stage0.json", {"prompt_id": pid, "prompt_vi": pr["text_vi"], "P0": p0, "P_ct": p_ct, "seed": seed,
                                   "refs": refs, "images": images, **({"t5": {"P_ct": t5_tokens(t5, p_ct)}} if t5 else {})})


def stage_llm(llm, prompts: dict, ids: list[str], wiki: dict, out_dir, contracts: dict | None = None, log=print) -> None:
    out_dir = Path(out_dir)
    tf = out_dir / "transcript_llm.json"
    tr = Transcript(); tr.rows = _read(tf)["rows"] if tf.exists() else []
    for pid in ids:
        d = out_dir / pid
        if (d / "stage1.json").exists():
            log(f"[llm] {pid} done, skip"); continue
        s0 = _read(d / "stage0.json")
        pr = prompts[pid]; p0, p_ct, i0 = s0["P0"], s0["P_ct"], s0["images"]["I0"]
        log(f"\n===== [llm] {pid} · {pr['text_vi']} =====")
        tr.rows = [r for r in tr.rows if r["prompt_id"] != pid]          # drop rows of a prompt cut off mid-way
        kw = list(pr.get("gold_entities") or pr.get("entities") or []) + [w for w in pr["text_vi"].split() if len(w) > 3]
        if contracts and pid in contracts:                                 # simple set only (contracts_v2 keyword anchors)
            c = contracts[pid]; kw += [c.get("entity_vi", "")] + [str(r.get("part", "")).replace("|", " ") for r in c.get("required", [])]
        cards = curator(llm, tr, pid, pr["text_vi"], p0, wiki.get(pid, []), kw, log)
        rep0 = observer(llm, tr, pid, i0, "I0", log)
        expansion = p_ct[len(p0):].strip()
        gap = refiner(llm, tr, pid, p0, expansion, cards, rep0, i0, log)
        actions = gap["repair_actions"]
        p1 = build_P1(p_ct, p0, actions, cards["prompt_preservation"], gap["drop_phrases"])
        tr.log(pid, "P1", "prompt", "(P1 = P0 verbatim + trimmed expansion + Keep clause + <=3 actions; no negative prompt)", "", {"P1": p1})
        _write(d / "stage1.json", {"P1": p1, "cards": cards, "report_I0": rep0, "gap": gap, "actions": actions, "noop": not actions,
                                   "llm_flags": llm_flags([r for r in tr.rows if r["prompt_id"] == pid])})
        _write(tf, {"rows": tr.rows})
        write_transcript(tr, out_dir / "transcript.md")


def stage_gen1(gen, ids: list[str], out_dir, refs_dir=None, text_only_arm: bool = False, log=print, t5=None) -> dict:
    """t5: as in stage_gen0; unit.json then records the length of P_ct and P1 and the actions cut off."""
    out_dir = Path(out_dir)
    units = []
    for pid in ids:
        d = out_dir / pid
        if (d / "unit.json").exists():
            units.append(_read(d / "unit.json")); log(f"[gen1] {pid} done, skip"); continue
        s0, s1 = _read(d / "stage0.json"), _read(d / "stage1.json")
        seed, p1, actions = s0["seed"], s1["P1"], s1["actions"]
        refs = reference_images(refs_dir, pid)
        i1 = gen.generate(p1, seed, d / "I1.png", refs=refs) if (actions or refs) else s0["images"]["I0"]   # as in run()
        images = {"A": s0["images"]["A"], "I0": s0["images"]["I0"], "I1": i1}
        if text_only_arm and actions:
            images["I1_text_only"] = gen.generate(p1, seed, d / "I1_text_only.png")
        if "refs_only" in s0["images"]:
            images["refs_only"] = s0["images"]["refs_only"]
        u = {"prompt_id": pid, "prompt_vi": s0["prompt_vi"], "P0": s0["P0"], "P_ct": s0["P_ct"], "P1": p1, "seed": seed, "refs": refs,
             "cards": s1["cards"], "report_I0": s1["report_I0"], "gap": s1["gap"], "actions": actions, "noop": s1["noop"], "images": images}
        if t5:
            u["t5"] = {"P_ct": t5_tokens(t5, s0["P_ct"]), "P1": t5_tokens(t5, p1, actions)}
        _write(d / "unit.json", u)
        units.append(u)
    tf = out_dir / "transcript_llm.json"
    _write(out_dir / "savier.json", {"units": units, "transcript": _read(tf)["rows"] if tf.exists() else []})
    contact_sheet(units, out_dir / "grid.png")
    return {"units": units}
