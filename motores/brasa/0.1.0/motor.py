"""BRASA 0.1.0. Compara amostras no mesmo espaço linear de Luz e Material."""
def executar(entrada, parametros=None):
    try:
        alvo, quadro = entrada["alvo"], entrada["quadro"]
        for perfil in (alvo, quadro):
            for nome in ("brilho","branco","contraste"):
                v = perfil[nome]
                if type(v) not in (int,float) or not 0 <= v <= 1:
                    raise ValueError
        excesso = max(0, quadro["branco"] - alvo["branco"])
        erro = (.4*abs(quadro["brilho"]-alvo["brilho"]) +
                .6*abs(quadro["contraste"]-alvo["contraste"]) + excesso)
        return {"desvio": round(erro,7),"saturacao":round(excesso,7)}
    except (KeyError,TypeError,ValueError):
        return {"erro":"Informe dois perfis com brilho, branco e contraste entre zero e um."}
