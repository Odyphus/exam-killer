'use strict';
const $ = id=>document.getElementById(id);
const params = new URLSearchParams(location.search);
const supported = [...$('course').options].map(o=>o.value);
const names=Object.fromEntries([...$('course').options].map(o=>[o.value,o.text]));
function compactNames(){
  const ds=$('course').querySelector('[value=ds]');
  $('course').querySelector('[value=cx]').textContent=innerWidth<=520?'复变函数':names.cx;
  ds.textContent=innerWidth<=370?'数据结构':names.ds;
}
compactNames();
window.addEventListener('resize',compactNames);
const rankNames = {A:'基础必做',B:'巩固变式',C:'综合提高'};
// These five printed questions present all four labelled alternatives inside the figure.
const figureChoices=new Set([25,39,68,108,129]);
const pad = n=>String(n).padStart(3,'0');
let code=supported.includes(params.get('course'))?params.get('course'):'or';
let currentChapter=null;
let data=[], pool=[], marked=new Set(), index=0, selected=null, epoch=0, busy=false, permanent=true;
function lock(yes) {
  busy=yes;
  for(const el of document.querySelectorAll('.filters select:not(#course),.filters button,.filters input')) el.disabled=yes;
  $('exercise').setAttribute('aria-busy',String(yes));
}
function resetFilters() {
  $('chapter').value='';
  $('tier').value='';
  $('only').checked=false;
  $('number').value='';
  $('invalid').textContent='';
}
function syncCount() {
  $('count').textContent='('+marked.size+')';
  $('copy-list').disabled=busy||!marked.size;
  $('copy-status').textContent='';
  $('record').textContent=permanent?'圈题只记在本浏览器。跳转到原题号会清除筛选。':'当前浏览器无法保存圈题，离开前请复制二刷题号。';
}
function loadMarks() {
  marked=new Set();permanent=true;
  try {
    const values=JSON.parse(localStorage.getItem('exam-bank:v1:'+code)||'[]');
    if(Array.isArray(values))marked=new Set(values.filter(n=>data.some(q=>q.n===n)));
  }catch{permanent=false}
  syncCount();
}
function saveMarks() {
  try {localStorage.setItem('exam-bank:v1:'+code,JSON.stringify([...marked]))}
  catch{permanent=false}
  syncCount();
}
function setLocation(q) {
  const url=new URL(location.href);
  url.search='';
  url.searchParams.set('course',code);
  if(q)url.searchParams.set('n',q.n);
  history.replaceState(null,'',url);
}
function refresh(wanted) {
  pool=data.filter(q=>(!$('chapter').value||q.chap===$('chapter').value)
    &&(!$('tier').value||q.rank===$('tier').value)
    &&(!$('only').checked||marked.has(q.n)));
  index=Math.max(0,pool.findIndex(q=>q.n===wanted));
  $('invalid').textContent='';
  draw();
}
function changeMarkText(n) {
  const active=marked.has(n);
  $('mark').textContent=active?'取消圈题':'圈出这题';
  $('mark').setAttribute('aria-pressed',String(active));
}
function answerState(show) {
  $('show').setAttribute('aria-expanded',String(show));
  $('show').textContent=show?'收起答案':'看答案与解析';
  $('solution').hidden=!show;
  const answer=$('answer').textContent.trim()[0];
  for(const el of $('question').querySelectorAll('button[data-answer]')) {
    const right=el.dataset.answer===answer;
    el.classList.toggle('right',show&&right);
    el.classList.toggle('wrong',show&&!right&&selected===el.dataset.answer);
    el.setAttribute('aria-disabled',String(show));
    el.disabled=show;
  }
  $('solution').querySelector('h3').textContent=!selected?'答案':
    (selected===answer?'选对了':'你选了 '+selected+'，正确答案是 '+answer);
}
function hintState(show) {
  $('hint').setAttribute('aria-expanded',String(show));
  $('hint').textContent=show?'收起提示':'给点提示';
  $('clue').hidden=!show;
}
function studyNotes(q) {
  const notes=typeof chapterNotes==='undefined'?null:chapterNotes[code]?.[q.chap];
  const prompt=typeof firstSteps==='undefined'?null:firstSteps[code]?.[q.n];
  $('step').textContent=prompt||q.hint;
  $('coach-status').textContent='';
  $('overview').hidden=!notes;
  const start=currentChapter!==q.chap;
  currentChapter=q.chap;
  const end=pool[index+1]?.chap!==q.chap;
  $('overview').open=!!notes&&start&&!$('only').checked;
  $('thread').textContent=notes?.脉络||'';
  $('self-check').hidden=!notes||!end;
  $('recall').textContent=notes?.自测||'';
  // Reveal a lesson only alongside an explicitly requested hint.
  const options=typeof lessons==='undefined'?[]:lessons.filter(x=>x.code===code&&x.chapter===q.chap);
  const lesson=options.find(x=>x.n===q.n)||options.find(x=>x.topic===q.topic);
  $('catch-up').hidden=!lesson;
  if(lesson){
    $('lesson').href=lesson.url;
    $('lesson').textContent=lesson.title;
    $('teacher').textContent=lesson.author+' · '+lesson.time;
  }
}
function studyRequest() {
  const q=pool[index];
  const course=names[code]+($('chapter').value?' '+$('chapter').value:'');
  const tier=$('tier').value?'，只练 '+$('tier').value+' 层':'';
  if($('only').checked){
    // In a filtered retry, keep the remaining printed order, including inserted IDs.
    const ids=pool.slice(index).map(x=>pad(x.n)).join('、');
    return '$exam-killer 用随附的样例题库考考我。'+course+tier+'，只做我圈的 '+ids+' 题，等我答完再讲。';
  }
  return '$exam-killer 用随附的样例题库陪我复习'+course+'，从 '+pad(q.n)+' 题开始'+tier+'。';
}
function draw() {
  const q=pool[index];
  setLocation(q);
  $('panel').hidden=!q;
  $('empty').hidden=Boolean(q);
  $('progress').textContent=pool.length===data.length?'样例共 '+data.length+' 题 · 按书中顺序':'筛出 '+pool.length+' 题 · 样例共 '+data.length+' 题';
  if(!q){
    $('reason').textContent=$('only').checked?'当前范围还没有圈题。先在题目旁点「圈出这题」。':'试试换个章节，或把层次切回全部。';
    return;
  }
  selected=null;
  $('qid').textContent='第 '+pad(q.n)+' 题';
  $('meta').textContent=q.chap+' · '+q.rank+' '+rankNames[q.rank]+' · '+q.form;
  // Only render the bundled exercise fragments verified by tests/check_examples.py.
  // No URL parameter, note or local storage value is parsed as HTML.
  $('question').innerHTML=q.readQ;
  studyNotes(q);
  $('answer').innerHTML=q.readA;
  $('why').innerHTML=q.why;
  for(const table of $('panel').querySelectorAll('.content table')){
    if(!table.parentElement.classList.contains('scrolltable')){
      const wrap=document.createElement('div');
      wrap.className='scrolltable';
      table.replaceWith(wrap);wrap.append(table);
    }
    const wrap=table.parentElement;
    wrap.tabIndex=0;
    wrap.setAttribute('role','region');
    wrap.setAttribute('aria-label','本题表格，宽表可左右滑动');
  }
  if(code==='ph' && figureChoices.has(q.n) && !$('question').querySelector('ol[type=A]')){
    const alternatives=document.createElement('ol');
    alternatives.type='A';
    alternatives.className='figure-options';
    alternatives.setAttribute('aria-label','选择图中的选项');
    for(let n=0;n<4;n++)alternatives.append(document.createElement('li'));
    $('question').append(alternatives);
  }
  const list=[...$('question').querySelectorAll('ol[type=A] > li')];
  list.forEach((li,i)=>{
    const button=document.createElement('button'),letter=document.createElement('span'),body=document.createElement('span');
    button.type='button';letter.className='letter';letter.textContent=String.fromCharCode(65+i);
    button.dataset.answer=letter.textContent;
    button.setAttribute('aria-pressed','false');
    body.append(...li.childNodes);button.append(letter,body);li.append(button);
    button.addEventListener('click',()=>{
      selected=button.dataset.answer;
      for(const b of $('question').querySelectorAll('button'))b.setAttribute('aria-pressed',String(b===button));
    });
  });
  answerState(false);hintState(false);changeMarkText(q.n);
  $('paper').href='samples/'+code+'/exercises.pdf#page='+q.page;
  $('paper').textContent=(q.originalPage?'节选':'习题册')+' · 第 '+q.page+' 页';
  $('key').href='samples/'+code+'/answers.pdf#page='+q.apage;
  $('key').textContent='答案册 · 第 '+q.apage+' 页';
  $('cursor').textContent='进度 '+(index+1)+' / '+pool.length;
  $('previous').disabled=index===0;
  $('next').disabled=index===pool.length-1;
  document.title=q.chap+' · '+pad(q.n)+' | '+names[code]+' · Exam Killer';
}
async function loadCourse(next,n) {
  const request=++epoch;
  currentChapter=null;
  code=next;$('course').value=code;
  lock(true);resetFilters();
  $('invalid').textContent='';$('count').textContent='';$('copy-status').textContent='';
  $('panel').hidden=$('empty').hidden=$('error').hidden=true;
  $('progress').textContent='正在读取题目…';
  $('fallback').href='samples/'+code+'/exercises.pdf';
  try {
    const response=await fetch('samples/'+code+'/questions.json');
    if(!response.ok)throw Error('read');
    const bank=await response.json();
    if(request!==epoch)return;
    if(bank.code!==code||!bank.questions?.length)throw Error('record');
    data=bank.questions;
    $('chapter').replaceChildren(new Option('全部章节',''));
    for(const c of new Set(data.map(q=>q.chap)))$('chapter').add(new Option(c,c));
    lock(false);
    loadMarks();
    refresh(n);
    if(n&&!data.some(q=>q.n===n))$('invalid').textContent='当前公开样例未收录这道题，已回到第一题。';
  } catch {
    if(request!==epoch)return;
    data=pool=[];index=0;
    $('progress').textContent='';$('error').hidden=false;
    $('exercise').setAttribute('aria-busy','false');
  }
}
function go(step) {
  if(busy||index+step<0||index+step>=pool.length)return;
  index+=step;draw();
  if($('exercise').getBoundingClientRect().top<0)$('exercise').scrollIntoView({block:'start',behavior:'instant'});
}
$('mark').onclick=()=>{
  const q=pool[index];
  if(!q)return;
  if(marked.has(q.n))marked.delete(q.n);else marked.add(q.n);
  saveMarks();
  if($('only').checked)refresh(pool[index+1]?.n??pool[index-1]?.n);
  else changeMarkText(q.n);
};
$('show').onclick=()=>answerState($('solution').hidden);
$('hint').onclick=()=>hintState($('clue').hidden);
$('course').onchange=()=>loadCourse($('course').value);
for(const id of ['chapter','tier','only'])$(id).onchange=()=>refresh();
$('reset').onclick=()=>{resetFilters();refresh()};
$('retry').onclick=()=>loadCourse(code);
$('previous').onclick=()=>go(-1);
$('next').onclick=()=>go(1);
$('find').onsubmit=e=>{
  e.preventDefault();
  const s=$('number').value.trim().normalize('NFKC');
  if(!/^[0-9]{1,3}$/.test(s)||!data.some(q=>q.n===+s)){
    $('invalid').textContent=code==='cx'?'请输入 1 至 372 的题号。':'节选仅包含 '+data.map(q=>pad(q.n)).join('、')+'。';
    return;
  }
  resetFilters();refresh(+s);
  $('exercise').focus({preventScroll:true});
  if(innerWidth<841)$('exercise').scrollIntoView({block:'start'});
};
$('copy-list').onclick=async()=>{
  const text='用样例题库，'+names[code]+'二刷 '+data.filter(q=>marked.has(q.n)).map(q=>pad(q.n)).join('、');
  const status=$('copy-status');
  try{await navigator.clipboard.writeText(text);status.textContent='题号已复制，可发给 Codex 生成二刷卷。'}
  catch{status.textContent='请长按复制　'+text}
};
$('copy-coach').onclick=async()=>{
  if(busy||!pool[index])return;
  const request=studyRequest();
  let message;
  try{
    await navigator.clipboard.writeText(request);
    message='已复制。粘贴到 Codex，可以顺便说说你卡在哪儿。';
  }catch{message='长按或选中复制　'+request}
  if(!busy&&pool[index]&&studyRequest()===request)$('coach-status').textContent=message;
};
document.addEventListener('keydown',e=>{
  if(e.defaultPrevented||e.isComposing||e.repeat||e.altKey||e.ctrlKey||e.metaKey||e.shiftKey)return;
  if(e.target.isContentEditable||e.target.closest('input,select,textarea,[role=textbox],.scrolltable,.fixed,pre,.eq'))return;
  if(e.key==='ArrowLeft')go(-1);
  if(e.key==='1'||e.key==='ArrowRight')go(1);
});
loadCourse(code,Number(params.get('n')));
