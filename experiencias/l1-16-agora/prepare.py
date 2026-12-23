"""Generate one independent toy order-size counterexample, no real markets."""
from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path.insert(0,str(BASE/'L1-01-genesis-candidato'))
from adapter import native
r=native('carrasco',{'regra':'q <= 4','entradas':{'q':'inteiro'},'faixas':{'q':{'min':1,'max':8}}},{'tentativas':50,'semente':33})
assert r['quebrou'] and r['menor_caso']['q']>4
(ROOT/'case.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf8')

