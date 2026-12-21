const {chromium}=require('playwright-core');
const fs=require('fs'),path=require('path')
const folder=path.resolve('dist/nai-091')
const sample=process.argv[2]||'final'
const preview=sample!=='final'
const img=(dir,key)=>'<img src="data:image/png;base64,'+fs.readFileSync(path.join(dir,'B',key+'.png')).toString('base64')+'">'
const fresh=preview?path.resolve('work/nai091/'+sample+'/dist/nai-091'):folder
const old=path.resolve('dist/nai-061')
let html=`<!doctype html><meta charset="utf-8"><style>
body{margin:0;padding:24px;background:#f4f3ee;color:#1e3937;font-family:"PingFang SC",sans-serif}
header,footer,section,div{display:flex;align-items:center}header,footer,div{justify-content:space-between}
header{border-bottom:2px solid #234742;margin:0 0 16px;padding-bottom:12px;font-size:18px}
b{font-weight:650;font-size:30px}
main{display:grid;gap:14px;grid-template-columns:1fr 1fr}
article{background:#fff;overflow:hidden;border-radius:9px}
div{padding:11px 18px;font-size:20px;font-weight:600}
small{font-weight:500;color:#41635d}
section img{width:50%;aspect-ratio:1.1574;object-fit:contain;background:#e6e8e5}
footer{margin-top:16px;font-size:16px;color:#385951}
</style><header><b>奶龙　/　${preview?'新版阶段预览':'增强版复测'}</b><span>每组左侧　0.6.1　　　右侧　0.9.1${preview?' 生成中':''}</span></header><main>`
for (const [key,label] of Object.entries(preview?{front:'正面',side:'侧面'}:{angle:'斜前方',front:'正面',side:'侧面',back:'背面'})){
html+='<article><div>'+label+'<small>旧版　　 /　　 新版</small></div><section>'+img(old,key)+img(fresh,key)+'</section></article>'}
html+='</main><footer><span>/blender-art-studio 做一个奶龙</span><span>同一提示词　·　同一模型　·　统一复拍</span></footer>';
(async()=>{const browser=await chromium.launch({channel:'chrome',headless:true});try{
const p=await browser.newPage({viewport:{width:1380,height:240},deviceScaleFactor:1});
await p.setContent(html);await p.evaluate(()=>Promise.all([...document.images].map(i=>i.decode())));
await p.screenshot({fullPage:true,path:path.join(folder,sample+'.png')});}finally{await browser.close()}})()
