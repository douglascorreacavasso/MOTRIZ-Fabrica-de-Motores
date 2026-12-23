from pathlib import Path
import sys,json,time,hashlib
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;PROFILE=ROOT/'perfil';P=PROFILE/'motores'/'tour-guiado'/'0.1.0'
sys.path[:0]=[str(P),str(BASE/'fonte-motriz-050')]
from motor import executar
from motriz import contrato as C
from motriz.servico import Fabrica
def main():
    steps=['inicio','meio','fim']
    get=lambda pos,action:executar({'steps':steps,'pos':pos,'action':action})
    checks={'next':get(0,'next')['pos']==1,'back':get(1,'back')['pos']==0,'reset':get(2,'reset')['pos']==0,'last_bound':get(2,'next')['boundary'],'first_bound':get(0,'back')['boundary'],'invalid':bool(get(-1,'next').get('erro')),'unknown':bool(get(0,'delete').get('erro')),'no_side_effect':get(1,'show')['executed_action'] is False}
    (PROFILE/'dados').mkdir(exist_ok=True);(PROFILE/'dados'/'motores_conhecidos.json').write_text('[]');(PROFILE/'dados'/'config.json').write_text(json.dumps({'raizes_publicas':[]}))
    f=Fabrica(str(PROFILE),str(BASE/'corpus-leitura-n0'));assert f.raizes_publicas()==[]
    con=C.ler(str(P));assert not C.validar(con);f.registrar('tour-guiado',con,'0.1.0',str(P),estado='candidata')
    job=f.provar('tour-guiado','0.1.0')['trabalho']
    while f.trabalhos[job]['estado']=='rodando':time.sleep(.3)
    pf=f.trabalhos[job].get('resultado') or {};active=f.b.q('select versao_ativa from motores where slug=?',('tour-guiado',))[0]['versao_ativa'];f.b.con.close()
    rec={'checks':checks,'direct':all(checks.values()),'native':pf,'active':active,'scope':'own static transition engine, no UI/system control, no promotion'}
    (ROOT/'receipt-l2-22.json').write_text(json.dumps(rec,indent=2,default=str),encoding='utf8');print(json.dumps(rec,default=str))
if __name__=='__main__':main()
