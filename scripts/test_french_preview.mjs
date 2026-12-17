import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { frenchRoute, assertFrenchPreviewIsolation, frenchPreviewTargets, renderFrenchPreview, emitFrenchPreview, buildFrenchPreviewPlan, previewResources, localeRoute } from './french_preview.mjs';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const origin='https://www.ernestinhocarioca.com.br';
const sources=['/','/guia/aeropuertos/','/guia/dinero/','/transportes/'];
const file=(route)=>path.join(root, route.slice(1), 'index.html');
const body=html=>html.match(/<body\b[^>]*>[\s\S]*<\/body>/i)?.[0];

test('valid route prefix and no local traversal',()=>{
 assert.equal(frenchRoute('/'),'/fr/');
 assert.equal(frenchRoute('/guia/dinero/'),'/fr/guia/dinero/');
 for(const input of ['/fr/','/pt/guia/','/en/','/../','//','https://test/','/guia/dinero/?x=1']) assert.throws(()=>frenchRoute(input));
});
test('preview cannot use source tree, live tree, an ancestor or default output',()=>{
 const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'ec-preview-test-'));
 try {
 const live=path.join(tmp,'live'), candidate=path.join(tmp,'out');
 const opts={root,out:candidate,liveRoot:live,explicitOutput:true,explicitFull:true,pilot:sources,manualUpdating:false};
 assert.doesNotThrow(()=>assertFrenchPreviewIsolation(opts));
 for(const change of [{out:root},{out:path.dirname(root)},{out:'/'},{out:live},{out:path.join(live,'nested')},{explicitOutput:false},{explicitFull:false},{pilot:null},{manualUpdating:true}]) assert.throws(()=>assertFrenchPreviewIsolation({...opts,...change}));
 fs.mkdirSync(live); fs.symlinkSync(live,path.join(tmp,'alias'));
 assert.throws(()=>assertFrenchPreviewIsolation({...opts,out:path.join(tmp,'alias','nested')}));
 } finally {fs.rmSync(tmp,{recursive:true,force:true});}
});
test('selects four existing French pages; rejects missing or nonindexable source',()=>{
 const files=sources.map(file), routeFor=f=>sources[files.indexOf(f)], selectedRoutes=new Set(sources);
 const opts={files,routeFor,root,selectedRoutes,indexableRoutes:new Set(sources)};
 assert.equal(frenchPreviewTargets(opts).length,4);
 assert.throws(()=>frenchPreviewTargets({...opts,selectedRoutes:new Set([...sources,'/nonexistent/'])}),/No eligible historical/);
 assert.throws(()=>frenchPreviewTargets({...opts,indexableRoutes:new Set(['/'])}),/No eligible historical/);
});
test('four real repository French pages render in an isolated tree without changing body or images',()=>{
 const out=fs.mkdtempSync(path.join(os.tmpdir(),'ec-french-pilot-'));
 try {
 for(const source of sources){
   const candidate=file(frenchRoute(source));
   const html=fs.readFileSync(candidate,'utf8');
   const row=emitFrenchPreview({root,out,source,candidate,origin});
   const output=fs.readFileSync(path.join(out,row.route.slice(1),'index.html'),'utf8');
   assert.equal(body(output),body(html));
   assert.equal(row.indexable,false);
   assert.equal(row.preview,true);
   assert.match(row.sourceHash,/^[0-9a-f]{64}$/);
   assert.match(row.candidateHash,/^[0-9a-f]{64}$/);
   assert.match(output,/<meta name="robots" content="noindex,nofollow">/);
   assert.match(output,/<meta name="googlebot" content="noindex,nofollow">/);
   assert.ok(output.includes('href="'+origin+row.route+'"'));
   const head=output.match(/<head\b[^>]*>[\s\S]*?<\/head>/i)[0];
   assert.doesNotMatch(head,/<link\b[^>]*hreflang=/i);
   console.log('Verified actual candidate:',row.route,'body bytes:',Buffer.byteLength(body(output)));
 }
 } finally {fs.rmSync(out,{recursive:true,force:true});}
});
test('rejects non-French or redirect candidate',()=>{
 assert.throws(()=>renderFrenchPreview('<html lang="es"><head><title>Test</title></head><body>Hola</body></html>','/',origin));
 assert.throws(()=>renderFrenchPreview('<html lang="fr"><head><title>Test</title><meta http-equiv="refresh" content="0; url=/"></head><body>Bonjour</body></html>','/',origin));
});


