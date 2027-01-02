"""scripts/vast/p2.sh và ctrip.sh với python, nvidia-smi, uv, git giả: thứ tự bước, khóa protocol, các điểm dừng. Không tải gì, không cần GPU."""
import time
from datetime import datetime, timezone

import pytest

from test_vast_scripts import BASH, box  # noqa: F401

pytestmark = pytest.mark.skipif(BASH is None, reason="needs bash")


@pytest.fixture
def p2box(box):  # noqa: F811
    p = box.repo / "research/experiments/P2-design/protocol.md"; p.parent.mkdir(parents=True)
    p.write_text("**Trạng thái: KHÓA**\n", encoding="utf-8", newline="\n"); box.git("add", "-A"); box.git("commit", "-qm", "lock")
    (box.repo / "runs/p2/from_p1").mkdir(parents=True); (box.repo / "runs/p2/from_p1/manifest.json").write_text("{}", encoding="utf-8")
    (box.repo / "runs/p2/ids.json").write_text('{"ids": [], "rerun": ["C008", "C019"]}', encoding="utf-8"); box.p2_protocol = p
    return box


def test_needs_the_locked_protocol_and_the_pilot_data(p2box):
    (p2box.repo / "runs/p2/from_p1/manifest.json").unlink()
    rc, out, _ = p2box.sh("vast/p2.sh"); assert rc == 1 and "run_p2.py prepare" in out
    p2box.p2_protocol.write_text("**Trạng thái: NHÁP.** `KHÓA`\n", encoding="utf-8", newline="\n"); p2box.git("commit", "-qam", "draft")
    rc, out, calls = p2box.sh("vast/p2.sh"); assert rc == 1 and "protocol not locked" in out and not any("run_" in c for c in calls)


def test_first_call_ends_after_llm_even_without_new_expansions(p2box):
    rc, out, calls = p2box.sh("vast/p2.sh")                              # CTRIP_SCRIPT chưa đặt: ctrip.sh hỏng, chuỗi vẫn đi tiếp
    assert rc == 0 and "no new expansions" in out, out
    runs = [c for c in calls if "run_" in c]; assert runs[0].endswith("run_p2.py expansions")
    gen0 = [c for c in runs if " gen0 " in c]; assert len(gen0) == 5 and all("--ids C008,C019 " in c and "--contracts none" in c and "--refs-only-arm" in c for c in gen0)
    assert [c.split("run_p2.py ")[1] for c in runs[6:]] == ["llm", "check-llm"] and "P2_DONE ctrip base llm" in (p2box.root / "status/p2.DONE").read_text(encoding="utf-8")
    assert "stop2.md" in (p2box.root / "status/p2.WAITING").read_text(encoding="utf-8")


def test_images_need_the_approval(p2box):
    (p2box.root / "status").mkdir(exist_ok=True); (p2box.root / "status/p2.WAITING").write_text("x", encoding="utf-8")
    rc, out, calls = p2box.sh("vast/p2.sh", "round1"); assert (p2box.root / "status/p2.WAITING").exists() and rc == 1 and "P2_APPROVED=1" in out and not any("run_" in c for c in calls)
    rc, out, calls = p2box.sh("vast/p2.sh", P2_APPROVED="1"); assert rc == 0 and p2box.status() == ["p2.DONE"], out
    got = [c.split("run_p2.py ")[1] for c in calls if "run_p2.py" in c]
    gen = lambda n: [f"gen --round {n} --backend {b}" for b in ("sdxl", "flux")]  # noqa: E731
    assert got == ["check-llm", *gen(1), "eval --round 1", "select --round 1", *gen(2), "eval --round 2", "select --round 2", *gen(3), "eval --round 3", "report"]
    assert sum("run_staged.py gen1 --out runs/p2/base/" in c for c in calls) == 5


