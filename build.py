"""
Rebuilds index.html by embedding data/er_visits_sample.csv into template.html.

Run this after editing data/er_visits_sample.csv (e.g. swapping in real data with the
same column headers) to regenerate the standalone dashboard file.

Usage:
    python3 build.py
"""
from pathlib import Path

ROOT = Path(__file__).parent
template = (ROOT / "template.html").read_text(encoding="utf-8")
csv_text = (ROOT / "data" / "er_visits_sample.csv").read_text(encoding="utf-8").replace("\r\n", "\n")

if "`" in csv_text:
    raise ValueError("CSV contains a backtick character, which would break the embedded "
                      "JS template literal in template.html. Remove or escape it first.")

output = template.replace("__CSV_DATA__", csv_text)
(ROOT / "index.html").write_text(output, encoding="utf-8")
print(f"Wrote index.html ({len(output):,} characters)")
