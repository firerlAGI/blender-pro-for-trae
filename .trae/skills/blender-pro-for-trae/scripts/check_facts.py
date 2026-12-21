"""Compare sourced expectations with independently collected observations, offline."""
import argparse
import json
import math
from pathlib import Path


def number(value):
    return type(value) in (float, int) and math.isfinite(value)


def present(value):
    return isinstance(value, str) and bool(value.strip())


def compare(profile, observed):
    subject = profile.get('subject')
    if not present(subject) or observed.get('subject') != subject:
        raise ValueError('Subject mismatch or missing subject')
    checks = profile['checks']
    values = observed['measurements']
    if not isinstance(values, dict) or not checks:
        raise ValueError('Expected a measurements object and nonempty checks')
    results = {}
    for spec in checks:
        key = spec['id']
        if not present(key) or key in results:
            raise ValueError(f'Invalid or duplicate check ID: {key}')
        expected = spec.get('expected')
        unit = spec.get('unit')
        source = profile.get('sources', {}).get(spec.get('source'))
        entry = values.get(key, {})
        if not isinstance(entry, dict):
            raise ValueError(f'Invalid measurement: {key}')
        actual = entry.get('value')
        evidence = entry.get('evidence')
        row = dict(label=spec['label'], expected=expected, unit=unit, actual=actual,
                   actual_unit=entry.get('unit'),
                   evidence=evidence, source=source, status='未核')
        results[key] = row
        if spec.get('conflict'):
            row['reason'] = spec['conflict']
            continue
        if not present(source):
            row['reason'] = '缺少来源'
            continue
        if actual is None or not present(evidence):
            row['reason'] = '缺少实测值或证据'
            continue
        if isinstance(expected, bool):
            if not isinstance(actual, bool):
                row['reason'] = '需要明确的布尔值'
                continue
            ok = actual == expected
        elif number(expected):
            tol = spec.get('tolerance')
            if not number(tol) or tol < 0 or not present(unit):
                raise ValueError(f'Invalid tolerance or unit: {key}')
            if not number(actual) or unit != entry.get('unit'):
                row['reason'] = '数值或单位不可比'
                continue
            row.update(delta=actual-expected, tolerance=tol)
            ok = abs(row['delta']) <= tol
        else:
            raise ValueError(f'Unsupported expectation: {key}')
        row['status'] = '符合' if ok else '偏差'
    unknown = set(values)-set(results)
    if unknown:
        raise ValueError(f'Unknown measurement IDs: {sorted(unknown)}')
    return dict(subject=subject, scope=profile.get('scope'), checked=profile.get('checked'),
                sha256=observed.get('sha256'), checks=results,
                counts={s:sum(r['status']==s for r in results.values()) for s in ('符合','偏差','未核')})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profile', type=Path)
    parser.add_argument('observations', type=Path)
    args = parser.parse_args()
    report = compare(json.loads(args.profile.read_text(encoding='utf-8')),
                     json.loads(args.observations.read_text(encoding='utf-8')))
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
