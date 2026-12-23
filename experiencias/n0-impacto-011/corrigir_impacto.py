"""Create candidate IMPACTO 0.1.1 from author N0 verified parent, isolated E only.
Preserve exact 0.1.0 and no production activation."""
from pathlib import Path
import sys,hashlib,json,difflib,math,time
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
sys.path[:0]=[str(BASE/'fonte-motriz-050'),str(BASE/'deps-numpy-audit')]
from motriz import contrato as C
from motriz.servico import Fabrica
SRC=BASE/'perfil-motriz-n0'/'motores'/'impacto'/'0.1.0'
PROFILE=ROOT/'perfil-impacto-011'
DST=PROFILE/'motores'/'impacto'/'0.1.1'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def prepare():
    assert not PROFILE.exists()
    old=(SRC/'motor.py').read_text(encoding='utf8')
    head='''    h = dt / sub; mem = {}; out = []; bat = []; k2 = 0; pares = [(i, j) for i in range(len(C)) for j in range(i + 1, len(C)) if C[i].im + C[j].im > 0]; vm = 2 * h * np.linalg.norm(g)
    for k in range(int(round(T / dt)) + 1):
        if gravar is None or k % gravar == 0: out.append((k * dt, [(c.p.copy(), c.a) for c in C]))
        if medir: medir(k * dt, C, mem, h)
        for _ in range(sub):'''
    patch='''    h = dt / sub; mem = {}; out = []; bat = []; k2 = 0; pares = [(i, j) for i in range(len(C)) for j in range(i + 1, len(C)) if C[i].im + C[j].im > 0]
    # Integrate only intervals inside [0,T]. Include remainder and an exact final frame.
    ratio = T / dt
    full = int(round(ratio)) if abs(ratio - round(ratio)) < 1e-10 else int(math.floor(ratio))
    intervals = [dt] * full
    rest = T - full * dt
    if rest > max(1e-12, dt * 1e-10): intervals.append(rest)
    elapsed = 0.
    for k in range(len(intervals) + 1):
        stamp = T if k == len(intervals) else elapsed
        if gravar is None or k % gravar == 0 or k == len(intervals): out.append((stamp, [(c.p.copy(), c.a) for c in C]))
        if medir: medir(stamp, C, mem, h)
        if k == len(intervals): break
        next_h = intervals[k] / sub
        # Prior impulse estimates are proportional to the duration of the next substep.
        if abs(next_h - h) > 1e-14:
            mem = {key: [v[0] * next_h / h, v[1] * next_h / h] for key, v in mem.items()}
        h = next_h; vm = 2 * h * np.linalg.norm(g)
        for sub_index in range(sub):'''
    assert old.count(head)==1
    new=old.replace(head,patch).replace('bat.append((k * dt, A.nome, B.nome, -vr / kn, p.copy()))','bat.append((stamp + sub_index * h, A.nome, B.nome, -vr / kn, p.copy()))')
    anchor='''              mem = {c[15]: [c[10], c[11]] for c in K}'''
    # Match indentation exactly (four levels 12 spaces in real source).
    marker='            mem = {c[15]: [c[10], c[11]] for c in K}\n    return out, bat, mem, h'
    assert new.count(marker)==1
    new=new.replace(marker,'            mem = {c[15]: [c[10], c[11]] for c in K}\n        elapsed += intervals[k]\n    return out, bat, mem, h')
    # Ensure changed impact timestamp found.
    assert 'stamp + sub_index * h' in new and 'int(round(T / dt)) + 1' not in new
    DST.mkdir(parents=True)
    for f in SRC.glob('*.py'):
        if f.name!='motor.py':(DST/f.name).write_bytes(f.read_bytes())
    (DST/'motor.py').write_text(new,encoding='utf8',newline='\n')
    contract=json.loads((SRC/'motor.json').read_text(encoding='utf8'))
    contract['versao']='0.1.1';contract['nota_versao']='Corrige intervalo final e timestamp; preserva contratos 0.1.0; candidata isolada.'
    (DST/'motor.json').write_text(json.dumps(contract,ensure_ascii=False,indent=2),encoding='utf8')
    assert not C.validar(contract)
    diff=''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='motor.py 0.1.0',tofile='motor.py 0.1.1'))
    (ROOT/'impacto-011.patch').write_text(diff,encoding='utf8')
    return contract
def request(folder,bodies,T,dt,grav=None,quadros=100):
    c=C.ler(str(folder))
    p={**C.parametros_padrao(c),'passo_s':dt,'quadros':quadros,'voltas':12,'gravidade': grav or [0,-9.80665]}
    r=C.rodar(str(folder),[{'entrada':{'corpos':bodies,'segundos':T},'parametros':p}])['resultados'][0]
    if not r['ok'] or r['saida'].get('erro'):raise RuntimeError(str(r.get('saida',{}).get('erro','execution')))
    return r['saida']
