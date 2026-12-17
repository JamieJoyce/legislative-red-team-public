// Runs the demo page's live analysis pipeline for one eval item, answering each model call
// from runs/<item>/<stage>.answer.txt. A call with no answer yet is written to <stage>.prompt.txt
// and the pipeline waits. Usage: node harness.js <item>
const { chromium } = require('playwright'); const fs=require('fs'); const path=require('path');
const item=process.argv[2]; const dir=path.join(__dirname,'runs',item); fs.mkdirSync(dir,{recursive:true});
const text=fs.readFileSync(path.join(__dirname,'items',item+'.txt'),'utf8');
function stage(p){ if(p.startsWith('What loopholes, red flags'))return'plain'; if(p.includes('You are the first pass'))return'p1'; if(p.includes('You are the second pass'))return'p2';
  if(p.includes('You are checking an independent review'))return'pm'; if(p.includes('You are a skeptic'))return'p3'; if(p.includes('specific-inquiry step'))return'p4'; if(p.includes('copy editor'))return'style'; return 'other'}
(async()=>{
  const b=await chromium.launch(); const pg=await b.newPage();
  await pg.exposeFunction('__ask',(p)=>{const s=stage(p); if(s==='p4'||s==='style'||s==='other')return {skip:true,stage:s};
    const a=path.join(dir,s+'.answer.txt'); if(fs.existsSync(a))return {text:fs.readFileSync(a,'utf8'),stage:s};
    fs.writeFileSync(path.join(dir,s+'.prompt.txt'),p); return {pending:true,stage:s}});
  await pg.addInitScript(()=>{const log=window.__log=[];
    const call=async(input)=>{const p=typeof input==='string'?input:input.map(m=>m.content).join('\n\n');const r=await window.__ask(p);log.push(r.stage+(r.pending?':pending':r.skip?':skip':':ok'));
      if(r.skip){const e=new Error('skipped');e.code='skipped';throw e} if(r.pending)return new Promise(()=>{}); return {text:r.text,truncated:false}};
    const s=async(i,o)=>call(i); s.json=async(i,o)=>{const r=await call(i);let t=r.text.trim().replace(/^```(json)?/,'').replace(/```$/,'');const a=t.indexOf('{'),z=t.lastIndexOf('}');return JSON.parse(t.slice(a,z+1))};
    s.limits=async()=>({images:false});
    window.claude={use:async(n)=>n==='sample'?s:null};});
  await pg.goto('file://'+path.resolve(__dirname,'../legislative-red-team.html')); await pg.evaluate(()=>{try{localStorage.setItem('toured','true')}catch(e){}});
  await pg.goto('file://'+path.resolve(__dirname,'../legislative-red-team.html')+'#new'); await pg.waitForTimeout(800);
  await pg.fill('#n-text',text); await pg.click('[data-act="analyze"]'); await pg.waitForTimeout(4000);
  console.log(item, JSON.stringify(await pg.evaluate(()=>window.__log)), await pg.evaluate(()=>{const e=document.querySelector('.err,#n-err');return e?e.textContent:''}));
  await b.close();
})();
