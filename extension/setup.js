'use strict';
const fs = require('node:fs');
const path = require('node:path');
const skill = 'blender-pro-for-trae';
const bundled = path.join(__dirname, 'skills', skill);
const prompt = fs.readFileSync(path.join(__dirname, 'prompt.txt'), 'utf8').trim();

function ensureDir(p) {
  try { fs.mkdirSync(p); } catch (e) { if (e.code !== 'EEXIST') throw e; }
  if (!fs.lstatSync(p).isDirectory()) throw Error('请使用普通目录，不能写入链接或文件：' + p);
}

function enable(root, source=bundled) {
  const folder = path.join(root, '.trae');
  const skills = path.join(folder, 'skills');
  const dest = path.join(skills, skill);
  if (!fs.existsSync(path.join(source, 'SKILL.md'))) throw Error('安装包缺少美术技能');
  ensureDir(folder);
  ensureDir(skills);
  // Exclusive creation protects a user's project skill from replacement.
  try { fs.mkdirSync(dest); }
  catch(e) {
    if(e.code==='EEXIST') throw Error('已有同名项目技能，已保留原件。请在新目录建立对照。');
    throw e;
  }
  // Copy into the reserved directory without asking cpSync to create it again.
  for (const name of fs.readdirSync(source)) {
    fs.cpSync(path.join(source, name), path.join(dest, name), {
      recursive:true, force:false, errorOnExist:true,
      filter: file=>path.basename(file)!=='canton-tower.json'
    });
  }
  return dest;
}

function pair(parent, source=bundled) {
  const root = fs.mkdtempSync(path.join(parent,'Blender-Pro-'));
  const dirs = ['A-Official','B-Pro'].map(name=>path.join(root,name));
  for(const dir of dirs) {
    fs.mkdirSync(dir);
    fs.writeFileSync(path.join(dir,'prompt.txt'),prompt+'\n',{flag:'wx'});
  }
  enable(dirs[1],source);
  return dirs;
}
module.exports = {pair, enable, prompt, ensureDir, bundled};
if(require.main===module && process.argv[2]==='pair' && process.argv[3]){
  console.log(JSON.stringify(pair(path.resolve(process.argv[3]))));
}
