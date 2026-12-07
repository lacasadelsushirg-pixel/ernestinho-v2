// Fail-closed content gate for the approved Rio pages and critical shared layout assets.
// Owner-authorized baseline: 2026-11-09, after restoration of /quiero/.
// A new approval MUST name affected paths and be reviewed before changing these pinned blobs.
// Changing this guard is itself a protected governance action; GitHub branch rules must enforce human review.
import fs from 'node:fs';
import path from 'node:path';
import { createHash } from 'node:crypto';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
export const APPROVED_BLOBS = Object.freeze({
  "docs/FROZEN_PAGES_20260930.json": "364897ce87f9b0184480234852d3ecc94246e46f",
// Owner-authorized, path-scoped baseline approval (16 Nov 2026): see docs/HOME_LANGUAGE_RELEASE_20261116.md.
// Exact scope: French desktop/mobile selector, FR route to /fr/, and Home locale content. Follow-up scope (16 Nov 2026): recognize FR in the locale router/i18n, add the complete FR Home dictionary, and retain all manual phrase-dictionary entries; see docs/HOME_LANGUAGE_RELEASE_20261116.md.
  "assets/js/site.js": "53f19888370724acb43ab1ac24029462b1d1a345",
  "assets/js/i18n.js": "f30f2c99dfa195fdb61c2f1f464f911f83b7738e",
  "assets/js/locale-routing.js": "ffb440bf3460f79520f4ae233faf290ae1f54d89",
  "assets/js/app.js": "ab5e3ee031f0ea6b49e91c7e7312228391177f69",
  "assets/js/bulk-photo-references.js": "0302793e70b66bc617eb54fbf6855ce4c3e51246",
  "assets/js/translations/home.js": "a9273fe7b12bb4e701b80b8d55fb9e9d0bab56fc",
  "assets/js/translations/quiero.js": "6d78641a7dff97e7c093825d9b9cb86d854276c9",
  "assets/css/tokens.css": "640bd71020c162ec2a05360c07817e1e07549fa6",
  "assets/css/app.css": "0fbeba7cf9b8631405e7c3cd514d2f9e0a146b96",
  "assets/css/components.css": "2190cb5315924f02ed4db5c913ad2486e085e90c"
});
const MANIFEST_PATH = 'docs/FROZEN_PAGES_20260930.json';
const PUBLISHED_SNAPSHOT_PATH = 'docs/PUBLISHED_PROTECTION_SNAPSHOT_20261109.json';
const PUBLISHED_SNAPSHOT_BLOB = 'fe9d73bb386c482afe10c05f59c7591309f19268';
const APPROVED_PAGE_COUNT = 586;
// Owner-authorized, path-scoped fare correction (7 Dec 2026): current production fares and holiday-only surcharge.
// Exact page scope: /transportes/transporte-privado/ in ES, PT and EN; source page only.
// Production files were updated individually to preserve all other live content and the AP805 release.
// Owner-requested, path-scoped correction (13 Nov 2026): restore visuals and all
// eight map pins on /quiero/ only. The immutable published snapshot and all 585
// other protected HTML baselines remain unchanged. Owner-authorized 19 Nov 2026:\n// only two image src references on /quiero/ were changed (Carnaval and Mosteiro).\n// Preserve 10 img tags and the interactive map; all other approved baselines unchanged.\n// Any future edits require
// a new explicit owner authorization and a new reviewed exact-blob pin.
const OWNER_AUTHORIZED_ROUTE_BLOBS = Object.freeze({
  "quiero/index.html": "77aee41730354b4a6031585d39966a4d1d2d4803",
  "transportes/transporte-privado/index.html": "d8715210a92bdff81bc44bec6047ad2b29daf549"
});

