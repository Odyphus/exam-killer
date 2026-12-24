const fs=require('fs'),path=require('path');
const katex=require('./vendor/katex'),{marked}=require('./vendor/marked');
const pathIn=f=>path.join(__dirname,f);
for (const id of Object.keys(JSON.parse(fs.readFileSync(pathIn('courses.json'),'utf8')))){
 const data=JSON.parse(fs.readFileSync(pathIn('formula/revisedDisplay'+id+'.json'),'utf8')).items;
 const group=[];let tex=0;
 for (const q of data){
  const ph=[];
  const s=q.why.replace(/\$\$([\s\S]+?)\$\$|\$([^\$\n]+?)\$/g,(str,d,l)=>{
    const math=d||((/\\(?:d|t)?frac/.test(l)?'\\displaystyle ':'')+l);
    let out;
    try{out=katex.renderToString(math,{displayMode:!!d,throwOnError:true,trust:false,output:'mathml',strict:'ignore'}).replace(/<annotation[^>]*>[\s\S]*?<\/annotation>/g,'')}
    catch(e){throw Error([id,q.n,str,e.message].join(' '))}
    tex++;
    const idx=ph.push(d?'<span class="eq">'+out+'</span>':out)-1;
    return (d?'\n\n':'')+'FORMULATOKEN'+idx+'END'+(d?'\n\n':'')
  });
  const a=s.split('\x60\x60\x60').map((piece,i)=>i%2?piece:piece.replace(/<(?=[a-zA-Z])/g,'&lt;')).join('\x60\x60\x60');
  let body=marked.parse(a,{gfm:true,breaks:true}).replace(/FORMULATOKEN(\d+)END/g,(_,k)=>ph[Number(k)]);
  if (/<(script|svg|iframe|img|link|a |style|input|object|embed)|FORMULATOKEN|katex-error/i.test(body))throw Error('unsafe markup '+id+q.n);
  group.push(body);
 }
 fs.writeFileSync(pathIn('revhtml'+id+'.json'),JSON.stringify(group));
 console.log(id,tex,'formulas',group.length,'items')
}
