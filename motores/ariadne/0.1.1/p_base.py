"""Peças de mnemosmotor-de-ap-core: digest."""
from __future__ import annotations

import json, hashlib

def dump(x): return json.dumps(x, sort_keys=True, ensure_ascii=False, allow_nan=False)

def digest(x): return hashlib.sha256(dump(x).encode()).hexdigest()
