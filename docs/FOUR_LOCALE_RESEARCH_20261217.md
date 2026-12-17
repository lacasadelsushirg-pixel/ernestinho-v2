# Investigación acelerada de cuatro idiomas — 2026-12-17

## Decisión
Sistema híbrido, no migración. Primero reconciliar producción y francés histórico, luego extraer por contexto/hash, reutilizar memoria verificada, usar motor local con licencia comercial si su benchmark supera QA, generar HTML estático y publicar incrementalmente. GitHub Actions estándar es gratuito en este repositorio público (sin runners premium; respetar límites); Hostinger shell confirmado para lectura ligera. R$0 adicional. No ejecutar inferencia pesada en producción.

## 18 alternativas (puntuaciones estimadas, no benchmarks)
Pesos: preservación/compatibilidad 30, escala/automatización 25, coste/licencia 20, velocidad inicial 15, calidad/mantenimiento 10. Componentes complementarios, no soluciones autónomas.
| Opción | /100 | Decisión / fuente |
|---|---:|---|
| Generador actual | 92 | Ampliar incrementalmente; scripts/build_multilingual.mjs |
| Recuperar FR histórico | 95 | Inmediato como candidatos; release/fr-public-initial-20261115 |
| Contenido estructurado por ID | 82 | Integrar etapas; https://docs.astro.build/en/guides/internationalization/ |
| Parser HTML | 94 | Extracción y QA; https://docs.python.org/3/library/html.parser.html |
| Hash incremental | 95 | Invalidar al cambiar fuente; https://docs.python.org/3/library/hashlib.html |
| Memoria de traducción | 93 | Reusar con fuente/contexto; https://docs.weblate.org/en/latest/formats/xliff.html |
| Argos Translate | 75 | Benchmark; verificar cada paquete; https://github.com/argosopentech/argos-translate |
| LibreTranslate | 62 | Complemento AGPL, requiere recursos; https://github.com/LibreTranslate/LibreTranslate |
| Marian/OPUS-MT | 87 | Benchmark CPU, es-fr Apache 2.0, otros pares verificar; https://huggingface.co/Helsinki-NLP/opus-mt-es-fr |
| NLLB-200 | 0 | Descartar comercial: CC BY-NC 4.0; https://huggingface.co/facebook/nllb-200-distilled-600M |
| GitHub Actions | 93 | CI estándar público; https://docs.github.com/en/actions/concepts/billing-and-usage |
| Hostinger shell | 72 | Lectura y QA ligera; https://www.hostinger.com/support/hostinger-node-js-limits-for-web-and-cloud-plans/ |
| Astro | 59 | No migrar ahora; https://docs.astro.build/en/guides/internationalization/ |
| Hugo | 57 | Migración innecesaria; https://gohugo.io/content-management/multilingual/ |
| Weblate | 69 | Opcional intercambio; no contratar hosting; https://github.com/WeblateOrg/weblate |
| CTranslate2 int8 | 85 | Benchmark con modelos compatibles; https://github.com/OpenNMT/CTranslate2/blob/master/docs/quantization.md |
| Sistema híbrido | 98 | Recomendado; integra candidatos, memoria, modelos, revisión |
| Pipeline por lotes | 97 | Falla cerrada, dependencias, checkpoints Git; https://docs.github.com/en/actions/concepts/billing-and-usage |

## Evidencias y plan
See scripts/FRENCH_PREVIEW_NEXT.md for measured evidence. 1196 canonical groups, potential 4784 locale URLs, 175 existing FR sitemap entries all with files (not new), 1021 missing FR canonical files. No HTTP or GSC claims. Existing FR templates differ, and base alternate links lack FR reciprocals. 30-group sample static triage ~0.8–1 s, not inference throughput. 35 missing-FR batches of 30 groups and 6 FR candidate batches if no inventory changes. No fabricated time-to-completion: need measured translation char/sec, QA throughput, build, publication, verification.

A (fast): review existing FR first, fix reciprocal groups and recover candidates selectively. B (safe): align source/target structure, preserve resources, translate missing context-aware nodes, verify semantic equivalence and functionality. C (recommended): do both in one staged pipeline with shared cache, isolated per-route errors, approved guard, versioned snapshot, rollback, live hash+HTTP checks. Preserve URL, lang, self-canonical, metadata, structured data, assets and rates. Emit only valid hreflang groups when eligible; do not index incomplete FR. Store status and source/candidate hashes, review asset variants. Read historical control documents in place rather than merging. No forced redirects or translation-only JS fallback. Submit sitemap only after deployment, verify Search Console independently. No Google indexing guarantee.

Sources: https://developers.google.com/search/docs/specialty/international/managing-multi-regional-sites ; https://developers.google.com/search/docs/specialty/international/localized-versions ; https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap ; https://developers.google.com/search/apis/indexing-api/v3/quickstart ; https://developers.google.com/search/docs/essentials/spam-policies .
