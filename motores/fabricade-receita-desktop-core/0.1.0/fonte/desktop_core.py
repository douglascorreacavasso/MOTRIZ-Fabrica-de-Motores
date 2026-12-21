"""Contratos da interface desktop; usa os 12 motores existentes, sem HTTP."""
import copy,json,os,sys
from pathlib import Path
from fabrica import sintetizar,planejar,Catalogo
from receitas_v30 import sintetizar_refinado,descobrir
from receitas_v31 import aprender_acoes,condicionais,conformidade,decompor
from receitas_v32 import parametricas,guardas_compostas,grafo_receita,replanejar
ROOT=Path(__file__).resolve().parent
MODOS=dict(zip('sintetizar planejar refinar descobrir acoes condicionais conformidade decompor parametricas guardas_compostas grafo replanejar'.split(),[sintetizar,planejar,sintetizar_refinado,descobrir,aprender_acoes,condicionais,conformidade,decompor,parametricas,guardas_compostas,grafo_receita,replanejar]))

def catalogo():
    antigo=Path.home()/'.local'/'share'/'FabricaDeReceitas'/'dados'
    if sys.platform=='darwin':
        base=antigo if (antigo/'catalogo.sqlite3').exists() else Path.home()/'Library'/'Application Support'/'FabricaDeReceitas'/'dados'
    elif sys.platform=='win32':
        base=Path(os.environ.get('LOCALAPPDATA',str(Path.home()/'.local'/'share')))/'FabricaDeReceitas'/'dados'
    else:
        base=antigo if (antigo/'catalogo.sqlite3').exists() else Path(os.environ.get('XDG_DATA_HOME',str(Path.home()/'.local'/'share')))/'FabricaDeReceitas'/'dados'
    path=Path(os.environ.get('FABRICA_DADOS',str(base)));path.mkdir(parents=True,exist_ok=True)
    return Catalogo(path/'catalogo.sqlite3')

def processar(modo,dados,salvar=False):
    if modo not in MODOS: raise ValueError('Modo desconhecido.')
    if len(json.dumps(dados,ensure_ascii=False,allow_nan=False).encode())>2_000_000: raise ValueError('Entrada maior que 2 MB.')
    r=MODOS[modo](dados)
    if salvar and r.get('estado_publicacao')=='candidato': r['catalogo_id']=catalogo().salvar(r)
    return r

