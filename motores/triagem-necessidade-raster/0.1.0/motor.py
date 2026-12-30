from triagem_necessidade import diagnosticar
import cv2,numpy as np
def diagnosticar_rgb(rgb,nominal_px=None,ensaios=(),intencao='desconhecida'):
    return diagnosticar(cv2.cvtColor(rgb,cv2.COLOR_RGB2BGR),nominal_px,ensaios,intencao)
def executar(entrada,parametros=None):
    try:
        d=entrada['dados']; a=d['grade']
        if not isinstance(a,list) or not 24<=len(a)<=256 or not isinstance(a[0],list) or not 24<=len(a[0])<=256:raise ValueError('grade RGB 24..256')
        if any(not isinstance(row,list) or len(row)!=len(a[0]) or any(not isinstance(px,list) or len(px)!=3 or any(type(v)!=int or not 0<=v<=255 for v in px) for px in row) for row in a):raise ValueError('grade RGB8 retangular')
        if d.get('acao','diagnosticar')!='diagnosticar':raise ValueError('somente diagnostico')
        if d.get('objeto_confirmado') is not None:raise ValueError('use interpretador com confirmacao de ROI')
        n=d.get('nominal_px')
        if n is not None and (type(n)!=int or not 24<=n<=32768):raise ValueError('nominal_px invalido')
        cv2.setNumThreads(1);r=diagnosticar_rgb(np.array(a,np.uint8),n,d.get('ensaios',()),d.get('intencao','desconhecida'))
        r.update(pixels_alterados=0,convencao_hash='BGR8',autenticidade_ensaios_verificada=False)
        return {'resultado':r,'etapas':['medir','avaliar_ensaios','triagem','abstencao_ou_candidato']}
    except (ValueError,KeyError,TypeError,OverflowError,cv2.error) as e:return {'erro':str(e)}
