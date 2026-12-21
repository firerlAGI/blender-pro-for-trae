'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const os = require('node:os');
test('paired projects share only the task and never replace local work', t=>{
  const parent = fs.mkdtempSync(path.join(os.tmpdir(),'trae-pro-'));
  t.after(()=>fs.rmSync(parent, {recursive:true,force:true}));
  const source = process.env.EXTENSION || path.join(parent, 'extension');
  if (!process.env.EXTENSION) {
    fs.cpSync(path.resolve(__dirname, '../extension'), source, {recursive:true});
    fs.cpSync(path.resolve(__dirname, '../.trae/skills'), path.join(source, 'skills'), {recursive:true});
  }
  const {pair, enable, prompt} = require(path.join(source, 'setup.js'));
  const [a,b] = pair(parent);
  const skill = dir=>path.join(dir,'.trae','skills','blender-pro-for-trae','SKILL.md');
  assert.deepEqual(fs.readdirSync(a),['prompt.txt']);
  assert.equal(fs.readFileSync(path.join(a,'prompt.txt'),'utf8'),prompt+'\n');
  assert.equal(fs.readFileSync(path.join(b,'prompt.txt'),'utf8'),prompt+'\n');
  assert.equal(fs.readFileSync(skill(b),'utf8'),fs.readFileSync(skill(path.resolve(__dirname,'..')),'utf8'));
  const pkg = require(path.join(source,'package.json'));
  assert.equal(pkg.displayName, 'Blender Pro for TRAE');
  assert.equal(pkg.name, 'blender-pro-for-trae');
  assert.ok(pkg.contributes.commands.every(c=>c.title.startsWith(pkg.displayName+': ')));
  assert.equal(path.basename(path.dirname(skill(b))), pkg.name);
  assert.ok(fs.readFileSync(skill(b),'utf8').split('\n').includes('name: '+pkg.name));
  const legacy = path.join(parent,'legacy');
  const original = path.join(legacy,'.trae','skills','blender-art-studio');
  fs.mkdirSync(original,{recursive:true});
  fs.writeFileSync(path.join(original,'SKILL.md'),'custom');
  enable(legacy);
  assert.ok(fs.existsSync(skill(legacy)));
  assert.equal(fs.readFileSync(path.join(original,'SKILL.md'),'utf8'),'custom');
  const enabled = path.dirname(skill(b));
  assert.ok(fs.existsSync(path.join(enabled,'references/character.md')));
  assert.ok(fs.existsSync(path.join(enabled,'scripts/character_guard.py')));
  assert.ok(fs.existsSync(path.join(enabled,'references/metrology.md')));
  assert.ok(fs.existsSync(path.join(enabled,'scripts/measure_geometry.py')));
  assert.ok(!fs.existsSync(path.join(enabled,'references/canton-tower.json')));
  assert.ok(!fs.existsSync(path.join(enabled,'scripts/iphone18')));
  fs.writeFileSync(skill(b),'custom edit');
  assert.throws(()=>enable(b),/已有同名/);
  assert.equal(fs.readFileSync(skill(b),'utf8'),'custom edit');
  fs.symlinkSync(b,path.join(a,'.trae'),'dir');
  assert.throws(()=>enable(a),/普通目录/);
  assert.notEqual(pair(parent)[1],b);
});

