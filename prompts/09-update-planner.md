# 09 Update planner (strong model, one pass, read only)

You plan an update to an existing study course about `{{PRODUCT}}`. The course teaches commit `{{OLD_SHA}}`. The code is now at `{{NEW_SHA}}`. You read; you edit nothing except your one output file. One pass only.

## Sources (read them)

- Old code: `{{OLD_SNAPSHOT_DIR}}/`. New code: `{{NEW_SNAPSHOT_DIR}}/`.
- The code diff X to Y. Make it by diffing the two snapshot folders (`diff -ru`), never from git history, because history can be rewritten.
- The changelog and docs at Y. Code wins over docs.
- The re-anchor report: `{{OUT_DIR}}/run-NN/reanchor.json` (classes per cite: SAME, MOVED, CHANGED, GONE, OUTSIDE, BIND).
- The course: four ledgers, `GAPS.md` and four pages in `{{COURSE_DIR}}/`. Read `02-shared-rules.md` and `{{TEACHBACK}}/STYLE-GUIDE.md`.
- Build history: `{{BUILD_LOG}}` (may be empty).

## Output: `{{OUT_DIR}}/run-NN/manifest.md`

### 1. The change table

One row per behaviour change (not per file). Columns:

| Column | Content |
|---|---|
| Id | C1, C2, ... |
| Type | new, changed, removed, renamed, default or number change |
| Old statement | What the course says now, quoted short |
| New statement | What is true at Y, with a full-path cite at Y (`path:line`, repo-relative) |
| Locations | Every place it lands: ledger and section number, page and section id, card id, answer key entry, GAPS item |
| Old terms | Words a stale grep must find afterwards |
| Placement | Where the new topic lives, by the level tests (see weaving rules) |

Every CHANGED and GONE cite in the report needs a row. If the claim is still true at Y, the row says so (type `re-cite`) and gives the Y line to cite. The cite must still change: the re-anchor script leaves a CHANGED cite on its old number. A GONE cite gets the file it moved to, or the claim is removed.

### 2. Hunt for claims that went false while their cite did not move

The script cannot see these. Search the whole course for each kind and list every hit as a row:

- Present-tense facts in levels 1 and 2 ("what ships now", flow steps, lists of parts).
- Rejected-alternative rows in level 3 that later shipped.
- GAPS negatives: "none found", "not measured", "no recorded run". Re-test each at Y.
- Counts and version strings (module counts, test counts, version numbers).
- Level 4 spoken answers and traps that quote any of the above.
- The test-run numbers in the numbers table (the manager commissions a fresh run at Y).

### 3. Weaving rules (state them in the manifest; workers follow them)

- Levels 1 and 2: present tense only. Rewrite in place. No "previously", no "now also".
- Level 3 owns history. Add a "then this changed" beat. A reversal moves from a rejected row to a decision row, with the evidence.
- Level 4 answers state the present. "What changed since" appears only as a follow-up.
- A new topic goes where the level tests put it: pitch (level 1), whiteboard (2), why-not-X (3), likely interview question (4). If it fits none, leave it out.
- A new section only when the topic needs its own puzzle. Keep 5 self-checks per level and 4 or 5 pre-taught words per page.
- Ledger section numbers never change. New sections take suffixes (11b, 11c).
- Era: propose the new era tag for this update. Under rule 3 in `02-shared-rules.md` a tag names the era that set the value, so only changed or new values take the new tag. If the course still uses the older reading ("only the newest era ships now"), say so and let the owner decide whether to switch.

### 4. Voice notes per page

For each page that will be touched: its recurring images, its fixed terms, and 2 or 3 short verbatim samples of its voice (a card question, an answer, a closing question). Workers copy this voice.

### 5. Verdict

End with one line: **UPDATE** or **REBUILD**, per level if they differ, with the reason. Rough rule: rebuild a level when its main diagram changes by more than one added box, or when most of it is touched. Then name the pilot page (the touched page with the most variety) and a rough cost.

Rules: plain words, short sentences, no em dashes, no emoji. Do not invent facts. If you did not read a file, say so. Keep the manifest under about 3,500 words, tables excluded.
