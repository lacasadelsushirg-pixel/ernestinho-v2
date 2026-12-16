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
