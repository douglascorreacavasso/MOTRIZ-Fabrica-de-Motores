"""Execute com pytest + Hypothesis instalados; não necessário para o núcleo."""
import pytest,json
hypothesis=pytest.importorskip('hypothesis')
from hypothesis import given,strategies as st
from cerberus.core import strict_json
@given(st.dictionaries(st.text(),st.integers(),max_size=30))
def test_json_roundtrip(data):
    assert strict_json(json.dumps(data))==data
