from pathlib import Path
import sys,json,time,hashlib,ast,types
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;PROFILE=ROOT/'perfil';P=PROFILE/'motores'/'metis'/'0.1.1'
sys.path[:0]=[str(P),str(BASE/'fonte-motriz-050')]
from motor import executar
from metis_base import executar as old
from motriz import contrato as C
from motriz.servico import Fabrica
BIM=BASE/'L2-18-supervisor'/'bim-source.py'
ns={}
for n in ast.parse(BIM.read_text(encoding='utf-8-sig')).body:
    if isinstance(n,ast.FunctionDef) and n.name=='_resumo_por_codigo':exec(compile(ast.Module(body=[n],type_ignores=[]),'selected_bim','exec'),ns)
def main():
    t=C.ler(str(P))['exemplos'][0]['entrada'];before=old(t)
    no=executar(dict(t,review_gate={'required':['bim','atlas'],'verified':['bim'],'max_actions':32}))
    bounded=executar(dict(t,review_gate={'required':['bim'],'verified':['bim'],'max_actions':1}))
    # Structurally admitted fixture does not authorize outside actions.
    yes=executar(dict(t,review_gate={'required':['bim'],'verified':['bim'],'max_actions':32}))
    summary=ns['_resumo_por_codigo']([{'ferramenta':'simulacao','ok':bool(yes.get('cumpriu'))},{'ferramenta':'atlas','ok':False}])
    checks={'legacy_same':executar(t)==before,'missing_atlas_blocks':no['faltantes']==['atlas'] and not no['simulado'],'entry_budget_blocks':not bounded['simulado'],'simulated_legacy_same':all(yes.get(k)==v for k,v in before.items()),'visible_failure':'atlas (falhou)' in summary,'never_approved':not yes['homologado']}
    (PROFILE/'dados').mkdir(exist_ok=True);(PROFILE/'dados'/'motores_conhecidos.json').write_text('[]');(PROFILE/'dados'/'config.json').write_text(json.dumps({'raizes_publicas':[]}))
    f=Fabrica(str(PROFILE),str(BASE/'corpus-leitura-n0'));assert f.raizes_publicas()==[]
    con=C.ler(str(P));assert not C.validar(con);f.registrar('metis',con,'0.1.1',str(P),estado='candidata')
    job=f.provar('metis','0.1.1')['trabalho']
    while f.trabalhos[job]['estado']=='rodando':time.sleep(.3)
    pf=f.trabalhos[job].get('resultado') or {};active=f.b.q('select versao_ativa from motores where slug=?',('metis',))[0]['versao_ativa'];f.b.con.close()
    rec={'checks':checks,'direct':all(checks.values()),'native':pf,'active':active,'baseline':before,'blocked_child':no,'entry_budget':bounded,'simulated':yes,'bim_summary':summary,'scope':'existing pure symbolic MÊTIS planner and BIM pure summary, optional declared review gate, ATLAS source unavailable, no actual action or hardware; budget only input count not CPU; no promotion'}
    (ROOT/'receipt-l3-05.json').write_text(json.dumps(rec,indent=2),encoding='utf8');print(json.dumps(rec))
if __name__=='__main__':main()
