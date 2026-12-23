"""Merge one week's Keyword.com results into data.json.

Usage: python build.py incoming.json

incoming.json shape:
{
  "executions": [
    {"id": "36eac602-6057-...", "prompt": "...", "engine": "chatgpt_gui",
     "executed_at": "2026-12-07T03:00:04Z", "found": true, "rank": 2, "cited": false}
  ],
  "lenders": [{"name": "Gateway Capital Mortgage", "mentions": 13, "is_own": false}]
}
executions: every row from aiv_list_executions (domain 7402, timeframe 7d); "id" is its execution_id.
Week totals ADD answers not seen before (tracked by id in data["seen"]), so a pull that covers only
part of a week never shrinks that week (Q-063, Ryan 2026-12-18). Weeks saved before ids were kept
("legacy") are only replaced when the pull has at least as many answers for that engine.
lenders: every brand from aiv_competitors (domain 7402, timeframe 30d), current.mentions.
"""
import json
import sys
from datetime import datetime, timedelta, timezone

ENGINE = {"chatgpt_gui": "ChatGPT", "google_gemini_gui": "Gemini", "perplexity_gui": "Perplexity"}
NOT_LENDERS = {
    "FHA", "VA", "FEMA", "Fannie Mae", "Freddie Mac", "CFPB", "HUD", "Conventional", "Zillow",
    "Redfin", "Airbnb", "Realtor.com", "Florida Hometown Heroes", "Pinellas County",
    "Pinellas County Housing Finance Authority", "USDA", "Florida Housing Finance Corporation", "City of St. Petersburg",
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

    # Week totals: add answers not already counted (by execution id), per week and engine.
    def key(r):
        k = r.get("id")
        return (str(k) if k not in (None, "") else f'{r["prompt"]}|{r["engine"]}|{r["executed_at"]}')[:36]
    by_week = {}
    for r in rows:
        by_week.setdefault(week_of(r["executed_at"]), []).append(r)
    runs = {r["week"]: r for r in data["runs"]}
    seen = data.setdefault("seen", {})
    weeks = {}
    for w, wrows in by_week.items():
        run = runs.setdefault(w, {"week": w, "engines": {}})
        legacy = w not in seen and bool(run["engines"])
        ids = set(seen.get(w, []))
        if legacy:
            inc = {}
            for r in wrows:
                e = inc.setdefault(ENGINE[r["engine"]], {"named": 0, "answers": 0})
                e["answers"] += 1
                e["named"] += 1 if r["found"] else 0
            for eng, tot in inc.items():
                have = run["engines"].get(eng, {"answers": 0})
                if tot["answers"] >= have["answers"]:
                    run["engines"][eng] = tot
                else:
                    print(f"Kept week {w} {eng}: {have['answers']} saved answers, pull has only {tot['answers']}.")
            ids |= {key(r) for r in wrows}
        else:
            for r in wrows:
                k = key(r)
                if k in ids:
                    continue
                ids.add(k)
                e = run["engines"].setdefault(ENGINE[r["engine"]], {"named": 0, "answers": 0})
                e["answers"] += 1
                e["named"] += 1 if r["found"] else 0
        seen[w] = sorted(ids)
        weeks[w] = run["engines"]
    data["runs"] = sorted(runs.values(), key=lambda r: r["week"])
    keep = {r["week"] for r in data["runs"]}
    data["seen"] = {w: v for w, v in seen.items() if w in keep}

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

    data["updated"] = max(data.get("updated", ""), max(r["executed_at"] for r in rows))
    # When this script last ran. "updated" is the age of the answers; the Bot Board needs the run itself (Q-127).
    data["refreshed"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    json.dump(data, open("data.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    named = sum(1 for r in newest.values() if r["found"])
    print(f"Updated: {len(rows)} answers, {len(newest)} question-engine cells, {named} named. Weeks: {sorted(weeks)}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "incoming.json")
