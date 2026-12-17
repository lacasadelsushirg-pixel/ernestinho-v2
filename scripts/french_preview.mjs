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
const attr = (tag, key) => tag.match(new RegExp('(?:^|\\s)' + key + '\\s*=\\s*(["\\\'])(.*?)\\1', 'i'))?.[2];
export const LOCALES = Object.freeze({ ES: {prefix: '', htmlLang: 'es'}, PT: {prefix: '/pt', htmlLang: 'pt-BR'}, EN: {prefix: '/en', htmlLang: 'en'}, FR: {prefix: '/fr', htmlLang: 'fr'} });
export function localeRoute(source, locale) {
  if (!Object.hasOwn(LOCALES, locale)) throw new Error('Unknown locale: '+locale);
  return LOCALES[locale].prefix + source;
}
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const safeFrenchRoute = route => {
  if (typeof route !== 'string' || !/^\/fr\/(?:[a-z0-9][a-z0-9_-]*\/)*$/.test(route)) throw new Error('Invalid historical French route: '+route);
  return route;
};
const websiteRoute = (href, origin) => {
  try {
    if (!href || (!href.startsWith('/') && !href.startsWith('https://'))) return null;
    const url = new URL(href, origin);
    if (url.origin !== origin || url.search || url.hash || url.username || url.password) return null;
    return url.pathname;
  } catch { return null; }
};
const headOf = html => html.match(/<head\b[^>]*>[\s\S]*?<\/head>/i)?.[0] || '';
const tags = (html, name) => [...html.matchAll(new RegExp('<'+name+'\\b[^>]*>', 'gi'))].map(m => m[0]);
const relHas = (tag, value) => (attr(tag,'rel') || '').toLowerCase().split(/\s+/).includes(value);

