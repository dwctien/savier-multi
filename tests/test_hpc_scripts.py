"""HPC job scripts: syntax, warm.sh, and the dependency graph of the submit scripts (dry run, no Slurm needed)."""
import itertools
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
BASH = shutil.which("bash")
pytestmark = pytest.mark.skipif(BASH is None, reason="needs bash")
SCRIPTS = sorted([*ROOT.glob("scripts/hpc/*.sh"), *ROOT.glob("scripts/hpc/*.sbatch"), *ROOT.glob("scripts/vast/*.sh")])


def _bash(*args, env=None):
    return subprocess.run([BASH, *map(str, args)], cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                          env={**os.environ, **(env or {})})


@pytest.mark.parametrize("script", SCRIPTS, ids=lambda p: p.name)
def test_syntax(script):
    r = _bash("-n", script.relative_to(ROOT).as_posix())
    assert r.returncode == 0, r.stderr


@pytest.mark.parametrize("script", sorted(ROOT.glob("scripts/hpc/*.sbatch")), ids=lambda p: p.name)
def test_sbatch_excludes_v100_node(script):
    assert "#SBATCH --exclude=gpu04" in script.read_text(encoding="utf-8")


def _jobs(stderr):
    """Parse '[id] sbatch ... --dependency=afterok:a:b ...' lines -> {id: set(parent ids)}."""
    jobs = {}
    for m in re.finditer(r"^\[(\d+)\] sbatch (.*)$", stderr, re.M):
        d = re.search(r"--dependency=afterok:([\d:]+)", m.group(2))
        jobs[int(m.group(1))] = {int(x) for x in d.group(1).split(":")} if d else set()
    return jobs


def _max_concurrent(jobs):
    """Largest set of jobs none of which (transitively) waits for another = most that can run at once."""
    anc = {}

    def ancestors(j):
        if j not in anc:
            anc[j] = set().union(*[{p} | ancestors(p) for p in jobs[j]]) if jobs[j] else set()
        return anc[j]

    ids = sorted(jobs)
    for k in range(len(ids), 0, -1):
        for combo in itertools.combinations(ids, k):
            if all(a not in ancestors(b) and b not in ancestors(a) for a, b in itertools.combinations(combo, 2)):
                return k
    return 0


def test_pilot_dry_run_never_more_than_two_jobs():
    r = _bash("scripts/hpc/submit_pilot.sh", "--dry-run", "all")
    assert r.returncode == 0, r.stdout + r.stderr
    jobs = _jobs(r.stderr)
    assert len(jobs) == 6 + 1 + 6 + 1                      # gen0 x6, llm, gen1 x6, eval
    assert _max_concurrent(jobs) == 2
    llm = 1007
    assert jobs[llm] == set(range(1001, 1007))             # llm waits for every gen0
    assert jobs[1014] == set(range(1008, 1014))            # eval waits for every gen1
    assert "--sdxl-variant" not in r.stderr and "--nodelist=gpu01" in r.stderr
    assert [m for m in r.stderr.splitlines() if "llm.sbatch" in m][0].endswith(" --llm-cast-pixels")
    assert r.stderr.count("--text-only-arm") == 6 and "--pair refs_only:I1 --pair A:I0" in r.stderr and "--quiet-tables" in r.stderr


@pytest.mark.parametrize("status,locked", [("**Trạng thái: NHÁP.** `**Trạng thái: KHÓA**`", False), ("**Trạng thái: KHÓA** (ngày)", True)])
def test_pilot_lock_check(tmp_path, status, locked):
    """On a copy, so that it does not depend on the state of the real protocol."""
    shutil.copytree(ROOT / "scripts/hpc", tmp_path / "scripts/hpc")
    p = tmp_path / "research/experiments/P1-pilot/protocol.md"; p.parent.mkdir(parents=True)
    p.write_text(status + "\n", encoding="utf-8", newline="\n")
    r = subprocess.run([BASH, "scripts/hpc/submit_pilot.sh", "--dry-run", "eval"], cwd=tmp_path, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stdout + r.stderr
    assert ("protocol is not locked" in r.stderr) != locked


def test_pilot_rejects_bad_stage_order():
    assert _bash("scripts/hpc/submit_pilot.sh", "--dry-run", "llm", "gen0").returncode != 0


def test_pilot_nodelist_can_be_unpinned():
    r = _bash("scripts/hpc/submit_pilot.sh", "--dry-run", "eval", env={"NODELIST": ""})
    assert r.returncode == 0 and "--nodelist" not in r.stderr


def test_parity_dry_run_two_jobs_fp32():
    r = _bash("scripts/hpc/submit_parity.sh", "--dry-run")
    assert r.returncode == 0, r.stdout + r.stderr
    jobs = _jobs(r.stderr)
    assert len(jobs) == 2 and "--sdxl-variant" not in r.stderr
    assert "--out runs/parity/v2/gen_sdxl_s5000 " in r.stderr            # the first parity run in runs/parity/ is kept
    assert "llm.sbatch --out runs/parity/v2/llm_on_paper_I0 --llm-cast-pixels" in r.stderr


def test_warm_reads_blobs_once_and_guards_speed(tmp_path):
    hub = tmp_path / "models--org--name"
    (hub / "blobs").mkdir(parents=True)
    (hub / "blobs" / "a").write_bytes(os.urandom(3 * 1024 * 1024))
    (hub / "blobs" / "b").write_bytes(b"x" * 1000)
    r = _bash("scripts/hpc/warm.sh", hub.as_posix(), env={"WARM_CHUNK_MB": "1"})
    assert r.returncode == 0 and "2 files, 3 MB" in r.stdout and "WARM_DONE 3 MB" in r.stdout, r.stdout + r.stderr
    r = _bash("scripts/hpc/warm.sh", hub.as_posix(), env={"WARM_GRACE_S": "0", "MIN_MBPS": "100000000"})
    assert r.returncode == 3 and "WARM FAIL" in r.stdout
    assert _bash("scripts/hpc/warm.sh", (tmp_path / "missing").as_posix()).returncode == 2


def test_fetch_models_patterns_are_lists():
    """`hf download --include A B` keeps only A as a pattern in huggingface-hub >= 1 (the rest become file names), which
    silently skipped config files once. Downloads go through snapshot_download with JSON pattern lists instead."""
    import json
    s = (ROOT / "scripts/hpc/fetch_models.sh").read_text(encoding="utf-8")
    code = "\n".join(line.split("#")[0] for line in s.splitlines() if not line.lstrip().startswith("#"))
    assert "hf download" not in code and "--include" not in code and "--exclude" not in code
    lists = re.findall(r"'(\[.*?\])'", s, re.S)
    assert len(lists) >= 8 and all(isinstance(json.loads(x), list) for x in lists)
    assert "du -sLBM" in s                                  # follow symlinks into the shared hub/blobs
