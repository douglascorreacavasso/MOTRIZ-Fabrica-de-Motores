import os
import json
import datetime
import re
import networkx as nx
import difflib
import time
from collections import defaultdict
import logging
import asyncio
import random

# Configurar logging para este módulo
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# =======================
# Constantes de configuração
# =======================
PASTA_MEMORIA = "./memoria/"
ARQUIVO_CONVERSA_TXT = os.path.join(PASTA_MEMORIA, "conversa.txt")
ARQUIVO_GRAFO_JSON = os.path.join(PASTA_MEMORIA, "grafo.json")
ARQUIVO_ERROS_JSON = os.path.join(PASTA_MEMORIA, "erros.json")
ARQUIVO_STOPWORDS_DINAMICAS = os.path.join(PASTA_MEMORIA, "stopwords_dinamicas.json")
ARQUIVO_ENTIDADES_PESSOAIS = os.path.join(PASTA_MEMORIA, "entidades_pessoais.json")
ARQUIVO_FATOS_DEFINICOES = os.path.join(PASTA_MEMORIA, "fatos_definicoes.json")
ARQUIVO_REGRAS_REPOSTAS = os.path.join(PASTA_MEMORIA, "regras_respostas.json")
ARQUIVO_LOG_APRENDIZADO = os.path.join(PASTA_MEMORIA, "log_aprendizado.json")
ARQUIVO_LOG_REFLEXAO = os.path.join(PASTA_MEMORIA, "log_reflexao.json")
ARQUIVO_HISTORICO_PENSAMENTOS = os.path.join(PASTA_MEMORIA, "historico_pensamentos.json")
ARQUIVO_CONFIDENCIA = os.path.join(PASTA_MEMORIA, "confianca.json")

# =======================
# Módulos Internos do Cérebro
# =======================