# título, situação, dados em linguagem comum, pergunta, respostas, índice correto, explicação
AULAS={
'sintetizar':('Descobrir um padrão','Uma loja quer padronizar códigos. Mostramos pares de palavras e o resultado esperado.','banana → ANANAB; cadeira → ARIEDAC; tomate → ETAMOT. Outros exemplos ficam disponíveis para validação.','Qual receita a fábrica deve descobrir?',['Somente colocar em maiúsculas','Inverter as letras e colocar em maiúsculas','Apagar a última letra'],1,'O motor procura uma sequência de operações que explica os pares e testa em palavras que não usou no treino.'),
'planejar':('Montar um passo a passo','Um documento precisa chegar à saída, mas antes deve ser observado.','Início: entrada. Observar cria observado. Mover exige observado e cria saída.','Qual sequência atende às condições?',['Mover → observar','Apenas mover','Observar → mover'],2,'O planejador só escolhe ações cujas condições estão satisfeitas. O custo total previsto é 3.'),
'refinar':('Corrigir uma hipótese','Um cadastro contém espaços extras e letras minúsculas.','“ ab ” → AB; “ cd ” → CD. Teste separado: “ Ef ” → EF.','Que operações resolvem os exemplos?',['Remover espaços e converter em maiúsculas','Inverter as letras','Somente remover espaços'],0,'O motor compara hipóteses e verifica exemplos separados. Operações equivalentes podem ter mais de uma ordem.'),
'descobrir':('Aprender observando','Dois funcionários registraram como revisam documentos.','Caso 1: observar → validar → salvar. Caso 2: observar → validar → revisar → salvar.','O que pode ser aprendido diretamente?',['Revisar é sempre obrigatório','Existem duas variantes observadas','As tarefas são necessariamente simultâneas'],1,'O motor encontra as variantes e o trecho comum observar → validar. Não deduz causalidade nem quando escolher cada variante.'),
'acoes':('Aprender condições e efeitos','Uma tarefa só consegue terminar quando está pronta e ainda não foi concluída.','Nos registros de sucesso, pronto é verdadeiro e feito passa de falso para verdadeiro; há também um registro de falha.','Que condição apareceu nos casos bem-sucedidos?',['Não precisa estar pronto','A tarefa já precisa estar feita','Estar pronto e ainda não estar feito'],2,'A fábrica aprende requisitos e efeitos observados e confere um caso separado. Isso não comprova causalidade.'),
'condicionais':('Escolher conforme o contexto','Um documento com risco deve ser revisado; sem risco pode ser salvo.','Risco = sim → revisar. Risco = não → salvar. Casos separados mudam um atributo extra.','Se existe risco, qual caminho é esperado?',['Revisar','Salvar diretamente','Apagar'],0,'O motor procura uma condição que distingue as duas receitas. Se não houver evidência suficiente, pode se abster.'),
'conformidade':('Encontrar uma etapa esquecida','Uma pessoa salvou um documento sem fazer uma etapa obrigatória do modelo.','Esperado: observar → validar → salvar. Observado: observar → salvar.','Qual etapa está faltando?',['Salvar','Validar','Observar'],1,'O motor compara sequências e indica a edição mínima: inserir validar. Ele não executa a correção.'),
'decompor':('Reutilizar uma pequena receita','Uma revisão tem duas etapas e aparece duas vezes no trabalho.','Observar → validar → observar → validar → salvar. Sub-receita revisão = observar → validar.','Como representar o procedimento de forma mais curta?',['Salvar apenas','Revisão → salvar','Revisão → revisão → salvar'],2,'A composição reduz cinco instruções a três referências, preservando as cinco operações originais.'),
'parametricas':('Reutilizar para objetos diferentes','A mesma ação funciona para os objetos A e B; queremos aplicá-la a C.','Processar(A, manual) e processar(B, manual). Teste: objeto C. O papel objeto foi anotado.','O que deve mudar na receita para C?',['Só o objeto: processar(C, manual)','A ação deve ser apagada','O método manual deve virar C'],0,'O motor mantém o método fixo e substitui o parâmetro objeto pelo novo valor.'),
'guardas_compostas':('Combinar duas condições','Uma tarefa só é executada com duas permissões verdadeiras.','a e b verdadeiros → executar; se algum é falso → revisar.','Com a e b verdadeiros, qual ação deve ocorrer?',['Revisar','Executar','Apagar'],1,'A fábrica aprende uma conjunção de até duas condições. Um valor desconhecido não é automaticamente falso.'),
'grafo':('Organizar dependências','Um processo possui etapas encadeadas e um vínculo redundante.','Observar → analisar → validar → salvar, além de observar → salvar.','Qual vínculo pode ser removido sem perder a ordem?',['Validar → salvar','Observar → analisar','Observar → salvar'],2,'A ligação direta observar → salvar é redundante, porque já há um caminho indireto. A ordem continua preservada.'),
'replanejar':('Recuperar após uma falha','A ferramenta principal está indisponível, mas uma alternativa custa um pouco mais.','Estado pronto; objetivo feito. Principal bloqueada (custo 1); alternativa disponível (custo 2).','Qual caminho deve ser selecionado?',['Alternativa','Principal bloqueada','Nenhum, mesmo havendo alternativa'],0,'O motor exclui a ação bloqueada e busca um plano válido a partir do estado atual.')}

BASE=json.loads((ROOT/'cenarios_base.json').read_text(encoding='utf-8'))

def cenario(modo,variante=0):
    d=copy.deepcopy(BASE[modo]); a=list(AULAS[modo]); v=variante%3
    if modo=='sintetizar' and v:
        words=[['abacaxi','melancia','morango','limonada','acerola','goiaba','abacate','cereja'],['planeta','saturno','estrela','cometa','galaxia','nebulosa','universo','foguete']][v-1]
        d=[[w,w[::-1].upper()] for w in words];a[2]='; '.join(f'{x} → {y}' for x,y in d[:3])+'. Mais cinco pares disponíveis para a fábrica.'
    elif modo=='replanejar' and v:
        d['acoes'][1]['custo']=2+v;a[2]=f'Estado pronto; objetivo feito. Principal bloqueada (custo 1); alternativa disponível (custo {2+v}).'
    elif modo=='parametricas' and v:
        names=[['caderno','livro','revista'],['caixa','pasta','envelope']][v-1]
        for row,name in zip(d['treino']+d['validacao'],names):row['vinculos']['objeto']=name;row['passos'][0]['args'][0]=name
        a[1]='O mesmo procedimento deve funcionar para diferentes objetos.';a[2]=f'Processar({names[0]}, manual), processar({names[1]}, manual). Teste: {names[2]}.';a[4]=[f'Só o objeto: processar({names[2]}, manual)','A ação deve ser apagada',f'O método manual deve virar {names[2]}'];a[6]='O motor mantém o método fixo e substitui o parâmetro pelo novo objeto.'
    elif v:
        # Renomear identificadores dos casos onde existem, mantendo todos os fatos e resultados.
        # Para os demais modos, o caso é repetido explicitamente; não alegar diversidade semântica.
        for k in ('treino','validacao','demonstracoes'):
            if isinstance(d,dict) and isinstance(d.get(k),list):
                for row in d[k]:
                    if isinstance(row,dict) and 'id' in row:row['id']=f'v{v}-{row["id"]}'
    return d,tuple(a)

