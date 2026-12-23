"""CERBERUS own-source offline validation of artificial metric samples only.
No scanning, external systems, credentials, payloads or network."""
from pathlib import Path
import sys,json,hashlib
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path[:0]=[str(ROOT),str(BASE/'L1-01-genesis-candidato')]
from adapter import native
from cerberus.core import gate,strict_json
from cerberus.validators import metrics
def case(name,rows):
    p=ROOT/(name+'.json');p.write_text(json.dumps({'samples':rows}),encoding='utf8')
    r,d=metrics([str(p),100,5])
    return {'case':name,'status':gate(r),'rows':r,'details':d}
def main():
    healthy=case('synthetic-good',[{'ok':True,'latency_ms':x} for x in range(1,21)])
    slow=case('synthetic-late',[{'ok':True,'latency_ms':200} for x in range(20)])
    error=case('synthetic-error',[{'ok':i>2,'latency_ms':20} for i in range(20)])
    c=native('carrasco',{'regra':'lat >= 0','entradas':{'lat':'inteiro'},'faixas':{'lat':{'min':-4,'max':0}}},{'tentativas':30,'semente':17})
    invalid=False
    try:case('synthetic-invalid',[{'ok':True,'latency_ms':c['menor_caso']['lat']}])
    except ValueError:invalid=True
    json_bad=[]
    for s in (b'{"x":1,"x":2}',b'{"x":NaN}'):
        try:strict_json(s)
        except ValueError:json_bad.append(True)
        else:json_bad.append(False)
    gate_ok=healthy['status']=='INCONCLUSIVO' and slow['status']=='REPROVADO' and error['status']=='REPROVADO' and invalid and all(json_bad)
    rec={'scope':'CERBERUS real offline metric validation only, entirely synthetic files; CARRASCO native invalid numeric input, no external testing','cases':[healthy,slow,error],'native_counterexample':c,'negative_rejected':invalid,'strict_json_rejections':json_bad,'gate':gate_ok,'source_hashes_lf':{f.name:hashlib.sha256(f.read_bytes().replace(b'\r\n',b'\n')).hexdigest() for f in (ROOT/'cerberus').glob('*.py')}}
    (ROOT/'receipt-l1-19.json').write_text(json.dumps(rec,ensure_ascii=False,indent=2),encoding='utf8')
    print('GATE',gate_ok,[x['status'] for x in rec['cases']],invalid,json_bad)
if __name__=='__main__':main()

