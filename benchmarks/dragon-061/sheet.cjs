const {chromium}=require('playwright-core'),fs=require('node:fs'),path=require('node:path');
const dir=path.resolve(__dirname,'../../dist/dragon-061');
const views={angle:'斜视',front:'正面',detail:'龙纹近景',side:'右侧',back:'背面',left:'左侧',top:'俯视',base:'器底',rim:'口沿近景',white:'灰模',section:'纵剖面',lip:'口沿剖面 · 每格 1 mm'};
let html=`<!DOCTYPE html><meta charset="utf-8"><style>
*{box-sizing:border-box}body{margin:0;width:1620px;padding:24px 28px 21px;color:#112f57;background:#f3f5f7;font-family:"PingFang SC",sans-serif}header,footer,aside{display:flex;align-items:center;justify-content:space-between}header{border-bottom:2px solid #1b467b;padding-bottom:14px;margin-bottom:14px}b{font-size:34px;letter-spacing:1px}em{font-style:normal;font-size:18px;color:#446182}strong{font-size:20px;font-weight:500}main{display:grid;grid-template-columns:repeat(3,1fr);gap:14px 18px}section{background:#fff;overflow:hidden;border-radius:7px}aside{padding:7px 12px;font-size:17px;font-weight:600}small{color:#4d6e98;font-size:14px;font-weight:500}article{display:flex;gap:2px}img{width:calc(50% - 1px);height:219px;object-fit:contain;background:#e4e9ef}section:nth-last-child(2) img,section:last-child img{background:#fafcfe}footer{margin-top:16px;color:#405b7a;font-size:15px}</style>
<header><b>龙纹青花瓷　<em>十二组视图</em></b><strong>每组左侧　官方版 1.0.6　　 /　　 每组右侧　增强版 0.6.1</strong></header><main>`;
for (const [i,[key,label]] of Object.entries(Object.entries(views))){
  html+='<section><aside><span>'+String(+i+1).padStart(2,'0')+'　'+label+'</span><small>官方　 /　 增强</small></aside><article>';
  for(const k of ['A','B']){
    const svg=['section','lip'].includes(key),where=dir;
    const data=fs.readFileSync(path.join(where,k,key+(svg?'.svg':'.png'))).toString('base64');
    html+='<img src="data:image/'+(svg?'svg+xml':'png')+';base64,'+data+'">';
  }
  html+='</article></section>'
}
html+='</main><footer><span>同题并行　「做一只龙纹青花瓷」　 ·　 01 至 10 统一布光并按器型取景　 ·　 11 至 12 取自模型截面</span><span>纵剖面按各自高度展示　　 2026.12.18</span></footer>';
(async()=>{const browser=await chromium.launch({channel:'chrome',headless:true});try{
for(const [scale,file] of [[1,'overview'],[3,'all-views']]){
const p=await browser.newPage({viewport:{width:1620,height:1000},deviceScaleFactor:scale});
await p.setContent(html);await p.evaluate(()=>Promise.all([...document.images].map(i=>i.decode())));
await p.screenshot({fullPage:true,path:path.join(dir,file+'.png')});await p.close();
}}finally{await browser.close()}})()