def main():
    original={f.name:sha(f) for f in SRC.iterdir() if f.is_file()};contract=C.ler(str(DST)) if DST.exists() else prepare()
    seed=PROFILE/'dados'/'motores_conhecidos.json'; seed.parent.mkdir(parents=True,exist_ok=True); seed.write_text('[]',encoding='utf8')
    (PROFILE/'dados'/'config.json').write_text(json.dumps({'raizes_publicas':[]}),encoding='utf8')
    f=Fabrica(str(PROFILE),str(BASE/'corpus-leitura-n0'));assert f.raizes_publicas()==[]
    f.registrar('impacto',contract,'0.1.1',str(DST),estado='candidata')
    tests=[]
    for T,dt in ((.2,.02),(.203,.02),(.201,.01),(.01,.05),(.2,.005)):
        y=2.;body=[{'nome':'bloco','tamanho':[1,1],'lugar':[0,y]}]
        a=request(SRC,body,T,dt);b=request(DST,body,T,dt,quadros=3)
        frame=b['quadros'][-1];end=b['fim'][0]['lugar'][1];pred=y-.5*9.80665*T*T
        err=abs(end-pred);alignment=abs(end-frame['corpos'][0][1]);old_err=abs(a['fim'][0]['lugar'][1]-pred)
        # semi-implicit numerical integration bound: sum(h^2)/2 <= dt*T/(2*sub)
        bound=9.80665*T*min(dt,T)/8+1e-5
        ok=abs(frame['t']-round(T,4))<1e-8 and alignment<=.00006 and err<=bound and all(q['t']<=round(T,4) for q in b['quadros'])
        tests.append({'case':'freefall','T':T,'dt':dt,'error_baseline':old_err,'error_candidate':err,'bound':bound,'alignment':alignment,'last_frame':frame['t'],'pass':ok})
    r=request(DST,[{'nome':'decor','tamanho':[1,1],'lugar':[0,1],'velocidade':[.3,.2],'giro_graus_s':10}],.203,.02,[0,0],3)
    row=r['fim'][0];expected=[.3*.203,1+.2*.203]
    tests.append({'case':'zero_gravity_constant_translation_rotation','position':row['lugar'],'expected':expected,'angle':row['graus'],'pass':max(abs(a-b) for a,b in zip(row['lugar'],expected))<=1e-5 and abs(row['graus']-2.03)<.0011})
    body=[{'nome':'chao','tamanho':[20,1],'lugar':[0,-.5],'fixo':True},{'nome':'bloco','tamanho':[1,1],'lugar':[0,.6]}]
    for T,dt in ((1.,.01),(1.003,.02)):
        a=request(SRC,body,T,dt);b=request(DST,body,T,dt,quadros=100);q=b['fim'][1]
        tests.append({'case':'floor_contact','T':T,'dt':dt,'baseline':a['fim'][1],'candidate':q,'min_center':min(x['corpos'][1][1] for x in b['quadros']),'pass':abs(q['lugar'][1]-.5)<.03 and b['tudo_parado'] and b['fim'][0]['lugar']==[0.,-.5] and min(x['corpos'][1][1] for x in b['quadros'])>=.47})
    try:request(DST,[{'nome':'bad','tamanho':[0,0],'lugar':[0,0]}],.2,.01)
    except RuntimeError:bad=True
    else:bad=False
    tests.append({'case':'invalid_shape','pass':bad})
    job=f.provar('impacto','0.1.1')
    jid=job['trabalho']
    while f.trabalhos[jid]['estado']=='rodando':time.sleep(.3)
    j=f.trabalhos[jid];r=j.get('resultado') or {}
    proof={'state':j['estado'],'approved':r.get('aprovado',False),'checks':r.get('provas',[]),'error':j.get('erro') or r.get('nao_rodou')}
    assert original=={q.name:sha(q) for q in SRC.iterdir() if q.is_file()}
    active=f.b.q('select count(*) as n from motores where versao_ativa is not null')[0]['n']
    gate=all(x['pass'] for x in tests) and proof['approved'] and active==0
    rec={'version':'0.1.1','tests':tests,'native_proof':proof,'active':active,'parent_hashes':original,'candidate_hashes':{q.name:sha(q) for q in DST.iterdir() if q.is_file()},'original_unchanged':True,'gate':gate}
    (ROOT/'receipt-impacto-011.json').write_text(json.dumps(rec,ensure_ascii=False,indent=2),encoding='utf8')
    f.b.con.close();print('GATE',gate,'tests',sum(x['pass'] for x in tests),len(tests),'native',len(proof['checks']),proof['approved'],'active',active)
    for x in tests:print(x['case'],x['pass'],x.get('error_baseline'),x.get('error_candidate'))
if __name__=='__main__':main()

