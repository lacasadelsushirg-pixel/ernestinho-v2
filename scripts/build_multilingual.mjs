// Build all locale HTML with the existing renderers, never maintain three sources.
import { verifyApprovedContent } from './guard_approved_content.mjs';
import { assertFrenchPreviewIsolation, buildFrenchPreviewPlan, emitFrenchPreview, LOCALES, localeRoute } from './french_preview.mjs';
import fs from 'node:fs';
import path from 'node:path';
import http from 'node:http';
import {createRequire} from 'node:module';
import {execFileSync} from 'node:child_process';
import {loadBuildLibraries} from './build_vendor.mjs';
import {buildBrowserOptions} from './build_browser.mjs';
import {SEO_METADATA} from '../assets/js/seo-metadata.js';
import {default as STANDALONE_EXPERIENCE_TRANSLATIONS} from '../assets/js/translations/chunks/experiencias-standalone.js';
import{renderBuziosMirror,mirrorRoutes}from'./build_buzios_mirror.mjs';
import { regionalRoutes, renderRegionalRoute } from './build_regional_destinations.mjs';
import{beachEditorial}from'../assets/js/translations/chunks/buzios-beaches-reviewed.js';
const require=createRequire(import.meta.url);
const root=path.resolve(path.dirname(new URL(import.meta.url).pathname),'..');
// Abort before staging or copying files when approved editorial content is altered.
verifyApprovedContent(root);
// A recovery plan reads the verified live inventory, never builds or publishes.
if(process.argv.includes('--recovery-plan')){
 if(!process.env.EC_LIVE_ROOT)throw Error('--recovery-plan requires an explicit EC_LIVE_ROOT');
 if(process.argv.some(a=>['--full','--update','--french-preview','--plan-only'].includes(a)||a.startsWith('--routes=')))throw Error('--recovery-plan cannot be combined with a build');
 const inspect=process.argv.find(a=>a.startsWith('--recovery-inspect='))?.split('=')[1];
 const size=process.argv.find(a=>a.startsWith('--recovery-batch-size='))?.split('=')[1]||'30';
 const args=[path.join(root,'scripts/plan_locale_recovery.py'),'--root',path.resolve(process.env.EC_LIVE_ROOT),'--summary','--counts-only','--batch-size',size];
 if(inspect)args.push('--inspect-batch',inspect);
 const after=process.argv.find(a=>a.startsWith('--recovery-after='))?.slice('--recovery-after='.length);
 const expected=process.argv.find(a=>a.startsWith('--recovery-expected-commit='))?.slice('--recovery-expected-commit='.length);
 if(after)args.push('--after',after);
 if(expected)args.push('--expected-commit',expected);
 execFileSync('python3',args,{stdio:'inherit'});
 process.exit(0);
}
const {chromium}=require(process.env.EC_PLAYWRIGHT_PATH || 'playwright-core');
const out=path.resolve(process.env.EC_DIST_ROOT||path.join(root,'dist'));
const origin='https://www.ernestinhocarioca.com.br';
const configs=JSON.parse(fs.readFileSync(path.join(root,'vercel.json')));
const redirects=new Set(configs.redirects.map(r=>r.source.replace(/\/$/,'')||'/'));
const ignore=new Set(['.git','node_modules','dist','.vercel','docs','scripts','upload']);
function walk(dir){return fs.readdirSync(dir,{withFileTypes:true}).flatMap(e=>ignore.has(e.name)?[]:e.isDirectory()?walk(path.join(dir,e.name)):e.name.endsWith('.html')?[path.join(dir,e.name)]:[]);}
// Google ownership files are static tokens, never localized or added to the sitemap.
const isGoogleVerification=f=>path.dirname(f)===root&&/^google[a-f0-9]+\.html$/i.test(path.basename(f));
const regionalRouteSet = new Set(regionalRoutes);
const regionalFiles = regionalRoutes.map(route => path.join(root, route.slice(1), 'index.html'));
const files = [...new Set([...walk(root).filter(f => !isGoogleVerification(f) && path.relative(root,f).split(path.sep)[0] !== 'fr'), ...regionalFiles])].sort();
const routeFor=f=>{const rel=path.relative(root,f).replaceAll(path.sep,'/');return rel==='index.html'?'/':rel.endsWith('/index.html')?'/'+rel.slice(0,-10):'/'+rel;};
const provisionalBuziosBeach=route=>{const m=route.match(/^\/destinos\/buzios\/playas\/([^/]+)\/$/);return !!m&&!beachEditorial[m[1]];};
const indexable=f=>{const route=routeFor(f);if(regionalRouteSet.has(route))return true;const html=fs.readFileSync(f,'utf8');return !/404\.html$/.test(f)&&!provisionalBuziosBeach(route)&&!redirects.has(route.replace(/\/$/,'')||'/')&&!/<meta\b[^>]*(?:http-equiv=["']refresh|name=["'](?:robots|googlebot)["'][^>]*content=["'][^"']*(?:noindex|none))/i.test(html);};
const indexableRoutes=new Set(files.filter(indexable).map(routeFor));
const frenchHomeSource=path.join(root,'fr','index.html');
const sourceFrenchHomeIndexable=fs.existsSync(frenchHomeSource)&&!/<meta\b[^>]*(?:http-equiv=["']refresh|name=["'](?:robots|googlebot)["'][^>]*content=["'][^"']*(?:noindex|none))/i.test(fs.readFileSync(frenchHomeSource,'utf8'));
const prefix=localeRoute;
const baseLocales=Object.keys(LOCALES).filter(locale=>locale!=='FR');
const pilot=process.argv.find(a=>a.startsWith('--routes='))?.slice(9).split(',');
const manualUpdating=process.argv.includes('--update');
const explicitFull=process.argv.includes('--full');
const planOnly=process.argv.includes('--plan-only');
const frenchPreview=process.argv.includes('--french-preview');
let runtimeAssetOnlyRelease=false;
let runtimeLodgingCacheRelease=false;
let runtimeLodgingBaseCommit=null;
const runtimeLodgingAsset='assets/js/data/lodging.js';
const runtimeLodgingExpectedBase='d49c2e3c0beae8fe76418ac0fd0b0d3bf219d907';
const runtimeLodgingCacheExpectedBase='732d13859a05bf339c78effba565e124854d912c';
const runtimeLodgingCacheVersion='20261206-ap805-26';
if(manualUpdating&&!pilot)throw Error('--update requires --routes');
const liveRoot=path.resolve(process.env.EC_LIVE_ROOT||path.join(root,'../../../public_html'));
const liveManifestPath=path.join(liveRoot,'locale-manifest.json');
if(frenchPreview)assertFrenchPreviewIsolation({root,out,liveRoot,explicitOutput:!!process.env.EC_DIST_ROOT,explicitFull,pilot,manualUpdating});
let liveManifest=null;
if(!manualUpdating&&!explicitFull){
 try{
  const raw=fs.readFileSync(liveManifestPath,'utf8');
  let candidate;
  try{candidate=JSON.parse(raw);}
  catch(parseError){
   const trimmed=raw.trimEnd();
   // Older Hostinger output may be cut after the routes array's closing bracket.
   // Recover only the single missing outer object brace; reject any other corruption.
   if(!trimmed.endsWith(']'))throw parseError;
   candidate=JSON.parse(trimmed+'}');
   console.warn('Recovered published locale manifest with one missing outer brace.');
  }
  if(!candidate||!Array.isArray(candidate.routes))throw Error('manifest routes are missing');
  if(candidate.routes.length<3588)throw Error('manifest has only '+candidate.routes.length+' routes; expected at least 3588');
  if(!/^[a-f0-9]{40}$/i.test(candidate.sourceCommit||''))throw Error('manifest sourceCommit is missing or invalid');
  const routeNames=candidate.routes.map(entry=>entry?.route).filter(Boolean);
  if(new Set(routeNames).size!==routeNames.length)throw Error('manifest contains duplicate routes');
  for(const required of ['/','/pt/','/en/'])if(!routeNames.includes(required))throw Error('manifest is missing '+required);
  const indexableCount=candidate.routes.filter(entry=>entry?.indexable).length;
  if(indexableCount<3588)throw Error('manifest has only '+indexableCount+' indexable routes; expected at least 3588');
  for(const requiredFile of ['index.html','sitemap.xml'])if(!fs.existsSync(path.join(liveRoot,requiredFile)))throw Error('published '+requiredFile+' is unavailable');
  liveManifest=candidate;
 }catch(error){throw Error('SAFE ABORT: a verified published manifest is required for an automatic incremental build; public_html and dist were not changed: '+error.message);}
}
const currentCommit=execFileSync('git',['rev-parse','HEAD'],{cwd:root,encoding:'utf8'}).trim();
const deletedSourceRoutes=new Set();
let incrementalRoutes=null;
let requiresFull=explicitFull;
// Runtime-only modules are copied during incremental builds; they don't require rerendering every locale page.
const runtimeOnlyJsAssets=new Set(['assets/js/site.js','assets/js/bulk-photo-references.js','assets/js/data/lodging.js','assets/js/hospedaje.js']);
// These files are the complete Home locale bundle. Re-render only the three indexable
// Home variants; the private FR source is copied as-is and remains noindex.
const homeLocaleInputs=new Set([
 'assets/js/i18n.js',
 'assets/js/locale-routing.js',
 'assets/js/translations/home.js',
 'assets/js/translations/fr/piloto-rio.json',
 'fr/index.html'
]);
if(liveManifest&&!manualUpdating&&!requiresFull){
 const baseCommit=liveManifest.sourceCommit||'34a2e081f39d95245f6720a1fb3296bde3f5891d';
 runtimeLodgingBaseCommit=baseCommit;
 let changes;
 try{
  changes=execFileSync('git',['diff','--name-status','--no-renames',baseCommit+'..'+currentCommit],{cwd:root,encoding:'utf8'}).trim().split('\n').filter(Boolean);
 }catch(error){
  console.warn('Local Git history is shallow; deepening the Hostinger checkout before using GitHub compare API.');
  try{
   execFileSync('git',['fetch','--deepen=100','origin','revision/rendimiento-traducciones-81a904c'],{cwd:root,stdio:'pipe'});
   changes=execFileSync('git',['diff','--name-status','--no-renames',baseCommit+'..'+currentCommit],{cwd:root,encoding:'utf8'}).trim().split('\n').filter(Boolean);
  }catch(fetchError){
   console.warn('History fetch unavailable; resolving changed files through GitHub compare API.');
   const response=await fetch('https://api.github.com/repos/lacasadelsushirg-pixel/ernestinho-v2/compare/'+baseCommit+'...'+currentCommit+'?per_page=100',{headers:{Accept:'application/vnd.github+json','User-Agent':'ernestinho-hostinger-build'},signal:AbortSignal.timeout(20000)});
   if(!response.ok)throw Error('Cannot compare this build with the last deployed source commit through Git or GitHub: '+error.message+'; history fetch: '+fetchError.message+'; GitHub HTTP '+response.status);
   const comparison=await response.json();
   if(!Array.isArray(comparison.files))throw Error('GitHub compare API returned no file list; refusing an incomplete incremental publication.');
   console.log('GitHub compare: '+comparison.status+', '+comparison.ahead_by+' commits ahead, '+comparison.files.length+' changed files.');
   changes=comparison.files.flatMap(file=>file.status==='renamed'&&file.previous_filename?['D\t'+file.previous_filename,'A\t'+file.filename]:[(file.status==='removed'?'D':file.status==='added'?'A':'M')+'\t'+file.filename]);
  }
 }
 const changeEntries=changes.map(line=>{const [status,file]=line.split('\t');return {status,file};}).filter(entry=>entry.file);
 const lodgingPhotoPatch=changeEntries.length===2&&changeEntries.every(entry=>entry.status==='M')&&new Set(changeEntries.map(entry=>entry.file)).size===2&&changeEntries.some(entry=>entry.file===runtimeLodgingAsset)&&changeEntries.some(entry=>entry.file==='scripts/build_multilingual.mjs');
 if(lodgingPhotoPatch){
  if(baseCommit!==runtimeLodgingExpectedBase||liveManifest.sourceCommit!==runtimeLodgingExpectedBase)throw Error('SAFE ABORT: lodging photo asset-only release requires the verified published base '+runtimeLodgingExpectedBase);
  runtimeAssetOnlyRelease=true;
 }
 const lodgingCachePatch=changeEntries.length===2&&changeEntries.every(entry=>entry.status==='M')&&new Set(changeEntries.map(entry=>entry.file)).size===2&&changeEntries.some(entry=>entry.file==='assets/js/hospedaje.js')&&changeEntries.some(entry=>entry.file==='scripts/build_multilingual.mjs');
 if(lodgingCachePatch){
  if(baseCommit!==runtimeLodgingCacheExpectedBase||liveManifest.sourceCommit!==runtimeLodgingCacheExpectedBase)throw Error('SAFE ABORT: AP805 cache refresh requires the verified live base '+runtimeLodgingCacheExpectedBase);
  runtimeLodgingCacheRelease=true;
 }
 const routes=new Set();let allBuzios=baseCommit==='25e117329015a3d8a7544787b6e2ab0fff5a7508';let fullRequired=false;
 if(!changes.length&&baseCommit!==currentCommit&&baseCommit!=='25e117329015a3d8a7544787b6e2ab0fff5a7508'){
  console.warn('The commit comparison is empty despite different SHAs; forcing a safe complete rebuild instead of publishing stale HTML.');
  fullRequired=true;
 }
 for(const line of changes){
  const [status,file]=line.split('\t');if(!file)continue;
  if(homeLocaleInputs.has(file)){routes.add('/');continue;}
  // A neighbourhood editor change requires its rendered HTML pages, not a zero-route build.
  // Preserve the existing approved pages outside the neighbourhood section.
  if (file === 'scripts/regional_neighborhoods.mjs' ||
      file === 'assets/js/translations/destinos/barrios-regionales.js') {
   for (const route of regionalRoutes) if (route.startsWith('/destinos/') && route.includes('/barrios/')) routes.add(route);
   continue;
  }
  if (file === 'assets/js/translations/destinos/petropolis-barrios-final.js' ||
      file === 'assets/js/translations/destinos/petropolis-barrios-continua.js' ||
      file === 'assets/js/translations/destinos/petropolis-barrios-profundo.js' ||
      file === 'assets/js/translations/destinos/petropolis-barrios-archivo.js' ||
      file === 'assets/js/translations/destinos/petropolis-barrios-editorial.js') {
   for (const route of regionalRoutes) if (route.startsWith('/destinos/petropolis/barrios/')) routes.add(route);
   continue;
  }
  if (['scripts/build_petropolis.mjs', 'scripts/petropolis_mesas.mjs', 'assets/css/petr-venues.css'].includes(file) || file.startsWith('assets/js/translations/destinos/petropolis-')) {
   for (const route of regionalRoutes) if (route.startsWith('/destinos/petropolis/')) routes.add(route);
   continue;
  }
  if (file === 'scripts/build_regional_destinations.mjs' ||
      file === 'assets/data/regional-destination-photos.json' ||
      file === 'assets/css/regional-destinations.css' ||
      file.startsWith('assets/js/translations/destinos/')) {
   for (const route of regionalRoutes) routes.add(route);
   continue;
  }
  const mirrorInputs=['scripts/buzios_approved_blocks.mjs','assets/js/translations/chunks/buzios-approved-blocks.js','scripts/buzios_neighborhood_corridors.mjs','assets/js/translations/chunks/buzios-neighborhood-corridors.js','scripts/buzios_transport_extras.mjs','assets/js/translations/chunks/buzios-transport-extras.js','scripts/build_buzios_dining_mirror.mjs','scripts/build_buzios_night_mirror.mjs','scripts/build_buzios_tips_mirror.mjs','assets/js/translations/chunks/buzios-dining-copy.js','assets/js/translations/chunks/buzios-dining-mirror.js','assets/js/translations/chunks/buzios-dining-editorial.js','assets/js/translations/chunks/buzios-night-mirror.js','assets/data/buzios-dining-photos.json','assets/js/buzios-catalog-controls.js','assets/js/translations/chunks/buzios-beaches-reviewed.js','assets/data/buzios-photo-review.json','scripts/build_buzios_detail_mirror.mjs','scripts/build_buzios_mirror.mjs','scripts/buzios_mirror_core.mjs','scripts/build_buzios_visual_mirror.mjs','scripts/build_buzios_guide_mirror.mjs','scripts/build_buzios_transport_mirror.mjs','scripts/build_buzios_events.mjs','scripts/build_buzios_things_parity.mjs','scripts/build_buzios_season_rental.mjs','assets/js/buzios-mirror-shell.js','assets/js/buzios-photography.js','assets/js/buzios-events.js','assets/js/buzios-events-2026.js','assets/js/buzios-season-tabs.js','assets/data/buzios-guide-rio-templates.json','assets/data/buzios-rental-preserved.json','assets/data/buzios-season-rental.json'];
  if(mirrorInputs.includes(file)||/^assets\/js\/translations\/chunks\/buzios-(?:transport-mirror|bus-timetable|guide-context|apps-mirror|events|things-parity)\.js$/.test(file)){for(const route of mirrorRoutes)routes.add(route);continue;}
  // This module only supplies texts for /quiero/; do not rebuild 3,522 unrelated locale pages.
  if(file==='assets/js/translations/quiero.js'){routes.add('/quiero/');continue;}
  if(file==='assets/js/buzios-taxonomy.js')continue;
  if(file.startsWith('destinos/buzios/')&&file.endsWith('.html')){
   const route=routeFor(path.join(root,file));routes.add(route);if(status==='D')deletedSourceRoutes.add(route);continue;
  }
  if(/^assets\/js\/buzios-[^/]+\.js$/.test(file)||file==='assets/css/buzios.css'){allBuzios=true;continue;}
  if(file.endsWith('.html')){const route=routeFor(path.join(root,file));routes.add(route);if(status==='D')deletedSourceRoutes.add(route);continue;}
  if((/^assets\/js\/.+\.js$/.test(file)&&!runtimeOnlyJsAssets.has(file)&&!/^assets\/js\/carioc-ia(?:-[a-z-]+)?\.js$/.test(file))||file==='package.json'||file==='package-lock.json'){fullRequired=true;continue;}
 }
 if(fullRequired)throw Error('SAFE ABORT: this automatic deployment contains global build inputs and would require a full rebuild. Use an explicitly reviewed --full release; public_html and dist were not changed.');
 else{
  if(allBuzios)for(const file of files){const route=routeFor(file);if(route.startsWith('/destinos/buzios/'))routes.add(route);}
  incrementalRoutes=routes;
 }
}
const useLiveIncremental=!!liveManifest&&!manualUpdating&&!requiresFull;
const updating=manualUpdating||useLiveIncremental;
const previous=manualUpdating?JSON.parse(fs.readFileSync(path.join(out,'locale-manifest.json'))):useLiveIncremental?liveManifest:null;
// Automatic incremental releases inherit the live FR tree and its current
// indexability exactly. A source-side FR candidate must never become public as
// a side effect of an unrelated PT/EN build.
const frenchHomeIndexable=!frenchPreview&&!useLiveIncremental&&sourceFrenchHomeIndexable;
const selectedRoutes=pilot?new Set(pilot):useLiveIncremental?incrementalRoutes:null;
const targets=files.filter(f=>!selectedRoutes||selectedRoutes.has(routeFor(f))).flatMap(f=>baseLocales.map(language=>({file:f,route:routeFor(f),language})));
const frenchPlan=frenchPreview?buildFrenchPreviewPlan({files,routeFor,root,selectedRoutes,indexableRoutes,origin}):null;
if(frenchPlan)targets.push(...frenchPlan.targets);
const renderedScope=useLiveIncremental?targets.length+' of '+previous.routes.filter(row=>!/^\/fr(?:\/|$)/i.test(row.route)).length+' locale pages':targets.length+' locale targets';
console.log('Build mode: '+(frenchPreview?'isolated French preview':useLiveIncremental?'incremental':'full')+'; rendering '+renderedScope+'; source '+currentCommit);
if(selectedRoutes)console.log('Selected source routes ('+selectedRoutes.size+'): '+[...selectedRoutes].sort().join(', '));
if(planOnly){
 console.log(JSON.stringify({mode:frenchPreview?'french-preview':useLiveIncremental?'incremental':'full',selectedRoutes:[...(selectedRoutes||[])].sort(),targets:targets.map(target=>target.outputRoute||prefix(target.route,target.language)),...(frenchPlan?{frenchReview:frenchPlan.review.map(({resources,sourceResources,...row})=>row),rejectedFrenchCandidates:frenchPlan.rejected}: {})}));
 process.exit(0);
}
// A legacy page shipped two plain-text meta declarations inside <head> without
// their opening angle bracket. Browsers treat those lines as body text. Repair
// only bare meta declarations in the head before either locale rendering path.
function repairBareHeadMeta(html){
 return html.replace(/<head\b[^>]*>[\s\S]*?<\/head>/i,head=>head.replace(/(^|\n)(\s*)meta\s+(?=(?:property|name)=["'])/g,'$1$2<meta '));
}
const escapeHtml=value=>String(value).replaceAll('&','&amp;').replaceAll('"','&quot;').replaceAll('<','&lt;').replaceAll('>','&gt;');
function setHtmlMeta(html,attribute,key,value){
 let replaced=false;const escaped=escapeHtml(value),matchAttr=new RegExp(`\\b${attribute}=["']${key}["']`,'i');
 html=html.replace(/<meta\b[^>]*>/gi,tag=>{
  if(replaced||!matchAttr.test(tag))return tag;
  replaced=true;
  return /\bcontent\s*=/i.test(tag)?tag.replace(/\bcontent\s*=\s*(["'])[\s\S]*?\1/i,`content="${escaped}"`):tag.replace(/\s*\/?>(?=$)/,` content="${escaped}">`);
 });
 return replaced?html:html.replace(/<\/head>/i,`<meta ${attribute}="${key}" content="${escaped}"></head>`);
}
// Marker exists only in build output. Preserve legacy source preview for audits.
const bootstrap=`<script data-ec-locale-bootstrap>(function(){var m=location.pathname.match(new RegExp('^/(pt|en)(?=/|$)','i')),l=m?m[1].toUpperCase():'ES';document.documentElement.lang=l==='PT'?'pt-BR':l.toLowerCase();try{localStorage.setItem('ec-lang',l);localStorage.setItem('ec-language',l.toLowerCase());localStorage.setItem('ec_lang',l.toLowerCase());}catch(_){}})();</script>`;
const types={'.html':'text/html','.js':'text/javascript','.css':'text/css','.json':'application/json','.svg':'image/svg+xml','.png':'image/png','.jpg':'image/jpeg','.webp':'image/webp'};
function adaptLegacyScripts(html,sourcePath){
 return html.replace(/(<script\b[^>]*>)([\s\S]*?)(<\/script>)/gi,(whole,open,code,close)=>{
  if(open.includes('application/ld+json'))return whole;
  // Sparse renderer dictionaries legitimately have no ES entry.
  code=code.replace(/T\[l\]\[k\]/g,'T[l]?.[k]');
  if(sourcePath==='/compras/mercado-sao-pedro/')code=code.replace(/function lang\(/g,'function ecMarketLanguage(').replace(/=>lang\(/g,'=>ecMarketLanguage(').replace(/;lang\(/g,';ecMarketLanguage(');
  return open+code+close;
 }).replace(sourcePath==='/compras/mercado-sao-pedro/'?/onclick="lang\(/g:/$^/g,'onclick="ecMarketLanguage(');
}
const server=http.createServer((req,res)=>{
 const pathname=decodeURIComponent(new URL(req.url,'http://localhost').pathname);
 const sourcePath=pathname.replace(/^\/(pt|en)(?=\/|$)/i,'')||'/';
 let file=path.resolve(root,'.'+sourcePath);
 if(!file.startsWith(root+path.sep)&&file!==root){res.writeHead(403).end();return;}
 if(fs.existsSync(file)&&fs.statSync(file).isDirectory())file=path.join(file,'index.html');
 if(!fs.existsSync(file)){res.writeHead(404).end();return;}
 res.setHeader('Content-Type',types[path.extname(file)]||'application/octet-stream');
 if(file.endsWith('.html')){
   let html=repairBareHeadMeta(adaptLegacyScripts(fs.readFileSync(file,'utf8'),sourcePath)).replace(/<html\b/i,'<html data-ec-locale-routes="true"');
   html=html.replace('src="https://cdn.tailwindcss.com"','src="https://cdn.tailwindcss.com/3.4.17"')
     .replace('src="https://unpkg.com/react@18/','src="https://unpkg.com/react@18.3.1/')
     .replace('src="https://unpkg.com/react-dom@18/','src="https://unpkg.com/react-dom@18.3.1/');
   // Base resolves original relative modules/assets against the unchanged ES tree.
   html=html.replace(/<head>/i,`<head><base data-ec-build-base href="${sourcePath}">${bootstrap}`);
   // Prevent aliases navigating away before the build can preserve their redirect.
   html=html.replace(/<meta\b[^>]*http-equiv=["']refresh["'][^>]*>/gi,'');
   res.end(html);
 }else fs.createReadStream(file).pipe(res);
});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const base=`http://127.0.0.1:${server.address().port}`;
const libraries=await loadBuildLibraries();
if(useLiveIncremental){
 fs.rmSync(out,{recursive:true,force:true});
 fs.cpSync(liveRoot,out,{recursive:true,dereference:true});
 const missingPublished=previous.routes.map(entry=>entry.route).filter(route=>{
  const relative=route==='/'?'index.html':route.endsWith('/')?route.slice(1)+'index.html':route.slice(1);
  return !fs.existsSync(path.join(out,relative));
 });
 if(missingPublished.length)throw Error('SAFE ABORT: the published tree copy is incomplete ('+missingPublished.slice(0,10).join(', ')+'); refusing a partial deployment.');
 console.log('Seeded '+previous.routes.length+' published routes from public_html before incremental build');
}else if(!updating)fs.rmSync(out,{recursive:true,force:true});
fs.mkdirSync(out,{recursive:true});
// Copy assets and route-local modules/data; exclude editorial/report/build inputs.
function copy(dir,dest){for(const e of fs.readdirSync(dir,{withFileTypes:true})){
 if(useLiveIncremental&&dir===root&&e.name==='fr')continue;
 if(ignore.has(e.name)||e.name.startsWith('.')||['package.json','package-lock.json','AGENTS.md','README.md','vercel.json','sitemap.xml'].includes(e.name))continue;
 const from=path.join(dir,e.name),to=path.join(dest,e.name);
 if(e.isDirectory()){fs.mkdirSync(to,{recursive:true});copy(from,to);}else if(!e.name.endsWith('.html')||isGoogleVerification(from)||(!frenchPreview&&path.relative(root,from).split(path.sep)[0]==='fr'))fs.copyFileSync(from,to);
}}
if(runtimeAssetOnlyRelease){
 if(!useLiveIncremental||targets.length!==0||runtimeLodgingBaseCommit!==runtimeLodgingExpectedBase)throw Error('SAFE ABORT: lodging photo asset-only mode lost its incremental zero-route preconditions.');
 const sourcePath=path.join(root,runtimeLodgingAsset),livePath=path.join(liveRoot,runtimeLodgingAsset);
 const readStayData=content=>{const marker='export const STAYS = ',start=content.indexOf(marker);if(start<0)throw Error('STAYS export missing');const rest=content.slice(start+marker.length),end=rest.lastIndexOf(';');if(end<0)throw Error('STAYS export terminator missing');return JSON.parse(rest.slice(0,end));};
 const liveContent=fs.readFileSync(livePath,'utf8'),sourceContent=fs.readFileSync(sourcePath,'utf8');
 const sourceData=readStayData(sourceContent),liveData=readStayData(liveContent),normalized=JSON.parse(JSON.stringify(sourceData));
 for(const id of ['805','1008']){if(!sourceData[id]||!liveData[id]||!Array.isArray(sourceData[id].photos)||!Array.isArray(liveData[id].photos))throw Error('SAFE ABORT: required lodging records or photo arrays are missing.');normalized[id].photos=liveData[id].photos;}
 if(liveData['805'].photos.length!==1||liveData['1008'].photos.length!==15||sourceData['805'].photos.length!==26||sourceData['1008'].photos.length!==15)throw Error('SAFE ABORT: lodging photo counts changed; manual reconciliation required.');
 if(JSON.stringify(normalized)!==JSON.stringify(liveData))throw Error('SAFE ABORT: changes extend beyond AP805/AP1008 photos.');
 for(const id of ['805','1008']){const photos=sourceData[id].photos;if(new Set(photos).size!==photos.length||!photos.every(url=>{try{return new URL(url).protocol==='https:';}catch{return false;}}))throw Error('SAFE ABORT: '+id+' photo references are duplicated or invalid.');}
 const destination=path.join(out,runtimeLodgingAsset);fs.mkdirSync(path.dirname(destination),{recursive:true});fs.copyFileSync(sourcePath,destination);
 console.log('Verified runtime-only lodging photo release: 0 locale pages rendered; only lodging.js replaced.');
}else if(runtimeLodgingCacheRelease){
 if(!useLiveIncremental||targets.length!==0||runtimeLodgingBaseCommit!==runtimeLodgingCacheExpectedBase)throw Error('SAFE ABORT: AP805 cache release requires the verified live base and zero rendered routes.');
 const sourcePath=path.join(root,runtimeLodgingAsset),livePath=path.join(liveRoot,runtimeLodgingAsset);
 const readStayData=content=>{const marker='export const STAYS = ',start=content.indexOf(marker);if(start<0)throw Error('STAYS export missing');const rest=content.slice(start+marker.length),end=rest.lastIndexOf(';');if(end<0)throw Error('STAYS export terminator missing');return JSON.parse(rest.slice(0,end));};
 const sourceData=readStayData(fs.readFileSync(sourcePath,'utf8')),liveData=readStayData(fs.readFileSync(livePath,'utf8'));
 if(sourceData['805']?.photos?.length!==26||sourceData['1008']?.photos?.length!==15||liveData['805']?.photos?.length!==26||liveData['1008']?.photos?.length!==15)throw Error('SAFE ABORT: live and source galleries must match the verified AP805=26/AP1008=15 baseline.');
 if(JSON.stringify(sourceData)!==JSON.stringify(liveData))throw Error('SAFE ABORT: source lodging data differs from the currently published data.');
 const photos=sourceData['805'].photos;
 if(new Set(photos).size!==photos.length||!photos.every(url=>{try{return new URL(url).protocol==='https:';}catch{return false;}}))throw Error('SAFE ABORT: AP805 photo references are duplicated or invalid.');
 const modulePath=path.join(root,'assets/js/hospedaje.js'),moduleContent=fs.readFileSync(modulePath,'utf8');
 const expectedImport='import { STAYS } from "./data/lodging.js?v='+runtimeLodgingCacheVersion+'";';
 if(!moduleContent.includes(expectedImport))throw Error('SAFE ABORT: lodging module does not import the explicitly versioned data asset.');
 for(const asset of [runtimeLodgingAsset,'assets/js/hospedaje.js']){
  const destination=path.join(out,asset);fs.mkdirSync(path.dirname(destination),{recursive:true});fs.copyFileSync(path.join(root,asset),destination);
 }
 const pageSources=[
  ['hospedaje/805/index.html','src="/assets/js/hospedaje.js?v=20261114-gallery"'],
  ['pt/hospedaje/805/index.html','src="/assets/js/hospedaje.js"'],
  ['en/hospedaje/805/index.html','src="/assets/js/hospedaje.js"']
 ];
 const newScript='src="/assets/js/hospedaje.js?v='+runtimeLodgingCacheVersion+'"';
 for(const [relativePath,oldScript] of pageSources){
  const pagePath=path.join(out,relativePath);
  if(!fs.existsSync(pagePath))throw Error('SAFE ABORT: published AP805 page is missing: '+relativePath);
  const html=fs.readFileSync(pagePath,'utf8'),count=html.split(oldScript).length-1;
  if(count!==1)throw Error('SAFE ABORT: expected exactly one AP805 script reference in '+relativePath+', found '+count);
  const updated=html.replace(oldScript,newScript);
  if(updated.replace(newScript,oldScript)!==html)throw Error('SAFE ABORT: AP805 page changed beyond its gallery script URL in '+relativePath);
  fs.writeFileSync(pagePath,updated);
 }
 console.log('Verified AP805 cache refresh: 0 locale pages rendered; gallery module/data cache-busted; only 3 existing ES/PT/EN AP805 script URLs updated.');
}else copy(root,out);
for(const route of deletedSourceRoutes)for(const language of baseLocales){
 const localized=prefix(route,language);
 const destination=path.join(out,localized.endsWith('/')?localized.slice(1)+'index.html':localized.slice(1));
 fs.rmSync(destination,{force:true});
}
const browser=targets.length?await chromium.launch(await buildBrowserOptions()):null;
let next=0;const manifest=[];const prunedRoutes=new Set();const errors=[];
async function worker(){
 const context=await browser.newContext({viewport:{width:1365,height:900}});
 await context.route('**/*',async r=>{
   const requestUrl=new URL(r.request().url());
   if(requestUrl.origin===base){
    const requestPath=decodeURIComponent(requestUrl.pathname);
    const sourcePath=requestPath.replace(/^\/(?:pt|en)(?=\/|$)/i,'')||'/';
    let file=path.resolve(root,'.'+sourcePath);
    if(!file.startsWith(root+path.sep)&&file!==root)return r.fulfill({status:403,body:'Forbidden'});
    if(fs.existsSync(file)&&fs.statSync(file).isDirectory())file=path.join(file,'index.html');
    if(!fs.existsSync(file))return r.fulfill({status:404,body:'Not found'});
    const contentType=types[path.extname(file)]||'application/octet-stream';
    if(file.endsWith('.html')){
     let html=repairBareHeadMeta(adaptLegacyScripts(fs.readFileSync(file,'utf8'),sourcePath)).replace(/<html\b/i,'<html data-ec-locale-routes="true"');
     html=html.replace('src="https://cdn.tailwindcss.com"','src="https://cdn.tailwindcss.com/3.4.17"')
      .replace('src="https://unpkg.com/react@18/','src="https://unpkg.com/react@18.3.1/')
      .replace('src="https://unpkg.com/react-dom@18/','src="https://unpkg.com/react-dom@18.3.1/');
     html=html.replace(/<head>/i,'<head><base data-ec-build-base href="'+sourcePath+'">'+bootstrap)
      .replace(/<meta\b[^>]*http-equiv=["']refresh["'][^>]*>/gi,'');
     return r.fulfill({status:200,body:html,contentType});
    }
    return r.fulfill({status:200,body:fs.readFileSync(file),contentType});
   }
   return r.fulfill({status:200,body:libraries.get(r.request().url())||'',contentType:r.request().resourceType()==='script'?'text/javascript':'text/plain'});
  });
 const page=await context.newPage();
 while(next<targets.length){
 const target=targets[next++],route=target.outputRoute||prefix(target.route,target.language);
  try{
   if(target.language==='FR'){
    if(!frenchPreview)throw Error('FR candidate is not authorized outside isolated preview');
    manifest.push(emitFrenchPreview({root,out,source:target.route,candidate:target.frenchCandidate,origin,candidateRoute:route,sourceFile:target.file}));
    continue;
   }
   if (regionalRouteSet.has(target.route)) {
    const destination = path.join(out, route.slice(1), 'index.html');
    fs.mkdirSync(path.dirname(destination), { recursive: true });
    fs.writeFileSync(destination, renderRegionalRoute(target.route, target.language));
    manifest.push({ route, source: target.route, language: target.language, indexable: true, generated: true });
    continue;
   }
   if(mirrorRoutes.includes(target.route)){
    const destination=path.join(out,route.slice(1)+'index.html');fs.mkdirSync(path.dirname(destination),{recursive:true});
    fs.writeFileSync(destination,renderBuziosMirror(target.route,target.language));
    manifest.push({route,source:target.route,language:target.language,indexable:!provisionalBuziosBeach(target.route),generated:true});continue;
   }
   if(provisionalBuziosBeach(target.route)){
    const destination=path.join(out,route.endsWith('/')?route.slice(1)+'index.html':route.slice(1));
    if(target.language==='ES'){
     fs.mkdirSync(path.dirname(destination),{recursive:true});
     fs.copyFileSync(target.file,destination);
     manifest.push({route,source:target.route,language:target.language,lang:'es',indexable:false,generated:true,passthrough:true});
    }else{
     if(fs.existsSync(destination))fs.unlinkSync(destination);
     prunedRoutes.add(route);
    }
    continue;
   }
   const source=fs.readFileSync(target.file,'utf8');
   const alias=source.match(/<meta\b[^>]*http-equiv=["']refresh["'][^>]*>/i);
   if(alias){
    const destination=new URL(alias[0].match(/url=([^"'>]+)/i)[1],base+target.route);
    const finalPath=prefix(destination.pathname,target.language)+destination.search+destination.hash;
    let html=source.replace(/<html\b[^>]*>/i,`<html lang="${target.language==='PT'?'pt-BR':target.language.toLowerCase()}">`)
      .replace(/(url=)([^"'>]+)/i,(_,key)=>key+finalPath)
      .replace(/window\.location\.replace\([^)]*\)/,`window.location.replace(${JSON.stringify(finalPath)})`)
      .replace(/(<link[^>]*rel=["']canonical["'][^>]*href=)["'][^"']*["']/i,`$1"${origin+finalPath}"`)
      .replace(/href=["']\.\.\/[^"']+["']/g,`href="${finalPath}"`);
    const seoCopy=SEO_METADATA[target.route]?.[target.language];
    if(seoCopy){
     const [title,description]=seoCopy;
     html=html.replace(/<title\b[^>]*>[\s\S]*?<\/title>/i,`<title>${escapeHtml(title)}</title>`);
     html=setHtmlMeta(html,'name','description',description);
     html=setHtmlMeta(html,'property','og:title',title);
     html=setHtmlMeta(html,'property','og:description',description);
     html=setHtmlMeta(html,'property','og:url',origin+finalPath);
     html=setHtmlMeta(html,'name','twitter:title',title);
     html=setHtmlMeta(html,'name','twitter:description',description);
    }
    const dest=path.join(out,route.slice(1)+'index.html');fs.mkdirSync(path.dirname(dest),{recursive:true});fs.writeFileSync(dest,html);
    manifest.push({route,source:target.route,language:target.language,indexable:false,redirect:finalPath});continue;
   }
   await page.goto(base+route,{waitUntil:'load',timeout:30000});
   if(new URL(page.url()).pathname!==route)throw Error('Unexpected client navigation '+page.url());
   await page.evaluate(async language=>{
    const scripts=[...document.querySelectorAll('script[type="module"][src]')];
    for(const script of scripts){if(new URL(script.src).origin===location.origin){const module=await import(script.src);if(module.ready)await module.ready;}}
    const i18n=await import('/assets/js/i18n.js');i18n.setLanguage(language);
    const site=scripts.find(s=>new URL(s.src).pathname.endsWith('/assets/js/site.js'));
    if(site)(await import(site.src)).apply(language);
    const buzios=scripts.find(s=>s.src.endsWith('/assets/js/buzios-page.js'));
    if(buzios)(await import(buzios.src)).apply(language);
    for(const name of ['luggage-page.js','bounce-integration.js']){const script=scripts.find(s=>s.src.endsWith('/assets/js/'+name));if(script)(await import(script.src)).apply(language);}
    await new Promise(r=>setTimeout(r,80));
    if(typeof window.ecApplyPracticalSummaryLocale==="function")window.ecApplyPracticalSummaryLocale(language);
   },target.language);
   const value=await page.evaluate(({origin,route,indexable,allRoutes,originalLanguageBar,seoCopy,standaloneTranslations,frenchHomeIndexable})=>{
    const language=document.documentElement.lang;
    if(standaloneTranslations&&/^\/experiencias\/pedra-(?:telegrafo|gavea|bonita)\/$/.test(route.replace(/^\/(?:pt|en)(?=\/|$)/,''))){
     const selected=language==='pt-BR'?'PT':language==='en'?'EN':'ES';
     if(selected!=='ES'){
      const walker=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
      let node;while((node=walker.nextNode())){
       const parent=node.parentElement;
       if(!parent||['SCRIPT','STYLE','NOSCRIPT'].includes(parent.tagName))continue;
       const original=node.nodeValue,trimmed=original.trim(),translation=standaloneTranslations[trimmed]?.[selected];
       if(translation)node.nodeValue=original.replace(trimmed,translation);
      }
     }
    }
    const canonical=origin+route;
    const sourcePath=route.replace(/^\/(pt|en)(?=\/|$)/,'')||'/';
    const prefix=(r,l)=>l==='es'?r:'/'+l+r;
    const isProvisionalBuziosBeach=r=>/^\/destinos\/buzios\/playas\/[^/]+\/$/.test(r);
    const setMeta=(key,content,attribute=key.includes(':')?'property':'name')=>{let m=document.querySelector(`meta[property="${key}"],meta[name="${key}"]`);if(!m){m=document.createElement('meta');m.setAttribute(attribute,key);document.head.appendChild(m);}m.content=content;m.removeAttribute('data-ec-content');};
    if(seoCopy){
     document.title=seoCopy[0];
     setMeta('description',seoCopy[1],'name');
     setMeta('og:title',seoCopy[0]);setMeta('og:description',seoCopy[1]);
    }
    if(sourcePath.startsWith('/naturaleza/')){
     setMeta('twitter:title',document.title,'name');
     setMeta('twitter:description',document.querySelector('meta[name="description"]')?.content||'','name');
     const heroAlt=document.querySelector('main img:not([src*="/assets/brand/"])')?.alt?.trim();
     const imageAlt=heroAlt||(language==='pt-BR'?'Paisagem natural do Rio de Janeiro':language==='en'?'Nature landscape in Rio de Janeiro':'Paisaje natural de Río de Janeiro');
     setMeta('og:image:alt',imageAlt);
     if(!document.querySelector('meta[name="twitter:card"]'))setMeta('twitter:card','summary_large_image','name');
    }
    const title=document.title,description=document.querySelector('meta[name="description"]')?.content;
    if(!title||!description)throw Error('Missing title/description');
    setMeta('og:title',title);setMeta('og:description',description);
    setMeta('twitter:title',title,'name');setMeta('twitter:description',description,'name');
    if(!document.querySelector('meta[property="og:image"]')){
     const image=document.querySelector('main img:not([src*="/assets/brand/"])');
     if(image?.getAttribute('src')){
      setMeta('og:image',new URL(image.getAttribute('src'),origin+sourcePath).href);
      if(image.alt)setMeta('og:image:alt',image.alt);
     }
    }
    let link=document.querySelector('link[rel="canonical"]');
    if(link)link.href=canonical;
    setMeta('og:url',canonical);setMeta('og:locale',language==='pt-BR'?'pt_BR':language==='en'?'en_US':'es_ES');
    for(const node of document.querySelectorAll('link[hreflang],meta[property="og:locale:alternate"]'))node.remove();
    if(indexable){
     if(!link){link=document.createElement('link');link.rel='canonical';link.href=canonical;document.head.appendChild(link);}
     for(const l of ['es','pt','en','x-default']){const a=document.createElement('link');a.rel='alternate';a.hreflang=l==='pt'?'pt-BR':l;a.href=origin+prefix(sourcePath,l==='x-default'?'es':l);document.head.appendChild(a);}
     if(frenchHomeIndexable&&sourcePath==='/'){const a=document.createElement('link');a.rel='alternate';a.hreflang='fr';a.href=origin+'/fr/';document.head.appendChild(a);}
    }
    const sourceBase=document.querySelector('base[data-ec-build-base]').href;
    for(const el of document.querySelectorAll('[src],[href],[poster],[action]')){
     for(const attr of ['src','href','poster','action']){
      const raw=el.getAttribute(attr);if(!raw||raw.startsWith('#')||/^(?:data:|mailto:|tel:|javascript:)/i.test(raw))continue;
      const url=new URL(raw,sourceBase);
      if(url.origin===location.origin){
       const unlocalized=url.pathname.replace(/^\/(?:pt|en)(?=\/|$)/i,'')||'/';
       el.setAttribute(attr,(isProvisionalBuziosBeach(unlocalized)?unlocalized:url.pathname)+url.search+url.hash);
      }
     }
    }
    // srcset URLs and inline CSS resources retain their original ES base.
    for(const el of document.querySelectorAll('[srcset]')){
      const raw=el.getAttribute('srcset');
      // Commas inside Cloudinary transformation URLs are not separators.
      if(!/\s+\d+(?:\.\d+)?[wx]/.test(raw)){
        const u=new URL(raw,sourceBase);if(u.origin===location.origin)el.setAttribute('srcset',u.pathname);
      }else el.setAttribute('srcset',raw.replace(/(\S+)\s+(\d+(?:\.\d+)?[wx])/g,(whole,url,descriptor)=>{const u=new URL(url,sourceBase);return u.origin===location.origin?u.pathname+' '+descriptor:whole;}));
    }
    for(const el of document.querySelectorAll('style,[style]')){
      const css=el.tagName==='STYLE'?el.textContent:el.getAttribute('style');
      const normalized=css.replace(/url\((['"]?)([^)'"\s]+)\1\)/g,(whole,q,value)=>{if(/^(?:data:|https?:|#)/.test(value))return whole;return `url(${q}${new URL(value,sourceBase).pathname}${q})`;});
      if(el.tagName==='STYLE')el.textContent=normalized;else el.setAttribute('style',normalized);
    }
    // Keep original resource base for inline imports/fetch in legacy renderers.
    // Navigation links are already locale-aware absolute paths.
    document.querySelector('base[data-ec-build-base]').setAttribute('href',sourcePath);
    // Recreate JS-only action buttons on load so their event handlers aren't lost.
    document.querySelector('.ec-global-actions')?.remove();
    if(!originalLanguageBar)document.querySelectorAll('.lang-switcher').forEach(n=>n.remove());
    // No per-build user state or externally supplied widget DOM is serialized.
    document.querySelectorAll('iframe[src^="about:"],script[src^="https://tpembd.com/"]').forEach(n=>n.remove());
    for(const s of document.querySelectorAll('script[type="application/ld+json"]')){
     try{const data=JSON.parse(s.textContent);const update=v=>{if(Array.isArray(v))return v.forEach(update);if(!v||typeof v!=='object')return;
      if(['WebPage','Article'].includes(v['@type'])){v.url=canonical;v.inLanguage=language;if(v.name!==undefined)v.name=title;if(v.description!==undefined)v.description=description;}
      for(const nested of Object.values(v))if(typeof nested==='object')update(nested);
     };update(data);s.textContent=JSON.stringify(data);}catch{throw Error('Invalid structured data');}
    }
    if(indexable&&sourcePath!=='/'){
     const crumbs=[{name:'Ernestinho Carioca',item:origin+prefix('/',language==='pt-BR'?'pt':language)}];
     const parent='/'+sourcePath.split('/').filter(Boolean)[0]+'/';
     if(parent!==sourcePath&&allRoutes.includes(parent)){
      const a=[...document.querySelectorAll('.topbar nav a')].find(a=>new URL(a.href).pathname===prefix(parent,language==='pt-BR'?'pt':language));
      if(a)crumbs.push({name:a.textContent.trim(),item:origin+prefix(parent,language==='pt-BR'?'pt':language)});
     }
     crumbs.push({name:document.querySelector('h1')?.textContent.trim()||title,item:canonical});
     const s=document.createElement('script');s.type='application/ld+json';s.dataset.ecBreadcrumb='';s.textContent=JSON.stringify({'@context':'https://schema.org','@type':'BreadcrumbList',itemListElement:crumbs.map((c,i)=>({'@type':'ListItem',position:i+1,...c}))});document.head.appendChild(s);
    }
    return {html:'<!doctype html>\n'+document.documentElement.outerHTML,title,description,lang:language,canonical,indexable,textLength:document.body.innerText.length,h1:document.querySelectorAll('h1').length};
   },{origin,route,indexable:indexableRoutes.has(target.route),allRoutes:[...indexableRoutes],originalLanguageBar:/class=["'][^"']*\blang-switcher\b/.test(source),seoCopy:SEO_METADATA[target.route]?.[target.language]||null,standaloneTranslations:STANDALONE_EXPERIENCE_TRANSLATIONS,frenchHomeIndexable});
   // Redirect-only source documents remain redirect-only and never get hreflang.
   const original=fs.readFileSync(target.file,'utf8');const refresh=original.match(/<meta\b[^>]*http-equiv=["']refresh["'][^>]*>/i);
   if(refresh){value.html=value.html.replace('</head>',refresh[0].replace(/(url=)([^"'>]+)/i,(_,p,destination)=>{const u=new URL(destination,base+target.route);return p+prefix(u.pathname,target.language)+u.search+u.hash;})+'</head>');}
   const destination=path.join(out,route.endsWith('/')?route.slice(1)+'index.html':route.slice(1));
   fs.mkdirSync(path.dirname(destination),{recursive:true});fs.writeFileSync(destination,value.html);
   delete value.html;manifest.push({route,source:target.route,language:target.language,...value});
   if(manifest.length%100===0)console.log(`Generated ${manifest.length}/${targets.length}`);
  }catch(e){errors.push({route,error:e.message});console.error(`[build route ${route}]`,e.stack||e.message);}
 }
 await context.close();
}
try{if(browser)await Promise.all(Array.from({length:Math.max(1,Math.min(3,Number(process.env.EC_BUILD_WORKERS||3)))},worker));}finally{if(browser)await browser.close().catch(error=>console.warn('Browser close after build:',error.message));server.close();}
if(errors.length)throw Error(JSON.stringify(errors));
if(previous){const changed=new Set([...manifest.map(r=>r.route),...prunedRoutes]);manifest.push(...previous.routes.filter(r=>!changed.has(r.route)&&!deletedSourceRoutes.has(r.source)));}
if(frenchHomeIndexable&&!manifest.some(r=>r.route==='/fr/'))manifest.push({route:'/fr/',source:'/fr/',language:'fr',indexable:true,generated:false,passthrough:true});
// The published manifest can carry a legacy /fr/ entry marked indexable even
// though the preserved French HTML is explicitly noindex. Never add that
// stale marker to the new public sitemap, and never change the French HTML.
if(useLiveIncremental&&manifest.some(row=>row.route==='/fr/')){
 const frenchFile=path.join(out,'fr','index.html');
 if(!fs.existsSync(frenchFile))throw Error('SAFE ABORT: legacy /fr/ manifest entry exists but published French HTML is missing');
 const frenchMarkup=fs.readFileSync(frenchFile,'utf8');
 const frenchRobotsNoindex=[...frenchMarkup.matchAll(/<meta\b[^>]*>/gi)].some(([tag])=>
  /\bname\s*=\s*["']robots["']/i.test(tag)&&/\bcontent\s*=\s*["'][^"']*\b(?:noindex|none)\b/i.test(tag));
 if(!frenchRobotsNoindex)throw Error('SAFE ABORT: legacy /fr/ must remain noindex; refusing to alter French indexability');
 for(let i=manifest.length-1;i>=0;i--)if(manifest[i].route==='/fr/')manifest.splice(i,1);
 console.log('Omitted stale /fr/ manifest entry; preserved French noindex HTML unchanged');
}

manifest.sort((a,b)=>a.route.localeCompare(b.route));
const isPilot=frenchPreview||(previous?previous.pilot:!!pilot);
const outputManifest=path.join(out,'locale-manifest.json');
fs.writeFileSync(outputManifest,JSON.stringify({sourceDocuments:files.length,indexablePerLanguage:indexableRoutes.size,generated:manifest.length,pilot:isPilot,sourceCommit:currentCommit,routes:manifest},null,2));
if(frenchPlan){
 const emitted=new Map(manifest.filter(row=>row.language==='FR'&&row.preview).map(row=>[row.source,row]));
 const review=frenchPlan.review.map(row=>{const result=emitted.get(row.contentId);return {...row,qaStatus:result?'preview-emitted-not-reviewed':row.qaStatus};});
 fs.writeFileSync(path.join(out,'french-review-inventory.json'),JSON.stringify({sourceCommit:currentCommit,preview:true,review,rejected:frenchPlan.rejected},null,2));
}
if(!isPilot&&!runtimeAssetOnlyRelease)execFileSync('python3',[path.join(root,'scripts/build_sitemap.py'),'--root',out,'--manifest',outputManifest],{stdio:'inherit'});
if(runtimeAssetOnlyRelease)console.log('Preserved live sitemap unchanged; no locale routes were added or rendered.');
console.log(runtimeAssetOnlyRelease?`Complete: asset-only release; ${targets.length} HTML rendered; ${manifest.length} manifest routes preserved.`:`Complete: ${manifest.length} generated HTML; ${indexableRoutes.size} indexable URLs per language.`);
