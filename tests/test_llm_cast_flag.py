"""The pixel_values cast is opt-in: the default MistralVL path stays the paper's."""
import ast
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_mistralvl_cast_pixels_defaults_off():
    tree = ast.parse((ROOT / "savier/llm.py").read_text(encoding="utf-8"))
    init = next(f for c in ast.walk(tree) if isinstance(c, ast.ClassDef) and c.name == "MistralVL"
                for f in c.body if isinstance(f, ast.FunctionDef) and f.name == "__init__")
    names = [a.arg for a in init.args.args]
    defaults = dict(zip(names[len(names) - len(init.args.defaults):], init.args.defaults))
    assert isinstance(defaults["cast_pixels"], ast.Constant) and defaults["cast_pixels"].value is False


def test_run_staged_llm_has_cast_flag():
    out = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "scripts/run_staged.py"), "llm", "--help"],
                         capture_output=True, text=True, check=True).stdout
    assert "--llm-cast-pixels" in out
