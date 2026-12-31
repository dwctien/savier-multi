"""run_staged.py check-errors: the stop rule between llm and gen1 of the pilot."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

import run_staged  # noqa: E402


def _runs(root, n_error):
    """Two runs of 5 units; the first n_error units have a failed agent call, all others only a salvaged one."""
    out = []
    for r in range(2):
        d = root / f"r{r}"; ids = [f"C{i}" for i in range(5)]
        for i, pid in enumerate(ids):
            (d / pid).mkdir(parents=True)
            flag = "_error" if r * 5 + i < n_error else "_truncated"
            (d / pid / "stage1.json").write_text(json.dumps({"llm_flags": [{"flag": flag}, {"flag": flag}]}), encoding="utf-8")
        (d / "run.json").write_text(json.dumps({"ids": ids}), encoding="utf-8"); out += ["--out", str(d)]
    return out


def test_stops_only_above_20_percent(tmp_path, capsys):
    run_staged.main(["check-errors", *_runs(tmp_path / "a", 2)])                    # exactly 20% goes on
    assert "2/10" in capsys.readouterr().out
    three = _runs(tmp_path / "b", 3)
    with pytest.raises(SystemExit) as e:
        run_staged.main(["check-errors", *three])
    assert "more than 20%" in str(e.value.code)                                     # a message = exit status 1
    run_staged.main(["check-errors", *three, "--allow"])


def test_missing_llm_output_is_an_error(tmp_path):
    out = _runs(tmp_path, 0); (tmp_path / "r1/C4/stage1.json").unlink()
    with pytest.raises(FileNotFoundError):
        run_staged.main(["check-errors", *out])
