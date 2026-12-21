'use strict';
const fs = require('node:fs');
const path = require('node:path');

function settings(root, blender, uv, environment) {
  const folder = path.join(__dirname, 'mcp');
  if (!path.isAbsolute(root) || !path.isAbsolute(environment)) throw Error('项目和运行环境需使用绝对路径');
  if (!blender.trim() || !uv.trim()) throw Error('请填写 Blender 和 uv 命令');
  if (/\s/.test(uv)) throw Error('TRAE 的启动命令不支持空格，请将 uv 加入 PATH');
  for (const file of ['server.py', 'worker.py', 'uv.lock', 'pyproject.toml']) {
    if (!fs.statSync(path.join(folder,file)).isFile()) throw Error('安装包缺少 '+file);
  }
  return {mcpServers:{'blender-pro':{
    command:uv,
    args:['--no-config','run','--no-env-file','--frozen','--project',folder,'--python','3.12',
          'python','-I',path.join(folder,'server.py'),'--root',root,'--blender',blender],
    env:{UV_PROJECT_ENVIRONMENT:environment}
  }}};
}

function createConfig(root, config) {
  const dir = path.join(root, '.trae');
  try { fs.mkdirSync(dir); } catch(e) { if(e.code !== 'EEXIST') throw e; }
  if(!fs.lstatSync(dir).isDirectory()) throw Error('.trae 必须是普通目录');
  try {
    fs.writeFileSync(path.join(dir,'mcp.json'), JSON.stringify(config,null,2)+'\n',{flag:'wx'});
    return true;
  } catch(e) {
    if(e.code === 'EEXIST') return false;
    throw e;
  }
}
module.exports = {settings, createConfig};