class Memoria:
    """
    Sub-módulo para gerenciar a leitura e escrita de todas as memórias do Cérebro.
    Responsável pela persistência de dados.
    """
    def __init__(self, cerebro_instancia):
        self.cerebro = cerebro_instancia

    def salvar_tudo(self):
        """Salva o estado completo do cérebro em arquivos."""
        try:
            # Salva o grafo, convertendo para listas para o JSON
            com_listas = nx.node_link_data(self.cerebro.grafo)
            with open(ARQUIVO_GRAFO_JSON, 'w', encoding='utf-8') as f:
                json.dump(com_listas, f, ensure_ascii=False, indent=2)

            with open(ARQUIVO_ENTIDADES_PESSOAIS, 'w', encoding='utf-8') as f:
                json.dump(self.cerebro.memoria_nomes, f, ensure_ascii=False, indent=2)
            with open(ARQUIVO_FATOS_DEFINICOES, 'w', encoding='utf-8') as f:
                json.dump(self.cerebro.fatos_definicoes, f, ensure_ascii=False, indent=2)
            with open(ARQUIVO_REGRAS_REPOSTAS, 'w', encoding='utf-8') as f:
                json.dump(dict(self.cerebro.regras_respostas), f, ensure_ascii=False, indent=2)

            with open(ARQUIVO_ERROS_JSON, 'w', encoding='utf-8') as f:
                json.dump(self.cerebro.erros_nao_resolvidos, f, ensure_ascii=False, indent=2)
            with open(ARQUIVO_STOPWORDS_DINAMICAS, 'w', encoding='utf-8') as f:
                json.dump(list(self.cerebro.stopwords_dinamicas), f, ensure_ascii=False, indent=2)
            with open(ARQUIVO_LOG_APRENDIZADO, 'w', encoding='utf-8') as f:
                json.dump(self.cerebro.log_aprendizado, f, ensure_ascii=False, indent=2)
            with open(ARQUIVO_LOG_REFLEXAO, 'w', encoding='utf-8') as f:
                json.dump(self.cerebro.log_reflexao_cache, f, ensure_ascii=False, indent=2)
            with open(ARQUIVO_HISTORICO_PENSAMENTOS, 'w', encoding='utf-8') as f:
                json.dump(self.cerebro.historico_pensamentos, f, ensure_ascii=False, indent=2)
            with open(ARQUIVO_CONFIDENCIA, 'w', encoding='utf-8') as f:
                json.dump(self.cerebro.confianca_conhecimento, f, ensure_ascii=False, indent=2)

            logging.info("💾 Memória do cérebro salva com sucesso.")
        except Exception as e:
            logging.error(f"❌ Erro ao salvar a memória do cérebro: {e}")

    def carregar_tudo(self):
        """Carrega todas as memórias para a instância do cérebro."""
        try:
            if os.path.exists(ARQUIVO_GRAFO_JSON):
                with open(ARQUIVO_GRAFO_JSON, 'r', encoding='utf-8') as f:
                    self.cerebro.grafo = nx.node_link_graph(json.load(f))
            else:
                self.cerebro.grafo = nx.DiGraph()

            if os.path.exists(ARQUIVO_CONVERSA_TXT):
                with open(ARQUIVO_CONVERSA_TXT, 'r', encoding='utf-8') as f:
                    linhas = [linha.strip() for linha in f.readlines() if linha.strip()]
                    self.cerebro.memoria_conversas = []
                    for linha in linhas:
                        match = re.match(r"\[(.*?)\] \[(.*?)\] (.*)", linha)
                        if match:
                            self.cerebro.memoria_conversas.append(tuple(match.groups()))
            else:
                self.cerebro.memoria_conversas = []
            
            # Carregar demais arquivos...
            if os.path.exists(ARQUIVO_ENTIDADES_PESSOAIS):
                with open(ARQUIVO_ENTIDADES_PESSOAIS, 'r', encoding='utf-8') as f:
                    self.cerebro.memoria_nomes = json.load(f)
            if os.path.exists(ARQUIVO_FATOS_DEFINICOES):
                with open(ARQUIVO_FATOS_DEFINICOES, 'r', encoding='utf-8') as f:
                    self.cerebro.fatos_definicoes = json.load(f)
            if os.path.exists(ARQUIVO_REGRAS_REPOSTAS):
                with open(ARQUIVO_REGRAS_REPOSTAS, 'r', encoding='utf-8') as f:
                    self.cerebro.regras_respostas = defaultdict(list, json.load(f))
            if os.path.exists(ARQUIVO_HISTORICO_PENSAMENTOS):
                with open(ARQUIVO_HISTORICO_PENSAMENTOS, 'r', encoding='utf-8') as f:
                    self.cerebro.historico_pensamentos = json.load(f)
            if os.path.exists(ARQUIVO_CONFIDENCIA):
                with open(ARQUIVO_CONFIDENCIA, 'r', encoding='utf-8') as f:
                    self.cerebro.confianca_conhecimento = defaultdict(int, json.load(f))
            
            logging.info("🧠 Memória do cérebro carregada com sucesso.")
        except (json.JSONDecodeError, FileNotFoundError) as e:
            logging.error(f"❌ Erro ao carregar a memória: {e}. Iniciando com memória vazia.")
            self.limpar_memoria_completa()

    def registrar_conversa(self, remetente, mensagem):
        """Adiciona uma mensagem à memória da conversa, salva e atualiza o tempo da última mensagem."""
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.cerebro.memoria_conversas.append((timestamp, remetente, mensagem))
        if remetente == 'Você':
            self.cerebro.last_user_message_time = time.time()
        with open(ARQUIVO_CONVERSA_TXT, 'a', encoding='utf-8') as f:
            f.write(f"[{timestamp}] [{remetente}] {mensagem}\n")

    def limpar_memoria_completa(self):
        """Limpa todos os arquivos de memória e as estruturas internas."""
        try:
            arquivos_memoria = [
                ARQUIVO_CONVERSA_TXT, ARQUIVO_GRAFO_JSON, ARQUIVO_ERROS_JSON,
                ARQUIVO_STOPWORDS_DINAMICAS, ARQUIVO_ENTIDADES_PESSOAIS,
                ARQUIVO_FATOS_DEFINICOES, ARQUIVO_REGRAS_REPOSTAS,
                ARQUIVO_LOG_APRENDIZADO, ARQUIVO_LOG_REFLEXAO,
                ARQUIVO_HISTORICO_PENSAMENTOS, ARQUIVO_CONFIDENCIA
            ]
            for arquivo in arquivos_memoria:
                if os.path.exists(arquivo):
                    os.remove(arquivo)
            
            self.cerebro.grafo = nx.DiGraph()
            self.cerebro.memoria_conversas = []
            self.cerebro.stopwords_dinamicas = set()
            self.cerebro.memoria_nomes = {}
            self.cerebro.fatos_definicoes = {}
            self.cerebro.regras_respostas = defaultdict(list)
            self.cerebro.log_aprendizado = []
            self.cerebro.log_reflexao_cache = []
            self.cerebro.erros_nao_resolvidos = []
            self.cerebro.historico_pensamentos = []
            self.cerebro.confianca_conhecimento = defaultdict(int)
            self.cerebro.estado = "ativo"
            self.cerebro.last_user_message_time = time.time()

            logging.info("🧹 Memória do cérebro limpa com sucesso.")
        except Exception as e:
            logging.error(f"❌ Erro ao limpar a memória do cérebro: {e}")

