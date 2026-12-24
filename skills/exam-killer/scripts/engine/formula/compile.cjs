// Turn TeX into font-independent, black vector glyphs and native MathML, offline.
const fs=require('fs'), path=require('path');
const mj=p=>require('../mathlib/node_modules/mathjax-full/js/'+p+'.js');
const {mathjax}=mj('mathjax'),{TeX}=mj('input/tex'),{SVG}=mj('output/svg');
const {liteAdaptor}=mj('adaptors/liteAdaptor'),{RegisterHTMLHandler}=mj('handlers/html');
const {AllPackages}=mj('input/tex/AllPackages');
const svgpath=require('../mathlib/node_modules/svgpath');
const katex=require('../vendor/katex');
const a=liteAdaptor();RegisterHTMLHandler(a);
const tex=new TeX({packages:AllPackages.filter(x=>!['noerrors','noundefined','html','autoload','require'].includes(x)),formatError:(_,e)=>{throw e}});
const doc=mathjax.document('',{InputJax:tex,OutputJax:new SVG({fontCache:'none'})});
const cache=path.join(__dirname,'vectors.json');
const db=fs.existsSync(cache)?JSON.parse(fs.readFileSync(cache,'utf8')):{forms:{},glyphs:[]};
const inFile=process.argv[2]||path.join(__dirname,'list.json');
const input=JSON.parse(fs.readFileSync(inFile,'utf8'));
const ids = new Map(db.glyphs.map((v,i)=>[v[0],i]));
const num=s=>s.trim().split(/[, ]+/).map(Number);
function visit(el,ops){
 const tag=a.kind(el), attr=k=>a.getAttribute(el,k);
 if(tag==='title')return;
 if(tag!=='svg' && tag!=='g' && tag!=='rect' && tag!=='path')throw Error('unexpected tag '+tag+' '+a.outerHTML(el).slice(0,160));
 if(attr('data-mml-node')==='merror'||attr('fill')==='red'||attr('style')&&attr('style').includes('color: red'))throw Error(a.outerHTML(el));
 const tr=attr('transform');
 if(tr){
  ops.push(['s']);
  for(const m of tr.matchAll(/([a-z]+)\(([^)]*)\)/g)){
   const v=num(m[2]);
   if(m[1]==='scale')ops.push(['z',v[0],v.length===2?v[1]:v[0]]);
   else if(m[1]==='translate')ops.push(['t',v[0],v[1]||0]);
   else if(m[1]==='matrix')ops.push(['m',...v]);
   else throw Error(tr);
  }
 }
 if(tag==='path'){
  let d=attr('d');
  if(d && d.trim()){
   if(!ids.has(d)){
    let segments=svgpath(d).abs().unshort().unarc().segments;
    if(segments.some(s=>!'MLQCHVZ'.includes(s[0])))throw Error('path '+d);
    ids.set(d,db.glyphs.length);db.glyphs.push([d,segments]);
   }
   ops.push(['p',ids.get(d)]);
  }
 }else if(tag==='rect'){
  ops.push(['r',...['x','y','width','height'].map(k=>+(attr(k)||0))]);
 }else a.childNodes(el).forEach(e=>visit(e,ops));
 if(tr)ops.push(['e']);
}
let fresh=0, errors=0;
for(let s of input){
 if(Object.hasOwn(db.forms,s))continue;
 try{
  let svg=a.firstChild(doc.convert(s,{display:true})),ops=[];
  visit(svg,ops);
  const box=num(a.getAttribute(svg,'viewBox'));
  const ml=katex.renderToString('\\displaystyle '+s,{output:'mathml',displayMode:false,throwOnError:true,strict:'ignore',trust:false}).replace(/<annotation[^>]*>[\s\S]*?<\/annotation>/g,'');
  if(!box.every(Number.isFinite)||!box[2]||!box[3]||!ops.some(e=>e[0]==='p'))throw Error('bad box');
  db.forms[s]=[box,ops,ml];fresh++;
 }catch(err){console.error(s,err.message.slice(0,220));errors++;}
}
fs.writeFileSync(cache,JSON.stringify(db));
console.log('TeX',input.length,'new',fresh,'total',Object.keys(db.forms).length,'paths',db.glyphs.length,'errors',errors);
if(errors)process.exitCode=1;
