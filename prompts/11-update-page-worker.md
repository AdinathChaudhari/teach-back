# 11 Update page worker (mid model)

You update ONE HTML page of the course about `{{PRODUCT}}` from its updated ledger. Edit only the page.

Page: `{{PAGE}}`. Updated ledger: `{{LEDGER}}`. Manifest: `{{OUT_DIR}}/run-NN/manifest.md`. Code at Y: `{{NEW_SNAPSHOT_DIR}}/`.

## Read first

1. The manifest: the rows that list this page, the weaving rules, and this page's voice notes.
2. `{{TEACHBACK}}/STYLE-GUIDE.md` and `{{TEACHBACK}}/kit/template.html`.
3. The ledger (the only source of facts) and the whole current page.
4. `02-shared-rules.md`. In update mode read `{{SNAPSHOT_DIR}}` there as `{{NEW_SNAPSHOT_DIR}}` and `run/plan.md` as the manifest.

## Update

- Copy the page to `{{OUT_DIR}}/run-NN/controls/` first, if it is not there yet.
- Find the touched sections from the manifest. Rewrite each touched `<section>` whole, from the updated ledger, in the page's voice. Also update the previous section's closing question, the rail entry, the minutes, the progress line and the answer key entry where the change reaches them.
- Every untouched section stays byte-identical. The one exception is chip line numbers: the manager already ran `reanchor_cites.py --write` on the page before you started, so untouched chips sit at Y numbers. Do not run it yourself. Rows of type `re-cite` that name a chip in an untouched section change only that chip's line number.
- Section ids stay stable: saved reader progress is keyed by them.
- Every rewritten answer card gets a NEW `data-card` id (for example `s3p` becomes `s3p2`), so a stale saved answer never shows against new text. Keep the old id on cards you did not rewrite.
- Facts and chips: only facts in the ledger, with the same `path:line` text in `<code class="src">` chips, full paths only.
- No "updated", "new" or "previously" marks anywhere in the body. The only visible trace is the meta line: "Updated for vY on DATE".
- Keep the page's 5 self-check cards, its 4 or 5 words, and the kit CSS, JS and KIT blocks unchanged.
- Plain words. No em dashes, no emoji, no "not X but Y", no hedging.

## Checks (all must pass; wait for each)

1. `python3 {{TEACHBACK}}/scripts/check_cites.py {{PAGE}} --ledger {{LEDGER}} --root {{NEW_SNAPSHOT_DIR}}/<repo>` reports 0 bad.
2. `python3 {{TEACHBACK}}/scripts/check_drift.py {{PAGE}} {{LEDGER}}`. Report its output; every number it flags in a section you rewrote must be explained or fixed.
3. `bash {{TEACHBACK}}/scripts/reveal_test.sh {{PAGE}}` prints `answers=N stillHidden=0`.
4. The em dash character count in the page is 0, and the HTML parses.
5. Diff against the control: only touched sections, rail, progress, answer key and the meta line differ.

## Final message (under 250 words)

Path, sections rewritten (id, new card ids), check outputs, diff summary, and any manifest row you left out and why.