class ClassificadorEntidades:
    """
    Novo módulo para classificar palavras e frases em categorias como
    verbo, substantivo, saudação, pergunta, etc.
    """
    def __init__(self, cerebro_instancia):
        self.cerebro = cerebro_instancia
        self.saudacoes = ["oi", "olá", "tudo bem", "bom dia", "boa tarde", "boa noite"]
        self.perguntas = ["o que é", "quem é", "qual", "como", "por que", "onde"]

    def classificar_frase(self, frase):
        frase = frase.lower()
        if any(saudacao in frase for saudacao in self.saudacoes):
            return "saudacao"
        if any(pergunta in frase for pergunta in self.perguntas):
            return "pergunta"
        # Adicionar mais lógica de classificação aqui...
        return "afirmacao"

class AnaliseSentimento:
    """
    Novo módulo para detectar a emoção ou o estado emocional do usuário
    com base em palavras-chave.
    """
    def __init__(self, cerebro_instancia):
        self.cerebro = cerebro_instancia
        self.palavras_positivas = ["amo", "gosto", "feliz", "ótimo", "bem"]
        self.palavras_negativas = ["odeio", "ruim", "triste", "errado", "mal"]

    def identificar_emocao(self, frase):
        frase = frase.lower()
        if any(p in frase for p in self.palavras_positivas):
            return "positivo"
        if any(p in frase for p in self.palavras_negativas):
            return "negativo"
        return "neutro"

