from pathlib import Path
import sys,json,importlib.util
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path.insert(0,str(BASE/'deps-numpy-audit'))
import numpy as np
s=importlib.util.spec_from_file_location('formula',ROOT/'formula-source.py');F=importlib.util.module_from_spec(s);s.loader.exec_module(F)
X=np.arange(12,dtype=float).reshape(-1,1);old=X.copy();out=F.evaluate('2*x+1',['x'],X);score=F.metrics(out,2*X[:,0]+1)
try:F.evaluate('x.real',['x'],X)
except ValueError:invalid=True
else:invalid=False
r={'id':'L4-17','checks':{'pure_formula':score['acerto']==1,'invalid_expression':invalid,'input_preserved':bool(np.array_equal(X,old))},'scope':'actual Fabrica de Formulas generic arithmetic and validation only, not circuit simulation, VOLTA physical integration blocked, no hardware/fabrication'}
r['pass_fixture']=all(r['checks'].values());(ROOT/'receipt-l4-17-specific.json').write_text(json.dumps(r,indent=2));print(json.dumps(r))
