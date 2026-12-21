import os
import logging
import pandas as pd
import numpy as np
import joblib
from itertools import combinations

# Configurações e paths
PASTA_MODELOS = "modelos"
MODELO_RF = os.path.join(PASTA_MODELOS, "RandomForest.pkl")
MODELO_GB = os.path.join(PASTA_MODELOS, "GradientBoosting.pkl")

PASTA_SAIDA = "hipoteses"
ARQUIVO_EXCEL = os.path.join(PASTA_SAIDA, "hipotese_jogos.xlsx")
ARQUIVO_TXT = os.path.join(PASTA_SAIDA, "hipotese_jogos.txt")

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")


def carregar_modelos():
    """Carrega os modelos RandomForest e GradientBoosting treinados."""
    if not os.path.exists(MODELO_RF) or not os.path.exists(MODELO_GB):
        logging.error("Modelos não encontrados. Execute a etapa 4 antes.")
        return None, None
    rf = joblib.load(MODELO_RF)
    gb = joblib.load(MODELO_GB)
    logging.info("Modelos carregados com sucesso.")
    return rf, gb


def gerar_possiveis_jogos(numeros_disponiveis=60, tamanho_jogo=6, max_amostras=10000):
    """
    Gera combinações aleatórias de 6 números entre 1 e numeros_disponiveis.
    Para limitar, gera até max_amostras combinações aleatórias.
    """
    logging.info(f"Gerando até {max_amostras} jogos aleatórios de {tamanho_jogo} números.")
    np.random.seed(42)
    jogos = set()
    while len(jogos) < max_amostras:
        jogo = tuple(sorted(np.random.choice(range(1, numeros_disponiveis+1), tamanho_jogo, replace=False)))
        jogos.add(jogo)
    logging.info(f"Gerados {len(jogos)} jogos únicos.")
    return list(jogos)


def extrair_features_para_jogo(jogo, df_ref):
    """
    Dado um jogo (lista ou tupla de números), extrai as features que o modelo espera.

    Como exemplo, aqui podemos:

    - Usar média, soma, quantidade de pares, ímpares, primos etc.
    - Criar dataframe compatível com colunas do dataset treinado.

    Para melhor resultado, adapte conforme suas features reais.
    """

    def eh_primo(n):
        if n < 2:
            return False
        for i in range(2, int(n**0.5)+1):
            if n % i == 0:
                return False
        return True

    soma = sum(jogo)
    media = round(soma / len(jogo), 2)
    qtd_pares = sum(1 for x in jogo if x % 2 == 0)
    qtd_impares = len(jogo) - qtd_pares
    qtd_primos = sum(1 for x in jogo if eh_primo(x))

    # Exemplo simples: crie um dict para depois converter em DataFrame
    features = {
        "Soma_Total": soma,
        "Media": media,
        "Qtd_Pares": qtd_pares,
        "Qtd_Impares": qtd_impares,
        "Qtd_Primos": qtd_primos,
    }

    # Se você tiver um DataFrame de referência com colunas específicas,
    # pode tentar replicar as colunas que os modelos usam, preenchendo zeros onde não tem.

    # Vamos garantir que todas colunas de df_ref estejam presentes:
    for col in df_ref.columns:
        if col not in features:
            features[col] = 0  # Valor default para colunas extras

    # Selecionar apenas as colunas que o modelo usa, na ordem correta:
    X_jogo = pd.DataFrame([features], columns=df_ref.columns)

    return X_jogo


def pontuar_jogos(jogos, modelos, df_referencia):
    """
    Para cada jogo simulado, calcula score pela média dos modelos carregados.
    Retorna DataFrame com 'Jogo' e 'Score'.
    """
    resultados = []
    for idx, jogo in enumerate(jogos):
        X = extrair_features_para_jogo(jogo, df_referencia)
        # Prever probabilidades para classe "1"
        prob_rf = modelos[0].predict_proba(X)[0][1]
        prob_gb = modelos[1].predict_proba(X)[0][1]
        score = (prob_rf + prob_gb) / 2  # média simples

        resultados.append({
            "Jogo": jogo,
            "Score": score
        })

        if (idx+1) % 1000 == 0:
            logging.info(f"Pontuados {idx+1} jogos...")

    df_result = pd.DataFrame(resultados)
    return df_result


def salvar_resultados(df_top):
    os.makedirs(PASTA_SAIDA, exist_ok=True)

    # Salvar Excel
    df_excel = df_top.copy()
    # Converter tupla para string formatada
    df_excel["Jogo"] = df_excel["Jogo"].apply(lambda x: ", ".join(str(n) for n in x))
    df_excel.to_excel(ARQUIVO_EXCEL, index=False)
    logging.info(f"Hipóteses salvas em Excel: {ARQUIVO_EXCEL}")

    # Salvar TXT
    with open(ARQUIVO_TXT, "w") as f:
        for idx, row in df_top.iterrows():
            f.write(f"Jogo {idx+1}: {', '.join(str(n) for n in row['Jogo'])} | Score: {row['Score']:.4f}\n")
    logging.info(f"Hipóteses salvas em TXT: {ARQUIVO_TXT}")


def main():
    logging.info("\n" + "="*50 + "\n🎯 Etapa 5: Gerar Hipóteses Preditivas\n" + "="*50)

    # Carregar modelos treinados
    rf, gb = carregar_modelos()
    if rf is None or gb is None:
        return

    # Carregar dataset referência (para estrutura de features)
    # Aqui use o arquivo pré-processado para obter as colunas corretas
    df_ref = pd.read_pickle(os.path.join("dados_processados", "dados_final.pkl"))

    # Gerar jogos simulados
    jogos = gerar_possiveis_jogos()

    # Pontuar jogos com os modelos
    df_resultados = pontuar_jogos(jogos, (rf, gb), df_ref.drop(columns=["Resultado", "Alvo"], errors="ignore").select_dtypes(include=["int64","float64"]))

    # Selecionar top 3 melhores jogos
    df_top = df_resultados.sort_values(by="Score", ascending=False).head(3).reset_index(drop=True)

    logging.info("Top 3 jogos preditos:")
    for idx, row in df_top.iterrows():
        logging.info(f"{idx+1}: {row['Jogo']} | Score: {row['Score']:.4f}")

    # Salvar resultados
    salvar_resultados(df_top)

    logging.info("✅ Etapa 5 concluída com sucesso!")


if __name__ == "__main__":
    main()