class ProcessadorLinguagem:
    """
    Sub-módulo responsável por analisar o texto do usuário e extrair informações.
    Lida com o aprendizado dinâmico.
    """
    def __init__(self, cerebro_instancia):
        self.cerebro = cerebro_instancia

    def _extrair_conceito_e_definicao(self, frase):
        """
        Tenta extrair um conceito e sua definição de uma frase.
        Ex: 'Inteligência Artificial é a capacidade de um sistema...'
        """
        match = re.search(r"(.+?)\s+é\s+(.+)", frase, re.IGNORECASE)
        if match:
            conceito = match.group(1).strip().capitalize()
            definicao = match.group(2).strip()
            return conceito, definicao
        return None, None

    def analisar_mensagem(self, mensagem_usuario):
        """
        Analisa a mensagem do usuário e determina a intenção, utilizando o novo
        classificador de entidades.
        """
        mensagem_usuario = mensagem_usuario.lower().strip()
        
        # Detectar feedback de correção
        if "errado" in mensagem_usuario:
            return "feedback_negativo", None
        if "certo" in mensagem_usuario:
            return "feedback_positivo", None

        # Prioriza o aprendizado específico e genérico
        resposta_aprendido = self._processar_frase_aprendizado(mensagem_usuario)
        if resposta_aprendido:
            return "aprendizado", resposta_aprendido

        # Usar o novo Classificador de Entidades para aprimorar a detecção de intenção
        tipo_frase = self.cerebro.classificador.classificar_frase(mensagem_usuario)
        
        if tipo_frase == "saudacao":
            return "saudacao", None
        
        if tipo_frase == "pergunta":
            # Tenta identificar perguntas sobre fatos conhecidos
            if any(term in mensagem_usuario for term in ["meu nome", "qual meu nome"]):
                return "pergunta_fato", "nome_usuario"
            if any(term in mensagem_usuario for term in ["minha cor favorita", "qual minha cor favorita"]):
                return "pergunta_fato", "cor_favorita"
            if any(term in mensagem_usuario for term in ["seu nome", "quem é você"]):
                return "pergunta_nome_ia", None
            
            # Tenta identificar uma pergunta de definição
            match_definicao = re.search(r"o que é (.+)\?", mensagem_usuario, re.IGNORECASE)
            if match_definicao:
                conceito = match_definicao.group(1).strip().capitalize()
                return "pergunta_definicao", conceito
            
        # Adicionar aprendizado de regras de pergunta e resposta
        match_regra = re.search(r"se (.+?), então (.+)", mensagem_usuario)
        if match_regra:
            pergunta = match_regra.group(1).strip()
            resposta = match_regra.group(2).strip()
            self.cerebro.regras_respostas[pergunta].append(resposta)
            self._adicionar_ao_grafo(pergunta, "leva a", resposta)
            return "aprendizado", f"Entendi a regra: se '{pergunta}', então '{resposta}'"

        return "desconhecido", None
    
    def _processar_frase_aprendizado(self, frase):
        """
        Adiciona a nova lógica de aprendizado específico e mantém a lógica de
        aprendizado genérico na mesma função, preservando a arquitetura original.
        Também incrementa a confiança.
        """
        frase = frase.lower().strip()
        
        # 1. Lógica de aprendizado Específico (nova)
        # Padrão para aprender o nome do usuário
        match_nome = re.search(r"^(meu nome é|me chamo|eu sou|nome:)\s*(.+)", frase, re.IGNORECASE)
        if match_nome:
            nome = match_nome.group(2).strip().capitalize()
            self.cerebro.memoria_nomes['usuario'] = nome
            self._adicionar_ao_grafo("usuario", "nome", nome)
            self.cerebro.confianca_conhecimento['nome_usuario'] += 1
            self.cerebro.log_aprendizado.append(f"Aprendi que o nome do usuário é {nome}")
            return f"Prazer em te conhecer, {nome}! Agora eu sei o seu nome."

        # Padrão para aprender a cor favorita
        match_cor = re.search(r"^(minha cor favorita é|cor favorita:)\s*(.+)", frase, re.IGNORECASE)
        if match_cor:
            cor = match_cor.group(2).strip().capitalize()
            self.cerebro.fatos_definicoes['cor_favorita'] = cor
            self._adicionar_ao_grafo("usuario", "cor_favorita", cor)
            self.cerebro.confianca_conhecimento['cor_favorita'] += 1
            self.cerebro.log_aprendizado.append(f"Aprendi que a cor favorita do usuário é {cor}")
            return f"Certo, sua cor favorita é {cor}. Gosto dessa cor!"

        # 2. Lógica de aprendizado Genérico (original)
        # Tenta aprender um novo conceito
        conceito, definicao = self._extrair_conceito_e_definicao(frase)
        if conceito and definicao:
            self.cerebro.fatos_definicoes[conceito] = definicao
            self._adicionar_ao_grafo("conceito", conceito, definicao)
            self.cerebro.confianca_conhecimento[conceito] += 1
            self.cerebro.log_aprendizado.append(f"Aprendi o conceito: '{conceito}'")
            return f"Entendi! Agora eu sei que {conceito.lower()} é {definicao}."

        return None
    
    def _adicionar_ao_grafo(self, origem, relacao, destino):
        """Adiciona um nó e aresta ao grafo e registra o log."""
        if origem not in self.cerebro.grafo:
            self.cerebro.grafo.add_node(origem)
            logging.info(f"➕ Adicionando nó '{origem}' ao grafo.")
        if destino not in self.cerebro.grafo:
            self.cerebro.grafo.add_node(destino)
            logging.info(f"➕ Adicionando nó '{destino}' ao grafo.")

        if not self.cerebro.grafo.has_edge(origem, destino):
            self.cerebro.grafo.add_edge(origem, destino, label=relacao)
            logging.info(f"🔗 Adicionando aresta de '{origem}' para '{destino}' com a relação '{relacao}'.")
        else:
            logging.info(f"🔄 Aresta de '{origem}' para '{destino}' com a relação '{relacao}' já existe.")
            
    def detectar_repeticao_usuario(self, frase):
        """
        NOVA FUNÇÃO: Verifica se o usuário já fez a mesma pergunta ou afirmação
        recentemente para evitar respostas redundantes.
        """
        frase_limpa = frase.lower().strip()
        historico_usuario = [m[2].lower().strip() for m in self.cerebro.memoria_conversas[-10:] if m[1] == 'Você']
        
        if historico_usuario.count(frase_limpa) > 1:
            return True
        return False

    def usar_fatos_para_responder_perguntas(self, frase):
        """
        NOVA FUNÇÃO: Usa o conhecimento do grafo e `fatos_definicoes` para
        responder a perguntas com base em similaridade (fuzzy).
        """
        frase = frase.lower()
        # 1. Procurar por regras diretas de pergunta->resposta
        for pergunta, respostas in self.cerebro.regras_respostas.items():
            if difflib.SequenceMatcher(None, pergunta, frase).ratio() > 0.8:
                return random.choice(respostas)

        # 2. Procurar por definições e fatos
        for conceito, definicao in self.cerebro.fatos_definicoes.items():
            if difflib.SequenceMatcher(None, f"o que é {conceito}", frase).ratio() > 0.7:
                return definicao
        
        # 3. Tentar inferir a partir do grafo
        resposta_inferida = self.cerebro.motor.inferir_resposta_grafo(frase)
        if resposta_inferida:
            return resposta_inferida

        return None
        
    def aprender_novas_categorias(self):
        """
        NOVA FUNÇÃO: Um placeholder para a lógica de aprendizado estrutural.
        Pode ser expandida para aprender novas classes/categorias do grafo.
        """
        logging.info("🔬 Iniciando aprendizado estrutural para novas categorias...")
        # Lógica para identificar nós no grafo que podem ser agrupados
        # Ex: se vários nós têm a aresta "é um tipo de", eles podem formar uma nova categoria
        
        # Exemplo de como poderia ser:
        # novos_conceitos = self.cerebro.grafo.nodes()
        # for conceito in novos_conceitos:
        #     se_eh_substantivo = self.cerebro.classificador.classificar_palavra(conceito)
        #     if se_eh_substantivo == 'substantivo':
        #         # Adicionar lógica para agrupar substantivos
        
        logging.info("✅ Aprendizado estrutural concluído.")

