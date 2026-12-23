from pathlib import Path
import sys,json,hashlib,math
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;PROFILE=ROOT/'perfil';P=PROFILE/'motores'/'manequim-de-movimento'/'0.1.0'
sys.path[:0]=[str(P),str(BASE/'deps-numpy-audit'),str(BASE/'fonte-motriz-050')]
sys.path.append(str(Path.home()/'AppData'/'Roaming'/'Python'/'Python314'/'site-packages'))
from motor import executar
from motriz import contrato as C
from motriz.servico import Fabrica
def main():
    frames=[]
    for i in range(12):
        a=math.radians(15+3*i);q=[[28,28,4,4],[28+20*math.cos(a),28+20*math.sin(a),4,4]]
        frames.append({'t':i*.1,'caixas':q if i%2==0 else q[::-1]})
    r=executar({'quadros':frames});assert r['estado']=='candidate_clip'
    missing=frames[:3]+[{'t':.3,'caixas':[[28,28,4,4]]}];bad=frames[:3]+[frames[2]]
    checks={'occluded_abstention':executar({'quadros':missing})['estado']=='abster','duplicate_timestamp_rejected':bool(executar({'quadros':bad}).get('erro'))}
    (ROOT/'clip-fixture.json').write_text(json.dumps(r,indent=2),encoding='utf8')
    (PROFILE/'dados').mkdir(exist_ok=True);(PROFILE/'dados'/'motores_conhecidos.json').write_text('[]',encoding='utf8');(PROFILE/'dados'/'config.json').write_text(json.dumps({'raizes_publicas':[]}),encoding='utf8')
    f=Fabrica(str(PROFILE),str(BASE/'corpus-leitura-n0'));assert f.raizes_publicas()==[]
    con=C.ler(str(P));assert not C.validar(con);f.registrar('manequim-de-movimento',con,'0.1.0',str(P),estado='candidata')
    n=C.rodar(str(P),[{'entrada':con['exemplos'][0]['entrada'],'parametros':{}}]);q=(n.get('resultados') or [{}])[0];ok=bool(q.get('ok') and q.get('saida',{}).get('erro'))
    active=f.b.q('select versao_ativa from motores where slug=?',('manequim-de-movimento',))[0]['versao_ativa'];f.b.con.close()
    rec={'scope':'OTA real box association and ÂNIMA Rig L1-12 limited single-axis virtual linkage, no human pose/capture','checks':checks,'native_single_ok':ok,'active':active,'source_hashes':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in P.glob('*.py')}}
    (ROOT/'receipt-l2-08-python.json').write_text(json.dumps(rec,indent=2),encoding='utf8')
    if not ok:(ROOT/'native-private.json').write_text(json.dumps(n,indent=2),encoding='utf8')
    print(json.dumps(rec))
if __name__=='__main__':main()

