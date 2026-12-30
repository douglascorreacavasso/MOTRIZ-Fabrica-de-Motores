"""Diagnostico e correção geométrica raster evidenciada. Sem alteração automática."""
import cv2,numpy as np
from geometria_evidenciada import diagnosticar,corrigir

def executar(entrada,parametros=None):
    try:
        if not isinstance(entrada,dict) or not isinstance(entrada.get('dados'),dict):raise ValueError('dados deve ser objeto')
        d=entrada['dados'];acao=d.get('acao','diagnosticar');grade=d.get('grade');max_linhas=d.get('max_linhas',200);v=d.get('intensidade',1.)
        if acao not in ('diagnosticar','corrigir'):raise ValueError('acao diagnosticar ou corrigir')
        if type(max_linhas)!=int or not 1<=max_linhas<=600:raise ValueError('max_linhas 1..600')
        if type(v) not in (int,float) or not 0<=v<=1:raise ValueError('intensidade 0..1')
        if not isinstance(grade,list) or not 1<=len(grade)<=256 or not isinstance(grade[0],list) or not 1<=len(grade[0])<=256:raise ValueError('grade RGB 1..256 por eixo')
        h,w=len(grade),len(grade[0]);
        if any(not isinstance(row,list) or len(row)!=w or any(not isinstance(px,list) or len(px)!=3 or any(type(q)!=int or not 0<=q<=255 for q in px) for px in row) for row in grade):raise ValueError('grade RGB inteiros 0..255 retangular')
        a=np.array(grade,np.uint8);prot=d.get('proteger')
        if prot is not None:
            if not isinstance(prot,list) or len(prot)!=h or any(not isinstance(row,list) or len(row)!=w or any(type(q)!=bool for q in row) for row in prot):raise ValueError('proteger deve ser grade booleana equivalente')
            prot=np.array(prot,dtype=bool)
        cv2.setNumThreads(1)
        if acao=='diagnosticar':
            info=diagnosticar(a,proteger=prot,max_linhas=max_linhas);mapa=info.pop('mapa');info.pop('_linhas',None)
            return {'resultado':{'acao':acao,'largura':w,'altura':h,'diagnostico':info,'mapa_diagnostico':mapa.tolist(),'pixels_alterados':0},'etapas':['diagnostico','LSD','subpixel','confianca','abstencao']}
        if d.get('aceita_correcao') is not True:raise ValueError('correcao exige aceite explicito')
        out,info=corrigir(a,v,proteger=prot,max_linhas=max_linhas);md=info.pop('mapa_diagnostico');ma=info.pop('mapa_aplicado');return {'resultado':{'acao':acao,'largura':w,'altura':h,'grade':out.tolist(),'mapa_diagnostico':md.tolist(),'mapa_aplicado':ma.tolist(),'info':info,'pixels_alterados':int(np.any(out!=a,2).sum())},'etapas':['diagnostico','especialistas_locais','curvas_protegidas','gate_ab','auditoria']}
    except (ValueError,TypeError,OverflowError,cv2.error) as e:return {'erro':str(e)}