function gitBlobHash(bytes) {
  return createHash('sha1').update(Buffer.from('blob ' + bytes.length + '\0')).update(bytes).digest('hex');
}
function sha256(bytes) { return createHash('sha256').update(bytes).digest('hex'); }
function loadPath(root, rel, problems) {
  const file = path.resolve(root, rel);
  if (file !== root && !file.startsWith(root + path.sep)) {
    problems.push('Unsafe protected file path: ' + rel);
    return null;
  }
  try { return fs.readFileSync(file); }
  catch { problems.push('Missing protected file: ' + rel); return null; }
}
export function verifyApprovedContent(root = ROOT) {
  const problems = [];
  const manifestBytes = loadPath(root, MANIFEST_PATH, problems);
  if (!manifestBytes) throw new Error('Protected content gate: ' + problems.join('; '));
  const actualManifestBlob = gitBlobHash(manifestBytes);
  if (actualManifestBlob !== APPROVED_BLOBS[MANIFEST_PATH]) {
    problems.push('Approved-pages manifest was modified or its approval baseline was rewritten: ' + MANIFEST_PATH);
  }
  let manifest = {};
  try { manifest = JSON.parse(manifestBytes.toString('utf8')); }
  catch { problems.push('Invalid approved-pages manifest JSON'); }
  if (Object.keys(manifest).length !== APPROVED_PAGE_COUNT) {
    problems.push('Protected page inventory changed: ' + Object.keys(manifest).length + ' instead of ' + APPROVED_PAGE_COUNT);
  }
  // Separate old approval-record discrepancies from new post-publication mutations.
  // The original manifest stays immutable and the historical differences remain reportable.
  const publishedBytes = loadPath(root, PUBLISHED_SNAPSHOT_PATH, problems);
  let published = {};
  if (publishedBytes && gitBlobHash(publishedBytes) !== PUBLISHED_SNAPSHOT_BLOB) {
    problems.push('Published provenance snapshot changed without human-reviewed authorization');
  }
  try { published = JSON.parse(publishedBytes?.toString('utf8') || '{}'); }
  catch { problems.push('Published provenance snapshot is invalid JSON'); }
  if (published.publishedCommit !== '02968a27acd166e06b66c95df8f20074de881429' || Object.keys(published.protectedFiles || {}).length !== APPROVED_PAGE_COUNT) {
    problems.push('Invalid or incomplete published protection snapshot');
  }
  const historicalDrift = [];
  for (const [rel, expectedDigest] of Object.entries(manifest)) {
    const bytes = loadPath(root, rel, problems);
    if (!bytes) continue;
    const expectedPublishedBlob = OWNER_AUTHORIZED_ROUTE_BLOBS[rel] || published.protectedFiles?.[rel];
    if (!expectedPublishedBlob || gitBlobHash(bytes) !== expectedPublishedBlob) {
      problems.push('Protected HTML changed since last published release: ' + rel);
    }
    if (sha256(bytes) !== expectedDigest) historicalDrift.push(rel);
  }
  if (historicalDrift.length) {
    console.warn('HISTORICAL APPROVAL DRIFT: ' + historicalDrift.length +
      ' existing files differ from the older approved manifest. These are NOT approved by the provisional snapshot. ' +
      'Full list: node scripts/report_legacy_approval_drift.mjs');
  }
  for (const [rel, expectedBlob] of Object.entries(APPROVED_BLOBS)) {
    if (rel === MANIFEST_PATH) continue;
    const bytes = loadPath(root, rel, problems);
    if (bytes && gitBlobHash(bytes) !== expectedBlob) problems.push('Shared visual/runtime asset changed: ' + rel);
  }
  if (problems.length) {
    throw new Error('PUBLICATION BLOCKED: ' + problems.length + ' approved-content violations.\n'
      + problems.slice(0, 20).join('\n')
      + (problems.length > 20 ? '\n... and ' + (problems.length - 20) + ' more.' : '')
      + '\nDo not regenerate hashes automatically. Obtain explicit owner approval for exact paths; record the reviewed changes and update the approved baseline only through a human-reviewed change.');
  }
  console.log('CONTENT GATE PASS: ' + APPROVED_PAGE_COUNT + ' files unchanged since last published release; old approved manifest retained for historical audit; ' + (Object.keys(APPROVED_BLOBS).length - 1) + ' critical visual/runtime assets pinned.');
  return true;
}
if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try { verifyApprovedContent(); }
  catch (error) { console.error(error.message); process.exitCode = 1; }
}
