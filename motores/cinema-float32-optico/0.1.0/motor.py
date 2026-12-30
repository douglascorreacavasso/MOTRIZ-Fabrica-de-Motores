"""Motor MOTRIZ de cinema linear SDR. Nao restaura fisica ou detalhe ausente."""
import cv2,numpy as np
from cinematografico import tratar

def executar(entrada,parametros=None):
    try:
        if not isinstance(entrada,dict) or not isinstance(entrada.get("dados"),dict):raise ValueError("dados objeto obrigatorio")
        d=entrada["dados"];grade=d.get("grade");perfil=d.get("perfil","suave");v=d.get("intensidade",.55);dither=d.get("dither",False)
        if d.get("aceita_tratamento_estetico") is not True:raise ValueError("aceite de tratamento estetico obrigatorio")
        if type(dither)!=bool:raise ValueError("dither deve ser booleano")
        if not isinstance(grade,list) or not 1<=len(grade)<=256 or not isinstance(grade[0],list) or not 1<=len(grade[0])<=256:raise ValueError("grade RGB 1..256 por eixo")
        w,h=len(grade[0]),len(grade)
        if any(not isinstance(row,list) or len(row)!=w or any(not isinstance(px,list) or len(px)!=3 or any(type(q)!=int or not 0<=q<=255 for q in px) for px in row) for row in grade):raise ValueError("RGB inteiros 0..255; grade retangular")
        a=np.array(grade,dtype=np.uint8);prot=d.get("proteger")
        if prot is not None:
            if not isinstance(prot,list) or len(prot)!=h or any(not isinstance(row,list) or len(row)!=w or any(type(q)!=bool for q in row) for row in prot):raise ValueError("mascara booleana deve corresponder a grade")
            prot=np.array(prot,dtype=bool)
        cv2.setNumThreads(1);b,info=tratar(cv2.cvtColor(a,cv2.COLOR_RGB2BGR),v,proteger=prot,dither=dither,perfil=perfil);b=cv2.cvtColor(b,cv2.COLOR_BGR2RGB)
        return {"resultado":{"largura":w,"altura":h,"grade":b.tolist(),"info":info,"ampliacao":False,"recuperacao_optica":False,"tratamento_estetico":True},"etapas":["validacao","srgb_linear_float32","bloom_multiescala","halation_discreta","joelho_incremento_sdr","protecao","auditoria"]}
    except (ValueError,TypeError,OverflowError,cv2.error) as e:return {"erro":str(e)}