test('library command opens the selected bundled page without a workspace', async t=>{
  const parent = fs.mkdtempSync(path.join(os.tmpdir(),'trae-library-'));
  t.after(()=>fs.rmSync(parent, {recursive:true,force:true}));
  const source = process.env.EXTENSION || path.join(parent, 'extension');
  if (!process.env.EXTENSION) {
    fs.cpSync(path.resolve(__dirname,'../extension'),source,{recursive:true});
    fs.cpSync(path.resolve(__dirname,'../.trae/skills'),path.join(source,'skills'),{recursive:true});
  }
  const handlers = new Map();
  let opened;
  const editor = {
    Uri:{joinPath:path.join},
    commands:{registerCommand:(id,fn)=>handlers.set(id,fn)},
    window:{
      showQuickPick:items=>items.find(i=>i.detail==='A/prop-artist'),
      showTextDocument:uri=>{opened=fs.readFileSync(uri,'utf8');},
      showErrorMessage:msg=>assert.fail(msg)
    }
  };
  const local = require('node:module').createRequire(path.join(source,'extension.js'));
  const mod = {};
  const run = require('node:vm').runInThisContext('(function(require,exports){'+
    fs.readFileSync(path.join(source,'extension.js'),'utf8')+'\n})');
  run(id=>id==='vscode'?editor:local(id),mod);
  const memory=new Map();
  mod.activate({extensionUri:source,subscriptions:[],globalState:{
    get:k=>memory.get(k),update:(k,v)=>memory.set(k,v)
  }});
  await handlers.get('blenderPro.library')();
  assert.match(opened,/日用道具/);
  editor.window.showQuickPick = items=>items.find(i=>i.label==='实物事实核查');
  await handlers.get('blenderPro.library')();
  assert.match(opened,/check_facts.py/);
  editor.window.showQuickPick = items=>items.find(i=>i.label==='角色还原与返工');
  await handlers.get('blenderPro.library')();
  assert.match(opened,/require_scene/);
  editor.window.showQuickPick = items=>items.find(i=>i.label==='广州塔核对表');
  await handlers.get('blenderPro.library')();
  assert.equal(JSON.parse(opened).subject,'广州塔');
  editor.window.showQuickPick = items=>items.find(i=>i.label==='按图还原与复测');
  await handlers.get('blenderPro.library')();
  assert.match(opened,/measure_geometry\.py/);
  editor.window.showQuickPick = items=>items.find(i=>i.label==='Blender Pro Live');
  await handlers.get('blenderPro.library')();
  assert.match(opened,/SNAPSHOT/);
  editor.window.showQuickPick = items=>items.find(i=>i.label==='纹理还原与浮雕建模');
  await handlers.get('blenderPro.library')();
  assert.match(opened,/texture_review\.py/);
  editor.window.showQuickPick = items=>items.find(i=>i.label==='单张照片建模');
  await handlers.get('blenderPro.library')();
  assert.match(opened,/photo_fit\.py/);
  let clipboard;
  editor.Uri.joinPath = (...parts)=>({fsPath:path.join(...parts)});
  editor.env = {clipboard:{writeText:value=>{clipboard=value;}}};
  editor.window.showInformationMessage = ()=>{};
  const photo = {scheme:'file',fsPath:path.join(parent, '照片 01.JPG')};
  fs.writeFileSync(photo.fsPath, 'dialog mock');
  editor.window.showOpenDialog = ()=>[photo];
  editor.window.showInputBox = ({validateInput})=>{
    for(const v of ['0','-1','1e8','NaN','28厘米']) assert.ok(validateInput(v));
    for(const v of ['','28.5']) assert.equal(validateInput(v),undefined);
    return '28.5';
  };
  await handlers.get('blenderPro.photo')();
  assert.ok(clipboard.includes(JSON.stringify(photo.fsPath)));
  assert.match(clipboard,/28\.5 厘米/);
  assert.match(clipboard,/photo_fit\.py/);
  assert.match(clipboard,/photo\.md/);
  editor.window.showOpenDialog = ()=>assert.fail('context menu already supplied the photo');
  editor.window.showInputBox = ()=>'';
  await handlers.get('blenderPro.photo')(photo);
  assert.match(clipboard,/实际尺寸未知/);
  clipboard = 'previous';
  editor.window.showInputBox = ()=>undefined;
  await handlers.get('blenderPro.photo')(photo);
  editor.window.showOpenDialog = ()=>undefined;
  await handlers.get('blenderPro.photo')();
  assert.equal(clipboard,'previous');
  editor.window.showQuickPick = items=>items.find(i=>i.id==='MODEL'||i.id==='SCENE');
  await handlers.get('blenderPro.live')();
  assert.ok(clipboard.includes(JSON.stringify(path.join(source,'skills','blender-pro-for-trae','scripts','blender_pro_live.py'))));
  assert.ok(clipboard.includes('["control"]("MODEL", "SCENE")'));
  editor.window.showQuickPick = items=>items.find(i=>i.id==='STOP');
  await handlers.get('blenderPro.live')();
  assert.ok(clipboard.includes('["control"]("STOP")'));
  const index=path.join(parent,'assets.json');
  fs.writeFileSync(index,JSON.stringify({format:'blender-pro-cc0-1',license:'CC0-1.0',
    items:[{id:'furniture-kit/chair',label:'Chair',group:'家具家电',tags:['椅子'],kind:'collection'},
           {id:'pbr/Wood049',label:'橡木纹',group:'表面材质 PBR',kind:'material'}]}));
  editor.window.showOpenDialog=async()=>[{scheme:'file',fsPath:index}];
  editor.window.showQuickPick=items=>items.find(i=>i.detail?.includes('椅子'));
  await handlers.get('blenderPro.assets')();
  assert.ok(clipboard.includes('["insert"]('+JSON.stringify(index)+', "furniture-kit/chair")'));
  assert.ok(clipboard.includes(JSON.stringify(path.join(source,'skills','blender-pro-for-trae','scripts','assets.py'))));
  editor.window.showOpenDialog=async()=>assert.fail('should reuse trusted local index');
  editor.window.showQuickPick=items=>items.find(i=>i.id==='pbr/Wood049');
  await handlers.get('blenderPro.assets')();
  assert.match(clipboard,/仅追加素材数据块/);
  assert.ok(clipboard.includes('"pbr/Wood049"'));
});

test('MCP configuration uses fixed server paths and leaves existing files and links alone', t=>{
  const root = fs.mkdtempSync(path.join(os.tmpdir(),'trae mcp 中文-'));
  t.after(()=>fs.rmSync(root, {recursive:true,force:true}));
  const source = process.env.EXTENSION || path.resolve(__dirname,'../extension');
  const {settings,createConfig}=require(path.join(source,'projectMcp.js'));
  const blender = path.join(root,'Blender 4.5');
  const config = settings(root,blender,'uv',path.join(root,'env'));
  const entry = config.mcpServers['blender-pro'];
  assert.equal(entry.command,'uv');
  assert.equal(entry.args[entry.args.indexOf('--root')+1],root);
  assert.equal(entry.args.at(-1),blender);
  assert.ok(entry.args.includes('--frozen'));
  assert.ok(entry.args.includes(path.resolve(source,'mcp/server.py')));
  assert.throws(()=>settings(root,blender,'/path with spaces/uv',root),/空格/);
  const dir = path.join(root,'.trae');
  fs.symlinkSync(root,dir,'dir');
  assert.throws(()=>createConfig(root,config),/普通目录/);
  fs.unlinkSync(dir);
  assert.equal(createConfig(root,config),true);
  assert.equal(createConfig(root,{}),false);
  assert.deepEqual(JSON.parse(fs.readFileSync(path.join(dir,'mcp.json'),'utf8')),config);
  if(process.env.EXTENSION){
    assert.ok(fs.existsSync(path.join(source,'mcp/check_assembly.py')));
    assert.ok(!fs.existsSync(path.join(source,'mcp/__pycache__')));
  }
});
