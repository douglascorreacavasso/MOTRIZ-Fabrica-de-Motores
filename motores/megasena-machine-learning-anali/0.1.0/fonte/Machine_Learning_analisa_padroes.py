# Machine_Learning_analisa_padroes.py

import pandas as pd
import os
import logging
import matplotlib.pyplot as plt
import seaborn as sns

# Caminho para os dados pré-processados
ARQUIVO_ENTRADA = os.path.join("dados_processados", "dados_final.pkl")
PASTA_SAIDA = "relatorios_analise"
os.makedirs(PASTA_SAIDA, exist_ok=True)

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")


def carregar_dados():
    if not os.path.exists(ARQUIVO_ENTRADA):
        logging.error(f"❌ Arquivo não encontrado: {ARQUIVO_ENTRADA}")
        return None
    df = pd.read_pickle(ARQUIVO_ENTRADA)
    logging.info(f"✔️ Dados carregados: {df.shape[0]} linhas, {df.shape[1]} colunas.")
    return df


def analisar_distribuicao_soma(df):
    if 'Soma_Total' not in df.columns:
        logging.warning("⚠️ Coluna 'Soma_Total' não encontrada. Pulando análise de soma.")
        return

    plt.figure(figsize=(10, 5))
    sns.histplot(df['Soma_Total'], bins=30, kde=True, color='skyblue')
    plt.title("Distribuição da Soma dos Números Sorteados")
    plt.xlabel("Soma")
    plt.ylabel("Frequência")
    caminho = os.path.join(PASTA_SAIDA, "distribuicao_soma_total.png")
    plt.savefig(caminho)
    plt.close()
    logging.info(f"📊 Gráfico de distribuição de soma salvo: {caminho}")


def correlacoes_principais(df):
    # Filtrar apenas colunas numéricas
    df_numerico = df.select_dtypes(include=['int64', 'float64'])

    if df_numerico.empty:
        logging.warning("⚠️ Nenhuma coluna numérica encontrada para correlação.")
        return

    corr = df_numerico.corr()

    # Salvar gráfico de calor
    plt.figure(figsize=(18, 14))
    sns.heatmap(corr, cmap="coolwarm", center=0)
    plt.title("Mapa de Correlação entre Variáveis Numéricas")
    caminho = os.path.join(PASTA_SAIDA, "correlacoes.png")
    plt.savefig(caminho)
    plt.close()
    logging.info(f"📊 Mapa de correlação salvo: {caminho}")


def analisar_pares_impares(df):
    if 'Qtd_Pares' not in df.columns:
        logging.warning("⚠️ Coluna 'Qtd_Pares' não encontrada.")
        return

    plt.figure(figsize=(6, 4))
    sns.countplot(x='Qtd_Pares', data=df, palette="viridis")
    plt.title("Distribuição de Quantidade de Pares por Sorteio")
    plt.xlabel("Quantidade de Pares")
    plt.ylabel("Frequência")
    caminho = os.path.join(PASTA_SAIDA, "quantidade_pares.png")
    plt.savefig(caminho)
    plt.close()
    logging.info(f"📊 Gráfico de quantidade de pares salvo: {caminho}")


def detectar_padroes_temporais(df):
    if 'Concurso' not in df.columns:
        logging.warning("⚠️ Coluna 'Concurso' não encontrada.")
        return

    df_ordenado = df.sort_values('Concurso')
    if 'Soma_Total' in df.columns:
        plt.figure(figsize=(12, 4))
        plt.plot(df_ordenado['Concurso'], df_ordenado['Soma_Total'], marker='o', linestyle='-')
        plt.title("Evolução da Soma dos Números ao Longo do Tempo")
        plt.xlabel("Concurso")
        plt.ylabel("Soma")
        caminho = os.path.join(PASTA_SAIDA, "soma_temporal.png")
        plt.savefig(caminho)
        plt.close()
        logging.info(f"📈 Gráfico temporal da soma salvo: {caminho}")


def gerar_estatisticas_gerais(df):
    resumo = df.describe(include='all')
    caminho = os.path.join(PASTA_SAIDA, "resumo_estatistico.xlsx")
    resumo.to_excel(caminho)
    logging.info(f"📄 Estatísticas descritivas salvas em: {caminho}")


def main():
    logging.info("\n" + "=" * 50 + "\n🔍 Etapa 3: Análise de Padrões\n" + "=" * 50)

    df = carregar_dados()
    if df is None:
        return

    analisar_distribuicao_soma(df)
    analisar_pares_impares(df)
    detectar_padroes_temporais(df)
    correlacoes_principais(df)
    gerar_estatisticas_gerais(df)

    logging.info("✅ Etapa 3 concluída. Relatórios disponíveis na pasta 'relatorios_analise'.")


if __name__ == "__main__":
    main()
