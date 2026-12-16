import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { frenchRoute, assertFrenchPreviewIsolation, frenchPreviewTargets, renderFrenchPreview, emitFrenchPreview } from './french_preview.mjs';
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
