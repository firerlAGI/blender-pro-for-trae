"""Small Chinese retrieval diagnostic, independent of TRAE. No tools are invoked."""
import json
from pathlib import Path
import re
import sqlite3

root = Path(__file__).resolve().parents[2]
lib = root/'.trae/skills/blender-pro-for-trae/references/library'
trials = root/'benchmarks/radio-03'
cases = [
    ((trials/'prompt.txt').read_text().splitlines()[0], ['A/prop-artist','I/blender-modeling-workflow']),
    ('格栅悬空，表盘和机身没接上，查一下', ['I/blender-asset-validation']),
    ('用参考图还原这个物体的三维结构', ['R/reference-to-3d']),
    ('给铜壶做旧，保留金属磨损和粗糙度变化', ['E/blender-pbr-materials']),
    ('人物走动的时候脚底打滑，看看哪里错了', ['I/blender-animation-workflow']),
    ('给室内空间布光并渲染，气氛温暖', ['I/blender-rendering-workflow']),
]
# Handwritten extensions to test the value of intent hints on the same examples.
tags = {
    'A/prop-artist':'家用电器 桌面器物 提手 旋钮 扬声器',
    'I/blender-modeling-workflow':'灰模 大形 机身比例 功能区',
    'I/blender-asset-validation':'悬空 接触 装配 间隙 共面 没接上',
    'I/blender-animation-workflow':'走动 脚底 打滑 步态',
}


def split_words(text):
    words = []
    for word in re.findall(r'[一-鿿]+|[a-zA-Z0-9]+',text):
        if word.isascii():
            words.append(word.lower())
        else:
            words.extend(word[i:i+2] for i in range(len(word)-1))
    return sorted(set(words))


def test_index(topics, hints):
    db = sqlite3.connect(':memory:')
    db.execute('create virtual table pages using fts5(id UNINDEXED, tokens)')
    for t in topics:
        words = split_words(t['title']+' '+hints.get(t['id'],''))
        db.execute('insert into pages values (?,?)',(t['id'],' '.join(words)))
    results = []
    for query,target in cases:
        expression = ' OR '.join('"'+t+'"' for t in split_words(query))
        ids = [r[0] for r in db.execute('select id from pages where pages match ? order by rank,id limit 3',(expression,))]
        results.append(dict(query=query,target=target,top3=ids,hit=set(target).issubset(ids)))
    db.close()
    return results


def check_budget():
    for trial in json.loads((trials/'events.json').read_text()):
        if not trial.get('modeling_steps'):
            continue
        calls = trial['modeling_steps']
        first = next((n for n,s in enumerate(calls,1) if s['save']),None)
        yield dict(trial=trial['trial'],executions=len(calls),first_save_code=first,
                   fourth_without_save=len(calls)>=4 and not any(s['save'] for s in calls[:4]))


if __name__ == '__main__':
    topics = json.loads((lib/'topics.json').read_text())
    print(json.dumps(dict(size=len(topics),titles=test_index(topics,{}),
                          with_hints=test_index(topics,tags),budget=list(check_budget())),
                     ensure_ascii=False,indent=2))
