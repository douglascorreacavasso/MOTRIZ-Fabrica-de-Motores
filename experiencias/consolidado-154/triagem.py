from pathlib import Path
import csv,json,collections
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent
rows=list(csv.DictReader((BASE/'receitas-L1-L7.csv').open(encoding='utf-8-sig',newline='')));by={r['id']:r for r in rows}
mat=json.loads((ROOT/'matriz-final-154.json').read_text(encoding='utf8'))['records']
parents={k:[a.strip() for a in v['receitas_dependentes'].split(';') if a.strip()] for k,v in by.items()}
children=collections.defaultdict(set)
for k,ds in parents.items():
 for d in ds:children[d].add(k)
def descendants(k):
 out=set();q=list(children[k])
 while q:
    x=q.pop()
    if x in out:continue
    out.add(x);q.extend(children[x])
 return out
def ancestor(k):
 out=set();q=list(parents[k])
 while q:
    x=q.pop()
    if x in out:continue
    out.add(x);q.extend(parents.get(x,[]))
 return out
root_block={
'L1-01':'rejeitado: duas variantes GÊNESIS sem ganho; só hipótese nova e holdout novo, orçamento igual',
'L1-02':'fonte ONIRIA-v0.7-candidato.zip SHA256 6c9681a8a5ee499efa9a572b62690e80e722445f2e95a508862e4c0293e1c532; v0.8 candidato sem fonte recuperada',
'L1-03':'fonte MORFOGENESE-V0.7-LOCAL.zip SHA256 f7f9e8ecbfc1eefe994fdde81f304d41d0644e331b195f59213b1e7e48746a4d',
'L1-06':'fonte CINETICA-Studio-v0.6.zip (SHA literal não disponível); IMPACTO corrigido 0.1.1 isolado não substitui CINÉTICA',
'L1-07':'DÉDALO base 0.5 SHA256 cca8d161ad7381d44a15bd99d9c1836e0d6ab4b2161468c3678aa365207c2917; delta 0.6 existente não executável sozinho',
'L1-08':'rejeitado custo PRÁXIS: GARRA 1,3–3,9s versus baseline; hipótese nova de poda/caching, medir virtual somente',
'L1-09':'fonte HEFESTO_0.6_alpha_local.zip sem hash verificável',
'L1-10':'fonte MATERIA-v0.6-codigo-local.zip sem hash literal; CAMADA 0.1.1 isolado não substitui MATÉRIA',
'L1-11':'MIMESIS 0.6 parcial dense_colmap, falta motor.py e COLMAP offline comprovado; sem instalar',
'L1-15':'rejeitado PERSUAS: manter somente auditoria técnica sintética; sem targeting/manipulação',
'L1-18':'ATLAS núcleo 0.6 ausente; adapter Infinity existente não equivale',
'L2-01':'OpenCV PATH guard; alternativa pura NumPy em fixture, não relaxar guard',
'L2-03':'SciPy fora guard; alternativa de associação pura delimitada, não métrica física',
'L2-04':'OpenCV/SciPy guard; máscara e contorno CPU alternativo, sem afirmar semântica',
'L2-05':'rastreio temporal não comprovado, CV2 guard',
'L2-06':'scikit-image ausente, meshing e validação geométrica pendentes',
'L2-07':'OpenCV guard; preservar modelo de fundo e máscara',
'L2-08':'SciPy guard e comportamento planar limitado; não inferir rig humano',
'L2-09':'Demucs/torch/librosa e pesos htdemucs_6s não verificados offline; não baixar/instalar',
'L2-14':'OpenCV PATH guard: candidato NumPy sRGB→Lab CIEDE2000, diferenças reais e regressão',
'L2-15':'OpenCV PATH guard: união de triângulos corrigida direta; raster CPU NumPy candidata, colisão segmento virtual apenas',
'L2-16':'IMAGINE fonte e contrato 37 pulsos não encontrados',
'L2-17':'críticos VID&A F1 e igualdade estática corrigidos em fixture, calibrar só dados artificiais; native wrapper pendente',
'L2-21':'voz/TTS real não verificado; manter áudio sem fala, não clonar',
'L3-03':'New API só protótipo, fonte núcleo sem confirmação',
'L3-05':'ATLAS bloqueado; wrapper MÊTIS nativo não substitui',
'L4-02':'OS sonar não executado; sem hardware',
'L4-16':'nenhuma ação de tela real autorizada/testada, só sequência',
'L4-17':'VOLTA físico bloqueado, só aritmética',
'L4-18':'EMOTION não integrado; não inferir emoções humanas',
'L4-23':'voz natural bloqueada, sem voz humana/clonagem',
'L4-28':'New API/CMP núcleo ausente, sem integração externa',
}
specific_next={
'L1-04':'teste contínuo candidato em perfil isolado e holdout novo sem reativação automática; River offline apenas se já disponível',
'L1-05':'fonte HEUREKA fallback real: regressões novas leis e incerteza; PySR/DoWhy não instalados',
'L1-12':'verificar adapter rig GLB em fixture autorizada, sem corpo humano ou runtime real',
'L1-13':'ampliar grade virtual e verificar caminhos sem falha, sem sistemas externos',
'L1-14':'calibrar identidade somente catálogo fictício e abstenção; não auto-merge',
'L1-16':'somente simulador fictício, testar conservação sem dados financeiros/trades reais',
'L1-17':'teste software load sintético holdout e abstain, sem decisões reais',
'L1-19':'métricas offline e incerteza, não scanner externo',
'L1-20':'provar alternativa CV2 compatível em imagens artificiais, não reconhecimento semântico',
'L2-02':'ligar CIS a matriz de teste do consumidor em staging, regressão dimensão e região',
'L2-10':'contrato técnico sinais sem fala, não reconhecer fonemas reais',
'L2-11':'pulsos artificiais e limites de amostragem, sem fala',
'L2-12':'sinal sintético e métricas independente, sem áudio usuário',
'L2-13':'testar vídeo artificial em memória e associação temporal, sem gravação',
'L2-18':'gate verificável de recibos e estados, sem fila real ou ação',
'L2-19':'métricas artificiais e revisão consultiva, não monitoramento',
'L2-20':'RIP grafo e exportação estática em fixture, sem código arbitrário',
'L2-22':'aplicar Tour declarado em fixture UI isolada e preservar API, sem clique real',
'L2-23':'identidade fictícia e vetos, não juntar ofertas reais',
'L2-24':'OCR real apenas documento artificial se fonte/dependência existente; não instalação',
'L2-25':'contador tentativas prospectivo fixo em problema artificial novo, sem claim científico real',
'L2-26':'snapshot artificial de HTML local, nunca scraping/live dados',
}
out=[]
for r in mat:
 k=r['id'];deps=parents[k];inherited=sorted((ancestor(k)|{k})&set(root_block))
 nxt=root_block.get(k) or specific_next.get(k)
 if not nxt:
    if inherited:nxt='Resolver prerequisitos listados e repetir somente fixture end-to-end da capacidade com critérios positivos/negativos, sem promover'
    elif int(r['nivel'])<=3:nxt='Provar composição real no consumidor em fixture controlada, A/B e compatibilidade, sem confundir recibo com runtime'
    else:nxt='Criar adapter staging do consumidor exclusivamente em fixture autorizada, validar API, regressão, falha e rollback; não tocar produção'
 out.append({'id':k,'classificacao':r['classificacao'],'gate_principal':r['gate_principal'],'prerequisitos_raiz':'; '.join(inherited),'descendentes_declarados':len(descendants(k)),'proximo_teste':nxt})
with (ROOT/'triagem-lacunas-154.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
prior=[{'id':k,'descendentes':len(descendants(k)),'causa_e_proximo':v} for k,v in root_block.items()]
prior.sort(key=lambda r:(-r['descendentes'],r['id']))
(ROOT/'lacunas-raiz-priorizadas.json').write_text(json.dumps(prior,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps({'receitas':len(out),'roots':len(prior),'top8':prior[:8]},ensure_ascii=True))

