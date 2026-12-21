"""Receitas declarativas derivadas de casos revisados. Nunca copia nem executa SQL."""
import datetime,json,uuid
import estrategias

GOOD={'indício','sem indício','recebido'}
FAMILIES={'referencia','contraprova','cruzamento','temporal','cardinalidade','empate','ausencia','fonte','manual','outro'}

def ensure(db):
    db.execute('CREATE TABLE IF NOT EXISTS receitas_investigativas (cliente TEXT, ambiente TEXT, id TEXT, rev INTEGER, caso TEXT, caso_rev INTEGER, estado TEXT, dados TEXT, PRIMARY KEY(cliente,ambiente,id,rev))')

def source(db,c,a,ident):
    return db.execute('SELECT rev,observado,dados FROM casos WHERE cliente=? AND ambiente=? AND id=? ORDER BY rev DESC LIMIT 1',(c,a,ident)).fetchone()

def derive(db,c,a,ident,rev):
    row=source(db,c,a,ident)
    if not row or row[0]!=rev:raise ValueError('Caso de origem inexistente ou revisão desatualizada.')
    _,day,raw=row; d=json.loads(raw); review=d.get('autocritica',{})
    if d.get('estado')!='validado' or not str(d.get('conclusao','')).strip() or review.get('revisada') is not True or review.get('blocked') is not False:
        raise ValueError('Origem precisa estar gravada, validada e revisada pela autocrítica.')
    tests=d.get('plano',{}).get('testes',[]); evid=d.get('evidencias',[]); names=sorted(estrategias.fontes(d)); mode=d.get('modo')
    if not names or len(names)>200 or not isinstance(mode,str) or not mode or not 1<=len(tests)<=64:raise ValueError('Plano sem fontes/modalidade ou fora do limite de 64 testes.')
    by={t['id']:t for t in tests}; ev={e['id']:e for e in evid}
    if len(by)!=len(tests) or len(ev)!=len(evid) or set(ev)!=set(by) or any(e.get('status') not in GOOD for e in ev.values()):raise ValueError('Evidências completas, únicas e sem erro são necessárias.')
    deps={i:set(t.get('depends') or [])|({t['parent']} if t.get('parent') else set()) for i,t in by.items()}
    if any(not v<=set(by) for v in deps.values()):raise ValueError('Dependência ausente.')
    order=[]; remaining=set(by)
    while remaining:
        ready=sorted((i for i in remaining if deps[i]<=set(order)),key=lambda i:(str(ev[i].get('recebido','')),i))
        if not ready:raise ValueError('Dependência circular.')
        i=ready[0];order.append(i);remaining.remove(i)
    steps=[{'n':n+1,'familia':estrategias.grupo(by[i]),'depende':[order.index(j)+1 for j in sorted(deps[i],key=order.index)],'resultado_historico':ev[i]['status']} for n,i in enumerate(order)]
    errors=set()
    for (old,) in db.execute('SELECT dados FROM casos WHERE cliente=? AND ambiente=? AND id=? AND rev<=? ORDER BY rev DESC LIMIT 20',(c,a,ident,rev)):
        previous=json.loads(old)
        if previous.get('modo')==mode and estrategias.fontes(previous)==set(names):errors.update(estrategias.grupo(t) for t,e in estrategias.pares(previous) if e.get('status')=='erro')
    return {'modo':mode,'fontes':names,'observado':day,'passos':steps,'familias_com_erro':sorted(errors),'criterios':['Mesmo cliente, ambiente, modalidade e conjunto de fontes físicas.','Recriar os testes a partir do SQL atual; confirmar chave, filtros, parâmetros e fotografia.','Recolher evidências novas, verificar dependências e executar contraprovas aplicáveis.','Revisar alternativas e validar a conclusão atual; coincidência não prova causalidade.']}

def latest(db,c,a,ident=None):
    sql='SELECT id,rev,caso,caso_rev,estado,dados FROM receitas_investigativas r WHERE cliente=? AND ambiente=? AND rev=(SELECT MAX(x.rev) FROM receitas_investigativas x WHERE x.cliente=r.cliente AND x.ambiente=r.ambiente AND x.id=r.id)'
    return list(db.execute(sql+(' AND id=?' if ident else '')+' ORDER BY id',(c,a,ident) if ident else (c,a)))

def view(db,c,a,row):
    ident,rev,case,case_rev,state,raw=row; d=json.loads(raw); s=source(db,c,a,case)
    if state!='retirada' and (not s or s[0]!=case_rev):state='desatualizada'
    return dict(d,id=ident,rev=rev,caso=case,caso_rev=case_rev,estado=state)

def operate(db,c,a,p):
    op=p['action']; ident=p.get('recipe_id'); case=p.get('id')
    if op=='recipe_list':return {'receitas':[view(db,c,a,r) for r in latest(db,c,a)]}
    if op=='recipe_preview':return {'receita':derive(db,c,a,case,p.get('rev'))}
    db.execute('BEGIN IMMEDIATE')
    if op=='recipe_propose':
        recipe=derive(db,c,a,case,p.get('rev'))
        for row in latest(db,c,a):
            if row[2:4]==(case,p.get('rev')):raise ValueError('Já existe uma receita para esta revisão de origem.')
        ident=str(uuid.uuid4());rev=1;case_rev=p['rev'];state='proposta';raw=json.dumps(recipe,ensure_ascii=False)
    elif op in ('recipe_approve','recipe_retire'):
        rows=latest(db,c,a,ident) if ident else []
        if len(rows)!=1 or rows[0][1]!=p.get('recipe_rev'):raise ValueError('Receita inexistente ou revisão desatualizada.')
        _,prev,case,case_rev,old,raw=rows[0];rev=prev+1
        if op=='recipe_approve':
            if p.get('confirm')!='APROVAR RECEITA INVESTIGATIVA' or old!='proposta':raise ValueError('Aprovação explícita de uma proposta necessária.')
            if derive(db,c,a,case,case_rev)!=json.loads(raw):raise ValueError('Origem mudou; gere nova proposta.')
            state='aprovada'
        else:
            if p.get('confirm')!='RETIRAR RECEITA' or old=='retirada':raise ValueError('Confirme a retirada de uma receita ativa ou proposta.')
            state='retirada'
    else:raise ValueError('Operação de receita desconhecida.')
    db.execute('INSERT INTO receitas_investigativas VALUES (?,?,?,?,?,?,?,?)',(c,a,ident,rev,case,case_rev,state,raw))
    return {'receita':view(db,c,a,(ident,rev,case,case_rev,state,raw))}

def matching(db,c,a,p):
    names=p.get('fontes',[]); day=p.get('observado'); mode=p.get('modo')
    datetime.date.fromisoformat(day)
    names=sorted({n.strip().casefold() for n in names if n.strip()})
    return [v for row in latest(db,c,a) if (v:=view(db,c,a,row))['estado']=='aprovada' and v['caso']!=p.get('id') and v['observado']<=day and v['modo']==mode and v['fontes']==names][:20]