def verificar(m,d,r):
    """Oráculo explícito para a aula, não para entradas livres."""
    try:
        if m=='sintetizar':
            p=r['resultado']; return set(p['passos'])=={'inverter','maiusculas'} and len(p['passos'])==2 and p['acerto_holdout']==1
        if m=='planejar':return r['passos']==['observar','mover'] and 'saida' in r['estado_final'] and r['custo_total']==3
        if m=='refinar':return set(r['passos'])=={'aparar','maiusculas'} and len(r['passos'])==2 and r['acerto_validacao']==1
        if m=='descobrir':return {tuple(x['passos']) for x in r['variantes']}=={('observar','validar','salvar'),('observar','validar','revisar','salvar')}
        if m=='acoes':return r['modelos']['executar']['requer']==['pronto'] and r['modelos']['executar']['impede']==['feito'] and r['modelos']['executar']['acrescenta']==['feito'] and r['validacao'][0]['estado']=='correto'
        if m=='condicionais':return {x['valor']:x['passos'] for x in r['regras']}=={True:['revisar'],False:['salvar']} and r['cobertura']==1
        if m=='conformidade':return r['distancia']==1 and not r['conforme'] and any(x.get('op')=='inserir' and x.get('para')=='validar' for x in r['edicoes'])
        if m=='decompor':return r['compactado']==[{'macro':'revisao'},{'macro':'revisao'},{'acao':'salvar'}]
        if m=='parametricas':return r['modelo']==[{'acao':'processar','args':[{'papel':'objeto'},{'literal':'manual'}]}] and r['validacao'][0]['previsto']==d['validacao'][0]['passos']
        if m=='guardas_compostas':return any(x['condicoes']=={'a':True,'b':True} and x['passos']==['executar'] for x in r['regras']) and r['cobertura']==1
        if m=='grafo':return set(map(tuple,r['arestas_minimas']))=={('observar','analisar'),('analisar','validar'),('validar','salvar')}
        if m=='replanejar':return r['passos']==['alternativa'] and r['custo']==d['acoes'][1]['custo'] and r['estado_final']['feito'] is True
    except (KeyError,TypeError,IndexError):return False
    return False

def resumo(m,r):
    if m=='sintetizar' and 'resultado' in r:
        p=r['resultado']; taxa=p.get('acerto_holdout'); taxa_texto=f'{taxa:.0%}' if isinstance(taxa,(int,float)) else 'não medida'; estado={'validado_holdout':'validado nos exemplos reservados','hipotese':'hipótese a conferir'}.get(p['estado'],p['estado'].replace('_',' ')); nomes={'maiusculas':'colocar em maiúsculas','minusculas':'colocar em minúsculas','inverter':'inverter letras','sem_vogais':'retirar vogais','duplicar':'duplicar texto','primeira_ultima':'manter primeira e última letra','tres_primeiras':'manter três primeiras letras','capitalizar':'capitalizar','sem_primeira':'retirar primeira letra','sem_ultima':'retirar última letra'};return 'Receita: '+' → '.join(nomes.get(x,x) for x in p['passos'])+f'\nAcerto em exemplos reservados: {taxa_texto}\nEstado: {estado}'
    if m=='conformidade' and 'edicoes' in r:return f"Diferenças: {r['distancia']}\n"+'\n'.join(f"{x['op']}: {x.get('para',x.get('de',''))}" for x in r['edicoes'] if x['op']!='igual')
    if m=='descobrir' and 'variantes' in r:return '\n'.join(' → '.join(x['passos'])+f" ({x['frequencia']} caso(s))" for x in r['variantes'])
    if m=='grafo' and 'ordem' in r:return 'Ordem: '+' → '.join(r['ordem'])+f"\nLigações necessárias: {len(r['arestas_minimas'])}"
    if m=='decompor' and 'compactado' in r:return ' → '.join(x.get('macro',x.get('acao','?')) for x in r['compactado'])+f"\nRepresentação: {r['tokens_originais']} → {r['tokens_compactados']} instruções."
    if m=='parametricas' and 'modelo' in r:return '\n'.join(x['acao']+'('+', '.join('$'+a['papel'] if 'papel' in a else str(a['literal']) for a in x['args'])+')' for x in r['modelo'])
    if m in ('condicionais','guardas_compostas') and 'regras' in r:return '\n'.join('Se '+(', '.join(f'{k}={v}' for k,v in x['condicoes'].items()) if 'condicoes' in x else f"{x['fato']}={x['valor']}")+' → '+' → '.join(x['passos']) for x in r['regras'])
    if m=='acoes' and 'modelos' in r:return '\n'.join(f"{k}: requer {', '.join(x['requer'])}; impede {', '.join(x['impede'])}; acrescenta {', '.join(x['acrescenta'])}" for k,x in r['modelos'].items())
    if 'passos' in r:return 'Receita: '+' → '.join(map(str,r['passos']))+'\nEstado: '+str(r.get('estado','candidato'))+ ('\nCusto: '+str(r.get('custo',r.get('custo_total'))) if 'custo' in r or 'custo_total' in r else '')
    return 'Estado: '+str(r.get('estado','sem resultado conclusivo'))+'\n'+str(r.get('motivo',r.get('aviso','Consulte os detalhes técnicos.')))
