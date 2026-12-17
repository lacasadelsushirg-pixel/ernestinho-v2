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


## 2026-12-17 — independent live recovery planner, no deploy

The protected CI run 50085558321 and Petrópolis run 50085557945 both completed successfully on e4460bcaf. Preserved all candidate/guard updates from that HEAD. The live Hostinger shell is available for safe read-only tasks (Node 24, Python, Git). Verified actual manifest bff1c4272: 3612 routes, 3588 listed indexable rows (1196 in each base locale), root sitemap 3588 distinct locs, /fr/sitemap.xml 175 distinct locs. All 175 FR URLs match the current canonical content IDs and have files on disk; 1021 canonical FR files missing, no sitemap orphans/unlisted FR files found. That is 3763 sitemap-listed files, NOT new pages, verified HTTP responses or Google indexation. Historical FR release 07925858921569f9dc0e96e577315df18a144b3a root sitemap also lists 175. Reuse selectively.

Added read-only scripts/plan_locale_recovery.py, optional --recovery-plan generator entry, and unit tests integrated after existing CI checks. The planner reconciles actual manifest + both sitemaps, groups by stable canonical path for this live baseline, checks file presence, prioritizes commercial pages, emits review/recovery batches, optionally hashes actual files and inspects HTML with stdlib parser; stable continuation cursor requires matching baseline commit. No files/guards changed by planner. Noncanonical historical FR slugs are handled by the existing historical pilot and must remain reviewed rather than inferred from the live planner. No certification or promotion.

Examples:
  python3 scripts/plan_locale_recovery.py --root /path/to/live-mirror --summary --sample
  python3 scripts/plan_locale_recovery.py --root /path/to/live-mirror --summary --counts-only --inspect-batch review --batch-size 30
  EC_LIVE_ROOT=/path/to/live-mirror node scripts/build_multilingual.mjs --recovery-plan --recovery-inspect=recovery --recovery-batch-size=30
  EC_LIVE_ROOT=/path/to/live-mirror node scripts/build_multilingual.mjs --recovery-plan --recovery-inspect=recovery --recovery-batch-size=30 --recovery-after=/barrios/botafogo-urca/ --recovery-expected-commit=bff1c4272a6043616b9b3f6029769cda38d65223

Read-only execution of exact planner code against live Hostinger tree; 10 sample groups / 38 files parsed / two FR missing. FR home 1829 body-node chars vs ES 3933; links 23 vs 62; resource refs 24 vs 54 (triage, not a proof of omission or asset loss, dynamic resources not fully measured).
- Review batch: 30 FR-listed groups, 120 files, 90 hreflang warnings (three base locales lack reciprocal FR); no parser errors; 0.970 s; 882 ES long body node occurrences, 693 unique, 189 repeated.
- Recovery batch: 30 FR-missing groups, 90 files, 30 missing FR, no parser errors; 0.806 s; 747 / 578 / 169.
- Cursor test next FR-missing batch: 90 files, 30 missing FR; 0.847 s; 794 / 532 / 262. First /barrios/botafogo/, last /barrios/tijuca/.
- 4 Python unit tests pass (temporary fixture, no production file modifications); rebased complete generator source passed Node 24 syntax check. New exact-commit CI pending.
- Times measure static triage only, NOT translation or build. No new translations certified, no new URLs published. Next: actual context-aware segment extraction and verified memory resolution; benchmark Apache-2.0 OPUS-MT es-fr in free standard GitHub runner and verify other pairs individually. Compare FR candidate layouts and dynamic assets against baseline, especially home/tours, then promote only QA-passed groups. Existing four-locale preview now passes prior CI; do not bypass guard.



### Live HTTP and selective memory follow-up (2026-12-17)
CI on 9e32148e2c8ae60ce1ba552a62c3a20a790659be: Protect approved content run 50112046788 and Petrópolis preview 50112046730 both SUCCESS. Prior run 50085558321 logs verified: 113/113 historical candidates with unchanged body/literal assets; 23 local HTML routes in isolated six-source preview (5 FR present, one FR missing isolated), browser smoke passed, live sentinel unchanged; 29 external requests not fetched, 13 local references absent from selected fixture; not full asset/translation verification.

Hostinger HTTP GET on five groups (home, Full Day Río, private transfer, money guide, AP805) x ES/PT-BR/EN/FR: 19 HTTP 200 at exact expected URL and response bytes SHA-256 matched on-disk files, FR private transfer 404 as expected absent. All old, no new publication. No Google indexation claims.

Added scripts/reconcile_translation_memory.py (no writes, reuse existing control registry, do not duplicate it; --emit-candidates is unapproved review data) and two fixture tests. Exact script executed with selected existing draft entries from work/translation-control-master/TRANSLATION_MEMORY.json via stdin, against current live Hostinger ES HTML. Seven missing-FR routes, 301 unique per-route candidate keys, 273 exact current text/attribute node matches, 9 conflicting keys isolated, 6 exact source SHA-256 matches. Route counts:
- Adega da Velha 29/43 (9 conflicts; recorded source hash missing)
- Oteque 37/47 (hash matches)
- Coisas de Bamba 47/47 (hash matches; PR130 draft)
- Iraja Redux 61/61 (hash matches)
- Talho Capixaba Ipanema 42/42 (hash matches)
- Plage Café 19/20 (hash matches)
- Boa Praça Leblon 38/41 (hash matches)
These are candidate-memory matches, NOT full page coverage or approved strings. Confirm context, shared UI and dynamic components before use. All 7 FR files absent; zero translated/pages published. Two memory regression tests pass (temporary fixture; conflict, source hash, scope and unchanged file). Added to existing CI, no new workflow or writer.
  python3 scripts/reconcile_translation_memory.py --root /path/to/live-mirror --memory /path/to/control-checkout/docs/translation-control/TRANSLATION_MEMORY.json
  python3 scripts/test_reconcile_translation_memory.py
Next: use the six exact-source candidates, particularly 3 with all saved pairs matching, integrate into isolated DOM translation and verify remaining content; do not invent approval. Benchmark licensed local engine for new text. No deployment and no pricing changes from this research turn.
