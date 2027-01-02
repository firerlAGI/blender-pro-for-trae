'use strict';

const {createHash} = require('node:crypto');
const repo = 'firerlAGI/blender-pro-for-trae';
const feed = 'https://api.github.com/repos/'+repo+'/releases?per_page=100';
const hosts = new Set(['api.github.com','github.com','release-assets.githubusercontent.com',
  'objects.githubusercontent.com','github-releases.githubusercontent.com']);
const sha = bytes=>createHash('sha256').update(bytes).digest('hex');
const valid = version=>typeof version==='string' && /^(0|[1-9]\d{0,7})(\.(0|[1-9]\d{0,7})){2}$/.test(version);

function compare(a,b) {
  if (!valid(a)||!valid(b)) throw Error('无法识别的版本号');
  const parts=b.split('.');
  return a.split('.').map((x,i)=>Number(x)-Number(parts[i])).find(Boolean)||0;
}

// Only exact, versioned assets from this repository. A skills-only tag never offers a VSIX.
function select(releases,channel,installed,active) {
  if (!Array.isArray(releases)) throw Error('无法读取 GitHub 版本列表');
  const result={};
  for (const r of releases) {
    if (r?.draft!==false || typeof r.prerelease!=='boolean' ||
        (r.prerelease && channel!=='preview') || !Array.isArray(r.assets)) continue;
    const m=/^(skills-)?v(.+)$/.exec(r.tag_name);
    if (!m || !valid(m[2])) continue;
    const version=m[2];
    for (const type of ['skills','vsix']) {
      if (type==='vsix'&&m[1]) continue;
      const name=type==='skills'?'blender-pro-skills-api1-'+version+'.json.gz':
        'blender-pro-for-trae-'+version+'.vsix';
      const asset=r.assets.find(a=>a.name===name && a.state==='uploaded');
      if (!asset || compare(version,result[type]?.version || (type==='skills'?active:installed))<=0) continue;
      const url='https://github.com/'+repo+'/releases/download/'+r.tag_name+'/'+name;
      result[type]={name,version,url,size:asset.size,digest:asset.digest,preview:r.prerelease};
    }
  }
  return result;
}

async function request(url,limit,fetcher=fetch) {
  const signal=AbortSignal.timeout(45000);
  for(let i=0;i<4;i++) {
    const u=new URL(url);
    if (u.protocol!=='https:' || !hosts.has(u.hostname) || u.username || u.password || u.port)
      throw Error('已阻止非 GitHub 下载地址');
    const response=await fetcher(u,{signal,redirect:'manual',headers:{'User-Agent':'Blender-Pro-for-TRAE'}});
    if ([301,302,303,307,308].includes(response.status) && response.headers.get('location')) {
      await response.body?.cancel();
      url=new URL(response.headers.get('location'),u);
      continue;
    }
    if (!response.ok || !response.body || Number(response.headers.get('content-length'))>limit) {
      await response.body?.cancel();
      throw Error('GitHub 请求失败或文件超限，HTTP '+response.status);
    }
    const chunks=[];
    let size=0;
    for await(const chunk of response.body) {
      size+=chunk.length;
      if (size>limit) throw Error('GitHub 下载超出大小限制');
      chunks.push(chunk);
    }
    return Buffer.concat(chunks);
  }
  throw Error('GitHub 下载重定向过多');
}

async function download(asset,fetcher) {
  if (!Number.isSafeInteger(asset.size) || asset.size<1 || asset.size>32*1024**2 ||
      !/^sha256:[0-9a-f]{64}$/.test(asset.digest)) throw Error('安装包缺少有效的大小或 SHA-256 校验值');
  const data=await request(asset.url,asset.size,fetcher);
  if (data.length!==asset.size || 'sha256:'+sha(data)!==asset.digest)
    throw Error('下载文件不完整或 SHA-256 校验失败，未安装');
  return data;
}

async function list() {
  return JSON.parse((await request(feed,4*1024**2)).toString('utf8'));
}
module.exports={list,select,download,compare,valid,sha};
