from interpretacao_semantica import observar,confirmar
import cv2,numpy as np
def executar(entrada,parametros=None):
    try:
        d=entrada['dados']; a=d['grade']
        if not isinstance(a,list) or not 24<=len(a)<=256 or not isinstance(a[0],list) or not 24<=len(a[0])<=256:raise ValueError('grade RGB 24..256')
        if any(not isinstance(row,list) or len(row)!=len(a[0]) or any(not isinstance(px,list) or len(px)!=3 or any(type(v)!=int or not 0<=v<=255 for v in px) for px in row) for row in a):raise ValueError('grade RGB8 retangular')
        acao=d.get('acao','observar')
        if acao not in ('observar','confirmar'):raise ValueError('somente observar/confirmar; nao renderiza')
        cv2.setNumThreads(1);r=observar(np.array(a,np.uint8))
        if acao=='confirmar':r=confirmar(r,d.get('confirmacoes'),d.get('consentimento',False))
        r.update(pixels_alterados=0,convencao_hash='RGB8',autenticidade_usuario_verificada=False,aplicar_automaticamente=False)
        return {'resultado':r,'etapas':['observar','formular_hipoteses','confirmacao_explicita_ou_abstencao']}
    except (ValueError,KeyError,TypeError,OverflowError,cv2.error,np.linalg.LinAlgError) as e:return {'erro':str(e)}
