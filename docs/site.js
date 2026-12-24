'use strict';

const notice = document.getElementById('notice');
let timeout;
function announce(message) {
  notice.textContent=message;
  notice.classList.add('visible');
  clearTimeout(timeout);
  timeout=setTimeout(()=>notice.classList.remove('visible'),3500);
}

function highlight(el) {
  const range=document.createRange();
  range.selectNodeContents(el);
  const selection=window.getSelection();
  selection.removeAllRanges();
  selection.addRange(range);
}

async function copyFrom(el,command) {
  const value=el.textContent.trim();
  let ok=false;
  try {
    await navigator.clipboard.writeText(value);
    ok=true;
  } catch {
    // Some embedded browsers have no Clipboard API. Keep a selectable fallback.
    highlight(el);
    try { ok=document.execCommand('copy'); } catch { ok=false; }
    if (ok) window.getSelection().removeAllRanges();
  }
  if (!ok) {
    el.scrollIntoView({block:'center',behavior:'instant'});
    highlight(el);
    announce('已选中文字，请长按复制，或按 Ctrl / ⌘ + C。');
    return;
  }
  const use=command.querySelector('use'),text=command.querySelector('span');
  const old=command.dataset.label||text.textContent;
  command.dataset.label=old;
  text.textContent='已复制';
  use.setAttribute('href','#done');
  const messages={
    'install-text':'已复制，把这句发给 Codex 即可安装。',
    'nominate-text':'已复制，可填好后发给同学。',
    'study-text':'已复制，发给装好技能的 Codex 就能开始讲题。'
  };
  announce(messages[el.id]||'已复制，在新对话里附上资料再发送。');
  clearTimeout(command.restoreLabel);
  command.restoreLabel=setTimeout(()=>{
    text.textContent=old;
    use.setAttribute('href','#copy');
  },2400);
}

for(const control of document.querySelectorAll('[data-copy]')) {
  control.addEventListener('click',()=>copyFrom(document.getElementById(control.dataset.copy),control));
}
