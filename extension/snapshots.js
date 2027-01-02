'use strict';

const fs=require('node:fs');
const path=require('node:path');
const {gunzipSync}=require('node:zlib');
const {sha,valid}=require('./releases');
const {ensureDir}=require('./setup');
const skill='blender-pro-for-trae';
const excluded='references/canton-tower.json';
const maxBytes=32*1024**2;

function readTree(root) {
  const files=new Map();
  let bytes=0;
  function walk(dir,prefix) {
    if (!fs.lstatSync(dir).isDirectory()) throw Error('技能目录不能是链接或文件');
    for (const item of fs.readdirSync(dir,{withFileTypes:true})) {
      const key=prefix+item.name;
      const file=path.join(dir,item.name);
      if (item.isSymbolicLink()) throw Error('技能内存在链接，已停止同步 '+key);
      if (item.isDirectory()) {
        if (item.name!=='__pycache__') walk(file,key+'/');
      } else if (item.name!=='.DS_Store') {
        if (!item.isFile() || files.size>=3000 || (bytes+=fs.statSync(file).size)>maxBytes)
          throw Error('存在非常规文件或技能过大 '+key);
        files.set(key,fs.readFileSync(file));
      }
    }
  }
  walk(root,'');
  return files;
}

function fingerprint(files) {
  return sha(JSON.stringify([...files.keys()].sort().map(name=>[name,sha(files.get(name))])));
}

function unpack(data,version) {
  const doc=JSON.parse(gunzipSync(data,{maxOutputLength:maxBytes}).toString('utf8'));
  if (doc?.api!==1 || doc.name!==skill || !valid(version) || doc.version!==version ||
      !Array.isArray(doc.files) || doc.files.length>3000) throw Error('技能包版本或接口不匹配');
  const files=new Map(), seen=new Set();
  for(const pair of doc.files) {
    if (!Array.isArray(pair)||pair.length!==2) throw Error('技能包条目无效');
    const [key,encoded]=pair;
    if (typeof key!=='string'||key.length>220||seen.has(key.toLowerCase())||
        !/^(LICENSE|NOTICE\.md|SKILL\.md|(?:licenses|references|scripts)\/.+\.(?:json|md|py|txt|html|npz))$/.test(key) ||
        !key.split('/').every(part=>/^[a-zA-Z0-9_-][a-zA-Z0-9_.-]*$/.test(part)&&
          !part.endsWith('.')&&!/^(con|prn|aux|nul|com\d|lpt\d)(\.|$)/i.test(part)) ||
        typeof encoded!=='string') throw Error('技能包路径或内容无效');
    seen.add(key.toLowerCase());
    const bytes=Buffer.from(encoded,'base64');
    if (bytes.toString('base64')!==encoded) throw Error('技能包编码无效');
    files.set(key,bytes);
  }
  for (const key of ['SKILL.md','LICENSE','NOTICE.md',excluded,'references/library/topics.json',
    'references/film-run.md','references/film-direction.md','references/photo.md','scripts/director.py',
    'scripts/film.py','scripts/film_render.py','scripts/film_blender.py','scripts/assets.py',
    'scripts/blender_pro_live.py','scripts/photo_fit.py','scripts/human/figure.py'])
    if (!files.get(key)?.length) throw Error('技能包缺少 '+key);
  const topics=JSON.parse(files.get('references/library/topics.json'));
  if (!/^---\r?\nname: blender-pro-for-trae\r?\n[\s\S]*?\r?\n---\r?\n/.test(files.get('SKILL.md').toString()) ||
      !Array.isArray(topics) || !topics.length || topics.some(t=>!files.has('references/library/'+t.path)))
    throw Error('技能入口或索引无效');
  return files;
}

// Write once. Existing paths remain valid for in-flight prompts, renders and retries.
function publish(parent,version,files) {
  if (!valid(version)) throw Error('技能版本无效');
  const id=version+'-'+fingerprint(files);
  const root=path.join(parent,id);
  ensureDir(parent);
  if (!fs.existsSync(root)) {
    const stage=fs.mkdtempSync(path.join(parent,'.stage-'));
    try {
      for (const [key,data] of files) {
        const file=path.join(stage,key);
        fs.mkdirSync(path.dirname(file),{recursive:true});
        fs.writeFileSync(file,data,{flag:'wx'});
      }
      try {fs.renameSync(stage,root);}
      catch(e) {if(!fs.existsSync(root)) throw e;}
    } finally { fs.rmSync(stage,{recursive:true,force:true}); }
  }
  return verify(parent,id);
}

function verify(parent,id) {
  if (typeof id!=='string' || !/^\d+\.\d+\.\d+-[0-9a-f]{64}$/.test(id)) throw Error('本地技能版本无效');
  const root=path.join(parent,id);
  if (!fs.lstatSync(parent).isDirectory() || fingerprint(readTree(root))!==id.split('-')[1])
    throw Error('技能副本已被修改，已停止切换。请保留自定义文件并检查 '+root);
  return {root,id,version:id.split('-')[0]};
}
module.exports={readTree,fingerprint,unpack,publish,verify,excluded,skill};
