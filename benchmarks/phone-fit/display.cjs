// Draw a custom OLED face at native resolution. Run with playwright-core installed.
const {chromium}=require('playwright-core');
const path=require('path');
(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true});
 try{
 const p=await b.newPage({viewport:{width:1320,height:2868}});
 await p.setContent('<body style="margin:0"><canvas width="1320" height="2868"></canvas></body>');
 await p.evaluate(()=>{
 const c=document.querySelector('canvas').getContext('2d');
 c.fillStyle='#02102b';c.fillRect(0,0,1320,2868);
 function field(x,y,a,b,t,colors){
  c.save();c.translate(x,y);c.rotate(t);c.scale(a,b);
  let g=c.createRadialGradient(0,0,.02,0,0,1);
  for(let [f,s] of colors)g.addColorStop(f,s);
  c.fillStyle=g;c.beginPath();c.arc(0,0,1,0,7);c.fill();c.restore()
 }
 field(120,380,2070,1540,0,[[0,'#8cc2e9'],[.35,'#467bab'],[.91,'#112b58'],[1,'#071332']]);
 const ice=[[0,'#02081b'],[.47,'#060f27'],[.72,'#113466'],[.84,'#245795'],[.93,'#669bc6'],[.973,'#a8dafa'],[.998,'#d6faff'],[1,'#a7dffc']];
 const light=[[0,'#85b6d8'],[.67,'#c6e4f5'],[.86,'#95c1dd'],[.94,'#668fb5'],[.985,'#4c6f98'],[1,'#d1f6ff']];
 field(1030,2140,784,1950,.70,light);
 field(130,868,544,1593,.74,ice);
 field(1320,2480,694,1520,.66,ice);
 field(475,2860,431,1250,.77,[[0,'#050a19'],[.55,'#10294b'],[.9,'#244578'],[.994,'#81bee4'],[1,'#ccf6ff']]);
 field(80,20,1600,1300,0,[[0,'#07142e92'],[.6,'#152c494c'],[1,'#14335a00']]);
 function rect(x,y,w,h,r,fill){c.fillStyle=fill;c.beginPath();c.roundRect(x,y,w,h,r);c.fill()}
 c.fillStyle='#fff'; c.strokeStyle='#fff';c.lineWidth=4;c.lineCap='round';
 for(let i=0;i<4;i++)rect(987+i*13,86-i*8,10,12+i*8,3,'white');
 for(let r of [11,21,32]){c.beginPath();c.lineWidth=7;c.arc(1077,96,r,3.99,5.43);c.stroke()}
 c.lineWidth=3;c.beginPath();c.roundRect(1126,65,69,33,9);c.stroke();rect(1130,69,61,25,6,'white');rect(1199,75,4,12,2,'white');
 c.textAlign='center';c.fillStyle='white';c.font='520 68px -apple-system, sans-serif';c.fillText('Friday, December 18',660,342);
 c.font='520 425px -apple-system, sans-serif';c.letterSpacing='-19px';c.fillStyle='#ebf7ffff';c.fillText('9:41',650,717);
 for(let x of [177,1143])rect(x-90,2546,180,180,90,'#04102466');
 c.fillStyle='white';c.beginPath();for(let [x,y] of [[152,2612],[202,2612],[190,2636],[190,2677],[164,2677],[164,2636]])c.lineTo(x,y);c.fill();
 rect(151,2597,52,10,4,'white');rect(1127,2600,34,14,5,'white');rect(1102,2608,82,56,10,'white');
 c.lineWidth=6;c.strokeStyle='#173353';c.beginPath();c.arc(1143,2635,16,0,7);c.stroke();
 rect(455,2822,410,14,7,'#fff');
 });
 await p.screenshot({path:path.resolve('benchmarks/phone-fit/recipe/face.png')});
 }finally{await b.close()}
})()
