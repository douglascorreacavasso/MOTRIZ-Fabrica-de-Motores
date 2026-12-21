"""V30: bounded version-space synthesis, explicit counterexamples, trace discovery.
All operations are pure and allowlisted; no user code or external actions executed.
"""
from collections import Counter
from itertools import product
from mrc import OPS_TEXTO, aplicar
from fabrica import digest

OPS = {**OPS_TEXTO, 'aparar':str.strip, 'sem_espacos':lambda s: ''.join(s.split()),
       'ordenar':lambda s: ''.join(sorted(s)), 'trocar_caixa':str.swapcase,
       'colapsar_espacos':lambda s: ' '.join(s.split()), 'casefold':str.casefold}

def pares(rows, nome):
    if not isinstance(rows,list) or len(rows)>256: raise ValueError(nome+' deve ter até 256 pares')
    out={}
    for row in rows:
        if not isinstance(row,list) or len(row)!=2 or any(not isinstance(s,str) or len(s)>512 for s in row): raise ValueError('Par inválido em '+nome)
        x,y=row
        if x in out and out[x]!=y: raise ValueError('Evidência contraditória em '+nome)
        out[x]=y
    return out

def envelope(tipo,d):
    return {'tipo':tipo,'versao':'30.0','evidencia_sha256':digest(d),'politica':'somente_simulacao','estado_publicacao':'candidato'}

def sintetizar_refinado(d):
    if not isinstance(d,dict): raise ValueError('Objeto esperado')
    tr=pares(d.get('treino',[]),'treino'); ce=pares(d.get('contraexemplos',[]),'contraexemplos'); ho=pares(d.get('validacao',[]),'validacao')
    if any(x in tr and tr[x]!=y for x,y in ce.items()): raise ValueError('Contraexemplo contradiz evidência anterior; revise a entrada')
    tr.update(ce)
    if not tr or not ho or tr.keys() & ho.keys(): raise ValueError('Treino e validação não vazios e disjuntos são obrigatórios')
    nomes=d.get('operacoes',list(OPS)); prof=d.get('max_passos',2); limite=d.get('max_candidatos',5000)
    if not isinstance(nomes,list) or not nomes or len(nomes)>len(OPS) or any(not isinstance(n,str) or n not in OPS for n in nomes) or len(set(nomes))!=len(nomes): raise ValueError('Operações inválidas')
    if type(prof)!=int or not 0<=prof<=4 or type(limite)!=int or not 1<=limite<=5000: raise ValueError('Orçamento inválido')
    sondas=d.get('sondas',[' AbC  12 ','ßé','aB','', 'x x'])
    if not isinstance(sondas,list) or len(sondas)>16 or any(not isinstance(s,str) or len(s)>512 for s in sondas): raise ValueError('Sondas inválidas')
    # Only training determines admissibility and ranking; holdout never selects a candidate.
    candidatos=[]; n=0; truncado=False; trabalho=0
    for k in range(prof+1):
        for seq in product(nomes,repeat=k):
            if n>=limite or trabalho>=2_000_000: truncado=True; break
            n+=1; valido=True
            for x,y in tr.items():
                z=aplicar(seq,x,OPS); trabalho+=len(x)+len(z)+1
                if z!=y: valido=False; break
            if valido: candidatos.append(seq)
        if truncado: break
    r=envelope('receita_refinada',d); r.update(candidatos_examinados=n,limite_atingido=truncado,treino_distinto=len(tr),validacao_distinta=len(ho),contraexemplos=len(ce),candidatos_consistentes=len(candidatos))
    if not candidatos: return {**r,'estado':'sem_candidato_no_orcamento' if truncado else 'sem_candidato','passos':[]}
    melhor=candidatos[0]; falhas=[[x,y] for x,y in ho.items() if aplicar(melhor,x,OPS)!=y]
    # Disagreement is observable only on supplied probes, not proof of equivalence.
    divergencias=[]
    for x in dict.fromkeys(sondas):
        if x in tr or x in ho: continue
        ys={aplicar(seq,x,OPS) for seq in candidatos}
        if len(ys)>1: divergencias.append({'entrada':x,'saidas_possiveis':sorted(ys)[:8],'total_saidas':len(ys)})
    r.update(passos=list(melhor),acerto_validacao=(len(ho)-len(falhas))/len(ho),falhas_validacao=falhas,alternativas=[list(s) for s in candidatos[:16]],sondas_divergentes=divergencias,estado='requer_refinamento' if falhas else ('ambiguo' if divergencias else ('busca_incompleta' if truncado else 'validado_amostra')),aviso='Validação empírica; não é prova formal. Contraexemplos devem ser confirmados e nova validação deve ser independente.')
    return r

def descobrir(d):
    if not isinstance(d,dict): raise ValueError('Objeto esperado')
    traces=d.get('demonstracoes'); origem=d.get('origem','eventos')
    if origem not in ('eventos','texto','imagem_extraida','audio_extraido','video_extraido','grafo_extraido','multimodal_extraido'): raise ValueError('Origem inválida')
    if not isinstance(traces,list) or not 1<=len(traces)<=256: raise ValueError('Forneça de 1 a 256 demonstrações')
    edges=Counter(); starts=Counter(); ends=Counter(); fragments=Counter(); variants=Counter(); nodes=[{'transicoes':{},'terminais':0}]; ids=set(); total=0
    for row in traces:
        if not isinstance(row,dict): raise ValueError('Demonstração inválida')
        ident=row.get('id'); seq=row.get('passos')
        if not isinstance(ident,str) or not 1<=len(ident)<=256 or ident in ids: raise ValueError('ID de demonstração ausente ou repetido')
        if not isinstance(seq,list) or not 1<=len(seq)<=128 or any(not isinstance(s,str) or not 1<=len(s)<=128 for s in seq): raise ValueError('Passos inválidos')
        total+=len(seq)
        if total>8192: raise ValueError('Orçamento de eventos excedido')
        ids.add(ident); variants[tuple(seq)]+=1; starts[seq[0]]+=1; ends[seq[-1]]+=1; edges.update(zip(seq,seq[1:])); fragments.update({tuple(seq[j:j+k]) for k in (2,3,4) for j in range(len(seq)-k+1)})
        node=0
        for action in seq:
            nxt=nodes[node]['transicoes']
            if action not in nxt: nxt[action]=len(nodes); nodes.append({'transicoes':{},'terminais':0})
            node=nxt[action]
        nodes[node]['terminais']+=1
    r=envelope('receita_demonstrada',d); r.update(origem=origem,estado='modelo_observado',casos=len(traces),eventos=total,variantes=[{'passos':list(s),'frequencia':n} for s,n in sorted(variants.items())],grafo_sequencial=[{'de':a,'para':b,'frequencia':n} for (a,b),n in sorted(edges.items())],inicios=dict(starts),finais=dict(ends),automato=nodes,sub_receitas=[{'passos':list(s),'suporte_casos':n} for s,n in sorted(fragments.items(),key=lambda p:(-p[1],-len(p[0]),p[0])) if n>=2][:64],aviso='Aceita somente sequências observadas; grafo de frequência não prova causalidade, condição ou paralelismo. Origem indica eventos já extraídos, não análise de mídia bruta.')
    return r

def aceita(modelo, passos):
    nodes=modelo['automato']; at=0
    for p in passos:
        nxt=nodes[at]['transicoes'].get(p)
        if nxt is None: return False
        at=nxt
    return nodes[at]['terminais']>0
