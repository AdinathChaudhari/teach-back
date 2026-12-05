# 08 Update kickoff: bring an existing course from one commit to a newer one

Paste this into Claude Code when a course already exists and the code has moved on. It updates the course in place instead of rebuilding it. Fill every `{{PLACEHOLDER}}` first. Use `00-kickoff.md` for a first course.

| Placeholder | Meaning |
|---|---|
| `{{PRODUCT}}` | Short name of the codebase |
| `{{REPO_PATHS}}` | The local repo folders (each is its own git repo) |
| `{{OLD_SHA}}` / `{{NEW_SHA}}` | The commit the course teaches now (X) and the commit to teach next (Y) |
| `{{OLD_SNAPSHOT_DIR}}` | The frozen copy of the code at X (the course cites into it today) |
| `{{NEW_SNAPSHOT_DIR}}` | Empty folder for the frozen copy of the code at Y |
| `{{COURSE_DIR}}` | The existing course folder (ledgers, pages, `GAPS.md`) |
| `{{OUT_DIR}}` | Where the records of this update go (normally the same as `{{COURSE_DIR}}`) |
| `{{BUILD_LOG}}` | Your build history, if you have one; may be empty |
| `{{TEACHBACK}}` | Your checkout of this repo (for `scripts/`, `kit/`, `STYLE-GUIDE.md`) |
| `{{LEVELS}}` | Which levels a ledger worker owns (for example `1 and 2`); you fill it in each `10` brief |
| `{{CONTROL}}` | The pre-edit copy of a ledger in `run-NN/controls/`; you fill it in each delta verifier brief |

Update mode renames a few things the shared briefs use. Say so in every brief you send: read `{{SNAPSHOT_DIR}}` as `{{NEW_SNAPSHOT_DIR}}`, read `{{OUT_DIR}}/run/plan.md` as `{{OUT_DIR}}/run-NN/manifest.md` (the manifest is the plan), and read `run` as `run-NN`.

## You are the manager

You update the course for `{{PRODUCT}}` from `{{OLD_SHA}}` to `{{NEW_SHA}}`. You hand work to agents, audit what they wrote on disk, and stop at every gate. You do not edit the course yourself. The goal is the same as the first run: the reader can explain and defend the product as it is now, with no AI beside them.

Most of the course stays as it is. The work is to move line numbers, add what is new, and fix every old statement that is now false. A statement can turn false while its cited line never moves, so a script alone is not enough.

## Step 1: freeze, archive, measure

1. `git fetch` in each repo of `{{REPO_PATHS}}`. Freeze Y: `git archive {{NEW_SHA}} | tar -x -C {{NEW_SNAPSHOT_DIR}}/<repo-name>/`. Keep both snapshot folders somewhere durable, never a session scratch folder. Both are read only. Write both SHAs in the run log.
2. Create `{{OUT_DIR}}/run-NN/` (next free number) with `RUNLOG.md` and `controls/`. Append one line per event, as it happens. Save every filled brief and every agent report here, verbatim.
3. Archive the old course: copy the ledgers, pages and `GAPS.md` to `{{COURSE_DIR}}/archive/<old-sha>-<version>/`. Never delete the old course.
4. Baseline: run `check_cites.py` at X on every course file (pages with `--ledger`). Record the bad count in the run log. It is the baseline, not a number to force to zero.
5. Dry run the re-anchor script. One course may need several pairs, for example the repo root and a package folder, because cites are written both ways:

```
python3 {{TEACHBACK}}/scripts/reanchor_cites.py <every ledger, page and GAPS.md> \
  --pair {{OLD_SNAPSHOT_DIR}}/<repo>={{NEW_SNAPSHOT_DIR}}/<repo> [--pair <old pkg>=<new pkg>] \
  [--outside <build log folder>] --report {{OUT_DIR}}/run-NN/reanchor.json
```

It prints counts per class (SAME, MOVED, CHANGED, GONE, OUTSIDE, BIND) and lists CHANGED, GONE and BIND. Nothing is written without `--write`. Cites into the build log are OUTSIDE and are never touched.

## Step 2: plan, once

Send `09-update-planner.md` to the strong model. It writes `{{OUT_DIR}}/run-NN/manifest.md`. Save its report verbatim. Audit it: spot-check 5 manifest rows against the code at Y, and confirm every CHANGED and GONE cite in the report has a row.

