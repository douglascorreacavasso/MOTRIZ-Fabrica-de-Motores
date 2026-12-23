from pathlib import Path
import sys,json,time,hashlib
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent;PROFILE=ROOT/'perfil';P=PROFILE/'motores'/'metron'/'0.1.1'
sys.path[:0]=[str(P),str(BASE/'deps-numpy-audit'),str(BASE/'fonte-motriz-050')]
from motor import executar
from metron_base import executar as old
from motriz import contrato as C
from motriz.servico import Fabrica
def main():
    paths={'audio':BASE/'L2-12-medidor-audio'/'receipt-l2-12.json','video':BASE/'L2-13-medidor-video'/'receipt-l2-13.json','imagem':BASE/'L2-14-medidor-imagem'/'receipt-l2-14.json','3d':BASE/'L2-15-medidor-3d'/'receipt-regression-union.json'}
    rows=[]
    for k,f in paths.items():
        data=json.loads(f.read_text(encoding='utf8'))
        mode='native_escopo_limitado' if k in ('audio','video') else 'direto_parcial'
        checks=data.get('checks',{})
        rows.append({'filho':k,'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'estado':mode,'medidas':{'checks_count':len(checks),'checks_passed':sum(bool(x) for x in checks.values())}})
    entry={'tipo':'multimodal_recibos','dado':rows};res=executar(entry)
    prev=[{'tipo':'numeros','dado':[1,2,3,4,5]},{'tipo':'texto','dado':'one two one'},{'tipo':'numeros','dado':[1]},{'tipo':'grafo','dado':{'nodes':[],'edges':[]}}]
    cmp=[executar(x)==old(x) for x in prev]
    checks={'legacy_identical':all(cmp),'all_four_counted':len(res['filhos'])==4,'partial_children_visible':res['limitados']==['imagem','3d'] and res['estado']=='parcial','no_false_approval':res['homologado'] is False,'missing_child':executar({'tipo':'multimodal_recibos','dado':rows[:3]})['faltantes']==['3d'],'duplicate_reject':bool(executar({'tipo':'multimodal_recibos','dado':[rows[0],rows[0]]}).get('erro')),'bad_digest_reject':bool(executar({'tipo':'multimodal_recibos','dado':[dict(rows[0],sha256='bad')]}).get('erro')),'all_native_claim_not_approved':executar({'tipo':'multimodal_recibos','dado':[dict(q,estado='native_escopo_limitado') for q in rows]})['homologado'] is False}
    (PROFILE/'dados').mkdir(exist_ok=True);(PROFILE/'dados'/'motores_conhecidos.json').write_text('[]');(PROFILE/'dados'/'config.json').write_text(json.dumps({'raizes_publicas':[]}))
    f=Fabrica(str(PROFILE),str(BASE/'corpus-leitura-n0'));assert f.raizes_publicas()==[]
    con=C.ler(str(P));assert not C.validar(con);f.registrar('metron',con,'0.1.1',str(P),estado='candidata')
    job=f.provar('metron','0.1.1')['trabalho']
    while f.trabalhos[job]['estado']=='rodando':time.sleep(.3)
    pf=f.trabalhos[job].get('resultado') or {};active=f.b.q('select versao_ativa from motores where slug=?',('metron',))[0]['versao_ativa'];f.b.con.close()
    rec={'checks':checks,'direct':all(checks.values()),'comparison_legacy':cmp,'native':pf,'active':active,'child_composition':res,'base_hashes':{n:hashlib.sha256((P/n).read_bytes()).hexdigest() for n in ('metron_base.py','p_num.py','p_grafo.py')},'scope':'existing METRON receipt composition adapter; four previous actual fixture receipts independently hashed locally, not runtime reexecution of media, cannot verify caller digest; two children partial; no promotion'}
    (ROOT/'receipt-l3-01.json').write_text(json.dumps(rec,indent=2,default=str),encoding='utf8');print(json.dumps(rec,default=str))
if __name__=='__main__':main()