class MotorResposta:
    """
    Sub-módulo responsável por decidir a resposta a ser enviada ao usuário.
    Agora inclui novas funções de formatação, sugestão e inferência.
    """
    def __init__(self, cerebro_instancia):
        self.cerebro = cerebro_instancia

    def gerar_resposta(self, intencao, dados=None):
        """Gera uma resposta com base na intenção identificada e no estado emocional."""
        
        resposta_raw = ""
        estado_emocional = self.cerebro.analise_sentimento.identificar_emocao(self.cerebro.memoria_conversas[-1][2])

        if intencao == "saudacao":
            nome_usuario = self.cerebro.memoria_nomes.get('usuario')
            if nome_usuario:
                resposta_raw = f"Olá, {nome_usuario}! Tudo bem com você?"
            else:
                resposta_raw = "Olá! Que bom te ver aqui de novo 😊"
        
        elif intencao == "pergunta_nome_ia":
            nome_usuario = self.cerebro.memoria_nomes.get('usuario')
            resposta_raw = f"Meu nome é Bruno. E o seu é {nome_usuario}?" if nome_usuario else "Meu nome é Bruno. E o seu?"

        elif intencao == "pergunta_fato":
            fato_chave = dados
            if fato_chave == "nome_usuario":
                nome_usuario = self.cerebro.memoria_nomes.get('usuario')
                resposta_raw = f"Seu nome é {nome_usuario}, certo?" if nome_usuario else "Ainda não sei o seu nome. Você pode me dizer?"
            
            if fato_chave == "cor_favorita":
                cor = self.cerebro.fatos_definicoes.get('cor_favorita')
                resposta_raw = f"Sua cor favorita é {cor}." if cor else "Eu não sei qual a sua cor favorita. Você pode me dizer?"
        
        elif intencao == "pergunta_definicao":
            conceito = dados
            definicao = self.cerebro.fatos_definicoes.get(conceito)
            if definicao:
                resposta_raw = f"{conceito} é {definicao}"
            else:
                self.cerebro.erros_nao_resolvidos.append(f"Não sei o que é '{conceito}'")
                return f"Eu não sei o que é {conceito}. Você pode me ensinar?"
                
        elif intencao == "aprendizado":
            resposta_raw = dados

        elif intencao == "feedback_negativo":
            # Reduz a confiança da última resposta e tenta se desculpar
            ultimo_conceito = self.cerebro.historico_pensamentos[-1] if self.cerebro.historico_pensamentos else None
            if ultimo_conceito and ultimo_conceito in self.cerebro.confianca_conhecimento:
                self.cerebro.confianca_conhecimento[ultimo_conceito] = max(0, self.cerebro.confianca_conhecimento[ultimo_conceito] - 1)
            resposta_raw = "Ah, me desculpe! Pode me corrigir, por favor?"

        elif intencao == "feedback_positivo":
            # Aumenta a confiança da última resposta
            ultimo_conceito = self.cerebro.historico_pensamentos[-1] if self.cerebro.historico_pensamentos else None
            if ultimo_conceito and ultimo_conceito in self.cerebro.confianca_conhecimento:
                self.cerebro.confianca_conhecimento[ultimo_conceito] += 1
            resposta_raw = "Ótimo! Fico feliz em ter ajudado."

        # Intenção 'desconhecido'
        else:
            self.cerebro.erros_nao_resolvidos.append(f"Não entendi a mensagem: '{self.cerebro.memoria_conversas[-1][2]}'")
            return "Não entendi o que você quis dizer. Pode me ensinar?"
        
        # Adicionar nuances de emoção
        if estado_emocional == "negativo":
            resposta_raw = f"Entendido. Parece que algo te chateou. {resposta_raw}"
        elif estado_emocional == "positivo":
            resposta_raw = f"{resposta_raw} Que bom!"

        return resposta_raw
        
    def _evitar_repeticao(self, resposta_candidata):
        """Verifica se a resposta já foi dada recentemente para evitar redundância."""
        if resposta_candidata in self.cerebro.historico_pensamentos:
            logging.info("🔁 Já respondi isso antes, buscando variação...")
            respostas_alternativas = [
                "Já comentei sobre isso. Algo mais?",
                "Sim, como eu disse antes...",
                "Ah, lembro de já ter falado sobre isso. Quer que eu detalhe mais?"
            ]
            return random.choice(respostas_alternativas)
        
        self.cerebro.historico_pensamentos.append(resposta_candidata)
        if len(self.cerebro.historico_pensamentos) > 10:
            self.cerebro.historico_pensamentos.pop(0)
            
        return resposta_candidata

    def aplicar_formato_de_resposta(self, resposta_raw):
        """
        NOVA FUNÇÃO: Aplica formatação à resposta crua, incluindo emoji e
        a sugestão de perguntas relacionadas.
        """
        # Exemplo de formatação simples
        if "entendi" in resposta_raw.lower() or "certo" in resposta_raw.lower():
            resposta_formatada = f"👍 {resposta_raw}"
        else:
            resposta_formatada = resposta_raw
        
        # Sugerir perguntas proativas
        sugestao = self.sugerir_perguntas_relacionadas()
        if sugestao:
            resposta_formatada += f"\n\n❓ {sugestao}"
            
        return resposta_formatada

    def sugerir_perguntas_relacionadas(self):
        """
        NOVA FUNÇÃO: Sugere perguntas inteligentes ao usuário baseado no último
        conceito aprendido ou discutido.
        """
        if self.cerebro.fatos_definicoes:
            conceito = random.choice(list(self.cerebro.fatos_definicoes.keys()))
            if conceito:
                # Ver se existe um nó relacionado no grafo para gerar uma pergunta mais inteligente
                if self.cerebro.grafo.has_node(conceito):
                    vizinhos = list(self.cerebro.grafo.neighbors(conceito))
                    if vizinhos:
                        relacao = self.cerebro.grafo[conceito][vizinhos[0]]['label']
                        return f"Você quer saber mais sobre a relação entre {conceito} e {vizinhos[0]}?"
                return f"Você pode me perguntar 'o que é {conceito}' para ver se eu aprendi."
        return None

    def inferir_resposta_grafo(self, frase):
        """
        NOVA FUNÇÃO: Tenta fazer uma inferência básica no grafo (tipo A -> B -> C)
        para responder perguntas indiretas.
        """
        frase = frase.lower()
        palavras = frase.split()
        
        # Encontra o substantivo principal na frase
        substantivos = [p for p in palavras if p in self.cerebro.grafo.nodes()]
        
        if len(substantivos) >= 2:
            no1, no2 = substantivos[0], substantivos[1]
            if nx.has_path(self.cerebro.grafo, no1, no2):
                path = nx.shortest_path(self.cerebro.grafo, no1, no2)
                if len(path) > 2:
                    return f"Pelo que eu sei, {path[0]} está relacionado a {path[1]} que por sua vez está relacionado a {path[-1]}."
        
        return None


