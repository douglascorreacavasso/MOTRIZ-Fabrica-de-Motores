from pathlib import Path
import sys,json,hashlib,sqlite3
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;PROFILE=ROOT/'perfil';P=PROFILE/'motores'/'rastreio-de-objeto'/'0.1.0'
# Explicit dependency read-only path, previously verified RECORD; not native guard.
sys.path[:0]=[str(P),str(BASE/'deps-numpy-audit'),str(BASE/'fonte-motriz-050')]
sys.path.append(str(Path.home()/'AppData'/'Roaming'/'Python'/'Python314'/'site-packages'))
from motor import executar
from motriz import contrato as C
from motriz.servico import Fabrica
def main():
    f0=[{'timestamp':0,'caixas':[[0,0,8,8],[40,20,8,8]]},{'timestamp':.2,'caixas':[[42,20,8,8],[2,0,8,8]]},{'timestamp':.4,'caixas':[[4,0,8,8]]},{'timestamp':.6,'caixas':[]},{'timestamp':.8,'caixas':[[8,0,8,8]]},{'timestamp':2.,'caixas':[[10,0,8,8]]}]
    r=executar({'quadros':f0},{'max_gap':1,'gate_px':12});q=r['quadros'];ids=[[x['track_id'] for x in t['observacoes']] for t in q]
    checks={'stable_after_order_shuffle':ids[0]==[1,2] and ids[1]==[2,1],
      'occluded_no_ghost':ids[2]==[1] and ids[3]==[],
      'short_gap_reassociation':ids[4]==[1],
      'long_gap_new_id':ids[5][0] not in (1,2),
      'no_metric_claim':all(x['center_xyz_m'] is None and x['speed_m_s'] is None for t in q for x in t['observacoes']),
      'timestamps_rejected':bool(executar({'quadros':[f0[0],f0[0]]}).get('erro')),
      'bad_box_rejected':bool(executar({'quadros':[{'timestamp':0,'caixas':[[0,0,-1,5]]}]}).get('erro'))}
    (PROFILE/'dados').mkdir(exist_ok=True);(PROFILE/'dados'/'motores_conhecidos.json').write_text('[]',encoding='utf8');(PROFILE/'dados'/'config.json').write_text(json.dumps({'raizes_publicas':[]}),encoding='utf8')
    f=Fabrica(str(PROFILE),str(BASE/'corpus-leitura-n0'));assert f.raizes_publicas()==[]
    con=C.ler(str(P));assert not C.validar(con);f.registrar('rastreio-de-objeto',con,'0.1.0',str(P),estado='candidata')
    n=C.rodar(str(P),[{'entrada':con['exemplos'][0]['entrada'],'parametros':C.parametros_padrao(con)}])
    rr=(n.get('resultados') or [{}])[0];native_ok=bool(rr.get('ok') and rr.get('saida',{}).get('scope')=='associacao_geometrica_nao_identidade')
    status=f.b.q('select versao_ativa from motores where slug=?',('rastreio-de-objeto',))[0]['versao_ativa'];f.b.con.close()
    rec={'scope':'OTA real spatial association direct; synthetic supplied boxes, no camera/person image or semantic identity','checks':checks,'ids':ids,'gate_direct':all(checks.values()),'native_single_ok':native_ok,'candidate_active':status,'source_hashes':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in P.glob('*.py')}}
    (ROOT/'receipt-l2-03.json').write_text(json.dumps(rec,indent=2),encoding='utf8')
    if not native_ok:(ROOT/'native-private.json').write_text(json.dumps(n,indent=2),encoding='utf8')
    print(json.dumps(rec))
if __name__=='__main__':main()

