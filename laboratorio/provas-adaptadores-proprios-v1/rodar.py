"""Provas em cópia; dependências pré-acessadas, sem download nem base real."""
import argparse, hashlib, heapq, json, os, shutil, subprocess, sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
SRC=json.loads((HERE/'fontes.json').read_text(encoding='utf-8'))
FIX=json.loads((HERE/'fixtures.json').read_text(encoding='utf-8'))

def h(data):return hashlib.sha256(data).hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf-8')
def pretty(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n'

def oracle_cost(case):
    """Busca exaustiva por relaxamentos no grafo finito, sem usar a fila do candidato."""
    u=case['fatos']; goal=case['objetivo']
    if case['max_expansoes']==0:return None
    states=[frozenset(x for j,x in enumerate(u) if mask>>j&1) for mask in range(1<<len(u))]
    initial=frozenset(x for x in u if case['atual'][x]);cost={initial:0}
    actions=[a for a in case['acoes'] if a['nome'] not in case.get('bloqueadas',[])]
    for _ in states:
        changes=False
        for s in states:
            if s not in cost:continue
            for a in actions:
                if not set(a.get('requer',[]))<=s or set(a.get('impede',[]))&s:continue
                t=(s-set(a.get('remove',[])))|set(a.get('acrescenta',[]))
                n=cost[s]+a.get('custo',1)
                if n<cost.get(t,10**20):cost[t]=n;changes=True
        if not changes:break
    return min((n for s,n in cost.items() if all((k in s)==v for k,v in goal.items())),default=None)

def copy_pin(spec,orig,out,role):
    if role!='motriz':
        sha=subprocess.check_output(['git','-C',str(orig),'rev-parse','HEAD'],text=True).strip()
        if sha!=spec['commit']:raise ValueError('Esta cópia não está na revisão esperada: '+role)
    for f,expected in spec['sha256'].items():
        p=orig/f
        if p.is_symlink() or not p.is_file():raise ValueError('Arquivo ausente ou não pode ser seguido: '+f)
        if orig not in p.resolve().parents:raise ValueError('Arquivo fora da cópia declarada')
        d=p.read_bytes()
        if h(d)!=expected:raise ValueError('Hash divergente: '+role+'/'+f)
        q=out/f;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(d)

def main(args):
    root=args.saida.resolve()
    root.mkdir(exist_ok=False)
    copy_pin(SRC['motriz'],args.motriz.resolve(),root/'_motriz','motriz')
    sys.path.insert(0,str(root/'_motriz'))
    from motriz import contrato as c, provas
    inventory={}
    staged={}
    for label,b in FIX.items():
        p=root/label/'0.1.0';p.mkdir(parents=True)
        staged[label]=p
        copy_pin(SRC[label],getattr(args,label).resolve(),p/'upstream',label)
        (p/'motor.py').write_bytes((HERE/'motor.py').read_bytes())
        (p/'tipo.txt').write_text(label,encoding='utf-8')
        if label=='origami':(p/'origami.cjs').write_bytes((HERE/'origami.cjs').read_bytes())
        examples=[{'entrada':{b['field']:case},'esperado':{'resultado':expected}} for _,case,expected in b['valid']]
        contract={'nome':'Piloto '+label,'versao':'0.1.0','categoria':'prova-adaptador','origem':'adaptacao-candidata',
            'descricao':'Valida apenas a entrada sintética do adaptador; não homologa o produto.',
            'upstream':SRC[label],'entrypoint':b['method'],'entradas':[{'nome':b['field'],'tipo':'objeto'}],
            'saidas':[{'nome':'resultado','tipo':'objeto'},{'nome':'erro','tipo':'texto','obrigatorio':False}],
            'limites':{'ms_por_chamada':500,'memoria_mb':128,'rede':False},'exemplos':examples}
        (p/'motor.json').write_text(pretty(contract),encoding='utf-8')
        if c.validar(contract):raise AssertionError('Contrato inválido: '+label)
        sig={n:h((p/n).read_bytes()) for n in ('motor.py','tipo.txt','motor.json')}
        if label=='origami':sig['origami.cjs']=h((p/'origami.cjs').read_bytes())
        evidence={'schema':'motriz.prova-adaptador/1','adaptador':'lab/'+label+'/0.1.0',
                  'vinculo_catalogo_legado':'nao_verificado','escopo':b['method'],
                  'fonte_commit':SRC[label]['commit'],'fonte_arquivos':SRC[label]['sha256'],
                  'implementacao':sig,'executor_motriz':SRC['motriz']['commit'],'casos':[]}
        named=[(n,{b['field']:x},expected) for n,x,expected in b['valid']]+[(n,{b['field']:x},None) for n,x in b['invalid']]
        lot=[{'entrada':x,'parametros':{}} for _,x,_ in named]
        a=c.rodar(str(p),lot)
        z=c.rodar(str(p),list(reversed(lot)))
        if 'erro_carga' in a or 'erro_carga' in z:raise RuntimeError('Falha de carga: '+repr(a)+repr(z))
        if len(a['resultados'])!=len(named) or len(z['resultados'])!=len(named):raise AssertionError('Lote incompleto')
        diagnostics=[]
        for (case,inp,want),r,s in zip(named,a['resultados'],reversed(z['resultados'])):
            if not r['ok'] or not s['ok']:
                evidence['casos'].append({'id':case,'estado':'falha_execucao'})
                diagnostics.append({'id':case,'erro_executor':r.get('erro') or s.get('erro')})
                continue
            out=r['saida']
            same=canon(out)==canon(s['saida'])
            match=out=={'resultado':want} if want is not None else out.get('classe')=='entrada_rejeitada' and bool(out.get('erro'))
            if want is not None and label=='receitas':
                match=match and out['resultado']['custo']==oracle_cost(inp[b['field']])
            evidence['casos'].append({'id':case,'entrada_sha256':h(canon(inp)),
                 'estado':'divergencia' if not match or not same else ('valido_equivalente' if want is not None else 'rejeitado_com_explicacao'),
                 'replay_ordem_inversa_identico':same,'saida':out})
        ev=provas.rodar_provas(str(p))
        evidence['banco_motriz']={'aprovado':ev['aprovado'],'provas':[{'prova':v['prova'],'volume':v['volume'],'ok':v['ok']} for v in ev['provas']]}
        evidence['banco_adicional_ok']=all(x['estado'] in ('valido_equivalente','rejeitado_com_explicacao') for x in evidence['casos'])
        evidence['evidencia_sha256']=h(canon(evidence))
        inventory[label]=evidence
        (root/(label+'-contrato.json')).write_text(pretty(contract),encoding='utf-8')
        (root/(label+'-banco-motriz.json')).write_text(pretty({'resultados':ev,'diagnosticos':diagnostics}),encoding='utf-8')
        print(label,'Banco MOTRIZ',ev['aprovado'],'e casos primários',evidence['banco_adicional_ok'],flush=True)
    pack={'schema':'motriz.piloto-provas/1','vinculo_catalogo_legado':'não verificado; IDs inéditos de bancada',
          'python':sys.version.split()[0],'node':subprocess.check_output(['node','--version'],text=True).strip(),
          'adaptadores':inventory,'promovidos':0}
    (root/'recibo-sem-tempo.json').write_text(pretty(pack),encoding='utf-8')
    return 0 if all(row['banco_adicional_ok'] and row['banco_motriz']['aprovado'] for row in inventory.values()) else 1

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    for key in ('motriz','argos','origami','receitas','saida'):ap.add_argument('--'+key,type=Path,required=True)
    raise SystemExit(main(ap.parse_args()))

