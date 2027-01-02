'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const os=require('node:os');
const {gzipSync,gunzipSync}=require('node:zlib');
const releases=require('../extension/releases');
const snapshots=require('../extension/snapshots');
const project=require('../extension/projectUpdates');
const {enable}=require('../extension/setup');
const pkg=require('../extension/package.json');
const pack=fs.readFileSync(path.join(__dirname,'../dist/blender-pro-skills-api1-'+pkg.version+'.json.gz'));
const files=snapshots.unpack(pack,pkg.version);
const temp=t=>{
  const root=fs.mkdtempSync(path.join(os.tmpdir(),'blender-update-'));
  t.after(()=>fs.rmSync(root,{recursive:true,force:true}));
  return root;
};
function release(version,preview=false,skillOnly=false) {
  return {draft:false,prerelease:preview,tag_name:(skillOnly?'skills-v':'v')+version,
    assets:['blender-pro-for-trae-'+version+'.vsix','blender-pro-skills-api1-'+version+'.json.gz']
      .map(name=>({name,state:'uploaded',browser_download_url:'https://example.org/ignored'}))};
}
test('numeric ordering, independent channels and no implicit downgrade',()=>{
  const feed=[release('1.0.10'),release('1.0.9'),release('1.0.11',false,true),
    release('2.1.0',true),{...release('9.0.0'),draft:true},release('8.0.9-rc.1')];
  const stable=releases.select(feed,'stable','1.0.8','1.0.1');
  assert.equal(stable.vsix.version,'1.0.10');
  assert.equal(stable.skills.version,'1.0.11');
  assert.match(stable.skills.url,/github.com\/firerlAGI\/blender-pro-for-trae\/releases\/download\/skills-v1.0.11\//);
  assert.equal(releases.select(feed,'preview','1.0.10','1.0.11').vsix.version,'2.1.0');
  assert.deepEqual(releases.select(feed,'stable','1.0.11','1.0.11'),{});
});
test('download checks digest, truncation, redirects and maximum bytes',async()=>{
  const asset={size:pack.length,url:'https://github.com/example',digest:'sha256:'+releases.sha(pack)};
  assert.deepEqual(await releases.download(asset,()=>new Response(pack)),pack);
  await assert.rejects(releases.download({...asset,digest:null},()=>assert.fail()),/SHA-256/);
  await assert.rejects(releases.download(asset,()=>new Response(Buffer.alloc(pack.length))),/SHA-256/);
  await assert.rejects(releases.download(asset,()=>new Response(pack.subarray(1))),/不完整/);
  await assert.rejects(releases.download(asset,()=>Response.redirect('https://example.com')),/非 GitHub/);
  await assert.rejects(releases.download({...asset,size:1},()=>new Response(pack)),/大小限制/);
});
test('real pack matches the source and rejects corrupt, incompatible and unsafe entries',()=>{
  for(const [key,data] of files) assert.deepEqual(data,fs.readFileSync(path.join(__dirname,'../.trae/skills',pkg.name,key)));
  assert.throws(()=>snapshots.unpack(pack,'99.99.99'),/版本/);
  assert.throws(()=>snapshots.unpack(pack.subarray(0,100),pkg.version));
  const invalid=entries=>snapshots.unpack(gzipSync(JSON.stringify({name:pkg.name,api:1,version:pkg.version,files:entries})),pkg.version);
  for(const name of ['scripts/../a.py','scripts/C:/a.py','/tmp/x.py','scripts/CON.py','references/a\\b.md','scripts/x.js'])
    assert.throws(()=>invalid([[name,'']]),/路径/);
  assert.throws(()=>invalid([['scripts/X.py',''],['scripts/x.py','']]),/路径/);
  assert.throws(()=>invalid([]),/缺少/);
});
test('project entry backup, simultaneous old/new script paths, conflict handling and restoration',t=>{
  const root=temp(t);
  const cache=path.join(root,'versions');
  const before=snapshots.publish(cache,pkg.version,files);
  const next=snapshots.publish(cache,'9.0.0',new Map(files).set('scripts/film.py',Buffer.from('new')));
  const dest=enable(root,before.root);
  const {entry,versions}=project.location(root);
  const original=fs.readFileSync(entry);
  const known=[snapshots.fingerprint(project.projectFiles(before))];
  const record=project.switchProject(root,null,before,known);
  const first=fs.readFileSync(entry,'utf8');
  assert.ok(first.includes(record.id));
  assert.equal(fs.readFileSync(path.resolve(dest,first.match(/\]\((.*?)\)/)[1]),'utf8'),original.toString());
  const changed=project.switchProject(root,record,next);
  assert.ok(fs.readFileSync(entry,'utf8').includes(changed.id));
  assert.equal(fs.readFileSync(path.join(versions,changed.id,'scripts/film.py'),'utf8'),'new');
  assert.deepEqual(fs.readFileSync(path.join(versions,record.id,'scripts/film.py')),files.get('scripts/film.py'));
  assert.deepEqual(fs.readFileSync(path.join(dest,'scripts/film.py')),files.get('scripts/film.py'));
  fs.appendFileSync(entry,'custom');
  assert.throws(()=>project.switchProject(root,changed,before),/自定义/);
  assert.ok(fs.readFileSync(entry,'utf8').endsWith('custom'));
  fs.writeFileSync(entry,first);
  const local=path.join(dest,'my-own.md');
  fs.writeFileSync(local,'custom');
  assert.throws(()=>project.switchProject(root,record,next),/自定义/);
  assert.equal(fs.readFileSync(local,'utf8'),'custom');
  fs.unlinkSync(local);
  assert.equal(project.switchProject(root,record,undefined),undefined);
  assert.deepEqual(fs.readFileSync(entry),original);
  fs.symlinkSync(versions,local,process.platform==='win32'?'junction':'dir');
  assert.throws(()=>project.switchProject(root,null,next,known),/链接/);
  assert.deepEqual(fs.readFileSync(entry),original);
});
test('update commands handle cancellation, live switch, persistence, offline rollback and VSIX install',async t=>{
  const root=temp(t);
  const host=path.join(root,'extension');
  fs.cpSync(path.join(__dirname,'../extension'),host,{recursive:true});
  const bundled=path.join(host,'skills',pkg.name);
  fs.mkdirSync(path.dirname(bundled),{recursive:true});
  const first=snapshots.publish(path.join(root,'source'),pkg.version,files);
  fs.cpSync(first.root,bundled,{recursive:true});
  enable(root,bundled);
  const handlers={},answers=[],calls=[],memory=new Map(),warnings=[];
  const folder={name:'Project',uri:{scheme:'file',fsPath:root}};
  const context={subscriptions:[],globalStorageUri:{fsPath:path.join(root,'storage')},extension:{packageJSON:pkg},
    globalState:{get:(k,d)=>memory.get(k)??d,update:(k,v)=>{memory.set(k,v);}}};
  const config={get:(k,d)=>memory.get(k)??d,update:(k,v)=>memory.set(k,v)};
  const vscode={ConfigurationTarget:{Global:1},ProgressLocation:{Notification:1},Uri:{file:fsPath=>({fsPath})},
    workspace:{isTrusted:true,workspaceFolders:[folder],getConfiguration:()=>config,textDocuments:[]},
    commands:{executeCommand:async(...args)=>calls.push(args)},
    window:{withProgress:(_,run)=>run(),showQuickPick:items=>items[1],showWarningMessage:s=>warnings.push(s),
      showInformationMessage:(msg,...buttons)=>{
        if (!buttons.length) return;
        const answer=answers.shift();
        if (answer) assert.ok(buttons.includes(answer),msg);
        return answer;
      }}};
  const doc=JSON.parse(gunzipSync(pack));
  doc.version='9.0.0';
  const newer=gzipSync(JSON.stringify(doc));
  let data=newer, downloads=0;
  const remote={select:releases.select,list:async()=>[release(doc.version,true)],download:async()=>{downloads++;return data;}};
  const attach=()=>require(path.join(host,'updates')).attach(vscode,context,(key,fn)=>handlers[key]=fn,remote);
  t.after(()=>context.subscriptions.forEach(d=>d.dispose()));
  const engine=attach();
  const initial=engine.root();
  await handlers.checkUpdates();
  assert.equal(downloads,0);
  answers.push('备份并开启同步');
  await handlers.syncProject();
  // Delayed user responses to a superseded prompt cannot start a download.
  await handlers.channel();
  assert.equal(memory.get('updateChannel'),'preview');
  await handlers.checkUpdates();
  assert.equal(downloads,0);
  const info=vscode.window.showInformationMessage;
  let resume;
  const waiting=new Promise(resolve=>{
    vscode.window.showInformationMessage=()=>new Promise(done=>{resume=done;resolve();});
  });
  const stale=handlers.checkUpdates();
  await waiting;
  vscode.window.showInformationMessage=info;
  await handlers.checkUpdates();
  resume('热更新技能 9.0.0（预发布）');
  await stale;
  assert.equal(downloads,0);
  data=Buffer.from('truncated');
  answers.push('热更新技能 9.0.0（预发布）');
  await assert.rejects(handlers.checkUpdates());
  assert.equal(engine.root(),initial);
  data=newer;
  answers.push('热更新技能 9.0.0（预发布）');
  await handlers.checkUpdates();
  const installed=engine.root();
  assert.notEqual(installed,initial);
  assert.equal(attach().root(),installed);
  assert.match(fs.readFileSync(project.location(root).entry,'utf8'),/9\.0\.0-/);
  assert.deepEqual(calls,[]);
  answers.push('回退技能');
  await handlers.rollback();
  assert.equal(engine.root(),initial);
  assert.ok(fs.existsSync(path.join(installed,'scripts/film.py')));
  answers.push('安装插件 9.0.0（预发布）');
  await handlers.checkUpdates();
  assert.equal(calls.length,1);
  assert.equal(calls[0][0],'workbench.extensions.installExtension');
  assert.equal(path.basename(calls[0][1].fsPath),'blender-pro-for-trae-9.0.0.vsix');
  answers.push('恢复原版并停止同步');
  await handlers.syncProject();
  assert.deepEqual(fs.readFileSync(project.location(root).entry),files.get('SKILL.md'));
  assert.deepEqual(warnings,[]);
});
