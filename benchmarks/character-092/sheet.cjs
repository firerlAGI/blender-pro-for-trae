const {chromium}=require('playwright-core'),fs=require('node:fs'),path=require('node:path');
const dir=path.resolve(__dirname,'../../dist/nai-092');
const views={angle:'斜前方',front:'正面',detail:'面部近景',side:'右侧',back:'背面',left:'左侧',top:'俯视',base:'仰视',upper:'斜俯视',white:'灰模',rear:'斜后方',foot:'腹部与双脚'};
let html=`<!DOCTYPE html><meta charset="utf-8"><style>
*{box-sizing:border-box}body{margin:0;width:1620px;padding:24px 28px 21px;color:#183b34;background:#f0f1ed;font-family:"PingFang SC",sans-serif}header,footer,aside{display:flex;align-items:center;justify-content:space-between}header{border-bottom:2px solid #29594c;padding-bottom:14px;margin-bottom:14px}b{font-size:34px;letter-spacing:1px}em{font-style:normal;font-size:18px;color:#846139}strong{font-size:20px;font-weight:500}main{display:grid;grid-template-columns:repeat(3,1fr);gap:14px 18px}section{background:#fff;overflow:hidden;border-radius:7px}aside{padding:7px 12px;font-size:17px;font-weight:600}small{color:#487263;font-size:14px;font-weight:500}article{display:flex;gap:2px}img{width:calc(50% - 1px);height:219px;object-fit:contain;background:#e5e7e3}footer{margin-top:16px;color:#44645c;font-size:15px}</style>
<header><b>奶龙　<em>十二组视图</em></b><strong>每组左侧　0.9.1 原始模型　　 /　　 每组右侧　返修样本</strong></header><main>`;
for (const [i,[key,label]] of Object.entries(Object.entries(views))){
  html+='<section><aside><span>'+String(+i+1).padStart(2,'0')+'　'+label+'</span><small>原始　 /　 返修</small></aside><article>';
  for(const k of ['A','B']){
    const svg=false,where=k=='A'?path.resolve(dir,'../nai-091'):dir;
    const data=fs.readFileSync(path.join(where,k=="A"?"B":"fixed",key+(svg?'.svg':'.png'))).toString('base64');
    html+='<img src="data:image/'+(svg?'svg+xml':'png')+';base64,'+data+'">';
  }
  html+='</article></section>'
}
html+='</main><footer><span>原模型独立返修　·　0.9.2 复核　 ·　 统一布光与视角，按各自尺寸取景</span><span>TRAE CN　 /　 Blender　　 2026.12.20</span></footer>';
(async()=>{const browser=await chromium.launch({channel:'chrome',headless:true});try{
for(const [scale,file] of [[1,'overview'],[3,'all-views']]){
const p=await browser.newPage({viewport:{width:1620,height:1000},deviceScaleFactor:scale});
await p.setContent(html);await p.evaluate(()=>Promise.all([...document.images].map(i=>i.decode())));
await p.screenshot({fullPage:true,path:path.join(dir,file+'.png')});await p.close();
}}finally{await browser.close()}})()
