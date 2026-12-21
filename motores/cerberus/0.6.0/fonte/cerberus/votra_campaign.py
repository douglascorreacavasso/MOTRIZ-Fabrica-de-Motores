"""Property campaign against the public VOTRA FrameClock source, not a mock."""
import argparse
import json
import random
import tempfile
from pathlib import Path
from .execution import RegressionStore

TARGET = 'VOTRA/FrameClock'
ADAPTER = '''
if __name__ == '__main__':
    import sys, json
    case = json.load(sys.stdin)
    c = FrameClock(file_source=case['file_source'], fps=case['fps'])
    try:
        samples = [c.sample(index, arrival) for index, arrival in case['samples']]
        print(json.dumps({'samples': samples}))
    except ValueError:
        print(json.dumps({'error': 'ValueError'}))
'''


def expected(case):
    fps = case['fps']
    values = []
    for index, arrival in case['samples']:
        if index < 0:
            return {'error': 'ValueError'}
        if case['file_source']:
            t, source = (index / fps, 'video_nominal_fps') if fps > 0 else (float(index), 'frame_index_unscaled')
        else:
            t, source = float(arrival), 'capture_return_monotonic'
        if values and t <= values[-1][0]:
            return {'error': 'ValueError'}
        values.append([t, source])
    return {'samples': values}


def fixed_cases(count=24, seed=42):
    rng = random.Random(seed)
    for _ in range(count):
        yield {'file_source': rng.choice([True, False]), 'fps': rng.choice([0, -1, 24, 30, 60]),
               'samples': [[rng.randint(-1, 10), rng.randint(0, 20)] for _ in range(rng.randint(1, 5))]}


def run(source, db, *, count=24, seed=42, use_hypothesis=True):
    if not 1 <= count <= 1000:
        raise ValueError('Invalid case budget')
    store = RegressionStore(db)
    report = {'target': TARGET, 'engine': 'Hypothesis' if use_hypothesis else 'random.Random (not Hypothesis)', 'regressions': [], 'cases': []}
    with tempfile.TemporaryDirectory() as tmp:
        script = Path(tmp) / 'target.py'
        script.write_text(Path(source).read_text(encoding='utf-8') + '\n' + ADAPTER, encoding='utf-8')
        report['regressions'] = store.replay(TARGET, script)
        def check(case):
            result = store.check(TARGET, script, case, expected(case))
            report['cases'].append({'input': case, 'expected': expected(case), 'result': result})
            return result
        if use_hypothesis:
            try:
                from hypothesis import given, settings, seed as hyp_seed, strategies as st, HealthCheck
            except ImportError as e:
                report['status'] = 'BLOCKED'; report['reason'] = str(e)
                return report
            strategy = st.fixed_dictionaries({'file_source': st.booleans(), 'fps': st.integers(-1, 120),
                    'samples': st.lists(st.lists(st.integers(-1, 50), min_size=2, max_size=2), min_size=1, max_size=6)})
            @hyp_seed(seed)
            @settings(max_examples=count, deadline=None, database=None, suppress_health_check=[HealthCheck.too_slow])
            @given(strategy)
            def property_test(case):
                result = check(case)
                if result['status'] == 'BLOCKED':
                    raise RuntimeError('Sandbox unavailable')
                assert result['status'] == 'PASS'
            try:
                property_test()
            except AssertionError as e:
                report['reason'] = str(e) or 'Property falsified'
            except RuntimeError as e:
                report['reason'] = str(e)
        else:
            for case in fixed_cases(count, seed):
                check(case)
    statuses = [x['status'] for x in report['regressions']] + [x['result']['status'] for x in report['cases']]
    report['status'] = 'FAIL' if 'FAIL' in statuses else 'BLOCKED' if not statuses or 'BLOCKED' in statuses else 'PASS'
    return report


def main():
    p = argparse.ArgumentParser(); p.add_argument('source'); p.add_argument('--db', required=True)
    p.add_argument('--count', type=int, default=24); p.add_argument('--seed', type=int, default=42)
    p.add_argument('--fixed', action='store_true', help='Explicit deterministic fallback, not Hypothesis')
    a = p.parse_args(); r = run(a.source, a.db, count=a.count, seed=a.seed, use_hypothesis=not a.fixed)
    print(json.dumps(r, ensure_ascii=False, indent=2)); return {'PASS': 0, 'BLOCKED': 2, 'FAIL': 3}[r['status']]


if __name__ == '__main__':
    raise SystemExit(main())