@pytest.mark.parametrize("fail,after,left", [("check-llm", "gen", ["p2.FAILED", "p2.WAITING"]), ("select --round 2", "--round 3", ["p2.FAILED"])])
def test_stop_points(p2box, fail, after, left):                         # lệnh giả thoát mã 1: ở select 2 đó là lỗi, không phải điểm chờ (mã 3)
    rc, _, calls = p2box.sh("vast/p2.sh", P2_APPROVED="1", FAIL_ON=fail)
    assert rc != 0 and not any(after in c for c in calls) and p2box.status() == left
    rc, _, calls = p2box.sh("vast/p2.sh", P2_APPROVED="1", ALLOW_LLM_CHECK="1", ALLOW_NO_REF_GAIN="1")
    assert rc == 0 and sum(c.endswith("--allow") for c in calls) == 2


def test_no_gain_from_photos_waits_for_a_person(p2box):
    stub = p2box.root.parent / "stubs/python"; s = stub.read_text(encoding="utf-8").replace("exit 1; } ;;", "exit 3; } ;;"); stub.write_text(s, encoding="utf-8", newline="\n")
    assert p2box.sh("vast/p2.sh", P2_APPROVED="1", FAIL_ON="select --round 2")[0] == 3 and p2box.status() == ["p2.FAILED", "p2.WAITING"]


# ------------------------------------------------------------------ Culture-TRIP: hai trần thời gian
@pytest.fixture
def ctrip(p2box):
    """Máy giả đã có repo và venv của Culture-TRIP; script nối chuỗi giả ghi C008 rồi ngủ SLEEP giây rồi ghi C019."""
    w = p2box.root / "ctrip"; (w / "Culture-TRIP/.git").mkdir(parents=True); (w / "venv/bin").mkdir(parents=True); stubs = p2box.root.parent / "stubs"
    for f, body in ((w / "venv/bin/python", 'case "$1" in --version) echo 3.11; exit;; esac\nwhile [ "$1" != --out ]; do shift; done\n'
                     'echo run >> "$CALLS"; echo {} > "$2/C008.json"; sleep "${SLEEP:-0}"; echo {} > "$2/C019.json"'),
                    (stubs / "ollama", 'echo "ollama $*" >> "$CALLS"; [ "$1" != serve ] || sleep 20'), (stubs / "git", 'echo "git $*" >> "$CALLS"')):
        f.write_text(f"#!/bin/bash\n{body}\n", encoding="utf-8", newline="\n"); f.chmod(0o755)
    f = p2box.root / "x.py"; f.write_text("", encoding="utf-8"); p2box.out = p2box.repo / "runs/p2/ctrip_new"
    p2box.ctrip = lambda **env: p2box.sh("vast/ctrip.sh", "C008,C019", CTRIP_SCRIPT=f.as_posix(), **env)
    return p2box


def test_ctrip_install_time_limit_counts_from_the_first_try(ctrip):
    rc, out, _ = ctrip.ctrip(CTRIP_INSTALL_S="0"); assert rc == 1 and "over the time limit" in out and ctrip.status() == ["ctrip.FAILED"]
    (ctrip.root / "ctrip/install_started").write_text(str(int(time.time()) - 1801), encoding="utf-8")
    rc, out, calls = ctrip.ctrip(); assert rc == 1 and "INSTALL FAILED" in out and "run" not in calls


def test_ctrip_normal_run_and_pins(ctrip):
    rc, out, calls = ctrip.ctrip(); assert rc == 0 and ctrip.status() == ["ctrip.DONE"], out
    assert any("checkout -q b6b2607" in c for c in calls) and any("transformers==4.57.1" in c for c in calls) and "ollama pull qwen2.5:14b" in calls
    (ctrip.root / "ctrip/install_started").write_text("0", encoding="utf-8")                                # đã cài xong: trần cài đặt không còn tác dụng
    rc, out, calls = ctrip.ctrip(); assert rc == 0 and not any(c.startswith("uv") for c in calls), out