test('existing four-locale prefixes remain compatible',()=>{
 for(const [locale,route] of Object.entries({ES:'/guia/',PT:'/pt/guia/',EN:'/en/guia/',FR:'/fr/guia/'})) assert.equal(localeRoute('/guia/',locale),route);
 assert.throws(()=>localeRoute('/','invalid'));
});
test('historical alternate paths and language switch mappings are preserved; missing and ambiguous IDs isolated',()=>{
 const fixture=fs.mkdtempSync(path.join(os.tmpdir(),'ec-fr-map-'));
 const write=(route,html)=>{const f=path.join(fixture,route.slice(1),'index.html');fs.mkdirSync(path.dirname(f),{recursive:true});fs.writeFileSync(f,html);return f;};
 const page=(route,source,extra='')=>'<html lang="fr"><head><title>Guide</title><link rel="canonical" href="'+origin+route+'"><link rel="alternate" hreflang="es" href="'+origin+source+'">'+extra+'</head><body><main><img src="/fr/photo.jpg" srcset="/fr/mobile.jpg 1x, /fr/desktop.jpg 2x" alt="Photo"><figcaption>Vue</figcaption><p>Bonjour</p></main></body></html>';
 try{
  const sourceRoutes=['/a/','/b/','/c/','/d/','/e/','/f/'];
  const files=sourceRoutes.map(r=>write(r,'<html lang="es"><body><main><img src="/es/foto.jpg" alt="Foto"><p>Hola</p></main></body></html>'));
  write('/fr/reelle/',page('/fr/reelle/','/a/'));
  write('/fr/dup1/',page('/fr/dup1/','/b/'));
  write('/fr/dup2/',page('/fr/dup2/','/b/'));
  write('/fr/d/',page('/fr/d/','/d/','<link rel="alternate" hreflang="en" href="'+origin+'/en/other/">'));
  write('/fr/e/',page('/fr/e/','/e/').replace('<link rel="alternate" hreflang="es" href="'+origin+'/e/">','').replace('<main>','<main><a hreflang="es" data-ec-language="ES" href="/e/">Espagnol</a>'));
  write('/fr/f/',page('/fr/f/','/f/').replace('lang="fr"','lang="es"'));
  const plan=buildFrenchPreviewPlan({files,routeFor:f=>sourceRoutes[files.indexOf(f)],root:fixture,selectedRoutes:new Set(sourceRoutes),indexableRoutes:new Set(sourceRoutes)});
  assert.deepEqual(plan.targets.map(t=>[t.route,t.outputRoute]),[['/a/','/fr/reelle/'],['/e/','/fr/e/']]);
  assert.equal(plan.review.find(r=>r.contentId==='/b/').candidateStatus,'ambiguous-historical-candidates');
  assert.equal(plan.review.find(r=>r.contentId==='/c/').candidateStatus,'missing-valid-historical-candidate');
  assert.equal(plan.review.find(r=>r.contentId==='/e/').association,'language-switch');
  assert.equal(plan.rejected.length,2);
  const row=plan.review.find(r=>r.contentId==='/a/');
  assert.ok(row.resources.media.some(x=>x.value==='/fr/photo.jpg'));
  assert.ok(row.sourceResources.media.some(x=>x.value==='/es/foto.jpg'));
  assert.equal(row.translationStatus,'unreviewed');
  assert.equal(row.googleIndexStatus,'unknown');
  const out=path.join(fixture,'out');
  const emitted=emitFrenchPreview({root:fixture,out,source:'/a/',sourceFile:files[0],candidate:plan.targets[0].frenchCandidate,candidateRoute:plan.targets[0].outputRoute,origin});
  assert.equal(emitted.route,'/fr/reelle/');
  assert.equal(emitted.indexable,false);
  assert.equal(body(fs.readFileSync(path.join(out,'fr/reelle/index.html'),'utf8')),body(fs.readFileSync(plan.targets[0].frenchCandidate,'utf8')));
 }finally{fs.rmSync(fixture,{recursive:true,force:true});}
});
test('localized resource extraction never substitutes Spanish resources or truncates srcsets',()=>{
 const res=previewResources('<picture><source srcset="https://cdn.example/a,b.jpg 1x, /fr/b.jpg 2x"><img data-src="/fr/lazy.jpg" alt="Rio"></picture><style>.x{background:url("/fr/banner.jpg")}</style><script src="/fr/runtime.js"></script><figcaption>Vue</figcaption>');
 assert.deepEqual(res.media.map(x=>x.attribute),['srcset','data-src','css-url']);
 assert.equal(res.media[0].value,'https://cdn.example/a,b.jpg 1x, /fr/b.jpg 2x');
 assert.deepEqual(res.scripts,[{kind:'script',value:'/fr/runtime.js'}]);
 assert.deepEqual(res.captions,[{kind:'alt',value:'Rio'},{kind:'figcaption',value:'Vue'}]);
});
test('every recoverable real French candidate keeps full body and literal media in isolated output',()=>{
 const frRoot=path.join(root,'fr');
 const candidateFiles=fs.readdirSync(frRoot,{recursive:true,withFileTypes:true}).filter(e=>e.isFile()&&e.name==='index.html').map(e=>path.join(e.parentPath||e.path,e.name));
 const allSources=candidateFiles.map(f=>'/'+path.relative(frRoot,f).split(path.sep).join('/').replace(/index\.html$/,''));
 const files=allSources.map(file);
 const indexableRoutes=new Set(allSources.filter(r=>fs.existsSync(file(r))));
 const out=fs.mkdtempSync(path.join(os.tmpdir(),'ec-fr-batch-'));
 try{
  const plan=buildFrenchPreviewPlan({root,files,routeFor:f=>allSources[files.indexOf(f)],selectedRoutes:new Set(allSources),indexableRoutes,origin});
  assert.ok(plan.targets.length>=sources.length);
  assert.equal(plan.review.length,allSources.length);
  for (const t of plan.targets) {
   const before=fs.readFileSync(t.frenchCandidate,'utf8');
   const row=emitFrenchPreview({root,out,source:t.route,sourceFile:t.file,candidate:t.frenchCandidate,candidateRoute:t.outputRoute,origin});
   const after=fs.readFileSync(path.join(out,row.route.slice(1),'index.html'),'utf8');
   assert.equal(body(after),body(before),row.route);
   assert.deepEqual(previewResources(after),previewResources(before),row.route);
   assert.equal(row.indexable,false);
  }
  console.log('Historical candidates rendered, byte-identical bodies and preserved references:',plan.targets.length,'/',allSources.length);
 } finally{fs.rmSync(out,{recursive:true,force:true});}
});
