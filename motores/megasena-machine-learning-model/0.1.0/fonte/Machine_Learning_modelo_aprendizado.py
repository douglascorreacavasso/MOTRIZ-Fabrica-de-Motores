# Machine_Learning_modelo_aprendizado.py

import pandas as pd
import numpy as np
import os
import logging
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
import joblib

ARQUIVO_ENTRADA = os.path.join("dados_processados", "dados_final.pkl")
PASTA_MODELOS = "modelos"
os.makedirs(PASTA_MODELOS, exist_ok=True)

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")


def carregar_dados():
    if not os.path.exists(ARQUIVO_ENTRADA):
        logging.error(f"❌ Arquivo não encontrado: {ARQUIVO_ENTRADA}")
        return None
    df = pd.read_pickle(ARQUIVO_ENTRADA)
    logging.info(f"✔️ Dados carregados: {df.shape[0]} linhas, {df.shape[1]} colunas.")
    return df


def preparar_dados(df):
    logging.info("🔧 Preparando dados para treino...")

    # Defina um rótulo artificial de exemplo: se a Soma_Total está no top 10% como "1"
    threshold = df["Soma_Total"].quantile(0.9)
    df["Alvo"] = df["Soma_Total"].apply(lambda x: 1 if x >= threshold else 0)

    X = df.drop(columns=["Resultado", "Alvo"], errors="ignore")
    X = X.select_dtypes(include=["int64", "float64"]).copy()  # apenas colunas numéricas
    y = df["Alvo"]

    return train_test_split(X, y, test_size=0.3, random_state=42)


def treinar_modelo(modelo, nome, X_train, X_test, y_train, y_test):
    logging.info(f"🚀 Treinando modelo {nome}...")
    modelo.fit(X_train, y_train)
    y_pred = modelo.predict(X_test)

    logging.info(f"📈 Avaliação do {nome}:")
    logging.info("\n" + classification_report(y_test, y_pred))

    caminho_modelo = os.path.join(PASTA_MODELOS, f"{nome}.pkl")
    joblib.dump(modelo, caminho_modelo)
    logging.info(f"💾 Modelo salvo: {caminho_modelo}")


def analisar_importancia(modelo, X):
    importancia = modelo.feature_importances_
    colunas = X.columns
    importancias = sorted(zip(colunas, importancia), key=lambda x: x[1], reverse=True)

    logging.info("\n🌟 Top 20 features mais importantes:")
    for nome, valor in importancias[:20]:
        logging.info(f"{nome}: {valor:.4f}")


def main():
    logging.info("\n" + "=" * 50 + "\n🤖 Etapa 4: Aprendizado de Máquina\n" + "=" * 50)

    df = carregar_dados()
    if df is None:
        return

    X_train, X_test, y_train, y_test = preparar_dados(df)

    modelos = {
        "RandomForest": RandomForestClassifier(n_estimators=100, random_state=42),
        "GradientBoosting": GradientBoostingClassifier(n_estimators=100, learning_rate=0.1, random_state=42),
    }

    for nome, modelo in modelos.items():
        treinar_modelo(modelo, nome, X_train, X_test, y_train, y_test)
        analisar_importancia(modelo, X_train)

    logging.info("✅ Etapa 4 concluída com sucesso!")


if __name__ == "__main__":
    main()