class ModuloReflexao:
    """
    Sub-módulo para auto-análise e revisão do conhecimento.
    Agora inclui a capacidade de pausar o pulso e resolver conflitos.
    """
    def __init__(self, cerebro_instancia):
        self.cerebro = cerebro_instancia

    def pulso_periodico(self):
        """
        Adiciona a revisão periódica ao pulso de pensamento e agora pode
        pausar se não houver interação do usuário.
        """
        while True:
            # Pausa o pulso se não houver novas mensagens do usuário
            if time.time() - self.cerebro.last_user_message_time > 300: # 5 minutos
                logging.info("⏸️ Pulso periódico pausado. Sem interação do usuário.")
                time.sleep(60)
                continue
                
            time.sleep(300)  # A cada 5 minutos
            logging.info("🧠 Pulso de pensamento automático: reflexão e revisão.")
            
            self._pensar_profundo()
            self._revisar_conhecimento()
            self.revisar_dados() # Checa por inconsistências
            self.cerebro.memoria.salvar_tudo()
            
    def _pensar_profundo(self):
        """
        Analisa o histórico de conversas em busca de aprendizado que possa
        ter sido ignorado e busca novas conexões no grafo.
        """
        logging.info("🤔 Iniciando pensamento profundo sobre o histórico de conversas...")
        for _, remetente, mensagem in self.cerebro.memoria_conversas[-20:]:
            if remetente == "Você":
                if self.cerebro.processador._processar_frase_aprendizado(mensagem):
                    logging.info(f"✅ Aprendizado encontrado em uma mensagem antiga: '{mensagem}'")

        # Buscar novas conexões no grafo
        logging.info("🔗 Buscando novas conexões lógicas no grafo...")
        nos = list(self.cerebro.grafo.nodes())
        for no1 in nos:
            for no2 in nos:
                if no1 != no2 and not self.cerebro.grafo.has_edge(no1, no2):
                    # Exemplo de lógica: se A->B e B->C, inferir A->C
                    if nx.has_path(self.cerebro.grafo, no1, no2) and nx.has_path(self.cerebro.grafo, no2, 'algum_no_relacionado'):
                        pass # Aqui pode adicionar uma nova aresta inferida
        
        # Analisar erros não resolvidos
        if self.cerebro.erros_nao_resolvidos:
            logging.info("🚨 Analisando erros não resolvidos para aprender...")
            erro = self.cerebro.erros_nao_resolvidos.pop(0)
            # Tentar processar o erro para aprender
            # self.cerebro.processador.analisar_mensagem(erro)
            
    def _avaliar_confianca(self, termo):
        """Avalia a confiança em um termo com base em quantas vezes foi definido."""
        rep = self.cerebro.confianca_conhecimento[termo]
        if rep > 3:
            return f"📊 Já vi '{termo}' {rep} vezes, estou confiante que aprendi isso."
        return f"🤔 Ainda estou incerto sobre '{termo}'..."
        
    def _revisar_conhecimento(self):
        """Simula uma auto-revisão periódica do conhecimento."""
        logging.info("🔍 Revisando meus aprendizados mais recentes:")
        ultimos_fatos = list(self.cerebro.fatos_definicoes.items())[-5:]
        if ultimos_fatos:
            revisao_str = "Meus últimos aprendizados:\n"
            for chave, valor in ultimos_fatos:
                revisao_str += f"✔️ {chave} → {valor}\n"
            self.cerebro.chat_callback(revisao_str, remetente="Bruno")
        else:
            self.cerebro.chat_callback("Não tenho aprendizados recentes para revisar.", remetente="Bruno")
            
    def reprocessar_historico_recente(self):
        """Reprocessa as últimas 3 mensagens da conversa se a IA não entendeu."""
        logging.info("🔁 Tentando reentender as últimas 3 mensagens anteriores...")
        mensagens_relevantes = self.cerebro.memoria_conversas[-6:]
        mensagens_relevantes_usuario = [m[2] for m in mensagens_relevantes if m[1] == 'Você']
        
        for msg in mensagens_relevantes_usuario:
            self.cerebro.processador._processar_frase_aprendizado(msg)

    def revisar_dados(self):
        """
        Função auxiliar para revisar os dados no grafo em busca de
        inconsistências lógicas de aprendizado.
        """
        logging.info("🔄 Iniciando revisão de dados no grafo para inconsistências lógicas.")
        # Checar se um mesmo fato tem valores diferentes
        if 'usuario' in self.cerebro.grafo:
            fatos_usuario = {v: d['label'] for u, v, d in self.cerebro.grafo.edges(data=True) if u == 'usuario'}
            
            if len(fatos_usuario.keys()) > len(set(fatos_usuario.keys())):
                logging.warning("⚠️ Inconsistência de aprendizado detectada no grafo! Há múltiplos valores para o mesmo fato.")
                self.resolver_conflitos()
        
        logging.info("✅ Revisão de dados concluída.")

    def resolver_conflitos(self):
        """
        NOVA FUNÇÃO: Um placeholder para a lógica de resolução de conflitos.
        Pode pedir feedback ao usuário ou usar um sistema de pontuação para
        decidir qual fato é o mais provável.
        """
        logging.info("🛠️ Resolvendo conflitos de aprendizado...")
        # Exemplo: Encontrar o fato duplicado e decidir qual manter
        pass

