"""Populate a source cache with explicitly pinned CC0 files."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

lock = json.loads(Path(__file__).with_name('sources.json').read_text())
root = Path(sys.argv[1]).resolve()
root.mkdir(parents=True, exist_ok=True)
repo = root/'kenney'
if not repo.exists():
    subprocess.run(['git','init',str(repo)],check=True)
    subprocess.run(['git','-C',str(repo),'fetch','--depth=1',lock['repository'],lock['commit']],check=True)
    subprocess.run(['git','-C',str(repo),'checkout','--detach',lock['commit']],check=True)
if subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD']).decode().strip()!=lock['commit']:
    raise SystemExit('Use a new cache directory. Existing checkout has another revision.')
for key, item in lock['surfaces'].items():
    dest = root/(key+('.zip' if key[0].isupper() else '.hdr'))
    src = dest if dest.exists() else dest.with_suffix('.part')
    if src!=dest:
        subprocess.run(['curl','-fsSL','--proto','=https','--retry','3','--max-time','120',
                        '--output',str(src),item['url']],check=True)
    if hashlib.sha256(src.read_bytes()).hexdigest()!=item['sha256']:
        raise SystemExit('Source hash mismatch: '+key)
    if src!=dest:
        src.rename(dest)
print('Verified',len(lock['surfaces']),'source files and',lock['commit'])
