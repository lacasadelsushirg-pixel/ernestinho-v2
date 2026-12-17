// Extra isolated QA, in addition to the existing protected incremental test.
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';
import {buildBrowserOptions} from './build_browser.mjs';
import {loadBuildLibraries} from './build_vendor.mjs';
import {previewResources,localeRoute} from './french_preview.mjs';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const sandbox=fs.mkdtempSync(path.join(os.tmpdir(),'ec-four-locale-ci-'));
const live=path.join(sandbox,'live'),out=path.join(sandbox,'dist');
const origin='https://www.ernestinhocarioca.com.br';
const completeSources=['/','/guia/aeropuertos/','/guia/dinero/','/transportes/','/gastronomia/amir/'];
const missingSource='/transportes/transporte-privado/';
const sources=[...completeSources,missingSource];
const file=(base,route)=>path.join(base,route.slice(1),'index.html');
const body=s=>s.match(/<body\b[^>]*>[\s\S]*<\/body>/i)?.[0];
const require=createRequire(import.meta.url);
const {chromium}=require(process.env.EC_PLAYWRIGHT_PATH||'playwright-core');
const mime={'.html':'text/html;charset=utf-8','.js':'text/javascript','.mjs':'text/javascript','.css':'text/css','.json':'application/json','.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg','.webp':'image/webp','.svg':'image/svg+xml','.woff2':'font/woff2'};
function run(args) {
 const p=spawnSync(process.execPath,args,{cwd:root,encoding:'utf8',maxBuffer:20*1024*1024,timeout:180000,
   env:{...process.env,EC_DIST_ROOT:out,EC_LIVE_ROOT:live,EC_BUILD_WORKERS:'2'}});
 if(p.stdout)console.log(p.stdout);
 if(p.stderr)console.error(p.stderr);
 if(p.error||p.status!==0)throw Error('Four-locale QA command failed '+args.join(' ')+': '+(p.error||p.status));
}
let browser;
try{
 fs.mkdirSync(live,{recursive:true});
 fs.writeFileSync(path.join(live,'sentinel'),'never-touch-live');
 run(['--test','scripts/test_french_preview.mjs']);
 run(['scripts/build_multilingual.mjs','--full','--routes='+sources.join(','),'--french-preview']);
 assert.equal(fs.readFileSync(path.join(live,'sentinel'),'utf8'),'never-touch-live');
 assert.deepEqual(fs.readdirSync(live),['sentinel']);
 const manifest=JSON.parse(fs.readFileSync(path.join(out,'locale-manifest.json'),'utf8'));
 const inventory=JSON.parse(fs.readFileSync(path.join(out,'french-review-inventory.json'),'utf8'));
 assert.equal(manifest.pilot,true);
 assert.equal(inventory.preview,true);
 assert.equal(inventory.review.length,sources.length);
 assert.equal(manifest.routes.length,sources.length*3+completeSources.length);
 assert.equal(fs.existsSync(path.join(out,'sitemap.xml')),false);
 for(const source of sources)for(const language of ['ES','PT','EN']){
   const route=localeRoute(source,language);
   const m=manifest.routes.find(row=>row.route===route);
   assert.ok(m,route+' missing');
   assert.ok(fs.existsSync(file(out,route)),route+' HTML missing');
 }
 const absent=inventory.review.find(row=>row.contentId===missingSource);
 assert.equal(absent.routes.FR,null);
 assert.equal(absent.candidateStatus,'missing-valid-historical-candidate');
 assert.equal(manifest.routes.some(r=>r.route===localeRoute(missingSource,'FR')),false);
 for(const source of completeSources){
   const review=inventory.review.find(r=>r.contentId===source);
   const m=manifest.routes.find(row=>row.route===review.routes.FR);
   assert.ok(m?.preview&&m.indexable===false,source+' FR must remain preview only');
   assert.equal(review.translationStatus,'unreviewed');
   assert.equal(review.qaStatus,'preview-emitted-not-reviewed');
   assert.equal(review.candidateHash,m.candidateHash);
   assert.equal(review.sourceHash,m.sourceHash);
   const previous=fs.readFileSync(file(root,m.route),'utf8');
   const generated=fs.readFileSync(file(out,m.route),'utf8');
   assert.equal(body(generated),body(previous),m.route+' body lost');
   assert.deepEqual(previewResources(generated),previewResources(previous),m.route+' references lost');
   assert.match(generated,/<meta name="robots" content="noindex,nofollow">/);
 }
 // Browser smoke on real generated FR HTML. All requests are intercepted:
 // only copied fixture assets and repository-vendored libraries are served.
 // Remote image availability and external third-party behaviour remain unverified.
 const vendor=await loadBuildLibraries();
 browser=await chromium.launch(await buildBrowserOptions());
 const context=await browser.newContext({viewport:{width:1365,height:900}});
 const external=new Set();
 const missingLocal=new Set();
 await context.route('**/*',async r=>{
   const request=r.request(), u=new URL(request.url());
   if(vendor.has(u.href))return r.fulfill({status:200,body:vendor.get(u.href),contentType:'text/javascript'});
   if(u.origin!==origin){external.add(u.href);return r.abort();}
   let filename=path.resolve(out,'.'+decodeURIComponent(u.pathname));
   if(filename!==out&&!filename.startsWith(out+path.sep))return r.fulfill({status:403,body:''});
   if(fs.existsSync(filename)&&fs.statSync(filename).isDirectory())filename=path.join(filename,'index.html');
   if(!fs.existsSync(filename)||!fs.statSync(filename).isFile()){missingLocal.add(u.pathname);return r.fulfill({status:404,body:'not present in isolated selected batch'});}
   return r.fulfill({status:200,body:fs.readFileSync(filename),contentType:mime[path.extname(filename)]||'application/octet-stream'});
 });
 const page=await context.newPage();
 for(const source of completeSources){
   const route=inventory.review.find(r=>r.contentId===source).routes.FR;
   const response=await page.goto(origin+route,{waitUntil:'domcontentloaded',timeout:20000});
   assert.equal(response.status(),200,route);
   await page.waitForTimeout(200);
   const snapshot=await page.evaluate(()=>({route:location.pathname,lang:document.documentElement.lang,title:document.title,text:document.querySelector('main')?.textContent.trim().length||0}));
   assert.equal(snapshot.route,route,'unexpected client-side language redirect');
   assert.equal(snapshot.lang,'fr','unexpected client-side language fallback');
   assert.ok(snapshot.title&&snapshot.text,route+' missing title or main content');
 }
 await context.close();
 console.log('FOUR-LOCALE PREVIEW QA PASS: '+manifest.routes.length+' local HTML routes, '+completeSources.length+' FR body/resource checks and browser smoke; missing FR independently isolated; live sentinel unchanged. External requests not fetched: '+external.size+'; local references absent from selected fixture: '+missingLocal.size+'. No FR indexability claims.');
}finally{
 if(browser)await browser.close();
 fs.rmSync(sandbox,{recursive:true,force:true});
}
