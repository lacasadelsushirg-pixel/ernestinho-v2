// Reuse historical French HTML in isolated pilots; never certify it as translated
// or indexable simply because a file exists. Preserve the complete body and assets.
import fs from 'node:fs';
import path from 'node:path';
import { createHash } from 'node:crypto';

export function frenchRoute(source) {
  if (typeof source !== 'string' || !/^\/(?:[a-z0-9][a-z0-9_-]*\/)*$/.test(source) || /^\/(?:fr|pt|en)\//.test(source)) {
    throw new Error('Invalid unlocalized source route: ' + source);
  }
  return '/fr' + source;
}
function routeFile(root, route) {
  return path.join(root, route.slice(1), 'index.html');
}
function resolvedPath(value) {
  const absolute = path.resolve(value);
  if (fs.existsSync(absolute)) return fs.realpathSync(absolute);
  return path.join(resolvedPath(path.dirname(absolute)), path.basename(absolute));
}
function overlaps(a, b) {
  const within = (base, candidate) => { const rel = path.relative(base, candidate); return rel === '' || (!rel.startsWith('..' + path.sep) && rel !== '..' && !path.isAbsolute(rel)); };
  return within(a,b) || within(b,a);
}
export function assertFrenchPreviewIsolation({ root, out, liveRoot, explicitOutput, explicitFull, pilot, manualUpdating }) {
  if (!explicitOutput || !explicitFull || !pilot?.length || manualUpdating) {
    throw new Error('French preview requires --full --routes=... and an explicit EC_DIST_ROOT; no --update');
  }
  for (const source of pilot) frenchRoute(source);
  const destination = resolvedPath(out);
  if ([root, liveRoot].map(resolvedPath).some(protectedRoot => overlaps(destination, protectedRoot))) {
    throw new Error('French preview output must be separate from the source repository and live tree');
  }
}
export function frenchPreviewTargets({ files, routeFor, root, selectedRoutes, indexableRoutes }) {
  const targets = [];
  const missing = [];
  const available = new Map(files.map(file => [routeFor(file), file]));
  for (const source of selectedRoutes) {
    const route = frenchRoute(source);
    const candidate = routeFile(root, route);
    if (!available.has(source) || !indexableRoutes.has(source) || !fs.existsSync(candidate)) {
      missing.push(source); continue;
    }
    targets.push({ file: available.get(source), route: source, language: 'FR', frenchCandidate: candidate });
  }
  if (missing.length) throw new Error('No eligible historical French candidate for: ' + missing.join(', '));
  return targets;
}
const attr = (tag, key) => tag.match(new RegExp('\\b' + key + '\\s*=\\s*(["\\\'])(.*?)\\1', 'i'))?.[2];
export function renderFrenchPreview(html, source, origin) {
  const route = frenchRoute(source);
  const langTag = html.match(/<html\b[^>]*>/i)?.[0];
  if (!langTag || attr(langTag, 'lang')?.toLowerCase() !== 'fr') throw new Error('Historical candidate is not French HTML: ' + route);
  if (!/<body\b[^>]*>[\s\S]*<\/body>/i.test(html) || !/<title\b[^>]*>[^<]+<\/title>/i.test(html)) {
    throw new Error('Historical candidate lacks a body or title: ' + route);
  }
  let foundHead = false;
  const result = html.replace(/<head\b[^>]*>[\s\S]*?<\/head>/i, head => {
    foundHead = true;
    // Remove only indexing instructions; the candidate body, scripts, styles,
    // src/srcset, CSS resources and every localized asset remain byte-identical.
    head = head.replace(/<meta\b[^>]*>/gi, tag => ['robots','googlebot'].includes(attr(tag,'name')?.toLowerCase()) ? '' : tag);
    if (/<meta\b[^>]*http-equiv\s*=\s*["']refresh["']/i.test(head)) throw new Error('French candidate redirects: ' + route);
    head = head.replace(/<link\b[^>]*>/gi, tag => {
      const rel = (attr(tag,'rel') || '').toLowerCase().split(/\s+/);
      return rel.includes('canonical') || (rel.includes('alternate') && attr(tag,'hreflang')) ? '' : tag;
    });
    return head.replace(/<\/head>/i, '<meta name="robots" content="noindex,nofollow"><meta name="googlebot" content="noindex,nofollow"><link rel="canonical" href="' + origin + route + '"></head>');
  });
  if (!foundHead) throw new Error('Historical candidate has no head: ' + route);
  return result;
}
export function emitFrenchPreview({ root, out, source, candidate, origin }) {
  const route = frenchRoute(source);
  const bytes = fs.readFileSync(candidate);
  const html = renderFrenchPreview(bytes.toString('utf8'), source, origin);
  const destination = routeFile(out, route);
  fs.mkdirSync(path.dirname(destination), { recursive: true });
  fs.writeFileSync(destination, html);
  return { route, source, language:'FR', lang:'fr', indexable:false, generated:true, preview:true,
    sourceHash:createHash('sha256').update(fs.readFileSync(routeFile(root, source))).digest('hex'),
    candidateHash:createHash('sha256').update(bytes).digest('hex'), reviewStatus:'unreviewed-historical-candidate' };
}
