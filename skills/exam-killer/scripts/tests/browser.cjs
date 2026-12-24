// Run only on a locally generated version. A new offline, nonpersistent Edge profile.
const fs=require('node:fs'),path=require('node:path'),os=require('node:os');
const {pathToFileURL}=require('node:url'),assert=require('node:assert/strict');
const {chromium}=require(process.env.BANK_PLAYWRIGHT||path.join(os.homedir(),'.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright'));
const which=process.env.BANK_EDGE||'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const dest=path.resolve(process.argv[2]), folder=path.resolve(process.argv[3]);
const info=JSON.parse(fs.readFileSync(path.join(dest,'核验','版本.json'),'utf8')).info;
const url=pathToFileURL(path.join(dest,'成品','二刷选题.html')).href;
const keys=Object.keys(info.groups);
fs.mkdirSync(folder,{recursive:true});
async function check(browser,width){
 const mobile=width<741;
 const ctx=await browser.newContext({offline:true,isMobile:mobile,hasTouch:mobile,acceptDownloads:true,
   viewport:{width,height:mobile?844:920},deviceScaleFactor:1,locale:'zh-CN',colorScheme:mobile?'dark':'light'});
 const page=await ctx.newPage(),errors=[],web=[];
 page.setDefaultTimeout(11000);
 const output=s=>path.join(folder,width+'_'+s);
 page.on('pageerror',e=>errors.push(e.message));
 page.on('dialog',d=>d.accept());
 page.on('request',r=>{if(/^https?:/.test(r.url()))web.push(r.url())});
 const click=sel=>page.locator(sel).click();
 async function download(sel,name){
   const [file]=await Promise.all([page.waitForEvent('download',{timeout:55000}),click(sel)]);
   await file.saveAs(output(name));
   assert.ok(fs.statSync(output(name)).size>120);
 }
 try{
   await page.goto(url,{waitUntil:'load',timeout:90000});
   await page.waitForSelector('#tabs button');
   assert.match(await page.title(),/二刷/);
   assert.equal(await page.locator('#tabs button').count(),keys.length);
   assert(await page.evaluate(()=>document.body.scrollWidth<=window.innerWidth+1));
   for(const code of keys){
     const cur=info.groups[code];
     await click('#tabs [data-code="'+code+'"]');
     const first=page.locator('#firstPass');
     await first.click();
     const a=await page.evaluate(()=>[...st.sel]);
     assert.equal(a.length,JSON.parse(fs.readFileSync(path.join(dest,'核验','版本.json'),'utf8')).stats['首轮'][cur.name]);
     await click('#clear');
     await page.fill('#input','9999');await click('#submit');
     assert.equal(await page.getAttribute('#input','aria-invalid'),'true');
     assert.equal(await page.evaluate(()=>st.sel.size),0);
   }
   const code=keys.includes('ph')?'ph':keys[0];
   const item=info.groups[code];
   await click('#tabs [data-code="'+code+'"]');
   if(code==='ph'){
     await page.selectOption('#ch',{label:'第14章 电磁场'});
     await click('#rangeAdd');
     assert.deepEqual(await page.evaluate(()=>[...st.sel]),[53,54,281,282,55,56]);
   }else{
     await click('#all');
     assert.equal(await page.evaluate(()=>st.sel.size),item.items.length);
     assert(!(await page.locator('#legacy').isVisible()));
   }
   await page.screenshot({path:output('selection.png')});
   await click(mobile?'#mobileStart':'#start');
   await page.locator('#modal').waitFor({state:'visible'});
   await click('#toggleHint');assert(await page.locator('#tip').isVisible());
   await click('#showKey');assert(await page.locator('#key').isVisible());
   await click('#showWhy');assert(await page.locator('#solution').isVisible());
   if(!(await page.locator('#flowQ').isVisible()))await click('#viewMode');
   if(code==='prob'){
     assert((await page.locator('#flowQ mfrac').count())>0);
     assert((await page.locator('#solution mfrac').count())>0);
   }
   assert.equal((await page.locator('#solution').textContent()).includes('FORMULATOKEN'),false);
   await page.screenshot({path:output('reader.png')});
   await click('#markW');await click('#noteToggle');await page.fill('#noteText','单独核对题号');
   const firstID=await page.evaluate(()=>pic.n);
   await click('#close');
   await download('#backup','progress.json');
   const progress=JSON.parse(fs.readFileSync(output('progress.json'),'utf8'));
   const current=progress.books.find(b=>b.code===code);
   assert.equal(current.f[firstID],'w');assert.equal(current.notes[firstID],'单独核对题号');
   await click('#wipe');assert.equal(await page.evaluate(()=>st.sel.size),0);
   await page.setInputFiles('#json',output('progress.json'));
   await page.waitForFunction(()=>document.querySelector('#msg').textContent.includes('已合并'));
   await page.reload({timeout:60000});
   await page.waitForSelector('.num');
   const restored=await page.evaluate(()=>snapshot(book));
   for(const key of ['s','f','notes','order','seed'])assert.deepEqual(restored[key],current[key]);
   const bad=structuredClone(progress);
   bad.books[0].key='not-this-edition';
   await page.setInputFiles('#json',{name:'mismatch.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(bad))});
   await page.waitForFunction(()=>document.querySelector('#msg').textContent.includes('无法读取'));
   assert.deepEqual(await page.evaluate(()=>snapshot(book)),restored);
   await download(mobile?'#mobileDl':'#download','questions.pdf');
   await download(mobile?'#mobileKey':'#keyDl','answers.pdf');
   await click('#both');assert.deepEqual(await page.evaluate(()=>[...st.sel]),[firstID]);
   if(code==='ph'){
     await click('#onlySupp');assert.equal(await page.evaluate(()=>st.sel.size),14);
     await click('#wipe');
     current.key='a7625202d767';current.s=[53,55];
     await page.setInputFiles('#json',{name:'previous.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(progress))});
     await page.waitForFunction(()=>document.querySelector('#msg').textContent.includes('已合并'));
     assert.deepEqual(await page.evaluate(()=>[...st.sel]),[53,55]);
   }
   assert.deepEqual(errors,[]);assert.deepEqual(web,[]);
   console.log(width,code,'offline ok; no external requests; export, restore, conflict and wrong-answer filter verified');
 }finally{await ctx.close()}
}
(async()=>{
 const browser=await chromium.launch({executablePath:which,headless:true,args:['--disable-background-networking','--disable-sync','--disable-default-apps','--no-first-run']});
 try{for(const width of [1365,390])await check(browser,width)}finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
