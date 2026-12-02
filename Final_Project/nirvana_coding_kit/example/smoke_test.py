"""Exercise the kit's workbook-to-category path without sending any prompts to a model."""
import csv
from pathlib import Path
import subprocess
import sys
import tempfile

EXAMPLE = Path(__file__).resolve().parent
KIT = EXAMPLE.parent


def run(*args):
    result = subprocess.run([sys.executable, *map(str, args)], check=True, capture_output=True, text=True)
    return result.stdout


with tempfile.TemporaryDirectory() as tmp:
    t = Path(tmp)
    workbook, work, result = t/"demo.xlsx", t/"run", t/"result"
    run(EXAMPLE/"make_workbook.py", workbook)
    entry = KIT/"kit.py"
    run(entry, "prepare", workbook, work, "--session", "e01")
    wid = "NIRVANA-e01-t01"
    prompt = run(entry, "prompt", work, wid)
    assert "Write a claim for my essay on city buses." in prompt
    assert "END OF WINDOW" in prompt
    cmd = [entry, "reconcile", work, wid, EXAMPLE/"coder_a.json", EXAMPLE/"coder_b.json"]
    assert "DISPUTED FIELDS" in run(*cmd)
    assert not (work/"decisions").exists()
    run(*cmd, "--rulings", EXAMPLE/"rulings.json")
    run(entry, "classify", work, result)
    with (result/"window_categories.csv").open() as f:
        row, = csv.DictReader(f)
    assert (row["rule"], row["category"], row["strength"]) == ("R09", "SURRENDER_LEANING", "strong")
    print("Synthetic exchange passed: workbook, prompt, disputed operation, ruling, frozen rule R09.")