// Inventory literal references from the original candidate, not from its ES
// counterpart. JS/CSS import URLs are recorded separately for runtime QA;
// this is deliberately not proof that remote images actually load.
export function previewResources(html) {
  const media = [], scripts = [], links = [], captions = [];
  for (const tag of tags(html,'[a-z][a-z0-9:-]*')) {
    for (const key of ['src','srcset','poster','imagesrcset','data-src','data-srcset','data-lazy-src','data-original','data-bg','data-background']) {
      // Ordinary script/iframe src belongs to runtime/link QA rather than image inventory.
      if (key==='src' && !/^<(?:img|source|video|image|input)\b/i.test(tag)) continue;
      const value = attr(tag,key);
      if (value) media.push({attribute:key,value});
    }
    const property = attr(tag,'property') || attr(tag,'name') || '';
    if (/^(?:og:image(?::url)?|twitter:image(?::src)?)$/i.test(property) && attr(tag,'content')) media.push({attribute:property,value:attr(tag,'content')});
    if (/^<image\b/i.test(tag) && (attr(tag,'href')||attr(tag,'xlink:href'))) media.push({attribute:'svg-image',value:attr(tag,'href')||attr(tag,'xlink:href')});
    if (attr(tag,'as') === 'image' && attr(tag,'href')) media.push({attribute:'preload',value:attr(tag,'href')});
    if (relHas(tag,'stylesheet') && attr(tag,'href')) scripts.push({kind:'stylesheet',value:attr(tag,'href')});
    if (/^<img\b/i.test(tag)) captions.push({kind:'alt',value:attr(tag,'alt') ?? null});
  }
  for (const m of html.matchAll(/url\(\s*(?:"([^"]*)"|'([^']*)'|([^)]*))\s*\)/gi)) media.push({attribute:'css-url',value:(m[1]??m[2]??m[3]).trim()});
  for (const tag of tags(html,'script')) if (attr(tag,'src')) scripts.push({kind:'script',value:attr(tag,'src')});
  for (const tag of tags(html,'a')) if (attr(tag,'href')) links.push(attr(tag,'href'));
  for (const m of html.matchAll(/<figcaption\b[^>]*>([\s\S]*?)<\/figcaption>/gi)) captions.push({kind:'figcaption',value:m[1]});
  return {media,scripts,links,captions};
}

function historicalCandidates(root, origin) {
  const discovered = new Map(), rejected = [];
  function scan(dir) {
    if (!fs.existsSync(dir) || fs.lstatSync(dir).isSymbolicLink()) return;
    for (const entry of fs.readdirSync(dir,{withFileTypes:true}).sort((a,b)=>a.name.localeCompare(b.name))) {
      const file=path.join(dir,entry.name);
      if (entry.isDirectory()) scan(file);
      if (!entry.isFile() || entry.name !== 'index.html') continue;
      const route='/'+path.relative(root,file).split(path.sep).join('/').slice(0,-10);
      try {
        safeFrenchRoute(route);
        const html=fs.readFileSync(file,'utf8'), head=headOf(html);
        const canonical=tags(head,'link').filter(t=>relHas(t,'canonical')).map(t=>websiteRoute(attr(t,'href'),origin));
        if (canonical.length !== 1 || canonical[0] !== route) throw new Error('Canonical does not identify the historical route');
        // Earlier gastronomic previews used body language-choice anchors
        // rather than head alternates. Recover their original association.
        const alternates=tags(head,'link').filter(t=>relHas(t,'alternate')&&attr(t,'hreflang'));
        const switches=tags(html,'a').filter(t=>attr(t,'hreflang')&&(attr(t,'data-desktop-language')||attr(t,'data-ec-language')));
        const declared=[...alternates,...switches];
        const es=[...new Set(declared.filter(t=>attr(t,'hreflang')?.toLowerCase()==='es').map(t=>websiteRoute(attr(t,'href'),origin)))];
        if (es.length!==1 || es[0]===null) throw new Error('No unique explicitly declared Spanish counterpart');
        const source=es[0];
        frenchRoute(source); // reject foreign prefixes, traversal and technical routes
        for (const locale of ['PT','EN']) {
          const declaredRoutes = [...new Set(declared.filter(t=>attr(t,'hreflang')?.toLowerCase()===LOCALES[locale].htmlLang.toLowerCase()).map(t=>websiteRoute(attr(t,'href'),origin)))];
          if (declaredRoutes.length && (declaredRoutes.length!==1 || declaredRoutes[0]!==localeRoute(source,locale))) throw new Error('Conflicting '+locale+' counterpart');
        }
        renderFrenchPreview(html, source, origin, route); // validate before queuing
        const list=discovered.get(source)||[];
        list.push({file,route,association:alternates.some(t=>attr(t,'hreflang')?.toLowerCase()==='es')?'head-alternate':'language-switch',candidateHash:hash(Buffer.from(html))});
        discovered.set(source,list);
      } catch(error) { rejected.push({route,reason:error.message}); }
    }
  }
  scan(path.join(root,'fr'));
  return {discovered,rejected};
}

// One missing or ambiguous French candidate never stops the other content IDs.
// Rejected and missing rows are NOT emitted as manifest URLs.
export function buildFrenchPreviewPlan({ files, routeFor, root, selectedRoutes, indexableRoutes, origin='https://www.ernestinhocarioca.com.br' }) {
  const targets=[], review=[];
  const available=new Map(files.map(file=>[routeFor(file),file]));
  const {discovered,rejected}=historicalCandidates(root,origin);
  for(const source of [...selectedRoutes].sort()) {
    frenchRoute(source);
    const file=available.get(source);
    const candidates=discovered.get(source)||[];
    const row={contentId:source, routes:{ES:source,PT:localeRoute(source,'PT'),EN:localeRoute(source,'EN'),FR:null},
      routeVerification:'not-live-verified',
      sourceHash:file&&fs.existsSync(file)?hash(fs.readFileSync(file)):null,
      translationStatus:'unreviewed',qaStatus:'pending',deploymentStatus:'not-deployed-by-preview',googleIndexStatus:'unknown'};
    let reason;
    if(!file || !indexableRoutes.has(source) || !row.sourceHash) reason='missing-or-nonindexable-source';
    else if(candidates.length===0) reason='missing-valid-historical-candidate';
    else if(candidates.length>1) reason='ambiguous-historical-candidates';
    if(reason) {
      review.push({...row, candidateStatus:reason, candidates:candidates.map(c=>c.route)});
      continue;
    }
    const candidate=candidates[0];
    row.routes.FR=candidate.route;
    review.push({...row,candidateStatus:'historical-candidate',candidateHash:candidate.candidateHash,association:candidate.association,
      sourceResources:previewResources(fs.readFileSync(file,'utf8')),resources:previewResources(fs.readFileSync(candidate.file,'utf8'))});
    targets.push({file,route:source,language:'FR',frenchCandidate:candidate.file,outputRoute:candidate.route});
  }
  return {targets,review,rejected,discoveredCount:[...discovered.values()].flat().length};
}
export function frenchPreviewTargets(options) {
  const plan=buildFrenchPreviewPlan(options);
  if(plan.targets.length!==options.selectedRoutes.size) throw new Error('No eligible historical French candidate for: '+plan.review.filter(r=>r.candidateStatus!=='historical-candidate').map(r=>r.contentId).join(', '));
  return plan.targets;
}
export function renderFrenchPreview(html, source, origin, candidateRoute = frenchRoute(source)) {
  frenchRoute(source);
  const route = safeFrenchRoute(candidateRoute);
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
    if (tags(head,'meta').some(tag=>attr(tag,'http-equiv')?.toLowerCase()==='refresh') || /<meta\b[^>]*http-equiv\s*=\s*refresh(?:\s|>)/i.test(head)) throw new Error('French candidate redirects: ' + route);
    head = head.replace(/<link\b[^>]*>/gi, tag => {
      const rel = (attr(tag,'rel') || '').toLowerCase().split(/\s+/);
      return rel.includes('canonical') || (rel.includes('alternate') && attr(tag,'hreflang')) ? '' : tag;
    });
    return head.replace(/<\/head>/i, '<meta name="robots" content="noindex,nofollow"><meta name="googlebot" content="noindex,nofollow"><link rel="canonical" href="' + origin + route + '"></head>');
  });
  if (!foundHead) throw new Error('Historical candidate has no head: ' + route);
  return result;
}
export function emitFrenchPreview({ root, out, source, candidate, origin, candidateRoute = frenchRoute(source), sourceFile = routeFile(root, source) }) {
  const route = safeFrenchRoute(candidateRoute);
  const bytes = fs.readFileSync(candidate);
  const html = renderFrenchPreview(bytes.toString('utf8'), source, origin, route);
  const destination = routeFile(out, route);
  fs.mkdirSync(path.dirname(destination), { recursive: true });
  fs.writeFileSync(destination, html);
  return { route, source, language:'FR', lang:'fr', indexable:false, generated:true, preview:true,
    sourceHash:createHash('sha256').update(fs.readFileSync(sourceFile)).digest('hex'),
    candidateHash:createHash('sha256').update(bytes).digest('hex'), reviewStatus:'unreviewed-historical-candidate' };
}
