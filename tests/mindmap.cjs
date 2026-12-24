'use strict';
// Exercise the generated file with network access disabled. No test writes to a student project.
const {chromium}=require(process.env.BANK_PLAYWRIGHT||'playwright');
const {execFileSync}=require('node:child_process');
const path=require('node:path'),os=require('node:os'),fs=require('node:fs'),assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const script=path.resolve(__dirname,'../skills/exam-killer/scripts/run.py');
const python=process.env.BANK_PYTHON||'python';
const folder=fs.mkdtempSync(path.join(os.tmpdir(),'exam-killer-map-'));
function generate(args){
  const s=execFileSync(python,['-B','-X','utf8',script,'mindmap',...args],{cwd:folder,encoding:'utf8',timeout:60000});
  const file=s.trim().replace(/^位置\s+/,'');
  assert.ok(file.startsWith(folder+path.sep)||fs.realpathSync(file).startsWith(fs.realpathSync(folder)+path.sep));
  return pathToFileURL(file).href;
}
async function inspect(browser,files,w){
  const ctx=await browser.newContext({offline:true,viewport:{width:w,height:880},locale:'zh-CN',colorScheme:w===390?'dark':'light'});
  const p=await ctx.newPage(),errors=[],remote=[];
  p.setDefaultTimeout(5000);
  p.on('pageerror',e=>errors.push(e.message));
  p.on('request',r=>{if(!r.url().startsWith('file:'))remote.push(r.url())});
  await p.addInitScript(()=>Object.defineProperty(navigator,'clipboard',{value:undefined}));
  let subjects=0,chapters=0,numbers=0;
  try{
    for(const file of files){
      await p.goto(file);
      assert.equal(await p.evaluate(()=>getComputedStyle(document.body).backgroundColor),'rgb(241, 238, 228)','Use the StudyOS paper canvas under either system theme');
      await p.waitForSelector('#lines path',{state:'attached'});
      const count=await p.locator('option').count();
      subjects++;
      for(let i=0;i<count;i++){
        await p.selectOption('select',String(i));
        await p.click('#all');
        await p.waitForFunction(()=>Array.from(document.querySelectorAll('details')).every(d=>d.open));
        await p.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
        const result=await p.evaluate(()=>{
          const q=s=>Array.from(document.querySelectorAll(s));
          const items=q('.ids').flatMap(el=>el.textContent.split('、'));
          const branch=q('.branch');
          return {ids:items.length,unique:new Set(items).size,expected:Number(document.querySelector('#stats').textContent.match(/(\d+) 道题/)[1]),
            wraps:q('.index').some(el=>el.getBoundingClientRect().height>parseFloat(getComputedStyle(el).lineHeight)+1),
            explanations:q('details').every(d=>d.querySelector('.explain')?.innerText.trim().length>0),
            colors:new Set(q('#lines path').map(el=>getComputedStyle(el).stroke)).size,
            overflow:document.documentElement.scrollWidth>innerWidth+1,
            bounds:q('.knot,.leaf').some(el=>el.getBoundingClientRect().right>innerWidth+1),
            lines:q('#lines path').length,expectedLines:branch.length+q('.leaf').length,
            collision:branch.some((a,i)=>i&&a.getBoundingClientRect().top<branch[i-1].getBoundingClientRect().bottom)};
        });
        assert.equal(result.overflow||result.bounds||result.collision,false);
        assert.equal(result.wraps,false);assert.ok(result.explanations);assert.equal(result.colors,1);
        assert.equal(result.ids,result.unique);assert.equal(result.ids,result.expected);
        assert.equal(result.lines,result.expectedLines);
        numbers+=result.ids;chapters++;
        await p.click('#reset');
        assert.equal(await p.locator('details[open]').count(),0);
      }
      assert.equal(await p.locator('#next').isDisabled(),true);
    }
    assert.deepEqual([subjects,chapters,numbers],[4,16,434]);
    await p.goto(files[0]+'#ch-2');
    await p.waitForFunction(()=>document.querySelector('h1').textContent==='线性规划');
    assert.match(await p.locator('#lead').innerText(),/原料和工时/);
    assert.equal(await p.locator('.explain:visible').count(),0);
    await p.click('#brief');
    assert.equal(await p.locator('.tips:visible').count(),0);
    assert.equal(await p.locator('.knot p:visible').count(),4);
    await p.click('#brief');
    assert.equal(await p.locator('details:visible').count(),8);
    await p.locator('.knot button').first().click();
    assert.ok(await p.locator('.tips').first().isHidden());
    await p.click('#all');
    assert.equal(await p.locator('details[open]').count(),8);
    await p.click('#all');
    assert.equal(await p.locator('details[open]').count(),0);
    const detail=p.locator('details').filter({hasText:'单纯形迭代'});
    await detail.locator('summary').press('Enter');
    assert.match(await detail.locator('.explain').innerText(),/工时.*5 件.*原料.*3 件.*最小比值/);
    await p.click('#brief');
    assert.equal(await detail.isVisible(),false);
    await p.click('#brief');
    assert.equal(await detail.locator('.explain').isVisible(),true);
    await detail.locator('.copy').click();
    assert.match(await detail.locator('textarea').inputValue(),/^\$exam-killer .*样例.*015、016 题/);
    await p.click('#prev');
    assert.equal(await p.locator('#prev').isDisabled(),true);
    assert.match(await p.title(),/绪论与模型/);
    await p.goBack();
    await p.waitForFunction(()=>document.querySelector('h1').textContent==='线性规划');
    await p.goto(files[0]+'#ch-999');
    await p.waitForFunction(()=>document.querySelector('h1').textContent==='绪论与模型');
    await p.goto(files[1]+'#ch-15');
    await p.waitForFunction(()=>document.querySelector('h1').textContent.includes('振动'));
    await p.click('#all');
    assert.match(await p.locator('main').innerText(),/068.*069.*070/s);
    await p.goto(generate(['--outline','单章.json']));
    assert.ok(await p.locator('.nav').isHidden()&&await p.locator('#all').isHidden());
    assert.equal(await p.locator('.topic').count(),2);
    assert.equal(await p.locator('.ids').count(),0);
    await p.goto(generate(['--outline','带解释.json']));
    await p.click('#all');
    assert.match(await p.locator('.explain').innerText(),/讲述者/);
    assert.equal(await p.locator('.ids,.copy').count(),0);
    assert.doesNotMatch(await p.locator('main').innerText(),/题号|道题/);
    assert.deepEqual(errors,[]);assert.deepEqual(remote,[]);
    console.log(w+'px offline · '+chapters+' chapters, '+numbers+' exercises, topic order, folds, copy fallback, reset, chapter history, notes-only OK');
  }finally{await ctx.close()}
}
(async()=>{
  const browser=await chromium.launch({headless:true,executablePath:process.env.BANK_EDGE||undefined,args:['--disable-background-networking','--no-first-run','--disable-sync']});
  try{
    const files=['运筹学','大学物理','数据结构与算法','复变函数与积分变换'].map(course=>generate(['公开样例',course]));
    fs.writeFileSync(path.join(folder,'单章.json'),JSON.stringify({'课程':'写作','章':'第1章 叙事','导图':[{'问题':'谁在讲？','要点':'先确定视角。','考点':['人物','视角']}]}));
    fs.writeFileSync(path.join(folder,'带解释.json'),JSON.stringify({'课程':'写作','章':'第1章 叙事','导图':[{'问题':'谁在讲？','要点':'先确定视角。','考点':['视角'],'直观解释':{'视角':'小说里的我指讲述者。'}}]}));
    for(const w of [1230,390,320,768])await inspect(browser,files,w);
  }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1}).finally(()=>{
  const target=fs.realpathSync(folder);
  assert.equal(path.dirname(target),fs.realpathSync(os.tmpdir()));
  assert.match(path.basename(target),/^exam-killer-map-[A-Za-z0-9]+$/);
  fs.rmSync(target,{recursive:true});
});
