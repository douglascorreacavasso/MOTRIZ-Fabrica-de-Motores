"""FICHA DE BANCADA: compatibilidade documental de equipamentos didáticos não críticos."""
import math
CLASSES={"alimentacao_didatica","sensor_ambiental_didatico","indicador_didatico","display_didatico","placa_passiva_didatica"}
INTERFACES={"alimentacao_cc","USB","I2C","SPI","UART","analogico"}
def texto(x,n=160):return isinstance(x,str) and bool(x.strip()) and len(x)<=n and x.strip().lower() not in {"?","n/a","na","null","desconhecido","unknown","a definir","tbd"}
def num(x,lim):
    return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x) and 0<x<=lim
def faixa(v):
    return isinstance(v,list) and len(v)==2 and all(num(x,24) for x in v) and v[0]<=v[1]
def interface(v):
    return isinstance(v,dict) and set(v)=={"nome","versao","conector"} and isinstance(v["nome"],str) and v["nome"] in INTERFACES and texto(v["versao"],40) and texto(v["conector"],80)
def ler(d,papel):
    erros=[]
    if not isinstance(d,dict):return ["ficha_invalida"]
    campos={"id","classe","fonte_documental","faixa_v","corrente_max_ma","interface"}
    if set(d)!=campos:erros.append("campos_ausentes_ou_extras")
    if not texto(d.get("id")):erros.append("id_desconhecido")
    if not texto(d.get("fonte_documental"),500):erros.append("fonte_documental_desconhecida")
    cls=d.get("classe")
    if not isinstance(cls,str) or cls not in CLASSES or (papel=="fonte" and cls!="alimentacao_didatica") or (papel=="modulo" and cls=="alimentacao_didatica"):
        erros.append("classe_fora_do_escopo_didatico")
    if not faixa(d.get("faixa_v")):erros.append("faixa_tensao_invalida_ou_desconhecida")
    if not num(d.get("corrente_max_ma"),2000):erros.append("corrente_invalida_ou_desconhecida")
    if not interface(d.get("interface")):erros.append("interface_invalida_ou_desconhecida")
    return erros
def calcular(e):
    pares=e.get("pares")
    if not isinstance(pares,list) or not 1<=len(pares)<=500:raise ValueError("pares: de 1 a 500 referências documentais")
    linhas=[];qtd={"compativel_no_declarado":0,"incompativel_no_declarado":0,"indeterminado":0}
    for i,p in enumerate(pares):
        if not isinstance(p,dict) or set(p)!={"fonte","modulo"}:
            r={"indice":i,"estado":"indeterminado","motivos":["par_invalido"]}
        else:
            a,b=p["fonte"],p["modulo"]
            faltas=[{"ficha":papel,"codigo":v} for papel,er in (("fonte",ler(a,"fonte")),("modulo",ler(b,"modulo"))) for v in er]
            if faltas:r={"indice":i,"estado":"indeterminado","lacunas":faltas}
            elif a["id"]==b["id"]:
                r={"indice":i,"estado":"indeterminado","motivos":["identidades_duplicadas"]}
            else:
                # Faixa inteira da saída deve estar contida no intervalo declarado do módulo.
                tensao=a["faixa_v"][0]>=b["faixa_v"][0] and a["faixa_v"][1]<=b["faixa_v"][1]
                corrente=a["corrente_max_ma"]>=b["corrente_max_ma"]
                nomes=a["interface"]["nome"]==b["interface"]["nome"]
                versoes=a["interface"]["versao"]==b["interface"]["versao"]
                conectores=a["interface"]["conector"]==b["interface"]["conector"]
                crit={"faixa_tensao_contida":tensao,"corrente_declarada_suficiente":corrente,"nome_interface_igual":nomes,"versao_interface_igual":versoes,"rotulo_conector_igual":conectores}
                r={"indice":i,"id_fonte":a["id"],"id_modulo":b["id"],"estado":"compativel_no_declarado" if all(crit.values()) else "incompativel_no_declarado","criterios":crit,"motivos":[k for k,v in crit.items() if not v]}
        qtd[r["estado"]]+=1;linhas.append(r)
    return {"pares":linhas,"resumo":qtd,"autoriza_ligacao_fisica":False,"seguranca_eletrica_comprovada":False}
def executar(entrada,parametros=None):
    if not isinstance(entrada,dict):return {"erro":"entrada precisa ser objeto"}
    try:return calcular(entrada)
    except (ValueError,TypeError,OverflowError) as e:return {"erro":str(e)}
