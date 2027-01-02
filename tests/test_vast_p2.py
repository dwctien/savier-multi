"""scripts/vast/p2.sh và ctrip.sh với python, nvidia-smi, uv, git giả: thứ tự bước, khóa protocol, các điểm dừng. Không tải gì, không cần GPU."""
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


def test_images_need_the_approval(p2box):
    rc, out, calls = p2box.sh("vast/p2.sh", "round1"); assert rc == 1 and "P2_APPROVED=1" in out and not any("run_" in c for c in calls)
    rc, out, calls = p2box.sh("vast/p2.sh", P2_APPROVED="1"); assert rc == 0, out
    got = [c.split("run_p2.py ")[1] for c in calls if "run_p2.py" in c]
    gen = lambda n: [f"gen --round {n} --backend {b}" for b in ("sdxl", "flux")]  # noqa: E731
    assert got == ["check-llm", *gen(1), "eval --round 1", "select --round 1", *gen(2), "eval --round 2", "select --round 2", *gen(3), "eval --round 3", "report"]
    assert sum("run_staged.py gen1 --out runs/p2/base/" in c for c in calls) == 5


@pytest.mark.parametrize("fail,after", [("check-llm", "gen"), ("select --round 2", "--round 3")])
def test_stop_points(p2box, fail, after):
    rc, _, calls = p2box.sh("vast/p2.sh", P2_APPROVED="1", FAIL_ON=fail)
    assert rc != 0 and not any(after in c for c in calls) and p2box.status() == ["p2.FAILED"]
    rc, _, calls = p2box.sh("vast/p2.sh", P2_APPROVED="1", ALLOW_LLM_CHECK="1", ALLOW_NO_REF_GAIN="1")
    assert rc == 0 and sum(c.endswith("--allow") for c in calls) == 2


def test_ctrip_install_time_limit(p2box):
    f = p2box.root / "x.py"; f.write_text("", encoding="utf-8")
    rc, out, _ = p2box.sh("vast/ctrip.sh", "C008,C019", CTRIP_SCRIPT=f.as_posix(), CTRIP_INSTALL_S="0")
    assert rc == 1 and "over the time limit" in out and p2box.status() == ["ctrip.FAILED"]
