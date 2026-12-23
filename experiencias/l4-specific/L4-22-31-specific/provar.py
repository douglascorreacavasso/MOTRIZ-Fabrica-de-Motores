from pathlib import Path
import sys,json,hashlib,time,ast,math,re,unicodedata
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
def save(i,c,scope):
 r={'id':f'L4-{i}','checks':c,'pass_fixture':all(c.values()),'scope':scope};(ROOT/f'receipt-l4-{i}-specific.json').write_text(json.dumps(r,indent=2));print(json.dumps(r))
def do22():
    p=BASE/'L2-12-medidor-audio'/'perfil'/'motores'/'medidor-de-audio'/'0.1.0'
    sys.path[:0]=[str(p),str(BASE/'deps-numpy-audit')]
    import numpy as np
    from motor import executar
    t=np.arange(16000)/16000;x=.4*np.sin(2*np.pi*240*t);r=executar({'origem':'sintetica','signal':x.tolist()})
    checks={'rms':abs(r['rms']-.4/2**.5)<1e-5,'duration':r['duracao_s']==1,'no_real_audio':bool(executar({'origem':'real','signal':x.tolist()}).get('erro'))}
    save('22',checks,'actual ORFEU pure signal measurement only, AEDO partial and stem separation blocked, no understanding of speech or human data')
    sys.path.remove(str(p));sys.modules.pop('motor',None)
def do26():
    p=BASE/'L1-13-argos-candidato';sys.path.insert(0,str(p))
    from argos.world import World,Demo
    from argos.engine import replay
    world=World((('S..','.#.','..G'),));a=replay(world,Demo(world,'bounds'),37,[[-1,0,0]]);b=replay(world,Demo(world,'none'),37,[[-1,0,0]])
    v=json.loads((BASE/'L2-19-vigia'/'receipt-l2-19.json').read_text())
    save('26',{'virtual_fault_detected':'out_of_bounds' in a[0]['codes'],'virtual_baseline_safe':not b[0]['codes'],'metrics_review_only':v['slow']['alert_for_review'] and not v['clean']['fully_approved']},'actual ARGOS virtual toy grid replay with deliberate boundary error, VIGIA previous synthetic latency, no external testing, no auto repair')
def do27():
    ns={'math':math,'re':re,'unicodedata':unicodedata}
    for path,names in [(BASE/'L3-07-aprendiz-parcial'/'timeline-source.py',{'instante_previa'}),(BASE/'L3-24-garimpo'/'baixador-source.py',{'nome_seguro','_RESERVADOS'})]:
        for n in ast.parse(path.read_text(encoding='utf-8-sig')).body:
            if isinstance(n,ast.FunctionDef) and n.name in names:exec(compile(ast.Module(body=[n],type_ignores=[]),'selected_meta','exec'),ns)
            elif isinstance(n,ast.Assign) and any(isinstance(k,ast.Name) and k.id in names for k in n.targets):exec(compile(ast.Module(body=[n],type_ignores=[]),'selected_meta','exec'),ns)
    a=ns['nome_seguro']('AUX');t=ns['instante_previa'](2.,2.)
    save('27',{'filename_reserved':a=='_AUX','time_clamp':t==1.75},'pure filename/preview time arithmetic from GARIMPO/GRAVA TELA, no acquisition, no recording or file creation using generated name, ARIADNE source verification absent')
def do30():
    p=BASE/'L2-22-tour-guiado'/'perfil'/'motores'/'tour-guiado'/'0.1.0';sys.path.insert(0,str(p))
    from motor import executar
    steps=['demo','observe','review'];a=executar({'steps':steps,'pos':0,'action':'next'});b=executar({'steps':steps,'pos':a['pos'],'action':'back'})
    save('30',{'forward_back':a['pos']==1 and b['pos']==0,'no_action':not a['executed_action'] and not b['executed_action'],'unchanged_steps':steps==['demo','observe','review']},'actual Tour candidate static state transitions, MINERVA synthetic advice prior partial, no recording or UI automation')
def do31():
    sys.path.insert(0,str(BASE/'L1-19-cerberus-fixture'))
    from cerberus.core import strict_json
    reject=[]
    for b in (b'{"x":1,"x":2}',b'{"x":NaN}'):
        try:strict_json(b)
        except ValueError:reject.append(True)
        else:reject.append(False)
    r=strict_json(b'{"fixture":true}')
    save('31',{'strict_valid':r=={'fixture':True},'duplicate_and_nan_reject':all(reject)},'actual CERBERUS strict JSON validation of tiny artificial object only, AGIDE previous advisory, no real private data/security modification')
if __name__=='__main__':
 for f in (do22,do26,do27,do30,do31):f()
