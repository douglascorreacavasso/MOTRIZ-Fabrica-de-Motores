"""TRILHA DE QUADROS: evidencia parcial de sequências de miniaturas de vídeo."""
import math,re
from collections import Counter
def num(x):return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)
def ler(d):
    if not isinstance(d,dict):raise ValueError("vídeo precisa ser objeto")
    dur=d.get("duracao_s");p=d.get("amostras")
    if not num(dur) or not 0<dur<=1e7 or not isinstance(p,list) or not 2<=len(p)<=256:
        raise ValueError("duração positiva e 2–256 amostras obrigatórias")
    out=[]
    for r in p:
        if not isinstance(r,dict):raise ValueError("amostra inválida")
        t,h=r.get("tempo_s"),r.get("sha256_miniatura")
        if not num(t) or not 0<=t<=dur or not isinstance(h,str) or not re.fullmatch("[A-Fa-f0-9]{64}",h) or (out and t<=out[-1][0]):
            raise ValueError("tempo estritamente crescente e SHA256 de miniatura obrigatórios")
        out.append((t,h.lower()))
    return dur,out
def alinhamento(a,b):
    n,m=len(a),len(b)
    tabela=[[0]*(m+1) for _ in range(n+1)]
    for i in range(n-1,-1,-1):
        for j in range(m-1,-1,-1):
            tabela[i][j]=1+tabela[i+1][j+1] if a[i][1]==b[j][1] else max(tabela[i+1][j],tabela[i][j+1])
    i=j=0;pares=[]
    while i<n and j<m:
        if a[i][1]==b[j][1]:pares.append((i,j));i+=1;j+=1
        elif tabela[i+1][j]>=tabela[i][j+1]:i+=1
        else:j+=1
    return pares
def cobertura(d,amostras):
    ts=[x[0] for x in amostras]
    gaps=[b-a for a,b in zip([0]+ts,ts+[d])]
    return {"inicio_s":ts[0],"fim_s":ts[-1],"intervalo_sem_amostra_max_s":round(max(gaps),6),"cobertura_temporal_amostrada":round((ts[-1]-ts[0])/d,6),"assinaturas_distintas":len(set(x[1] for x in amostras))}
def calcular(e,p):
    da,a=ler(e.get("video_a"));db,b=ler(e.get("video_b"))
    gap=p.get("lacuna_max_s",10)
    if not num(gap) or not 0<gap<=1e7:raise ValueError("lacuna_max_s inválida")
    pares=alinhamento(a,b)
    ca,cb=cobertura(da,a),cobertura(db,b)
    n=len(pares);distintos=len(set(a[i][1] for i,j in pares))
    inter=sum((Counter(x[1] for x in a)&Counter(x[1] for x in b)).values())
    razao=min(da,db)/max(da,db)
    avisos=[]
    if min(ca["assinaturas_distintas"],cb["assinaturas_distintas"])<3:avisos.append("assinaturas_pouco_distintas")
    if max(ca["intervalo_sem_amostra_max_s"],cb["intervalo_sem_amostra_max_s"])>gap:avisos.append("lacunas_temporais")
    if inter>n:avisos.append("assinaturas_compartilhadas_fora_da_ordem")
    if razao<.95:avisos.append("duracoes_diferentes")
    if n==0:estado="sem_correspondencia_amostral"
    elif distintos<3:estado="evidencia_insuficiente"
    elif n==len(a)==len(b) and not avisos:estado="sequencia_amostral_compativel"
    else:estado="correspondencia_parcial"
    return {"estado":estado,"pares": [{"indice_a":i,"indice_b":j,"tempo_a":a[i][0],"tempo_b":b[j][0]} for i,j in pares],"amostras_compartilhadas":inter,"casamentos_ordenados":n,"assinaturas_distintas_casadas":distintos,"fracao_a":round(n/len(a),6),"fracao_b":round(n/len(b),6),"razao_duracoes":round(razao,6),"cobertura_a":ca,"cobertura_b":cb,"avisos":avisos,"autoriza_exclusao":False,"equivalencia_integral_comprovada":False}
def executar(entrada,parametros=None):
    if not isinstance(entrada,dict):return {"erro":"entrada precisa ser objeto"}
    try:return calcular(entrada,parametros or {})
    except (ValueError,TypeError,OverflowError) as e:return {"erro":str(e)}
