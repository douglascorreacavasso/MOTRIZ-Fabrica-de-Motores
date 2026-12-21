"""
orquestrador_geral.py — coordenação central do conjunto BIM v2 / ARCH-NEURAL.

Mescla o que era duas entidades no material original ("Orquestrador-
Blender" e "Gestor de Tarefas") num único componente que cobre TODOS os
domínios do sistema (Blender/3D, vídeo/cinema, impressão 3D, código,
matemática visual), não só um.

Responsabilidades (ver system_prompt_orquestrador.md para a lógica de
decisão completa):
  1. Classificar o pedido do usuário e decompor em sub-tarefas ordenadas.
  2. Carregar/descarregar modelo via Ollama, sequencialmente — nunca dois
     modelos pesados ao mesmo tempo na mesma GPU.
  3. Gerenciar o loop de feedback gerador <-> validador até aprovação ou
     limite de iterações.
  4. Logar histórico de feedback e reportar métricas (iterações, tempo) ao
     final.

Este script é a camada de EXECUÇÃO. A camada de DECISÃO (qual agente para
qual tipo de pedido, quando anunciar o plano, quando encaminhar pro
Agente-Criador) vive no LLM orientado pelo system_prompt_orquestrador.md —
este script expõe as funções que esse LLM aciona como tools/function
calling, ou que um humano pode chamar diretamente em modo manual/debug.
"""

import json
import subprocess
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

OLLAMA_URL = "http://host.docker.internal:11434/api/generate"
PASTA_FEEDBACK = Path("/feedback")
PASTA_PADROES_APROVADOS = Path("/padroes_aprovados")
LIMITE_ITERACOES_PADRAO = 5

# Mapa de domínio -> (nome do agente, modelo Ollama, tem validador correspondente)
# Espelha a seção 3 do system_prompt_orquestrador.md
MAPA_AGENTES = {
    "produto_blender": {"modelo": "mistral:7b", "validador": "validador_visual"},
    "animacao_blender": {"modelo": "mistral:7b", "validador": "validador_visual"},
    "objeto_blender": {"modelo": "deepseek-coder:7b", "validador": None},
    "editor_video": {"modelo": "mistral:7b", "validador": "validador_visual"},
    "diretor": {"modelo": "llama3.1:70b", "validador": None},
    "storyboard": {"modelo": "mistral:7b", "validador": None},
    "3d_printing": {"modelo": "mistral:7b", "validador": "validador_impressao"},
    "validador_impressao": {"modelo": "mistral:7b", "validador": None},
    "arquiteto": {"modelo": "llama3.1:70b", "validador": None},
    "python_coder": {"modelo": "codellama:34b", "validador": "agente_qa"},
    "js_ts_builder": {"modelo": "qwen2.5-coder:32b", "validador": "agente_qa"},
    "excel_analyst": {"modelo": "llama3.1:70b", "validador": None},
    "qa": {"modelo": "mistral:7b", "validador": None},
    "formula_geometrica": {"modelo": "deepseek-coder:7b", "validador": "validador_visual"},
    "reverse_engineering": {"modelo": "deepseek-coder:7b", "validador": None},
    "validador_visual": {"modelo": "qwen2.5vl:7b", "validador": None},
    "revisor_qualidade": {"modelo": "mistral:7b", "validador": None},
    "criador": {"modelo": "llama3.1:70b", "validador": None},
}

_modelo_carregado_atualmente: str | None = None


@dataclass
class ResultadoEtapa:
    agente: str
    aprovado: bool
    iteracoes: int
    tempo_segundos: float
    saida: str
    feedback_log: list = field(default_factory=list)


def descarregar_modelo(modelo: str) -> None:
    subprocess.run(["ollama", "stop", modelo], capture_output=True, check=False)


def carregar_modelo(modelo: str) -> None:
    """Garante que só o modelo necessário está carregado — descarrega o
    anterior primeiro (princípio 1 do system_prompt_orquestrador.md)."""
    global _modelo_carregado_atualmente
    if _modelo_carregado_atualmente and _modelo_carregado_atualmente != modelo:
        descarregar_modelo(_modelo_carregado_atualmente)
        time.sleep(1)  # pequena folga pra liberação de VRAM
    _modelo_carregado_atualmente = modelo


def chamar_agente(agente: str, prompt: str, system_prompt: str) -> str:
    """Carrega o modelo do agente (descarregando o anterior) e executa a chamada."""
    info = MAPA_AGENTES[agente]
    carregar_modelo(info["modelo"])

    import requests

    resposta = requests.post(
        OLLAMA_URL,
        json={
            "model": info["modelo"],
            "system": system_prompt,
            "prompt": prompt,
            "stream": False,
        },
        timeout=600,
    )
    resposta.raise_for_status()
    return resposta.json()["response"]


def chamar_validador(agente_validador: str, caminho_saida: str, pedido_original: str) -> dict:
    """Chama o validador correspondente e retorna {aprovado, score, critica}."""
    prompt = (
        f"Pedido original do usuário: {pedido_original}\n"
        f"Caminho do resultado a avaliar: {caminho_saida}\n"
        "Avalie conforme os critérios carregados e retorne aprovação, score "
        "e crítica específica."
    )
    # na prática, o validador é chamado como um LLM com acesso à imagem/
    # vídeo (multimodal) — aqui simplificado pra função de dispatch; a
    # integração real depende de como o Validador-Visual lê o arquivo
    resposta_texto = chamar_agente(agente_validador, prompt, system_prompt="")

    # parsing simplificado — na integração real, instruir o validador a
    # devolver JSON estruturado facilita isso bastante
    aprovado = "aprovado" in resposta_texto.lower() and "reprovado" not in resposta_texto.lower()
    return {"aprovado": aprovado, "critica": resposta_texto}


