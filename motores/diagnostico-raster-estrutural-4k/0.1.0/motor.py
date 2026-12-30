"""Analyzers only: structural and nominal 4K sample redundancy, no image writes or restoration."""
import cv2,numpy as np
import diagnostico_4k as d4
import diagnostico_estrutural as de

def executar(entrada,parametros=None):
    try:
        if not isinstance(entrada,dict) or not isinstance(entrada.get('dados'),dict):raise ValueError('dados deve ser objeto')
        d=entrada['dados'];mode=d.get('modo','ambos');g=d.get('grade');tile=d.get('tile',128);nom=d.get('escala_nominal')
        if mode not in ('ambos','4k','estrutural'):raise ValueError('modo 4k, estrutural ou ambos')
        if not isinstance(g,list) or not 24<=len(g)<=256 or not isinstance(g[0],list) or not 24<=len(g[0])<=256:raise ValueError('grade RGB 24..256 por eixo')
        h,w=len(g),len(g[0]);
        if any(not isinstance(row,list) or len(row)!=w or any(not isinstance(px,list) or len(px)!=3 or any(type(q)!=int or not 0<=q<=255 for q in px) for px in row) for row in g):raise ValueError('RGB inteiros 0..255 retangular')
        cv2.setNumThreads(1);a=cv2.cvtColor(np.asarray(g,np.uint8),cv2.COLOR_RGB2BGR);r={'modo':mode,'largura':w,'altura':h,'pixels_alterados':0,'abster_reconstrucao':True,'amostra_limitada':True}
        if mode in ('4k','ambos'):r['redundancia']=d4.diagnosticar(a)
        if mode in ('estrutural','ambos'):r['estrutural']=de.diagnosticar(a,tile=tile,escala_nominal=nom)
        return {'resultado':r,'etapas':['validacao','analise_amostral','abstencao','sem_escrita']}
    except (ValueError,TypeError,OverflowError,cv2.error) as e:return {'erro':str(e)}
