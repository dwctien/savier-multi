"""scripts/vast/*.sh with fake python, nvidia-smi, df, curl and uv: status files, separate parity folder, chain steps, disk checks.
Nothing is downloaded and no GPU is touched. The scripts run from a copy of the repo inside a temporary SAVIER_ROOT."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
BASH = shutil.which("bash")
pytestmark = pytest.mark.skipif(BASH is None, reason="needs bash")

STUBS = {
    # run_staged.py / check_chain.py / downloads are logged, not run; "python -c <arithmetic>" goes to the real interpreter
    "python": '''case "$*" in
  *snapshot_download*) echo "download ${@: -3:1}" >> "$CALLS" ;;
  -c*) exec "$REAL_PY" "$@" ;;
  -) cat > /dev/null ;;
  *) echo "$*" >> "$CALLS"; [ -z "${FAIL_ON:-}" ] || [[ "$*" != *"$FAIL_ON"* ]] || { echo "Traceback"; exit 1; } ;;
esac''',
    "nvidia-smi": '''mem=${FAKE_MEM:-81920}; name="${FAKE_GPU:-NVIDIA A100-SXM4-80GB}"
for _ in $(seq "${FAKE_NGPU:-1}"); do case "$*" in
  *-l\\ *) echo "timestamp" ;;
  *name,memory.total,driver_version*) echo "$name, $mem, 550.54" ;;
  *name,memory.total*) echo "$name, $mem" ;;
  *=memory.total*) echo "$mem" ;;
  *driver_version*) echo "550.54" ;;
esac; done''',
    "df": 'echo Avail; echo "${FAKE_FREE:-500}G"',
    "curl": 'echo "curl $*" >> "$CALLS"; echo -n "${FAKE_BPS:-150000000}"',
    "uv": 'echo "uv $*" >> "$CALLS"',
}


@pytest.fixture
def box(tmp_path):
    root = tmp_path / "savier-multi"; repo = root / "repo"
    shutil.copytree(ROOT / "scripts", repo / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
    (repo / "research/experiments/P1-pilot").mkdir(parents=True)
    protocol = repo / "research/experiments/P1-pilot/protocol.md"
    protocol.write_text("**Trạng thái: NHÁP.** `**Trạng thái: KHÓA**`\n", encoding="utf-8", newline="\n")
    stubs = tmp_path / "stubs"; stubs.mkdir()
    for name, body in STUBS.items():
        (stubs / name).write_text(f"#!/bin/bash\n{body}\n", encoding="utf-8", newline="\n"); (stubs / name).chmod(0o755)
    (root / "venv-cu124/bin").mkdir(parents=True); (root / "venv-cu124/bin/activate").write_text("", encoding="utf-8")
    meminfo = tmp_path / "meminfo"; meminfo.write_text("MemTotal:       131072000 kB\n", encoding="utf-8", newline="\n")
    git = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "core.autocrlf=false", *a], cwd=repo, check=True, capture_output=True)  # noqa: E731
    git("init", "-q"); git("add", "-A"); git("commit", "-qm", "x")

    class Box:
        calls_file = tmp_path / "calls"

        def __init__(self): self.root, self.repo, self.protocol, self.git = root, repo, protocol, git

        def sh(self, script, *args, **env):
            e = {k: v for k, v in os.environ.items() if k not in ("USER", "HF_TOKEN", "SAVIER_HF_HOME", "DISK_CHECK")}   # USER is unset in containers
            e.update(PATH=str(stubs) + os.pathsep + e["PATH"], SAVIER_ROOT=root.as_posix(), CALLS=self.calls_file.as_posix(),
                     REAL_PY=Path(sys.executable).as_posix(), MEMINFO=meminfo.as_posix(), **env)
            self.calls_file.write_text("", encoding="utf-8")
            r = subprocess.run([BASH, f"scripts/{script}", *args], cwd=repo, env=e, capture_output=True, text=True, encoding="utf-8",
                               stdin=subprocess.DEVNULL, timeout=60)
            return r.returncode, r.stdout + r.stderr, self.calls_file.read_text(encoding="utf-8").splitlines()

        def status(self): return sorted(p.name for p in (root / "status").glob("*"))

        def prepare_parity(self, where="runs/parity/vast"):
            d = repo / "runs/parity/vast/llm_on_paper_I0/S001"; d.mkdir(parents=True)
            (d / "stage0.json").write_text(f'{{"images": {{"I0": "{where}/llm_on_paper_I0/S001/I0.png"}}}}', encoding="utf-8")
    return Box()


def test_parity_writes_only_to_its_own_folder(box):
    box.prepare_parity()
    rc, out, calls = box.sh("vast/parity.sh")
    assert rc == 0, out
    assert [c.split()[2] for c in calls] == ["gen0", "llm"]
    assert all("--out runs/parity/vast/" in c for c in calls) and "parity/v2" not in " ".join(calls)
    assert "--llm-cast-pixels" in calls[1]
    assert box.status() == ["parity.DONE"] and "PARITY_DONE" in (box.root / "status/parity.DONE").read_text(encoding="utf-8")


def test_parity_refuses_missing_or_foreign_input(box):
    assert box.sh("vast/parity.sh")[0] == 1
    box.prepare_parity(where="runs/parity/v2")               # a copy of the cluster folder
    rc, out, calls = box.sh("vast/parity.sh")
    assert rc == 1 and "was not prepared for this path" in out and not calls
    assert box.status() == ["parity.FAILED"]


def test_failed_stage_leaves_FAILED_and_a_good_rerun_replaces_it(box):
    box.prepare_parity()
    rc, out, _ = box.sh("vast/parity.sh", FAIL_ON=" llm ")
    assert rc == 1 and box.status() == ["parity.FAILED"]
    assert "exit 1, log" in (box.root / "status/parity.FAILED").read_text(encoding="utf-8")
    assert box.sh("vast/parity.sh")[0] == 0 and box.status() == ["parity.DONE"]


@pytest.mark.parametrize("env,msg", [
    ({"FAKE_MEM": "40960"}, "need an 80 GB card"), ({"FAKE_NGPU": "2"}, "more than one GPU"),
    ({"FAKE_GPU": "Tesla V100-DGXS-32GB"}, "is not an A100"), ({"FAKE_FREE": "10"}, "only 10 GB free"),
])
def test_wrong_machine_stops_before_any_stage(box, env, msg):
    box.prepare_parity()
    rc, out, calls = box.sh("vast/parity.sh", **env)
    assert rc == 2 and msg in out and not calls and box.status() == ["parity.FAILED"]


def test_chain_steps(box):
    rc, out, calls = box.sh("vast/chain.sh")
    assert rc == 0, out
    assert calls[0] == "scripts/verify_ref_freeze.py"
    gen0, llm, gen1, check = calls[1:3], calls[3], calls[4:6], calls[6]
    for c, b in zip(gen0, ("sdxl", "flux")):
        assert f"gen0 --out runs/smoke/chain_{b}_s1234 --backend {b} --ids C008,C042 --seed 1234 " in c
        assert "--contracts none" in c and "--refs-only-arm --text-only-arm" in c and "--refs-dir data/reference_images_complex" in c
    assert "llm --llm-device auto --llm-cast-pixels --out runs/smoke/chain_sdxl_s1234 --out runs/smoke/chain_flux_s1234" in llm
    assert ["gen1 --out runs/smoke/chain_sdxl_s1234" in gen1[0], "gen1 --out runs/smoke/chain_flux_s1234" in gen1[1]] == [True, True]
    assert "check_chain.py" in check and "--judge qwen" in check and len(calls) == 7
    rows = (box.repo / "runs/smoke/chain_times.tsv").read_text(encoding="utf-8").splitlines()
    assert [r.split("\t")[0] for r in rows] == ["gen0_sdxl", "gen0_flux", "llm", "gen1_sdxl", "gen1_flux"]
    assert box.status() == ["chain.DONE"]


def test_chain_uses_the_same_inputs_as_the_pilot():
    common = [(ROOT / f"scripts/vast/{s}.sh").read_text(encoding="utf-8").split("--prompts ")[1].split(")")[0].split() for s in ("chain", "pilot")]
    assert common[0] == common[1]


def test_chain_FAILED_when_a_condition_fails(box):
    rc, _, calls = box.sh("vast/chain.sh", FAIL_ON="check_chain")
    assert rc == 1 and len(calls) == 7 and box.status() == ["chain.FAILED"]


def test_pilot_needs_the_locked_protocol(box):
    rc, out, calls = box.sh("vast/pilot.sh")
    assert rc == 1 and "protocol not locked" in out and not any("run_staged" in c for c in calls)
    assert box.status() == ["pilot.FAILED"]
    box.protocol.write_text("**Trạng thái: KHÓA**\n", encoding="utf-8", newline="\n"); box.git("commit", "-qam", "lock")
    rc, out, calls = box.sh("vast/pilot.sh", "gen0", "eval")
    assert rc == 0, out
    assert sum("--refs-only-arm --text-only-arm" in c for c in calls) == 6
    score = next(c for c in calls if "eval_multi.py score" in c)
    assert "--quiet-tables" in score and score.count("--pair ") == 5
    assert all(f"--pair {p}" in score for p in ("I0:I1 ", "I0:refs_only", "I0:I1_text_only", "refs_only:I1", "A:I0"))
    rc, out, calls = box.sh("vast/pilot.sh", "gen1")
    assert rc == 0, out
    assert sum("gen1 --out runs/p1/" in c for c in calls) == 6
    staged = [c for c in calls if "run_staged.py" in c]
    assert "check-errors" in staged[0] and staged[0].count("--out") == 6 and "--allow" not in staged[0]
    assert "PILOT_DONE gen1" in (box.root / "status/pilot.DONE").read_text(encoding="utf-8")


def test_pilot_stops_before_gen1_when_too_many_agent_errors(box):
    box.protocol.write_text("**Trạng thái: KHÓA**\n", encoding="utf-8", newline="\n"); box.git("commit", "-qam", "lock")
    rc, _, calls = box.sh("vast/pilot.sh", "llm", "gen1", FAIL_ON="check-errors")
    assert rc != 0 and box.status() == ["pilot.FAILED"] and any("run_staged.py llm" in c for c in calls) and not any("gen1" in c for c in calls)
    rc, _, calls = box.sh("vast/pilot.sh", "gen1", ALLOW_AGENT_ERRORS="1")
    assert rc == 0 and any("check-errors" in c and c.endswith("--allow") for c in calls) and sum("gen1 --out" in c for c in calls) == 6


def test_fetch_checks_the_disk_of_the_machine_not_the_quota(box):
    rc, out, calls = box.sh("vast/fetch.sh", "qwen", QUOTA_DIR="/nonexistent")
    assert rc == 0, out
    assert calls == ["download Qwen/Qwen2.5-VL-7B-Instruct"] and "500 GiB free" in out and "quota" not in out
    assert box.status() == ["fetch.DONE"]
    rc, out, calls = box.sh("vast/fetch.sh", "qwen", FAKE_FREE="40")          # 16 + 25 > 40
    assert rc == 2 and "NOT ENOUGH DISK for qwen" in out and not calls and box.status() == ["fetch.FAILED"]


def test_fetch_default_is_every_group_of_the_pilot(box):
    rc, out, calls = box.sh("vast/fetch.sh", HF_TOKEN="fake")
    assert rc == 0, out
    assert {c.split()[1] for c in calls} == {
        "stabilityai/stable-diffusion-xl-base-1.0", "madebyollin/sdxl-vae-fp16-fix", "h94/IP-Adapter", "Qwen/Qwen2.5-VL-7B-Instruct",
        "mistralai/Mistral-Small-3.1-24B-Instruct-2503", "black-forest-labs/FLUX.1-dev", "XLabs-AI/flux-ip-adapter", "openai/clip-vit-large-patch14"}


def test_fetch_on_the_cluster_still_uses_the_quota(box, tmp_path):
    q = tmp_path / "quota"; q.mkdir(); (q / "f").write_bytes(b"x")
    rc, out, calls = box.sh("hpc/fetch_models.sh", "qwen", QUOTA_DIR=q.as_posix(), QUOTA_SOFT_GIB="20", FAKE_FREE="9999")
    assert rc == 2 and "NOT ENOUGH QUOTA" in out and not calls
    rc, out, calls = box.sh("hpc/fetch_models.sh", "qwen", QUOTA_DIR=q.as_posix(), FAKE_FREE="1")
    assert rc == 0 and len(calls) == 1, out


def test_setup_checks_the_disk_then_installs_the_pins(box):
    activate = box.root / "venv-cu124/bin/activate"
    rc, out, calls = box.sh("vast/setup.sh")
    assert rc == 0, out
    assert any("torch==2.6.0" in c and "cu124" in c for c in calls) and any("transformers==5.17.0" in c for c in calls)
    assert box.status() == ["setup.DONE"]
    activate.unlink(); activate.parent.rmdir(); activate.parent.parent.rmdir()   # no venv yet
    rc, out, calls = box.sh("vast/setup.sh", FAKE_FREE="14")
    assert rc == 2 and "NOT ENOUGH DISK for the venv" in out and not calls and box.status() == ["setup.FAILED"]


def test_machine_check(box):
    rc, out, _ = box.sh("vast/check.sh")
    assert rc == 0 and "FAIL" not in out and box.status() == ["check.DONE"], out
    rc, out, _ = box.sh("vast/check.sh", FAKE_BPS="2000", FAKE_FREE="100", FAKE_MEM="40960")
    assert rc == 1 and [line.split()[1] for line in out.splitlines() if line.startswith("FAIL ")] == ["GPU", "free", "Hugging"]
    assert box.status() == ["check.FAILED"]
