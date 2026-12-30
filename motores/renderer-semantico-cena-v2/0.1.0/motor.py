import base64,binascii,hashlib
import numpy as np,cv2
from semantic_renderer import render_scene,validate_scene
def executar(entrada,parametros=None):
    try:
        d=entrada['dados'];acao=d.get('acao','validar_cena')
        if acao not in ('validar_cena','renderizar'):raise ValueError('acao invalida')
        aceite=d.get('aceita_recriacao_semantica')
        scene=d.get('cena')
        cv2.setNumThreads(1);validate_scene(scene,accept_semantic=aceite)
        if acao=='validar_cena':
            return {'resultado':{'acao':acao,'cena_valida':True,'pixels_alterados':0,'aplicar_automaticamente':False,'autenticidade_usuario_verificada':False},'etapas':['confirmacao_declarada','validacao_cena']}
        raw=d.get('rgb_base64');n=384*384*3
        if not isinstance(raw,str) or len(raw)!=4*((n+2)//3):raise ValueError('RGB8 384x384 base64')
        buf=base64.b64decode(raw,validate=True)
        if len(buf)!=n:raise ValueError('RGB8 384x384 base64')
        a=np.frombuffer(buf,np.uint8).reshape(384,384,3)
        seed=d.get('seed',39073)
        if type(seed)!=int or not 0<=seed<2**32:raise ValueError('seed invalida')
        q,mask,info=render_scene(a,scene,accept_semantic=aceite,seed=seed)
        if q.shape!=a.shape or q.dtype!=np.uint8 or mask.shape!=a.shape[:2] or not np.array_equal(a[~mask],q[~mask]):raise ValueError('saida fora do contrato')
        rec={'acao':acao,'dimensoes':[384,384],'rgb_base64':base64.b64encode(q.tobytes()).decode('ascii'),'mascara_base64':base64.b64encode(mask.astype(np.uint8).tobytes()).decode('ascii'),'info':info,'pixels_alterados':int(mask.sum()),'aplicar_automaticamente':False,'autenticidade_usuario_verificada':False,'fotorrealismo_certificado':False,'recuperacao_optica_comprovada':False}
        return {'resultado':rec,'etapas':['confirmacao_declarada','validacao_ROI','render_candidato','auditoria_mascara']}
    except (ValueError,TypeError,KeyError,AttributeError,OverflowError,binascii.Error,cv2.error) as e:return {'erro':str(e)}
