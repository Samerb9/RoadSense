"""Every number in REPORT_ML.md must appear in a file written by the code (results/, models/) or in the config."""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "REPORT_ML.md"
NUMBER = re.compile(r"(?<![\w.])[+-]?\d[\d,]*(?:\.\d+)?(?:/\d[\d,]*)?%?")
# figure and table numbers, fold and setup names, model ids and section numbers are labels, not results
LABEL = re.compile(r"(?:Figure|Table|Tables|figures|fold|folds|Setup|M|B|E|Section|section|§|depth|seed)\s*$")


def _found(tok, text):
    """Whole-number match: '3.8' must not match inside '13.84' or '0.038'."""
    return re.search(rf"(?<![\d.]){re.escape(tok)}(?![\d]|\.\d)", text) is not None


def corpus():
    files = [p for p in (ROOT / "results").rglob("*") if p.suffix in (".md", ".json")]
    files += list((ROOT / "models").glob("*.md")) + list((ROOT / "models").glob("*.json"))
    files += [ROOT / "README.md", ROOT / "src" / "config.py"]
    text = "\n".join(p.read_text() for p in files if p.exists())
    return text, text.replace(",", "")


@pytest.mark.skipif(not REPORT.exists(), reason="no report yet")
def test_every_number_in_the_report_is_in_the_results():
    text, plain = corpus()
    missing = []
    for line in REPORT.read_text().splitlines():
        if line.startswith("#"):
            continue
        for m in NUMBER.finditer(line):
            tok = m.group(0)
            if LABEL.search(line[:m.start()]):
                continue
            if re.match(r"\s?ms\b", line[m.end():]):      # timings depend on the computer (E7 reruns differ)
                continue
            bare = tok.lstrip("+").rstrip("%")
            if _found(tok, text) or _found(bare, text) or _found(bare.replace(",", ""), plain):
                continue
            missing.append((tok, line.strip()[:90]))
    assert not missing, "numbers not found in results/models:\n" + "\n".join(f"{t!r}: {l}" for t, l in missing)
