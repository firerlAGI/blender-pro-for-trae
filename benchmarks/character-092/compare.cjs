const {chromium}=require('playwright-core')
const path=require('path'),fs=require('fs')
const base=path.resolve(__dirname,'../../dist/nai-092')
const img=(dir,k)=>'<img src="data:image/png;base64,'+fs.readFileSync(path.join(base,dir,k+'.png')).toString('base64')+'">'
let html=`<!doctype html><meta charset="utf-8"><style>
*{box-sizing:border-box}body{width:1300px;background:#f4f3ee;margin:0;padding:22px 26px;color:#183834;font-family:"PingFang SC",sans-serif}header,aside,footer{display:flex;align-items:center;justify-content:space-between}header{border-bottom:2px solid #21463d;padding-bottom:12px;font-size:19px;}b{font-size:30px}section{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-top:16px}article{background:white;overflow:hidden;border-radius:8px}aside{font-size:21px;font-weight:600;padding:10px 14px}small{font-size:16px;font-weight:400;color:#52665f}img{display:block;width:100%}footer{font-size:16px;margin-top:13px;color:#415c54}</style>
<header><b>奶龙　/　返修前后</b><span>Blender　·　0.9.2 验收复测</span></header>
<section><article><aside>原始模型<small>TRAE 0.9.1 自动生成</small></aside>${img('../nai-091/B','angle')}</article>
<article><aside>返修样本<small>在原模型上单独修改</small></aside>${img('fixed','angle')}</article></section>
<footer><span>原始模型　·　下腹超差，6 个爪尖脱离手掌</span><span>返修样本　·　7 项轮廓通过，6 个爪尖已接合</span></footer>`;
(async()=>{const browser=await chromium.launch({channel:'chrome',headless:true});try{
const p=await browser.newPage({viewport:{width:1300,height:220}})
await p.setContent(html);await p.evaluate(()=>Promise.all([...document.images].map(i=>i.decode())))
await p.screenshot({path:path.join(base,'comparison.png'),fullPage:true})
}finally{await browser.close()}})()
