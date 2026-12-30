import base64,binascii,math,hashlib
import cv2,numpy as np
from emissao_discreta import analisar_emissao,avaliar_recriacao_emissiva
def imagem(v,h,w):
    if not isinstance(v,str) or len(v)!=4*((h*w*3+2)//3):raise ValueError('RGB8 base64 dimensao exata')
    b=base64.b64decode(v,validate=True)
    if len(b)!=h*w*3:raise ValueError('RGB8 base64 dimensao exata')
    return np.frombuffer(b,np.uint8).reshape(h,w,3)
def executar(entrada,parametros=None):
    try:
        d=entrada['dados'];h,w=d.get('altura'),d.get('largura')
        if any(type(n)!=int or not 24<=n<=384 for n in (h,w)):raise ValueError('24..384 px por eixo')
        a=imagem(d.get('rgb_base64'),h,w);acao=d.get('acao','analisar')
        if acao not in ('analisar','comparar'):raise ValueError('acao invalida')
        if d.get('eixo_confirmado_usuario') is not True:raise ValueError('eixo definido explicitamente pelo usuario')
        xy=[d.get('a'),d.get('b')]
        if any(not isinstance(v,list) or len(v)!=2 or any(type(x) not in (float,int) or not math.isfinite(x) or not -.25<=x<=1.25 for x in v) for v in xy):raise ValueError('eixo normalizado invalido')
        radius=d.get('radius')
        if type(radius) not in (float,int) or not .005<=radius<=.1:raise ValueError('radius invalido')
        sha=hashlib.sha256(a.tobytes()).hexdigest()
        if d.get('roi_sha256_rgb')!=sha:raise ValueError('ROI SHA256 RGB mismatch')
        cv2.setNumThreads(1)
        if acao=='comparar':
            if d.get('mesma_roi_alinhada_confirmada') is not True:raise ValueError('comparacao exige declaracao de mesma ROI alinhada')
            b=imagem(d.get('recriado_base64'),h,w)
            rec=avaliar_recriacao_emissiva(a,b,*xy,radius)
            rec['recriado_sha256_rgb']=hashlib.sha256(b.tobytes()).hexdigest()
        else:rec=analisar_emissao(a,*xy,radius)
        rec.update(acao=acao,roi_sha256_rgb=sha,autenticidade_eixo_verificada=False,pixels_alterados=0,aplicar_automaticamente=False)
        return {'resultado':rec,'etapas':['validar_ROI_e_eixo','perfil_emissivo','abstencao_ou_candidato']}
    except (ValueError,TypeError,KeyError,AttributeError,OverflowError,binascii.Error,cv2.error) as e:return {'erro':str(e)}
