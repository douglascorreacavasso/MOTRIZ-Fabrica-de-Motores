"""PERSUAS reconstruction offline aggregate statistical QA only.
Counts are synthetic automated unit-test batches, not people or persuasion.
"""
from pathlib import Path
import sys,json,hashlib
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path[:0]=[str(ROOT),str(BASE/'L1-01-genesis-candidato')]
from adapter import native
from estatistica_v02 import avaliar_experimento,avaliar_deriva
def one(shift):
    values=[930+(i*7%13) for i in range(30)]
    if shift:values[15:]=[440+(i*11%13) for i in range(15)]
    periods=[{'periodo':f'batch{i}','n':1000,'ok':n} for i,n in enumerate(values)]
    base=avaliar_deriva({'origem':'sintetica','periodos':periods,'efeito_minimo':.02})
    other=native('vigilia',{'leituras':[[v/1000] for v in values]},{'semente':43})
    return {'shift_injected':shift,'baseline':base,'independent_n0':other,'candidate_alert':base['estado']=='mudanca_detectada' and other['mudou']}
def main():
    cases=[one(False),one(True)]
    # Software-build success counts only; check imbalance and missing randomization abstention.
    normal={'origem':'sintetica','estratos':[{'estrato':'test-suite','a_n':1000,'a_ok':700,'b_n':1000,'b_ok':850,'placebo_a_ok':500,'placebo_b_ok':500}],
            'randomizacao_declarada':True,'exigir_placebo':True}
    balanced=avaliar_experimento(normal)
    no_random=avaliar_experimento({**normal,'randomizacao_declarada':False})
    unequal=avaliar_experimento({**normal,'estratos':[{'estrato':'test-suite','a_n':500,'a_ok':350,'b_n':1500,'b_ok':1275,'placebo_a_ok':250,'placebo_b_ok':750}]})
    gate=not cases[0]['candidate_alert'] and cases[1]['candidate_alert'] and balanced['estado']=='diferenca_detectada' and no_random['estado']=='abster' and unequal['estado']=='abster'
    rec={'scope':'real PERSUAS reconstruction statistical module only, aggregate synthetic automated test batches; no audience, ads, user attributes or targeting. VIGILIA N0 independent advisory.',
         'cases':cases,'balanced_test_batches':balanced,'undeclared_randomization':no_random,'unequal_allocation':unequal,'gate':gate,
         'source_sha256_lf':hashlib.sha256((ROOT/'estatistica_v02.py').read_bytes().replace(b'\r\n',b'\n')).hexdigest()}
    (ROOT/'receipt-l1-15.json').write_text(json.dumps(rec,indent=2,ensure_ascii=False),encoding='utf8')
    print('GATE',gate,[(r['baseline']['estado'],r['independent_n0']['mudou'],r['candidate_alert']) for r in cases],balanced['estado'],no_random['estado'],unequal['estado'])
if __name__=='__main__':main()

