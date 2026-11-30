"""Merge one week's Keyword.com results into data.json.

Usage: python build.py incoming.json

incoming.json shape:
{
  "executions": [
    {"prompt": "...", "engine": "chatgpt_gui", "executed_at": "2026-12-07T03:00:04Z",
     "found": true, "rank": 2, "cited": false}
  ],
  "lenders": [{"name": "Gateway Capital Mortgage", "mentions": 13, "is_own": false}]
}
executions: every row from aiv_list_executions (domain 7402, timeframe 7d).
lenders: every brand from aiv_competitors (domain 7402, timeframe 30d), current.mentions.
"""
import json
import sys
from datetime import datetime, timedelta, timezone

ENGINE = {"chatgpt_gui": "ChatGPT", "google_gemini_gui": "Gemini", "perplexity_gui": "Perplexity"}
NOT_LENDERS = {
    "FHA", "VA", "FEMA", "Fannie Mae", "Freddie Mac", "CFPB", "HUD", "Conventional", "Zillow",
    "Redfin", "Airbnb", "Realtor.com", "Florida Hometown Heroes", "Pinellas County",
    "Pinellas County Housing Finance Authority", "USDA", "Florida Housing Finance Corporation",
}
ET = timezone(timedelta(hours=-5))  # Eastern standard time; week buckets only


def week_of(ts):
    d = datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(ET).date()
    return (d - timedelta(days=d.weekday())).isoformat()


def main(path):
    inc = json.load(open(path, encoding="utf-8"))
    data = json.load(open("data.json", encoding="utf-8"))
    rows = [r for r in inc["executions"] if r.get("engine") in ENGINE]
    if not rows:
        sys.exit("No executions in the incoming file; nothing changed.")

    # Week totals: every answer in each week, per engine.
    weeks = {}
    for r in rows:
        e = weeks.setdefault(week_of(r["executed_at"]), {}).setdefault(ENGINE[r["engine"]], {"named": 0, "answers": 0})
        e["answers"] += 1
        e["named"] += 1 if r["found"] else 0
    runs = {r["week"]: r for r in data["runs"]}
    for w, engines in weeks.items():
        runs[w] = {"week": w, "engines": engines}
    data["runs"] = sorted(runs.values(), key=lambda r: r["week"])

    # Newest answer per question and engine replaces that cell in the grid.
    newest = {}
    for r in rows:
        k = (r["prompt"], ENGINE[r["engine"]])
        if k not in newest or r["executed_at"] > newest[k]["executed_at"]:
            newest[k] = r
    grid = {g["q"]: g for g in data["latest"]}
    for (q, eng), r in newest.items():
        g = grid.setdefault(q, {"q": q})
        g[eng] = {"named": bool(r["found"]), "rank": r["rank"] if r["found"] else None, "cited": bool(r["cited"])}
    data["latest"] = list(grid.values())

    if inc.get("lenders"):
        ls = [l for l in inc["lenders"] if l["name"] not in NOT_LENDERS]
        ls.sort(key=lambda l: -l["mentions"])
        data["lenders"] = [{"name": l["name"], "mentions": l["mentions"], "is_own": bool(l.get("is_own"))} for l in ls[:11]]

    data["updated"] = max(r["executed_at"] for r in rows)
    json.dump(data, open("data.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    named = sum(1 for r in newest.values() if r["found"])
    print(f"Updated: {len(rows)} answers, {len(newest)} question-engine cells, {named} named. Weeks: {sorted(weeks)}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "incoming.json")
