'use strict';

const fs=require('node:fs');
const path=require('node:path');
const {randomUUID}=require('node:crypto');
const {ensureDir}=require('./setup');
const {sha}=require('./releases');
const {skill,excluded,readTree,publish,verify,fingerprint}=require('./snapshots');

// Fingerprints of project copies produced by the published 0.12.1 and 0.16 RC1 VSIX files.
const originals=new Set([
  '4e3c5b178619ebf74eb6a6dc98645bd0d967873cbbed7576d7240f4943610470',
  '8259f6b6afe485832ad05e557aa9172f8b4d62ed5debbf8c207ec25992d93b9f'
]);
const keyFor=root=>'sync:'+sha(path.resolve(root));
const conflict='检测到自定义内容或未知版本，已保留项目原件并暂停同步。';

function location(root) {
  const trae=path.join(root,'.trae');
  const skills=path.join(trae,'skills');
  const dir=path.join(skills,skill);
  for (const p of [trae,skills,dir]) {
    if (!fs.existsSync(p)) throw Error('请先为当前项目启用美术增强');
    if (!fs.lstatSync(p).isDirectory()) throw Error('项目技能路径不能包含链接');
  }
  const entry=path.join(dir,'SKILL.md');
  if (!fs.lstatSync(entry).isFile()) throw Error(conflict);
  return {dir,entry,versions:path.join(trae,'blender-pro-versions')};
}

function projectFiles(snapshot) {
  const files=readTree(snapshot.root);
  if (snapshot.id!==snapshot.version+'-'+fingerprint(files)) throw Error('技能副本已变动');
  files.delete(excluded);
  return files;
}

function entryFor(files,id) {
  const header=/^---\r?\n[\s\S]*?\r?\n---\r?\n/.exec(files.get('SKILL.md')?.toString());
  if (!header) throw Error('缺少项目技能说明');
  const relative='../../blender-pro-versions/'+id+'/SKILL.md';
  return Buffer.from(header[0]+'\n请先读取[本次任务的完整技能]('+relative+')，遵循其中的要求。'+
    '以该文件所在目录为技能根目录，解析 references 和 scripts 等相对路径。'+
    '本次任务及续作始终使用这个版本。\n');
}

function plain(file) {
  if (!fs.lstatSync(file).isFile()) throw Error(conflict);
  return fs.readFileSync(file);
}

function replace(entry,before,after) {
  const tmp=entry+'.'+randomUUID()+'.tmp';
  try {
    fs.writeFileSync(tmp,after,{flag:'wx'});
    if (!plain(entry).equals(before)) throw Error(conflict);
    fs.renameSync(tmp,entry);
  } finally {fs.rmSync(tmp,{force:true});}
}

// Only the entry changes. No active script is ever moved or overwritten, even on rollback.
function switchProject(root,record,snapshot,known=[]) {
  const {entry,dir,versions}=location(root);
  const files=readTree(dir);
  const before=files.get('SKILL.md');
  if (!before || (record && sha(before)!==record.entry)) throw Error(conflict);
  const original=record?.original || fingerprint(files);
  if (!record && !originals.has(original) && !known.includes(original)) throw Error(conflict);
  ensureDir(versions);
  const backup=path.join(versions,'original-'+original+'.md');
  if (!record && !fs.existsSync(backup)) fs.writeFileSync(backup,before,{flag:'wx'});
  const saved=plain(backup);
  files.set('SKILL.md',saved);
  if (fingerprint(files)!==original) throw Error(conflict);
  if (!snapshot) {
    replace(entry,before,saved);
    return undefined;
  }
  if (record) verify(versions,record.id);
  const next=projectFiles(snapshot);
  const {id}=publish(versions,snapshot.version,next);
  const after=entryFor(next,id);
  if (!before.equals(after)) replace(entry,before,after);
  return {entry:sha(after),original,id};
}
module.exports={replace,keyFor,location,switchProject,projectFiles};