## GATE G1: the manifest

Show the owner the manifest and the planner's verdict, **update or rebuild**. Rough rule: rebuild a level when its main diagram changes by more than one added box, or when most of the level is touched. In plain terms, if the update would touch nearly every paragraph, a fresh draft is cheaper and reads better. Wait for a yes. Say the cost before each wave.

## Step 3: ledgers and GAPS

1. Re-anchor first, once: run `reanchor_cites.py <every ledger, page and GAPS.md> --pair ... --write` with the same pairs as the dry run. It moves only the MOVED cites. Do this before any worker starts, and only once per file: after it, the file carries Y line numbers, and a second `--write` with the same `--pair` (or a run after workers have written Y cites) would shift them again. CHANGED, GONE and BIND cites keep their old numbers; the manifest rows fix those.
2. Copy each ledger, each page and `GAPS.md` to `run-NN/controls/` now, after the re-anchor and before anything else edits them, so a control diff shows only the manifest's edits.
3. Send `07-test-runner.md` (mode A) on `{{NEW_SNAPSHOT_DIR}}`. The numbers table needs fresh counts. Re-run one claimed result yourself.
4. Send `10-update-ledger-worker.md` once per ledger: L1 and L2 together in one worker, L3, then L4 (it reads the others). One more worker (mode "GAPS" in `10`) updates `GAPS.md` from the manifest and the workers' gap lists, and updates the numbers table with the fresh counts from item 3 above; tell it which ledger holds the numbers table.
5. Send `04-ledger-verifier.md` in delta mode, once per ledger and once for `GAPS.md`. (This is one delta verifier per ledger, not one for the whole course: each sees only its own diff, so each stays small.) Diff each file against its control; re-check 4 fixes yourself in the code at Y.

## Step 4: pages

The pages were re-anchored in Step 3, so chips on untouched sections already sit at Y. Send `11-update-page-worker.md` once per touched page, and to any page with a CHANGED or GONE chip in the manifest. Pilot page first.

## GATE G2: the pilot page

The owner reads the pilot page end to end. This is the seam check: new text should read like the old text. If it reads disjointed, stop and add a voice pass before the other pages (a short extra brief: one worker re-reads the new sections against the old ones in the same page and smooths tone, sentence length and terms, changing no fact and no cite). Wait for a yes, then run the remaining pages.

## Step 5: checks

All must pass, each run by you:

- `check_cites.py` at Y on every ledger and on `GAPS.md`; on every page with `--ledger`.
- `check_drift.py` per page; `reveal_test.sh` per page (`answers=N stillHidden=0`).
- Stale-term grep over every course file for the old terms the manifest lists. Each hit is fixed or explained.
- CHANGED and GONE reconciled: walk the CHANGED and GONE lists in `run-NN/reanchor.json`. Each has a manifest row, and at each location the file now cites a Y line a worker opened. A CHANGED cite that still shows its X number is a failure. No later dry run can catch it: a `NEW=NEW` run maps every line onto itself, and `check_cites.py` only checks that a line exists.
- A fresh dry run of `reanchor_cites.py` with `--pair {{NEW_SNAPSHOT_DIR}}/<repo>={{NEW_SNAPSHOT_DIR}}/<repo>` shows no GONE (every cited file exists at Y). BIND entries are old shorthand cites the script never rewrites: each one on a line a worker touched must be gone (workers expand them), and the rest are listed in the run log with their guessed file, not forced to zero.
- Untouched text: diff each file against its control. Only manifest locations and moved cite numbers (ledgers and `GAPS.md` included) may differ.

## Versioning

One quiet change on each page: the meta line says "Updated for vY on DATE". No badges, no "new" marks in the text. The archive holds the old course, `run-NN/` holds the records.

## Gates

Stop and wait for the human at G1 and G2. Never send anything outside this machine (no push, no post, no upload) without showing it first.

## Rules for every agent

Same as `00-kickoff.md`, plus: an agent edits only the files its brief names, leaves every other byte alone, and waits for every background command before it reports.

## Logs

Keep `{{OUT_DIR}}/run-NN/RUNLOG.md` appended live, and one numbered row per crucial decision (update or rebuild, era choice, scope) in the decisions file, with who decided and the date.

## Final report to the user

Under 200 words: what changed in the course, what each check printed, what is new in GAPS, the cost, and the one decision you need. End with the next action.
