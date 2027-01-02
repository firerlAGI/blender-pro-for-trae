'use strict';

const fs=require('node:fs');
const path=require('node:path');
const {bundled,ensureDir}=require('./setup');
const releases=require('./releases');
const {readTree,fingerprint,publish,verify,unpack}=require('./snapshots');
const project=require('./projectUpdates');
const day=24*60*60*1000;

function attach(vscode,context,register,remote=releases) {
  const ui=vscode.window;
  const storage=context.globalStorageUri.fsPath;
  const cache=path.join(storage,'skills-api1');
  const state=context.globalState;
  const host=context.extension.packageJSON.version;
  const config=()=>vscode.workspace.getConfiguration('blenderPro');
  const channel=()=>config().get('updateChannel','stable');
  const folders=()=>vscode.workspace.isTrusted ?
    (vscode.workspace.workspaceFolders||[]).filter(f=>f.uri.scheme==='file') : [];
  const stateKey='skills.api1';
  let busy=false;
  let current;
  function bundle() {
    fs.mkdirSync(storage,{recursive:true});
    return publish(cache,host,readTree(bundled));
  }
  function active() {
    const record=state.get(stateKey);
    // A newer host supersedes an older pack. Rollback stays pinned for this host version.
    if (!record || (record.host!==host && releases.compare(host,record.active.split('-')[0])>=0)) {
      if (!current || current.version!==host) current=bundle();
    } else if (current?.id!==record.active) current=verify(cache,record.active);
    return current;
  }
  async function sync(folder,source) {
    const root=folder.uri.fsPath;
    const key=project.keyFor(root);
    const {entry,dir,versions}=project.location(root);
    if (vscode.workspace.textDocuments.some(d=>d.isDirty &&
        [dir,versions].some(parent=>d.uri.fsPath.startsWith(parent+path.sep))))
      throw Error('技能文件有未保存的编辑，已暂停同步');
    const record=state.get(key);
    const known=record?[]:[state.get('base:'+key),fingerprint(project.projectFiles(bundle())),
      fingerprint(project.projectFiles(source))];
    const before=fs.readFileSync(entry);
    const next=project.switchProject(root,record,source,known);
    const after=fs.readFileSync(entry);
    try {await state.update(key,next);}
    catch(e) {
      if (!before.equals(after)) project.replace(entry,after,before);
      throw e;
    }
  }
  async function follow() {
    for(const folder of folders()) {
      if (!state.get(project.keyFor(folder.uri.fsPath))) continue;
      try {await sync(folder,active());}
      catch (e) {ui.showWarningMessage(folder.name+' · '+e.message);}
    }
  }
  async function change(next,previous=active()) {
    await state.update(stateKey,{host,active:next.id,previous:previous.id});
    current=next;
    await follow();
    ui.showInformationMessage('技能已切换至 '+next.version+'。新指令立即生效，项目斜杠技能请新建对话。未加入同步的项目保持原样。');
  }
  function exclusive(fn) {
    return async(...args)=>{
      if (busy) return ui.showInformationMessage('正在处理更新，请稍候。');
      busy=true;
      try {await fn(...args);} finally {busy=false;}
    };
  }
  register('syncProject',exclusive(async()=>{
    const local=folders();
    if (!local.length) return ui.showInformationMessage('请先打开可信的本地项目。');
    const folder=local.length===1?local[0]:await ui.showWorkspaceFolderPick();
    if (!folder||!local.some(f=>f.uri.fsPath===folder.uri.fsPath)) return;
    const enrolled=state.get(project.keyFor(folder.uri.fsPath));
    const choice=enrolled?'恢复原版并停止同步':'备份并开启同步';
    const action=await ui.showInformationMessage(enrolled?
      '此项目已同步。可立即同步，或恢复开启前的技能入口。':
      '将在 '+folder.name+' 的 .trae/blender-pro-versions 保留原入口和各版脚本。以后随技能切换，检测到自定义改动时暂停。',
      {modal:true},choice,...(enrolled?['立即同步']:[]));
    if (!action) return;
    const stop=enrolled&&action===choice;
    await sync(folder,stop?undefined:active());
    ui.showInformationMessage(stop?'已恢复原入口并停止同步。':'已开启项目热更新，请新建 Agent 对话。');
  }));
  register('rollback',exclusive(async()=>{
    const record=state.get(stateKey);
    // A missing or damaged active pack must not prevent recovery.
    let now;
    try {now=active();}
    catch(e) {
      if (!record?.previous) throw e;
      now={version:'损坏的技能副本',id:undefined};
    }
    const id=!now.id || record?.active===now.id?record?.previous:record?.active;
    if (!id) return ui.showInformationMessage('尚无可回退的技能版本。');
    const previous=verify(cache,id);
    if (await ui.showInformationMessage('从 '+now.version+' 回退到 '+previous.version+'？已开启同步的项目会一同切换。',{modal:true},'回退技能')==='回退技能')
      await change(previous,now);
  }));
  register('channel',async()=>{
    const pick=await ui.showQuickPick([{label:'稳定版',id:'stable'},{label:'体验版（包含预发布）',id:'preview'}],
      {placeHolder:'选择后续检查的范围，不降级已安装版本'});
    if (pick) await config().update('updateChannel',pick.id,vscode.ConfigurationTarget.Global);
  });

  async function install(asset,data) {
    fs.mkdirSync(storage,{recursive:true});
    const installers=path.join(storage,'installers');
    ensureDir(installers);
    const dir=fs.mkdtempSync(path.join(installers,'vsix-'));
    const file=vscode.Uri.file(path.join(dir,asset.name));
    fs.writeFileSync(file.fsPath,data,{flag:'wx'});
    try {
      await vscode.commands.executeCommand('workbench.extensions.installExtension',file);
    } catch {
      const reveal=await ui.showWarningMessage('TRAE 未完成自动安装。可在扩展面板选择「从 VSIX 安装」。文件已校验，位于 '+file.fsPath,'显示文件');
      if (reveal) await vscode.commands.executeCommand('revealFileInOS',file);
      return;
    }
    Promise.resolve(ui.showInformationMessage('已提交安装 '+asset.version+'。如需重载，请先完成当前任务。','重新加载窗口'))
      .then(reload=>reload && vscode.commands.executeCommand('workbench.action.reloadWindow'))
      .catch(e=>ui.showErrorMessage(e.message));
  }
  let requestId=0;
  async function check(auto) {
    const scope=channel();
    const last='lastCheck:'+scope;
    if (auto && (!config().get('checkForUpdates',true) || Date.now()-state.get(last,0)<day)) return;
    const id=++requestId;
    const items=await remote.list();
    if (id!==requestId || channel()!==scope) return;
    await state.update(last,Date.now());
    const now=active();
    const {skills,vsix}=remote.select(items,scope,host,now.version);
    const label=scope==='preview'?'体验版':'稳定版';
    if (!skills && !vsix) {
      if (!auto) ui.showInformationMessage(label+'暂无可用更新。插件 '+host+'，技能 '+now.version+'。');
      return;
    }
    const pack=skills&&'热更新技能 '+skills.version+(skills.preview?'（预发布）':'');
    const installer=vsix&&'安装插件 '+vsix.version+(vsix.preview?'（预发布）':'');
    const choice=await ui.showInformationMessage('Blender Pro 有新版本（'+label+'）。技能无需重启，安装插件可能需要重载。',...[pack,installer].filter(Boolean));
    if (!choice || scope!==channel() || id!==requestId) return;
    // A notification can stay visible for hours. Serialize the actual switch only.
    const apply=exclusive(async()=>{
      if (active().id!==now.id) throw Error('技能版本已变更，请重新检查。');
      const asset=choice===pack?skills:vsix;
      const data=await ui.withProgress({location:vscode.ProgressLocation.Notification,title:'正在下载并校验 '+asset.name},
        ()=>remote.download(asset));
      if (scope!==channel() || active().id!==now.id) throw Error('更新设置或版本已变更，请重新检查。');
      if (choice===installer) return install(asset,data);
      const files=unpack(data,asset.version);
      for (const name of readTree(bundled).keys()) {
        if (!files.has(name)) throw Error('技能包不完整，缺少 '+name);
      }
      await change(publish(cache,asset.version,files));
    });
    try {await apply();} catch(e) {
      if (!auto) throw e;
      ui.showErrorMessage('Blender Pro 更新失败 · '+e.message);
    }
  }
  register('checkUpdates',()=>check(false));
  const automatic=async()=>{
    if (busy || !vscode.workspace.isTrusted) return;
    try {await check(true);}
    catch(e) {console.warn('Blender Pro 自动检查未完成',e.message);}
  };
  const start=setTimeout(()=>follow().then(automatic),4000);
  if (vscode.workspace.onDidChangeWorkspaceFolders)
    context.subscriptions.push(vscode.workspace.onDidChangeWorkspaceFolders(()=>follow()));
  const timer=setInterval(automatic,60*60*1000);
  context.subscriptions.push({dispose(){clearTimeout(start);clearInterval(timer);}});
  return {
    root:()=>active().root,
    async remember(root,source) {
      await state.update('base:'+project.keyFor(root),fingerprint(project.projectFiles(source)));
    },
    active
  };
}
module.exports={attach};
