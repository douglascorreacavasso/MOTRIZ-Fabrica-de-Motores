"""Adaptador conservador, sem mudanças em arquivos de origem ou ações externas."""
import json, math, subprocess, sys
from pathlib import Path

ROOT=Path(__file__).resolve().parent
KIND=(ROOT/'tipo.txt').read_text(encoding='utf-8').strip()
FIELD={'argos':'campanha','receitas':'cenario','origami':'cena'}[KIND]
UP=ROOT/'upstream'
if KIND=='receitas':
    sys.path.insert(0,str(UP/'src'))
    from receitas_v32 import replanejar
elif KIND=='argos':
    sys.path.insert(0,str(UP))
    from argos.world import World, Demo
    from argos.adaptive import investigate

def reject(reason,stage='adaptador'):
    return {'erro':reason,'classe':'entrada_rejeitada','camada':stage}

def executar(entrada,parametros=None):
    if not isinstance(entrada,dict) or set(entrada)!={FIELD} or not isinstance(entrada[FIELD],dict):
        return reject('objeto '+FIELD+' obrigatório')
    x=entrada[FIELD]
    if len(json.dumps(x,allow_nan=False))>24000:return reject('entrada maior que 24 KB')
    if KIND=='receitas':
        if not isinstance(x.get('fatos'),list) or len(x['fatos'])>12:return reject('até 12 fatos explícitos')
        if not isinstance(x.get('acoes'),list) or len(x['acoes'])>30:return reject('até 30 ações declaradas')
        if 'prior_navegacao' in x:return reject('este piloto usa somente o planejador nativo')
        if type(x.get('max_expansoes')) is not int or x['max_expansoes']>128:return reject('orçamento inteiro explícito entre 0 e 128')
        try: r=replanejar(x)
        except ValueError as e: return reject(str(e),'upstream')
        return {'resultado':{'estado':r['estado'],'passos':r.get('passos'),'custo':r.get('custo')}}
    if KIND=='argos':
        if set(x)!={'linhas','defeito','semente','orcamento'}:return reject('campos da campanha inválidos')
        g=x['linhas'];seed=x['semente'];budget=x['orcamento']
        if type(budget) is not int or not 0<=budget<=110 or type(seed) is not int:
            return reject('semente e orçamento inteiro de 0 a 110 exigidos')
        if x['defeito'] not in ['none','collision','score']:return reject('variante sintética não suportada')
        if not isinstance(g,list) or not 1<=len(g)<=12 or any(not isinstance(r,str) or len(r)>12 for r in g):
            return reject('grade textual até 12x12')
        try: w=World((tuple(g),))
        except ValueError as e: return reject(str(e),'upstream')
        r=investigate(w,lambda:Demo(w,x['defeito']),seed=seed,budget=budget)
        return {'resultado':{
           'estado':r['status'],'primeiro':r['first_fault_step'],
           'replay':sorted({f['code'] for f in r['findings'] if f.get('reproduced') is True})}}
    if set(x)!={'angulo','pecas'}:return reject('campos da cena inválidos')
    th=x['angulo']; ps=x['pecas']
    if type(th) not in (int,float) or not math.isfinite(th) or not 0<=th<=180:
        return reject('ângulo numérico de 0 a 180 exigido')
    if not isinstance(ps,list) or not 1<=len(ps)<=8:return reject('cena exige 1 a 8 V simples')
    for p in ps:
        if not isinstance(p,dict) or set(p)!={'id','nome','pai','y0','a','phi','dir','forma','cor'}:
            return reject('campos da peça inválidos')
        if type(p['id']) is not int or not isinstance(p['nome'],str) or not 1<=len(p['nome'])<=60:
            return reject('id inteiro e nome curto exigidos')
        if p['pai'] is not None and type(p['pai']) is not int:return reject('pai inválido')
        if type(p['dir']) is not int or p['dir'] not in (-1,1):return reject('direção inválida')
        if type(p['cor']) is not int or not 0<=p['cor']<=0xffffff:return reject('cor inválida')
        if any(type(p[k]) not in (int,float) or not math.isfinite(p[k]) for k in ('y0','a','phi')):
            return reject('parâmetros geométricos inválidos')
        if abs(p['y0'])>1000:return reject('posição fora dos limites da bancada')
        f=p['forma']
        if not isinstance(f,list) or not 3<=len(f)<=30 or any(not isinstance(v,list) or len(v)!=2 or any(type(z) not in (int,float) or not math.isfinite(z) or abs(z)>1000 for z in v) for v in f):
            return reject('contorno não suportado')
    r=subprocess.run(['node',str(ROOT/'origami.cjs')],input=json.dumps(x,allow_nan=False),
                     text=True,capture_output=True,check=True,timeout=3,encoding='utf-8')
    return json.loads(r.stdout)

