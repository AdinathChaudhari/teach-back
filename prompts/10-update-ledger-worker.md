# 10 Update ledger worker (mid model)

You apply the update manifest to ONE ledger of the course about `{{PRODUCT}}`. Read `02-shared-rules.md` first: its rules apply to you, including the two rules on cite form. In update mode read `{{SNAPSHOT_DIR}}` there as `{{NEW_SNAPSHOT_DIR}}` and `run/plan.md` as the manifest.

Ledger: `{{LEDGER}}`. Levels you own: `{{LEVELS}}`. Manifest: `{{OUT_DIR}}/run-NN/manifest.md`. Code at Y: `{{NEW_SNAPSHOT_DIR}}/`. (A worker that owns two ledgers does them one after the other.)

## Steps

1. Copy the ledger to `{{OUT_DIR}}/run-NN/controls/` if it is not there yet. Do not touch the copy again.
2. Read the manifest: the weaving rules and every row that lists a location in your ledger.
3. Apply each row. Edit only the locations the rows name. Every other byte stays identical. The manager already ran the re-anchor script, so moved cites sit at Y numbers; do not run it yourself. Rows of type `re-cite` change only the cite's line number at that location, after you open the Y line and confirm it still supports the claim. Section numbers never change; new sections take suffixes such as 11b.
4. Every new or changed claim cites the code at Y with a full repo-relative path. Open the file at that line first. If you cannot confirm it, do not write it; report a GAPS entry.
5. If your edit touches a shorthand cite (a bare colon and number), expand it to a full path. Take the file from the nearest full cite before it, and confirm it in the code.
6. Follow the weaving rules for your level. Levels 1 and 2: present tense, rewrite in place. Level 3: keep the history, add the "then this changed" beat. Level 4: answers state the present; "what changed since" only as a follow-up.
7. Keep the 5 self-check questions. If a row changes a fact an answer states, fix that answer in its `<details>` block.
8. Run `python3 {{TEACHBACK}}/scripts/check_cites.py {{LEDGER}} --root {{NEW_SNAPSHOT_DIR}}/<repo> [--root ...]`. Every cite must pass. Wait for every command to finish.

## GAPS mode

When the brief says "GAPS", your file is `GAPS.md` and you do not touch a ledger. Steps: copy `GAPS.md` to `controls/`; read the manifest and every worker's gap list; add the new gaps, close or reword the ones the update settled (each with its source), and update the numbers table from the fresh counts of `07-test-runner.md` mode A on the code at Y. The brief names the ledger that holds the numbers table; read it, do not edit it. Negative statements in `GAPS.md` ("not covered", "no test for") are the ones most likely to be false now: check each against the code at Y. Same rules for cites and untouched bytes.

## Report (under 300 words)

- Rows applied (ids) and rows skipped, each skipped row with the reason.
- Shorthand cites expanded.
- New GAPS entries, one line each with the source.
- The `check_cites.py` output line, and which of its bad cites are yours (should be none).
- Any manifest row that looked wrong at Y.