def test_ctrip_run_time_limit_drops_both_prompts_for_good(ctrip):
    rc, out, _ = ctrip.ctrip(CTRIP_RUN_S="2", SLEEP="15")
    assert rc == 1 and "RUN over the time limit" in out and not list(ctrip.out.glob("C0*.json")) and (ctrip.out / "late_files/C008.json").exists(), out
    rc, out, calls = ctrip.ctrip(); assert rc == 1 and "went over its time limit before" in out and "run" not in calls


# ------------------------------------------------------------------ autostop
@pytest.fixture
def autostop(p2box):
    """vastai giả: ghi giờ dừng rồi giết autostop (máy tắt). run() trả (log, giây từ lúc bắt đầu tới lúc dừng hoặc None)."""
    st = p2box.root / "status"; st.mkdir(exist_ok=True); stub = p2box.root.parent / "stubs/vastai"
    stub.write_text('#!/bin/bash\n[ -z "${BAD_KEY:-}" ] || { echo "invalid key"; exit 1; }\ncase "$1" in stop) date +%s > "$STOPPED"; kill -9 "$MAIN";; *) echo ok;; esac\n', encoding="utf-8", newline="\n"); stub.chmod(0o755)
    wrap = p2box.repo / "scripts/vast/wrap.sh"                                                        # chạy tối đa MAX giây
    wrap.write_text('export MAIN=$$\n( sleep "$MAX"; kill -9 $$ ) >/dev/null 2>&1 &\nset -- "$(date -u +%FT%TZ)"; source scripts/vast/autostop.sh\n', encoding="utf-8", newline="\n")
    stopped = p2box.root / "stopped"

    def run(files=None, max_s=8, **env):
        for n, t in (files or {}).items(): (st / n).write_text(t, encoding="utf-8")
        t0 = int(time.time()); e = {"LIMIT_S": "1000", "GRACE_S": "3", "NOTICE_S": "2", "POLL_S": "1", "CONTAINER_ID": "1", "CONTAINER_API_KEY": "sekret", "VASTAI": stub.as_posix(), "STOPPED": stopped.as_posix(), "MAX": str(max_s)}
        p2box.sh("vast/wrap.sh", **{**e, **env})
        return (st / "autostop.log").read_text(encoding="utf-8"), int(stopped.read_text()) - t0 if stopped.exists() else None
    p2box.run = run; p2box.st = st
    return p2box


def notice_age(log):
    at = lambda w: next(datetime.strptime(x[:20], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc) for x in log.splitlines() if w in x)  # noqa: E731
    return (at("stopping (") - at("NOTICE")).total_seconds()


@pytest.mark.parametrize("files", [{"p2.DONE": "P2_DONE round3 eval3 report"}, {"p2.FAILED": "exit 1"}])
def test_autostop_after_the_end_or_a_crash(autostop, files):
    log, t = autostop.run(files, 20); assert t is not None and t >= 2 and notice_age(log) >= 2 and "sekret" not in log, log


@pytest.mark.parametrize("files", [{"p2.DONE": "P2_DONE ctrip base llm", "p2.WAITING": "read stop2.md"}, {"p2.FAILED": "exit 3", "p2.WAITING": "photos"}, {}])
def test_autostop_keeps_the_machine_while_a_person_decides(autostop, files):
    log, t = autostop.run(files); assert t is None and "stopping" not in log
    assert (autostop.st / "AUTOSTOP_NOTICE").exists() == bool(files) and "stop at" in (autostop.st / "AUTOSTOP").read_text(encoding="utf-8")


def test_autostop_hard_limit_also_while_waiting_but_with_notice(autostop):
    log, t = autostop.run({"p2.WAITING": "x"}, 25, LIMIT_S="6", NOTICE_S="3"); assert t is not None and t >= 6 and notice_age(log) >= 3, log


def test_autostop_late_start_still_gives_notice(autostop):
    log, t = autostop.run({"p2.WAITING": "x"}, 25, LIMIT_S="0", NOTICE_S="3"); assert t is not None and notice_age(log) >= 3, log


def test_autostop_refuses_a_bad_key(autostop):
    log, t = autostop.run(BAD_KEY="1"); assert "the key does not work" in log and t is None
