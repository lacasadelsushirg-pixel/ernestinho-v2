import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {spawnSync} from 'node:child_process';

const root=path.resolve(path.dirname(new URL(import.meta.url).pathname),'..');
const sandbox=fs.mkdtempSync(path.join(os.tmpdir(),'ec-incremental-qa-'));
const live=path.join(sandbox,'public_html');
const dist=path.join(sandbox,'dist');
const origin='https://www.ernestinhocarioca.com.br';
fs.mkdirSync(path.join(live,'fr'),{recursive:true});
fs.mkdirSync(dist,{recursive:true});

const execute=(liveRoot,args=['--plan-only'])=>spawnSync(process.execPath,['scripts/build_multilingual.mjs',...args],{
 cwd:root,
 encoding:'utf8',
 maxBuffer:10*1024*1024,
 env:{...process.env,EC_LIVE_ROOT:liveRoot,EC_DIST_ROOT:dist,EC_BUILD_WORKERS:'1'}
});
const localize=(source,language)=>language==='ES'?source:`/${language.toLowerCase()}${source}`;

try{
 const indexableSources=['/','/transportes/transporte-privado/'];
 for(let index=0;index<1194;index++)indexableSources.push(`/preserved-${index}/`);
 const nonIndexableSources=['/quiero/',...Array.from({length:7},(_,index)=>`/private-fixture-${index}/`)];
 const sources=[...indexableSources,...nonIndexableSources];
 const routes=[];
 for(const source of sources)for(const language of ['ES','PT','EN']){
  const route=localize(source,language);
  const relative=route==='/'?'index.html':route.slice(1)+'index.html';
  const destination=path.join(live,relative);
  fs.mkdirSync(path.dirname(destination),{recursive:true});
  const alternates=[['es',localize(source,'ES')],['pt-BR',localize(source,'PT')],['en',localize(source,'EN')],['x-default',localize(source,'ES')]]
   .map(([lang,href])=>`<link rel="alternate" hreflang="${lang}" href="${origin+href}">`).join('');
  const isIndexable=indexableSources.includes(source);
  const robots=isIndexable?'':'<meta name="robots" content="noindex,nofollow">';
  const body=route==='/en/preserved-1193/'?'PRESERVE-DEEP-SENTINEL':'published fixture';
  fs.writeFileSync(destination,`<!doctype html><html><head><link rel="canonical" href="${origin+route}">${robots}${alternates}</head><body>${body}</body></html>`);
  routes.push({route,source,language,indexable:isIndexable});
 }
 const frenchHtml='<!doctype html><html lang="fr"><head><meta name="robots" content="noindex,nofollow"><link rel="canonical" href="'+origin+'/fr/"></head><body>PRIVATE-FR-SENTINEL</body></html>';
 fs.writeFileSync(path.join(live,'fr','index.html'),frenchHtml);
 // Reproduce Hostinger's 2026-11-22 failure: stale legacy FR route marked
 // indexable in the manifest despite a real French noindex page.
 routes.push({route:'/fr/',source:'/fr/',language:'fr',indexable:true,generated:false,passthrough:true});
 fs.writeFileSync(path.join(live,'sitemap.xml'),'<urlset/>');
 fs.writeFileSync(path.join(live,'locale-manifest.json'),JSON.stringify({
  sourceDocuments:1204,
  indexablePerLanguage:1196,
  generated:3613,
  pilot:false,
  sourceCommit:'13281f87fb16ba57be07f230c00d877657ba7bdf',
  routes
 }));

 const transferSource=fs.readFileSync(path.join(root,'transportes/transporte-privado/index.html'),'utf8');
 if ((transferSource.match(/ec-holiday-note/g)||[]).length!==3) throw Error('source holiday notices missing');
 if ((transferSource.match(/ec-transfer-season-alert/g)||[]).length<2) throw Error('source seasonal alert missing');
 for (const id of ['ec-rate-pill','ec-rate-validity','ec-rate-source']) {
  if (!transferSource.includes('id="'+id+'"')) throw Error('dynamic fare hook missing: '+id);
 }
 for (const fare of ['["Barra da Tijuca → Conceição de Jacareí / Angra dos Reis",530,630,780]','["Recreio → Conceição de Jacareí / Angra dos Reis",530,630,780]']) {
  if (!transferSource.includes(fare)) throw Error('Costa Verde calculator fare missing: '+fare);
 }
 if (!transferSource.includes('R$ 530</td><td>R$ 630</td><td>R$ 780</td>')) throw Error('Costa Verde table fares missing');
 const planned=execute(live);
 if(planned.status!==0)throw Error('valid incremental plan failed:\n'+planned.stdout+'\n'+planned.stderr);
 const jsonLine=planned.stdout.trim().split('\n').find(line=>line.startsWith('{"mode"'));
 const plan=JSON.parse(jsonLine||'null');
 if(plan?.mode!=='incremental'||JSON.stringify(plan.selectedRoutes)!=='["/","/quiero/","/transportes/transporte-privado/"]'||JSON.stringify(plan.targets)!=='["/","/pt/","/en/","/quiero/","/pt/quiero/","/en/quiero/","/transportes/transporte-privado/","/pt/transportes/transporte-privado/","/en/transportes/transporte-privado/"]'){
  throw Error('unexpected incremental plan: '+jsonLine);
 }

 const missing=path.join(sandbox,'missing-public-html');
 fs.mkdirSync(missing);
 const sentinel=path.join(dist,'SAFE_ABORT_SENTINEL');
 fs.writeFileSync(sentinel,'keep-me');
 const refused=execute(missing);
 if(refused.status===0)throw Error('missing manifest did not abort');
 if(fs.readFileSync(sentinel,'utf8')!=='keep-me')throw Error('safe abort modified dist');
 if(!refused.stderr.includes('SAFE ABORT: a verified published manifest is required')){
  throw Error('missing manifest did not report the safe-abort reason');
 }

 const built=execute(live,[]);
 if(built.status!==0)throw Error('full-tree incremental QA failed:\n'+built.stdout+'\n'+built.stderr);
 if(!built.stdout.includes('Build mode: incremental; rendering 9 of 3612 locale pages'))throw Error('incremental build did not render exactly 9/3612 pages');
 if(!built.stdout.includes('Seeded 3613 published routes from public_html'))throw Error('published tree was not seeded before rendering');
 for (const route of ['/transportes/transporte-privado/index.html','pt/transportes/transporte-privado/index.html','en/transportes/transporte-privado/index.html']) {
  const page=fs.readFileSync(path.join(dist,route),'utf8');
  if ((page.match(/ec-holiday-note/g)||[]).length!==3) throw Error('holiday notices missing from '+route);
  if ((page.match(/ec-transfer-season-alert/g)||[]).length<2) throw Error('seasonal alert missing from '+route);
  for (const id of ['ec-rate-pill','ec-rate-validity','ec-rate-source']) {
   if (!page.includes('id="'+id+'"')) throw Error('dynamic fare hook missing from '+route+': '+id);
  }
 }
 if(!fs.readFileSync(path.join(dist,'en','preserved-1193','index.html'),'utf8').includes('PRESERVE-DEEP-SENTINEL'))throw Error('unrelated deep EN page was not preserved');
 if(fs.readFileSync(path.join(dist,'fr','index.html'),'utf8')!==frenchHtml)throw Error('private FR tree was overwritten');
 const outputManifest=JSON.parse(fs.readFileSync(path.join(dist,'locale-manifest.json'),'utf8'));
 if(outputManifest.routes.length!==3612||outputManifest.routes.filter(entry=>entry.indexable).length!==3588)throw Error('route inventory changed during incremental build');
 if(outputManifest.routes.some(entry=>entry.route==='/fr/'))throw Error('legacy indexable FR route was not removed from the public manifest');
 if(!built.stdout.includes('Omitted stale /fr/ manifest entry; preserved French noindex HTML unchanged'))throw Error('legacy French manifest correction was not exercised');
 const sitemap=fs.readFileSync(path.join(dist,'sitemap.xml'),'utf8');
 if((sitemap.match(/<url>/g)||[]).length!==3588||sitemap.includes('<loc>'+origin+'/fr/</loc>'))throw Error('public sitemap changed its 3588-route/FR-private contract');

 console.log('HOSTINGER INCREMENTAL QA PASS: 9/3612 rendered; 3613 published input documents incl legacy FR, 3612 output manifest routes, 3588 indexable routes, deep EN page, private FR tree and sitemap preserved; missing manifest aborts before dist changes.');
}finally{
 fs.rmSync(sandbox,{recursive:true,force:true});
}