def registrar_feedback(agente: str, iteracao: int, critica: str) -> None:
    PASTA_FEEDBACK.mkdir(parents=True, exist_ok=True)
    selo = datetime.now().strftime("%Y%m%d_%H%M%S")
    caminho = PASTA_FEEDBACK / f"{agente}_feedback_{selo}_iter{iteracao}.json"
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump({"agente": agente, "iteracao": iteracao, "critica": critica}, f, ensure_ascii=False, indent=2)


def salvar_padrao_aprovado(agente: str, descricao: str, conteudo: str) -> None:
    PASTA_PADROES_APROVADOS.mkdir(parents=True, exist_ok=True)
    selo = datetime.now().strftime("%Y%m%d_%H%M%S")
    caminho = PASTA_PADROES_APROVADOS / f"{agente}_{selo}.md"
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(f"# Padrão aprovado — {agente}\n\n{descricao}\n\n```\n{conteudo}\n```\n")


def executar_etapa_com_validacao(
    agente: str,
    prompt: str,
    system_prompt: str,
    pedido_original: str,
    limite_iteracoes: int = LIMITE_ITERACOES_PADRAO,
) -> ResultadoEtapa:
    """Executa um agente gerador e, se ele tiver validador correspondente,
    roda o loop de feedback até aprovação ou limite de iterações (passo
    4-9 da seção 4 do system_prompt_orquestrador.md)."""
    inicio = time.time()
    info = MAPA_AGENTES[agente]
    validador = info["validador"]
    feedback_log = []
    prompt_atual = prompt

    for iteracao in range(1, limite_iteracoes + 1):
        saida = chamar_agente(agente, prompt_atual, system_prompt)

        if not validador:
            # agente sem validador correspondente (ex. Storyboard, Diretor) —
            # não há loop de feedback automático, aprova direto
            return ResultadoEtapa(
                agente=agente, aprovado=True, iteracoes=iteracao,
                tempo_segundos=time.time() - inicio, saida=saida,
                feedback_log=feedback_log,
            )

        resultado_validacao = chamar_validador(validador, saida, pedido_original)
        feedback_log.append({"iteracao": iteracao, **resultado_validacao})
        registrar_feedback(agente, iteracao, resultado_validacao["critica"])

        if resultado_validacao["aprovado"]:
            salvar_padrao_aprovado(agente, pedido_original, saida)
            return ResultadoEtapa(
                agente=agente, aprovado=True, iteracoes=iteracao,
                tempo_segundos=time.time() - inicio, saida=saida,
                feedback_log=feedback_log,
            )

        # reprovado: incorpora a crítica no próximo prompt e tenta de novo
        prompt_atual = (
            f"{prompt}\n\nFeedback da rodada anterior (iteração {iteracao}):\n"
            f"{resultado_validacao['critica']}\n\nAjuste considerando esse feedback."
        )

    # esgotou o limite sem aprovação — reporta honestamente (princípio 7 do
    # system prompt: não apresentar como aprovado sem ressalva)
    return ResultadoEtapa(
        agente=agente, aprovado=False, iteracoes=limite_iteracoes,
        tempo_segundos=time.time() - inicio, saida=saida,
        feedback_log=feedback_log,
    )


def executar_cadeia(etapas: list[dict], pedido_original: str) -> list[ResultadoEtapa]:
    """Executa uma cadeia de etapas em ordem de dependência (ex. Diretor ->
    Storyboard -> Objeto-Blender -> Animação-Blender -> Editor-Vídeo).

    Cada item de `etapas` é um dict: {"agente": str, "prompt": str,
    "system_prompt": str}. A saída de uma etapa pode ser referenciada na
    etapa seguinte via o próprio orquestrador (LLM) ao montar os prompts —
    este script só executa a sequência e propaga o resultado.
    """
    resultados = []
    tempo_total_inicio = time.time()

    for etapa in etapas:
        resultado = executar_etapa_com_validacao(
            agente=etapa["agente"],
            prompt=etapa["prompt"],
            system_prompt=etapa["system_prompt"],
            pedido_original=pedido_original,
        )
        resultados.append(resultado)

        if not resultado.aprovado:
            # cadeia interrompida — reporta onde parou em vez de seguir
            # adiante com uma etapa que não foi aprovada (princípio 7)
            break

    tempo_total = time.time() - tempo_total_inicio
    total_iteracoes = sum(r.iteracoes for r in resultados)
    print(
        f"Cadeia concluída: {len(resultados)}/{len(etapas)} etapas, "
        f"{total_iteracoes} iterações totais, {tempo_total:.1f}s no total."
    )
    return resultados


if __name__ == "__main__":
    # exemplo mínimo de uso manual/debug — na prática, o LLM orientado pelo
    # system_prompt_orquestrador.md decide a cadeia de etapas dinamicamente
    # conforme o pedido do usuário, e chama estas funções como tools
    cadeia_exemplo = [
        {
            "agente": "produto_blender",
            "prompt": "Cena de garrafa de vidro, iluminação profissional",
            "system_prompt": "(system prompt do Agente-Produto-Blender)",
        },
    ]
    executar_cadeia(cadeia_exemplo, pedido_original="Foto profissional de garrafa de vidro")
