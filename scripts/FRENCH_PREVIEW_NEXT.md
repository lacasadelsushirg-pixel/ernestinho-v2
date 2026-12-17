# Four-locale pilot checkpoint - 2026-12-16

Base: production bff1c4272a6043616b9b3f6029769cda38d65223. The earlier work/rocinha-localization-20261214 branch remains untouched; its protected Rocinha HTML differs from the published snapshot. This pilot uses the clean production parent to avoid importing that unrelated content violation.

Implemented: an explicit --french-preview mode in scripts/build_multilingual.mjs, enabled only with --full, --routes=... and a separate EC_DIST_ROOT. It adds FR targets from existing historical counterparts (not Spanish fallback), renders noindex/nofollow French candidates, preserves their body byte-for-byte and copies their localized assets. Missing historical candidates fail closed. Preview mode cannot touch the live tree and never creates a public sitemap.

Example isolated evaluation on a real checkout (do not deploy):
  EC_DIST_ROOT=/tmp/ernestinho-fr-preview EC_LIVE_ROOT=/tmp/ernestinho-live-fixture node scripts/build_multilingual.mjs --full --routes=/,/guia/aeropuertos/,/guia/dinero/,/transportes/ --french-preview

Executed locally against files retrieved from the exact production commit:
- node --check scripts/build_multilingual.mjs: PASS
- node --test scripts/test_french_preview.mjs: 5 tests PASS, four actual French historical candidates rendered and their complete body verified as identical.
- python3 scripts/check_frozen_pages.py: 246 historical discrepancies, matching the already documented historical drift. No approved hashes altered.
- node scripts/guard_approved_content.mjs: PASS, 586 protected source pages intact and 10 shared assets pinned.

No full browser build or publication performed, no new fully translated/indexable URLs claimed. The 4 candidates are historical and must undergo complete comparison to current ES source, localized media, links, runtime language handling, metadata and pricing. Next: extend the candidate registry by content ID/source hash, review translation coverage, fix per-route FR navigation and reciprocal hreflang, then run isolated full generator QA. Do not change protected runtime assets, approve drift, or publish without owner-authorized review and the existing gates.

## Checkpoint 2026-12-17 — historical candidate batch

Production base checked against bff1c4272a6043616b9b3f6029769cda38d65223; work branch parent 66e7ac669fa3386ed154ba1377a398379379f07a. No protected source, guard, snapshot, workflow or live HTML edited.

Implemented in the common generator: central four-locale route configuration; real historic FR canonical + explicit ES counterpart association (head hreflang or historical language-switch anchor), with conflicting or absent candidates isolated; explicit review inventory with content ID, source/candidate hashes, per-locale routes, translation/QA/deployment/Google index status, original ES and FR literal media (including srcset, CSS URLs and lazy attributes), script/style references, links and captions. FR output stays noindex/nofollow and has no public sitemap. Retains the original FR route even if it differs from the ES slug. No Spanish fallback.

Local verification on retrieved exact work-branch files (722 files): node --check both modules PASS; node --test scripts/test_french_preview.mjs 9/9 PASS; all 113 actual FR historical candidates (100 gastronomía, 11 guía, 1 transportes, 1 home) emitted independently with identical body and literal resource references. Content gate PASS: 586 protected pages, 10 critical assets. check_frozen_pages.py detected exactly the existing 246 historical discrepancies; before/after report identical. No new changes to protected files. Local runtime went offline after tests (409 environment_offline), so tested patch was reconstructed from the recorded edits through GitHub, not re-executed after reconstruction. Browser smoke was attempted: /usr/bin/chromium resolves to a wrapper but /usr/lib/chromium/chromium is absent; bundled Playwright Chromium also absent. No full browser build, actual image-load, translation completeness or live reciprocal hreflang verification; 0 newly translated pages certified and 0 new live URLs. Existing production deployment unchanged. Next action: exact-commit CI/working browser QA and structural/language parity for these 113 historical candidates, starting with commercial and guide routes; recover verified memory selectively for missing candidates. Do not publish until full QA and required human protection review.

### CI follow-up
Draft PR #132 runs existing protected-content workflow without deployment. Run 50073359032 passed immutable approved baseline and completed the actual incremental build, then failed the existing log-contract assertion in qa_hostinger_incremental_plan.mjs: expected 'Build mode: incremental; rendering 9 of 3612 locale pages'. Restored truthful incremental log using the actual prior base-locale route count (excludes legacy FR entry), without modifying the QA or gate; next CI must pass remaining assertions. Petrópolis preview QA run 50073359045 passed. No production changes.

Follow-up: existing CI runs 50081895507 (Protect approved content) and 50081895440 (Petrópolis preview) both passed on 924c271c382494a35d7ad84d5f7e3228437b0637; the real incremental build passed all original assertions (9 of 3612 rendered, 3588 indexable, historic FR and unrelated EN preserved). Added separate four-locale preview CI test *after* every original incremental assertion, without changing existing checks or workflows. It runs all candidate tests, a six-source/four-locale isolated build (five available FR, one missing), compares exact body/resource hashes and verifies noindex, then intercepts browser requests to local preview assets. No external image-load claims and no deployment. Await new CI result.