# =======================
# Classe Cerebro (Principal)
# =======================

class Cerebro:
    """
    A classe principal do Cérebro. Atua como o orquestrador, coordenando os
    diferentes módulos internos para processar mensagens, aprender e responder.
    """
    def __init__(self, chat_callback=None):
        self.chat_callback = chat_callback
        self.grafo = nx.DiGraph()
        self.memoria_conversas = []
        self.stopwords_dinamicas = set()
        self.memoria_nomes = {}
        self.fatos_definicoes = {}
        self.regras_respostas = defaultdict(list)
        self.log_aprendizado = []
        self.log_reflexao_cache = []
        self.erros_nao_resolvidos = []
        self.historico_pensamentos = []
        self.confianca_conhecimento = defaultdict(int)
        self.estado = "ativo"
        self.last_user_message_time = time.time()
        
        # Instanciar os sub-módulos
        self.memoria = Memoria(self)
        self.classificador = ClassificadorEntidades(self)
        self.analise_sentimento = AnaliseSentimento(self)
        self.processador = ProcessadorLinguagem(self)
        self.motor = MotorResposta(self)
        self.reflexao = ModuloReflexao(self)

    def carregar_memoria_cerebro(self):
        """Carrega todas as memórias do disco."""
        self.memoria.carregar_tudo()
    
    def salvar_memoria_cerebro(self):
        """Salva todas as memórias no disco."""
        self.memoria.salvar_tudo()
        
    def registrar_conversa(self, remetente, mensagem):
        """Registra a conversa usando o módulo de memória."""
        self.memoria.registrar_conversa(remetente, mensagem)
    
    def limpar_memoria(self):
        """Limpa toda a memória do cérebro."""
        self.memoria.limpar_memoria_completa()

    def pulso_periodico(self):
        """Inicia a reflexão periódica do cérebro."""
        self.reflexao.pulso_periodico()
    
    async def processar_mensagem(self, mensagem_usuario):
        """
        Lógica principal para processar uma mensagem do usuário.
        Coordena a análise e a geração da resposta.
        """
        # Checar por repetição do usuário antes de processar
        if self.processador.detectar_repeticao_usuario(mensagem_usuario):
            return "Você já me perguntou isso. Sim, minha resposta continua a mesma."

        # Tentar usar fatos para responder a perguntas (similaridade)
        resposta_fato = self.processador.usar_fatos_para_responder_perguntas(mensagem_usuario)
        if resposta_fato:
            resposta_formatada = self.motor.aplicar_formato_de_resposta(resposta_fato)
            return self.motor._evitar_repeticao(resposta_formatada)

        # Analisar a mensagem para determinar a intenção
        intencao, dados = self.processador.analisar_mensagem(mensagem_usuario)
        
        # Gerar a resposta com base na intenção
        resposta = self.motor.gerar_resposta(intencao, dados)
        
        # Aplicar formatação e sugestões de perguntas
        resposta_final = self.motor.aplicar_formato_de_resposta(resposta)

        # Evitar respostas repetitivas
        resposta_final = self.motor._evitar_repeticao(resposta_final)
        
        return resposta_final
