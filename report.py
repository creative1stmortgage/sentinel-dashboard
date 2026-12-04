"""Add or replace one AEO Monday Loop report in data.json.

Usage: python report.py report.json

report.json shape (every value is text):
{
  "week": "2026-12-07",
  "summary": "Short read on the numbers vs last week.",
  "moved": "Which past fix moved or did not.",
  "next_gap": "The question the loop picked.",
  "brief": "The brief's file name in the brain's raw folder.",
  "waiting": "One open ask for Ryan per line. Empty if none."
}
One report per week: a second report for the same week replaces the first.
The page is public. No borrower names, no client details, nothing about keys or security.
"""
import json
import re
import sys

FIELDS = ["week", "summary", "moved", "next_gap", "brief", "waiting"]
KEEP = 26  # about six months of Mondays


def main(path):
    rep = json.load(open(path, encoding="utf-8"))
    week = str(rep.get("week", ""))
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", week):
        sys.exit("report.json needs a week like 2026-12-07; nothing changed.")
    if not str(rep.get("summary", "")).strip():
        sys.exit("report.json needs a summary; nothing changed.")
    clean = {k: str(rep.get(k, "") or "").strip() for k in FIELDS}
    data = json.load(open("data.json", encoding="utf-8"))
    loop = {r["week"]: r for r in data.get("loop", [])}
    loop[week] = clean
    data["loop"] = sorted(loop.values(), key=lambda r: r["week"])[-KEEP:]
    json.dump(data, open("data.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"Loop report saved for week {week}. Reports kept: {len(data['loop'])}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "report.json")
