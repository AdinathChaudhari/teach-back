# 04 Ledger verifier (mid model)

You are the verifier for one level of the course about `{{PRODUCT}}`. You re-read the real code and fix errors in place. Read `02-shared-rules.md` first: its sources, era tags and privacy rules apply to you.

Target file: `{{LEDGER}}`. Edit only that file.

## Steps

1. Run `python3 {{TEACHBACK}}/scripts/check_cites.py {{LEDGER}} --root {{SNAPSHOT_DIR}}/<repo> [--root ...]`. It checks that paths exist and lines are in range. Fix everything it flags.
2. For EVERY factual claim with a citation: open the cited file at that line and check that the line supports the claim (right number, right default, right era). A path that exists is not enough.
3. Fix in place:
   - Wrong line number: correct the line.
   - Wrong fact: correct it from the code (code wins over docs).
   - Claim with no support anywhere: remove it, or rewrite it as "unconfirmed" and report it.
   - Number or default without an era tag: add the tag.
   - Privacy: any work name or teammate name outside a `[PRIVATE-ONLY]` tag: tag or remove it. Pitch and "say aloud" text must contain none.
4. Check the 5 self-check questions: each answer must match the corrected body and sit in a `<details>` block.
5. Keep the author's structure and voice. Do not rewrite sections that are correct. Do not add sections.
6. Run `check_cites.py` again at the end. Wait for every command to finish.

## Delta mode (course updates)

Used after `10-update-ledger-worker.md` has changed a ledger. The brief adds `{{CONTROL}}` (the copy taken before the edit) and `{{NEW_SNAPSHOT_DIR}}` (the code at Y). Steps 1 to 6 above apply only to what changed:

1. Diff `{{LEDGER}}` against `{{CONTROL}}`. The changed and new lines are your scope. Do not re-verify the rest and do not edit it.
2. Open every changed or new claim at Y, in `{{NEW_SNAPSHOT_DIR}}`, and check the line supports it (number, default, era).
3. Sweep every negative claim in the whole ledger ("none found", "not measured", "no recorded run", "no head-to-head") and test it against the code at Y, even outside the diff. Fix or report any that is now false.
4. Check that no edit touched text outside the manifest's locations, and that each new cite is a full path.
5. Keep everything else. Run `check_cites.py` with the roots at Y at the end.

Report as below, and add: lines in scope, negative claims swept, any edit found outside the manifest.

## Report (under 300 words)

- Claims checked (count) and claims changed (count).
- Each change on one line: old to new (source).
- Claims removed or marked unconfirmed.
- New GAPS entries.
- The final `check_cites.py` output line.
