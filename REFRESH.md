# Refreshing the Sentinel dashboard

This folder is the public copy of the Sentinel dashboard that sits inside GHL:
https://creative1stmortgage.github.io/sentinel-dashboard/

The page is public. Nothing goes in data.json that a stranger shouldn't read: no borrower
names, no client details, nothing about keys or security.

## Weekly refresh (the "Sentinel dashboard weekly refresh" task, Tuesdays 9 AM)

1. Pull the week's results from Keyword.com (domain 7402): aiv_list_executions for 7 days,
   aiv_competitors for 30 days. Save them as incoming.json in the shape build.py describes, with each row's execution_id as "id".
   A pull that covers only part of a week now adds to that week instead of replacing it (Q-063, 2026-12-18).
2. Run `python build.py incoming.json`.
3. Add the newest AEO Monday Loop report (added 2026-12-04, Ryan asked for the report on this page):
   - The Monday loop saves its report in the Second Brain raw folder in Google Drive as
     `YYYY-MM-DD-claude-aeo-loop-report.md`. It may have been moved to raw/processed. Find the
     newest one by title with the Drive connector (title contains `claude-aeo-loop-report`).
   - Copy the JSON block from that file into report.json in this folder.
   - Run `python report.py report.json`.
   - If there is no new report since the last refresh, skip this step. Do not write one yourself.
4. Commit data.json and push to main. The page updates a minute or two later.
   Pull first (Ryan, 2026-12-12): before you push, run git pull --rebase. If data.json conflicts because a cloud backup already refreshed the page, keep whichever copy has the newer "updated" time, then push.

`report.json` and `incoming.json` are scratch files and stay out of git.
