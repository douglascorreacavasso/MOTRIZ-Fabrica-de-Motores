"""Independent property verification of a reviewed, immutable VOTRA component.

This suite runs in the CI process, not the CERBERUS sandbox. It never imports
an arbitrary target or falls back from a blocked sandbox campaign.
"""
import hashlib
import runpy
from pathlib import Path

import pytest

hypothesis = pytest.importorskip('hypothesis')
from hypothesis import given, settings, strategies as st
from cerberus.votra_campaign import expected


def test_votra_frameclock_properties():
    source = Path(__file__).resolve().parents[1] / 'examples/ecosystem/votra_timebase.py'
    raw = source.read_bytes()
    assert hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest() == 'b8e7ddd3dcdc2978c4989e6af384026fcbe264db'
    FrameClock = runpy.run_path(str(source))['FrameClock']
    count = 0
    strategy = st.fixed_dictionaries({'file_source': st.booleans(), 'fps': st.integers(-1, 120),
        'samples': st.lists(st.tuples(st.integers(-1, 1000), st.integers(-1, 1000)), min_size=1, max_size=8)})

    @settings(max_examples=100, deadline=None, derandomize=True, database=None)
    @given(strategy)
    def verify(case):
        nonlocal count
        c = FrameClock(file_source=case['file_source'], fps=case['fps'])
        try:
            observed = {'samples': [list(c.sample(index, arrival)) for index, arrival in case['samples']]}
        except ValueError:
            observed = {'error': 'ValueError'}
        assert observed == expected(case)
        count += 1

    verify()
    assert count >= 100
    print(f'VOTRA Hypothesis verified {count} actual cases (direct, reviewed component).')
