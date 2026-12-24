
'use strict';
const path=require('node:path'),fs=require('node:fs'),http=require('node:http'),assert=require('node:assert/strict');
const {chromium}=require(process.env.BANK_PLAYWRIGHT||'playwright');
const root=path.resolve(__dirname,'../docs');
const folder=process.argv[2]&&path.resolve(process.argv[2]);
if(folder)fs.mkdirSync(folder,{recursive:true});
const server=http.createServer((req,res)=>{
 const url=new URL(req.url,'http://localhost');
 let file=decodeURIComponent(url.pathname).replace(/^\/exam-killer\//,'');
 if(!file||file.endsWith('/'))file+='index.html';
 const suffix=path.extname(file);
 const f=path.resolve(root,file);
 if(!f.startsWith(root+path.sep)||!fs.existsSync(f)||!fs.statSync(f).isFile()){res.writeHead(404);res.end();return}
 const mime={'.html':'text/html; charset=utf-8','.css':'text/css','.js':'text/javascript','.webp':'image/webp','.svg':'image/svg+xml','.png':'image/png','.woff2':'font/woff2','.pdf':'application/pdf','.json':'application/json','.md':'text/markdown; charset=utf-8'}[suffix]||'application/octet-stream';
 res.writeHead(200,{'Content-Type':mime});fs.createReadStream(f).pipe(res)
});
async function cover(p){
 await p.setViewportSize({width:1280,height:640});
 await p.addStyleTag({content:`
    .mast{border:none;position:absolute;top:45px;left:6%;height:60px}
    .mast nav,.actions,.hero-copy .fine,figcaption,.section,.tint,footer{display:none}
    .brand{font-size:32px}.brand img{width:41px;height:41px}
    .hero{height:640px;min-height:0;padding:0}.hero-copy{margin-top:52px}
    .hero h1{font-size:66px}.hero-copy>p:not(.fine){font-size:21px;max-width:26em;margin-bottom:0}
    .stack{width:65%}.edition{padding-top:0}.hero-copy>p:after{content:"编题库    /    按章刷题    /    圈题二刷";font:600 17px var(--sans);white-space:pre;display:block;margin-top:46px;color:var(--dark)}
  `});
 await p.evaluate(()=>document.fonts.ready);
 await p.screenshot({path:path.join(folder,'cover.png')});
}
async function everyQuestion(p) {
 // Exhaustive layout pass. The navigation and history assertions above use real
 // links. This pass suppresses push-state throttling during 434 rapid redraws.
 const tally={questions:0,choices:0,images:0,fractions:0};
 for(const [course,total] of [['or',21],['ph',21],['ds',20],['cx',372]]){
   await p.selectOption('#course',course);
   await p.waitForFunction(t=>document.getElementById('progress').textContent.includes('样例共 '+t+' 题'),total);
   const record=await p.evaluate(async expected=>{
     const el=id=>document.getElementById(id);
     const stats={questions:0,choices:0,images:0,fractions:0};
     const original=history.replaceState;
     history.replaceState=()=>{};
     try{
       for(const n of data.map(q=>q.n)){
         el('number').value=String(n);
         el('find').requestSubmit();
         if(el('qid').textContent!=='第 '+String(n).padStart(3,'0')+' 题')throw Error('id '+n);
         el('show').click();
         el('hint').click();
         const imgs=el('panel').querySelectorAll('img');
         await Promise.all([...imgs].map(i=>i.decode()));
         const context=el('course').value+' '+n;
         if(el('solution').hidden || !el('answer').innerHTML || !el('why').innerHTML ||
             !el('clue').innerText.trim())throw Error('empty '+context);
         if(el('step').textContent!==firstSteps[el('course').value][n]||!el('thread').textContent||!el('recall').textContent)
           throw Error('missing coach material '+context);
         el('overview').open=true;
         if(document.documentElement.scrollWidth>innerWidth+1)throw Error('overflow '+context);
         if(el('meta').textContent.endsWith('选择')){
           if(el('question').querySelectorAll('button.right').length!==1)throw Error('choice '+context);
           stats.choices++;
         }
         stats.images+=imgs.length;
         stats.fractions+=el('panel').querySelectorAll('mfrac').length;
         stats.questions++;
       }
     }finally{history.replaceState=original}
     return stats;
   },total);
   for(const k in tally)tally[k]+=record[k];
 }
 assert.equal(tally.questions,434);
 assert.equal(tally.choices,66);
 console.log('All-question mobile check',tally);
}
async function inspect(ctx,w,base,live){
 const p=await ctx.newPage(),errors=[];
 p.setDefaultTimeout(live?25000:10000);
 p.on('pageerror',err=>errors.push(err.message));
 const snap=async name=>{if(folder)await p.screenshot({path:path.join(folder,name+'-'+w+'.png'),fullPage:true})};
 const check=async()=>assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),true,'horizontal overflow at '+w);
 await p.goto(base,{waitUntil:'domcontentloaded'});
 await p.evaluate(()=>document.fonts.ready);
 assert.match(await p.title(),/Exam Killer.*高效考试速通方案/);
 assert.match(await p.locator('#headline').textContent(),/一套高效的考试速通方案/);
 assert.equal(await p.locator('#materials .guide dt').count(),11);
 assert.ok((await p.locator('#install-text').innerText()).includes('github.com/Odyphus/exam-killer/tree/main/skills/exam-killer'));
 assert.equal(await p.locator('a[href="https://github.com/Odyphus/exam-killer/releases/latest/download/exam-killer.zip"]').count(),1);
 assert.equal(await p.locator('.files a[href$="mindmap.html"]').count(),4);
 const shared=p.locator('nav a[href="https://github.com/Odyphus/exam-killer-courses"]');
 assert.ok(await shared.isVisible());
 const join=await ctx.newPage();
 try{
   await join.goto(base+'#join');
   await join.evaluate(()=>document.fonts.ready);
   await join.waitForFunction(()=>Math.abs(document.querySelector('#join').getBoundingClientRect().top)<55);
   const repo='https://github.com/Odyphus/exam-killer';
   const targets=['-courses/issues/new?template=recommend.yml','-courses/blob/main/CONTRIBUTING.md',
     '/issues/new?template=suggestion.yml','/issues/new?template=problem.yml'];
   for(const target of targets){
     const link=join.locator('#join a[href="'+repo+target+'"]');
     assert.ok(await link.isVisible());
     await link.click({trial:true});
   }
   assert.ok(await join.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   if(folder)await join.locator('#join').screenshot({path:path.join(folder,'join-'+w+'.png')});
 }finally{await join.close()}
 assert.equal(await p.locator('.brand').innerText(),'Exam Killer');
 assert.equal(await p.locator('a[href="courses.html"]').count(),0);
 assert.ok(await p.locator('header').evaluate(h=>{
   const n=h.querySelector('nav').getBoundingClientRect(), b=h.querySelector('.brand').getBoundingClientRect();
   return n.left-b.right>=12 || n.top-b.bottom>=6;
 }),'Keep the brand apart from the navigation');
 assert.ok(await p.locator('header').evaluate(h=>h.getBoundingClientRect().height>0&&
   [...h.querySelectorAll('a')].every(a=>!a.offsetWidth||a.getBoundingClientRect().height<=h.clientHeight)));
 assert.ok(await p.evaluate(()=>document.fonts.check('740 40px Review')));
 await p.evaluate(async()=>{for(const img of document.images) {img.loading='eager';await img.decode()}});
 assert.equal(await p.locator('.library article').count(),3);
 await check();await snap('home');
 if(!live && w===1440&&folder){
   const page=await ctx.newPage();await page.goto(base);await cover(page);await page.close();
 }
 if(folder)await p.locator('#study').screenshot({path:path.join(folder,'methods-'+w+'.png')});
 for(const id of ['install-text','ask-text','study-text']){
   const btn=p.locator('[data-copy="'+id+'"]').first();
   await btn.click();
   const source=(await p.locator('#'+id).textContent()).trim();
   await p.waitForFunction(()=>document.getElementById('notice').textContent.includes('已复制'));
   assert.equal(await p.evaluate(()=>navigator.clipboard.readText()),source);
 }
 await p.locator('#install a[href="#study"]').click();
 assert.equal(new URL(p.url()).hash,'#study');
 await p.locator('nav a[href="#study"]').click();
 assert.equal(new URL(p.url()).hash,'#study');
 const invitation=await p.locator('#study-text').innerText();
 assert.match(invitation,/我发的题册/);
 assert.doesNotMatch(invitation,/样例|自带|运筹学|大学物理|数据结构|015/);
 assert.match(await p.locator('#samples h2').innerText(),/试一题/);
 await p.locator('#samples').scrollIntoViewIfNeeded();
 if(folder)await p.locator('#samples').screenshot({path:path.join(folder,'samples-'+w+'.png')});
 await p.click('.full-sample .solid');
 await p.waitForSelector('#panel:visible');
 assert.match(await p.locator('#progress').innerText(),/372/);
 await p.waitForSelector('#question math',{state:'attached'});
 assert.equal(await p.isVisible('#solution'),false);
 await p.click('#show');assert.ok(await p.isVisible('#solution'));await check();
 await p.selectOption('#course','or');
 await p.waitForFunction(()=>document.querySelector('#progress').textContent.includes('21 题'));
 async function jump(n){await p.fill('#number',String(n));await p.click('#find button')}
 await jump(16);await p.click('#next');assert.match(await p.innerText('#qid'),/030/);
 await jump(17);assert.ok(await p.innerText('#invalid'));assert.match(await p.innerText('#qid'),/030/);
 await jump(4);await p.click('#mark');await jump(32);await p.click('#mark');await p.check('#only');
 await p.click('#copy-list');assert.match(await p.evaluate(()=>navigator.clipboard.readText()),/004、032/);
 await p.uncheck('#only');await jump(15);await p.click('#hint');assert.ok(await p.isVisible('#clue'));
 await p.click('#copy-coach');assert.match(await p.evaluate(()=>navigator.clipboard.readText()),/015/);
 await p.click('#next');assert.ok(!await p.isVisible('#clue'));await check();
 await p.goto(base+'practice.html?course=ph&n=68');
 await p.waitForSelector('#panel:visible');assert.match(await p.innerText('#qid'),/068/);
 assert.match(await p.getAttribute('#paper','href'),/page=2$/);assert.ok(await p.locator('#question img').count());
 await p.locator('#question button').first().click();await p.click('#show');assert.equal(await p.locator('#question button.right').count(),1);await check();
 await p.selectOption('#chapter',{index:1});await p.selectOption('#tier','C');await p.click('#reset');await p.waitForSelector('#panel:visible');
 await p.goto(base+'practice.html?course=ds&n=87');await p.waitForSelector('#panel:visible');
 assert.match(await p.innerText('#qid'),/087/);await check();
 if(!live&&w===320)await everyQuestion(p);
 assert.deepEqual(errors,[]);console.log(w,'home, copy, 4 samples, number gaps, quiz, marks, chapter and tier, reset OK')
}
async function main(){
 const live=process.argv[3];
 if(!live)await new Promise(r=>server.listen(0,'127.0.0.1',r));
 const base=live||'http://127.0.0.1:'+server.address().port+'/exam-killer/';
 const browser=await chromium.launch({headless:true,executablePath:process.env.BANK_EDGE||undefined,args:['--disable-background-networking','--disable-sync','--no-first-run']});
 try{
  for(const w of (live?[1440,390]:[1440,390,320,768])){
   const ctx=await browser.newContext({viewport:{width:w,height:w>700?900:844},deviceScaleFactor:1,locale:'zh-CN',colorScheme:w===390?'dark':'light',reducedMotion:'reduce',permissions:['clipboard-read','clipboard-write']});
   try {await inspect(ctx,w,base,live)} finally{await ctx.close()}
  }
 }finally{await browser.close();if(server.listening)server.close()}
}
main().catch(e=>{if(server.listening)server.close();console.error(e);process.exitCode=1})