// Exercise the previously untested four-locale preview alongside (never instead of) the protected incremental assertions.
const fourLocaleQA=spawnSync(process.execPath,['scripts/qa_four_locale_preview.mjs'],{cwd:root,encoding:'utf8',maxBuffer:30*1024*1024,timeout:240000});
if(fourLocaleQA.stdout)console.log(fourLocaleQA.stdout);
if(fourLocaleQA.stderr)console.error(fourLocaleQA.stderr);
if(fourLocaleQA.error||fourLocaleQA.status!==0)throw Error('Four-locale isolated QA failed: '+(fourLocaleQA.error||fourLocaleQA.status));

 // Independent read-only inventory planner unit tests; not a replacement for any gate.
 const localeRecoveryQA=spawnSync('python3',['scripts/test_locale_recovery_plan.py'],{cwd:root,encoding:'utf8',timeout:30000});
 if(localeRecoveryQA.stdout)console.log(localeRecoveryQA.stdout);
 if(localeRecoveryQA.stderr)console.error(localeRecoveryQA.stderr);
 if(localeRecoveryQA.error||localeRecoveryQA.status!==0)throw Error('Locale recovery plan unit tests failed: '+(localeRecoveryQA.error||localeRecoveryQA.status));

 const memoryReconcileQA=spawnSync('python3',['scripts/test_reconcile_translation_memory.py'],{cwd:root,encoding:'utf8',timeout:30000});
 if(memoryReconcileQA.stdout)console.log(memoryReconcileQA.stdout);
 if(memoryReconcileQA.stderr)console.error(memoryReconcileQA.stderr);
 if(memoryReconcileQA.error||memoryReconcileQA.status!==0)throw Error('Translation memory reconciliation unit tests failed: '+(memoryReconcileQA.error||memoryReconcileQA.status));
