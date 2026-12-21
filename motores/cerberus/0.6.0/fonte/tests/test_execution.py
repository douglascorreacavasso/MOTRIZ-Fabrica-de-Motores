import json
import os
import sqlite3
import sys
from pathlib import Path

import pytest
from cerberus.execution import run_python, RegressionStore, MAX_INPUT
from cerberus.votra_campaign import run, expected


def fixture(tmp_path, code):
    p = tmp_path / 'target.py'; p.write_text(code, encoding='utf-8'); return p


@pytest.fixture(scope='module')
def native(tmp_path_factory):
    p = fixture(tmp_path_factory.mktemp('probe'), 'print("ok")')
    r = run_python(p, None)
    if r['status'] == 'BLOCKED':
        pytest.skip('Native namespaces unavailable: ' + r['stderr'][:200])
    assert r['status'] == 'PASS' and r['stdout'].strip() == 'ok'


def test_isolation_and_capture(tmp_path, native, monkeypatch):
    marker = tmp_path / 'host-marker'; marker.write_text('not visible')
    monkeypatch.setenv('CERBERUS_SECRET_TEST', 'secret')
    p = fixture(tmp_path, f'''import os,sys,json,socket
try:
    os.chroot('/')
    cap=False
except PermissionError:
    cap=True
try:
    open('/usr/lib/cerberus-test-marker', 'w')
    readonly=False
except OSError:
    readonly=True
print(json.dumps(dict(data=json.load(sys.stdin),cwd=os.getcwd(),host=os.path.exists({str(marker)!r}),secret=os.getenv('CERBERUS_SECRET_TEST'),net=socket.socket().connect_ex(('127.0.0.1', 80)),cap_dropped=cap,readonly=readonly)))
print('captured', file=sys.stderr)
''')
    r = run_python(p, {'x': 42}); d = json.loads(r['stdout'])
    assert r['isolated'] and r['exit_code'] == 0 and r['stderr'].strip() == 'captured'
    assert d == {'data': {'x': 42}, 'cwd': '/work', 'host': False, 'secret': None, 'net': d['net'], 'cap_dropped': True, 'readonly': True}
    assert d['net'] != 0 and marker.read_text() == 'not visible'


def test_exit_code(tmp_path, native):
    r = run_python(fixture(tmp_path, 'import sys\nprint("err",file=sys.stderr)\nsys.exit(7)'), None)
    assert r['status'] == 'FAIL' and r['exit_code'] == 7 and 'err' in r['stderr']


def test_timeout(tmp_path, native):
    r = run_python(fixture(tmp_path, 'import time\nprint("start",flush=True)\ntime.sleep(20)'), None, timeout=1)
    assert r['isolated'] and r['timed_out'] and r['status'] == 'FAIL' and r['duration_s'] < 5 and 'start' in r['stdout']


def test_memory(tmp_path, native):
    r = run_python(fixture(tmp_path, 'a=bytearray(256*1024*1024)'), None, memory_mb=64)
    assert r['isolated'] and r['status'] == 'FAIL' and 'MemoryError' in r['stderr']


def test_output_bound(tmp_path, native):
    r = run_python(fixture(tmp_path, 'import os\nwhile True: os.write(1,b"x"*65536)'), None)
    assert r['status'] == 'FAIL' and r['stdout_limit_reached'] and len(r['stdout']) <= 1024*1024


def test_budget(tmp_path):
    p = fixture(tmp_path, 'pass')
    for kwargs in [{'timeout': 0}, {'memory_mb': 1}]:
        with pytest.raises(ValueError): run_python(p, None, **kwargs)
    with pytest.raises(ValueError): run_python(p, 'x' * MAX_INPUT)


def test_no_fallback_when_unavailable(tmp_path, monkeypatch):
    monkeypatch.setattr('cerberus.execution.shutil.which', lambda name: None)
    r = run_python(fixture(tmp_path, 'raise RuntimeError("should not execute")'), None)
    assert r['status'] == 'BLOCKED' and r['exit_code'] is None and not r['isolated']


def test_persistent_failure_and_automatic_replay(tmp_path, native):
    p = fixture(tmp_path, 'print(0)'); db_path = tmp_path / 'cases.db'; db = RegressionStore(db_path)
    first = db.campaign('demo', p, [(2, 2)])['new_cases'][0]
    assert first['status'] == 'FAIL'
    p.write_text('import json,sys\nprint(json.dumps(json.load(sys.stdin)))')
    second = RegressionStore(db_path).campaign('demo', p, [(3, 3)])
    assert second['regressions'][0]['case_id'] == first['case_id'] and second['regressions'][0]['status'] == 'PASS'
    assert second['new_cases'][0]['status'] == 'PASS'
    with sqlite3.connect(db_path) as con:
        assert con.execute('SELECT COUNT(*) FROM regression_cases').fetchone()[0] == 1
        assert con.execute('SELECT COUNT(*) FROM regression_runs').fetchone()[0] == 2
        assert con.execute('SELECT first_sha FROM regression_cases').fetchone()[0] == first['script_sha256']
    assert RegressionStore(db_path).campaign('different', p, [])['regressions'] == []


def test_votra_public_component(tmp_path, native):
    source = Path(__file__).resolve().parents[1] / 'examples/ecosystem/votra_timebase.py'
    report = run(source, tmp_path/'votra.db', count=8, seed=7, use_hypothesis=False)
    assert report['engine'] == 'random.Random (not Hypothesis)' and report['status'] == 'PASS' and len(report['cases']) == 8


def test_votra_hypothesis(tmp_path, native):
    pytest.importorskip('hypothesis')
    source = Path(__file__).resolve().parents[1] / 'examples/ecosystem/votra_timebase.py'
    report = run(source, tmp_path/'votra.db', count=12, seed=7)
    assert report['status'] == 'PASS' and report['engine'] == 'Hypothesis' and len(report['cases']) >= 12


def test_replay_preserves_original_resource_budget(tmp_path, native):
    p = fixture(tmp_path, 'print(0)'); db = RegressionStore(tmp_path/'cases.db')
    first = db.check('demo', p, 2, 2, timeout=2, memory_mb=64)
    assert first['status'] == 'FAIL'
    p.write_text('print(2)')
    result = db.campaign('demo', p, [(3, 2)], timeout=4, memory_mb=128)
    assert result['regressions'][0]['case_id'] == first['case_id']
    assert result['regressions'][0]['timeout_s'] == 2 and result['regressions'][0]['memory_mb'] == 64
    assert result['new_cases'][0]['timeout_s'] == 4


def test_namespace_helper_rejects_direct_execution(tmp_path, monkeypatch):
    from cerberus.execution import _jail
    if sys.platform != 'linux': pytest.skip('Linux helper')
    monkeypatch.delenv('CERBERUS_PARENT_NS', raising=False)
    with pytest.raises(RuntimeError, match='Namespace isolation'):
        _jail(str(tmp_path), 1, 128, 2)


def test_oracle_votra_timing():
    assert expected({'file_source': True, 'fps': 25, 'samples': [[0,9],[25,1]]}) == {'samples': [[0.,'video_nominal_fps'],[1.,'video_nominal_fps']]}
    assert expected({'file_source': False, 'fps': 0, 'samples': [[0,1],[1,1]]}) == {'error':'ValueError'}
    assert expected({'file_source': True, 'fps': 0, 'samples': [[0,7],[2,3]]}) == {'samples': [[0.,'frame_index_unscaled'],[2.,'frame_index_unscaled']]}
