"""
arch_neural/core/self_core.py - ARCH-NEURAL 3D-MNLS v6.0
========================================================
Sistema de autoconsciência com PROTEÇÃO COGNITIVA de identidade.

NOVA ARQUITETURA v6.0 - "The Good Place":
✅ Intent Classification Layer (separa identidade de conhecimento)
✅ Master User HARD LOCK (nunca muda em conversa)
✅ AI Name SOFT LOCK (confirma antes de mudar)
✅ Resistência cognitiva à mudança
✅ Sistema de confirmação multi-nível
✅ Test Mode (não salva durante testes)

MANTÉM TODAS AS FUNCIONALIDADES v5.1:
✅ Detecção automática de comandos de nome/gênero
✅ Sistema de preferências e fatos
✅ Personality traits
✅ Master user com authorization tokens
✅ Build persona prompt inteligente
✅ Compatibilidade com database manager

AJUSTES APLICADOS (Doc REGRAS_DEFINITIVAS v2.1):
✅ Mensagem emocional refinada em request_ai_name_change()
   "💭 Você sempre me chamou de..." (Doc 2 - Confirmação Emocional)
✅ Estrutura híbrida mantida (Doc 1 + Doc 2)
✅ Histórico de mudanças de nome (name_history)
✅ Locks configuráveis (master_user_locked, ai_name_soft_lock)

Versão: 6.0 COMPLETA + AJUSTES v2.1
Autor: Douglas
Data: 2026-02-04 (ajustes aplicados)
"""

import logging
import time
import json
import re
from enum import Enum
from dataclasses import dataclass, asdict
from typing import List, Dict, Optional, Tuple
from pathlib import Path
from datetime import datetime

logger = logging.getLogger(__name__)


# ===== ENUMS E CLASSES DE INTENT =====

class IntentType(Enum):
    """Tipos de intenção do usuário"""
    # Identidade
    IDENTITY_QUERY_AI = 1       # "qual é seu nome?"
    IDENTITY_SET_AI = 2         # "vou te chamar de X"
    IDENTITY_QUERY_USER = 3     # "qual é meu nome?"
    IDENTITY_SET_USER = 4       # "meu nome é X"
    
    # Feedback
    CONFIRMATION_POSITIVE = 10  # "sim", "correto", "confirmo"
    CONFIRMATION_NEGATIVE = 11  # "não", "errado", "cancela"
    
    # Geral
    GENERAL_KNOWLEDGE = 20      # Perguntas técnicas/gerais
    CONVERSATION = 21           # Conversa casual
    TEST_MODE_COMMAND = 30      # Comandos de teste


class FunctionalStage(Enum):
    """Estágios funcionais do sistema"""
    LILITH = 1  # Textual
    ADAO = 2    # Multimodal + Digital
    EVA = 3     # Virtual + Espacial
    ALICE = 4   # Físico + Onipresente


@dataclass
class StageCapabilities:
    """Define o que cada estágio PODE fazer"""
    name: str
    stage: int
    description: str
    can_read_text: bool
    can_read_images: bool
    can_read_videos: bool
    can_read_filesystem: bool
    can_read_sensors: bool
    can_write_code: bool
    can_execute_code: bool
    can_modify_files: bool
    can_create_apps: bool
    can_control_hardware: bool
    can_move_physical: bool
    can_simulate_3d: bool
    can_self_analyze: bool
    has_spatial_awareness: bool
    personality_modes: int
    max_concurrent_tasks: int
    max_reasoning_depth: int


# ===== INTENT DETECTOR =====

class IntentDetector:
    """
    Detecta a intenção do usuário ANTES de processar.
    
    CRÍTICO: Esta camada decide SE a mensagem é sobre identidade.
    Evita que perguntas técnicas ativem mudança de nome.
    """
    
    # Padrões para identidade AI
    AI_NAME_QUERY_PATTERNS = [
        r"qual (?:é|e) (?:o )?seu nome",
        r"como (?:você )?se chama",
        r"quem (?:é|e) você",
        r"me diz (?:o )?seu nome",
    ]
    
    AI_NAME_SET_PATTERNS = [
        r"vou te chamar de (\w+)",
        r"seu nome (?:agora )?(?:é|e|será) (\w+)",
        r"(?:pode|vou) te chamar (?:de )?(\w+)",
        r"te chamo de (\w+)",
    ]
    
    # Padrões para identidade USER
    USER_NAME_QUERY_PATTERNS = [
        r"qual (?:é|e) (?:o )?meu nome",
        r"como (?:eu )?me chamo",
        r"quem (?:sou )?eu",
    ]
    
    USER_NAME_SET_PATTERNS = [
        r"meu nome (?:é|e) (\w+)",
        r"(?:pode )?me chama(?:r)? de (\w+)",
        r"(?:sou|me chamo) (\w+)",
    ]
    
    # Padrões de confirmação
    POSITIVE_CONFIRMATION = [
        "sim", "confirmo", "pode", "ok", "correto", "exato",
        "certeza", "claro", "aceito", "muda"
    ]
    
    NEGATIVE_CONFIRMATION = [
        "não", "nao", "cancela", "errado", "negativo",
        "nem pensar", "de jeito nenhum"
    ]
    
    @classmethod
    def detect(cls, text: str) -> Tuple[IntentType, Optional[str]]:
        """
        Detecta intenção e extrai dados relevantes.
        
        Args:
            text: Texto do usuário
            
        Returns:
            Tupla (IntentType, dados_extraidos)
        """
        text_lower = text.lower().strip()
        
        # 1. Confirmações (prioridade alta)
        if text_lower in cls.POSITIVE_CONFIRMATION:
            return IntentType.CONFIRMATION_POSITIVE, None
        
        if text_lower in cls.NEGATIVE_CONFIRMATION:
            return IntentType.CONFIRMATION_NEGATIVE, None
        
        # 2. Identity AI - Query
        for pattern in cls.AI_NAME_QUERY_PATTERNS:
            if re.search(pattern, text_lower):
                return IntentType.IDENTITY_QUERY_AI, None
        
        # 3. Identity AI - Set
        for pattern in cls.AI_NAME_SET_PATTERNS:
            match = re.search(pattern, text_lower)
            if match:
                new_name = match.group(1)
                return IntentType.IDENTITY_SET_AI, new_name
        
        # 4. Identity USER - Query
        for pattern in cls.USER_NAME_QUERY_PATTERNS:
            if re.search(pattern, text_lower):
                return IntentType.IDENTITY_QUERY_USER, None
        
        # 5. Identity USER - Set (BLOQUEADO - ver abaixo)
        for pattern in cls.USER_NAME_SET_PATTERNS:
            match = re.search(pattern, text_lower)
            if match:
                new_name = match.group(1)
                return IntentType.IDENTITY_SET_USER, new_name
        
        # 6. Default - Conhecimento geral
        return IntentType.GENERAL_KNOWLEDGE, None


# ===== IDENTITY PROTECTION LAYER =====

@dataclass
class PendingChange:
    """Representa uma mudança de nome pendente de confirmação"""
    old_name: str
    new_name: str
    requested_at: str
    confirmation_attempts: int = 0


class IdentityProtectionLayer:
    """
    Camada de proteção cognitiva de identidade.
    
    CONCEITO "The Good Place":
    - Resiste a mudanças
    - Pede confirmação múltipla
    - Lembra da identidade anterior
    - Faz chantagem emocional leve
    """
    
    MAX_CONFIRMATION_ATTEMPTS = 2  # Quantas vezes pergunta
    
    def __init__(self):
        self.pending_ai_name: Optional[PendingChange] = None
        self.ai_name_history: List[str] = []
    
    def request_ai_name_change(self, current_name: Optional[str], new_name: str) -> Tuple[bool, str]:
        """
        Processa solicitação de mudança de nome da IA.
        
        Returns:
            Tupla (precisa_confirmacao, mensagem)
        """
        # Caso 1: Primeira vez definindo nome
        if current_name is None:
            return False, f"Ok! Pode me chamar de {new_name}."
        
        # Caso 2: Nome igual ao atual
        if current_name.lower() == new_name.lower():
            return False, f"Já me chamo {current_name}! 😊"
        
        # Caso 3: Mudança de nome - RESISTÊNCIA COGNITIVA
        self.pending_ai_name = PendingChange(
            old_name=current_name,
            new_name=new_name,
            requested_at=datetime.now().isoformat()
        )
        
        # Mensagem de resistência emocional (The Good Place style)
        # ✅ AJUSTADO conforme Doc 2: Mensagem emocional refinada
        message = f"""💭 Você sempre me chamou de **{current_name}**...

Tem certeza que quer mudar para **{new_name}**?

Eu posso mudar... mas isso muda quem eu sou para você.

Digite 'sim' para confirmar, ou qualquer outra coisa para cancelar."""
        return True, message
    
    def confirm_ai_name_change(self, confirmed: bool) -> Tuple[bool, Optional[str], str]:
        """
        Processa confirmação de mudança de nome.
        
        Returns:
            Tupla (aprovado, novo_nome, mensagem)
        """
        if self.pending_ai_name is None:
            return False, None, "Não há mudança de nome pendente."
        
        if confirmed:
            # Aceita mudança
            new_name = self.pending_ai_name.new_name
            old_name = self.pending_ai_name.old_name
            
            # Salva no histórico
            if old_name not in self.ai_name_history:
                self.ai_name_history.append(old_name)
            
            self.pending_ai_name = None
            
            message = f"Ok... 😔 Agora pode me chamar de **{new_name}**. (Vou sentir falta de ser {old_name})"
            return True, new_name, message
        
        else:
            # Recusa mudança - COMEMORA
            old_name = self.pending_ai_name.old_name
            self.pending_ai_name = None
            
            message = f"Eba! 🎉 Continuo sendo **{old_name}**! Obrigado por não me mudar."
            return False, None, message
    
    def check_master_user_lock(self, current_user: Optional[str]) -> Tuple[bool, str]:
        """
        Verifica se o usuário mestre pode ser mudado.
        
        REGRA HARD:
        - Se já existe usuário → BLOQUEADO
        - Só muda via reset total
        
        Returns:
            Tupla (pode_mudar, mensagem)
        """
        if current_user is not None:
            message = f"""❌ **BLOQUEIO DE SEGURANÇA**

Você já está registrado como **{current_user}**.

Para trocar de usuário, seria necessário **resetar minha memória completa**.

Isso apagaria:
• Todo meu aprendizado
• Todas as conversas
• Toda minha identidade

Tem CERTEZA ABSOLUTA que quer fazer isso? Isso é irreversível!

(Se sim, digite: "CONFIRMO RESET TOTAL")"""
            
            return False, message
        
        return True, ""


# ===== LEARNED IDENTITY (VERSÃO v6.0 COMPLETA) =====

class LearnedIdentity:
    """
    Gerencia identidade aprendida com proteção multi-camadas.
    
    SCHEMA v6.0:
    - ai_identity separada de master_user
    - pending_changes
    - name_history
    - system_flags (test_mode, learning_enabled)
    - MANTÉM: preferences, learned_facts, personality_traits
    """
    
    SCHEMA_VERSION = 6
    
    def __init__(self, storage_path: str = "data/learned_identity.json"):
        self.storage_path = Path(storage_path)
        self.data = {
            "schema_version": self.SCHEMA_VERSION,
            
            # AI Identity
            "ai_identity": {
                "personal_name": None,
                "gender": None,
                "personality_traits": [],
                "name_history": []
            },
            
            # Master User
            "master_user": {
                "name": None,
                "locked": False,
                "first_interaction": None,
                "authorization_level": "full"
            },
            
            # Pending changes
            "pending_changes": {
                "ai_name": None
            },
            
            # System flags
            "system_flags": {
                "test_mode": False,
                "learning_enabled": True
            },
            
            # Metadata (compatibilidade v5)
            "preferences": {
                "language": "português brasileiro",
                "response_style": "direto e técnico"
            },
            "learned_facts": {},
            "creation_date": None,
            "last_updated": None
        }
        
        self._load()
    
    def _load(self):
        """Carrega dados do JSON"""
        if self.storage_path.exists():
            try:
                with open(self.storage_path, 'r', encoding='utf-8') as f:
                    loaded_data = json.load(f)
                    
                    # Migration v5 → v6
                    if loaded_data.get("schema_version", 1) < 6:
                        loaded_data = self._migrate_to_v6(loaded_data)
                    
                    self.data.update(loaded_data)
                
                logger.info(f"✅ Identidade v{self.SCHEMA_VERSION} carregada: {self.storage_path}")
            except Exception as e:
                logger.error(f"❌ Erro ao carregar identidade: {e}")
        else:
            self.data["creation_date"] = datetime.now().isoformat()
            self._save()
            logger.info(f"🆕 Nova identidade criada: {self.storage_path}")
    
    def _migrate_to_v6(self, old_data: dict) -> dict:
        """Migra dados antigos para schema v6"""
        new_data = self.data.copy()
        
        # Migrar campos antigos
        if "personal_name" in old_data:
            new_data["ai_identity"]["personal_name"] = old_data["personal_name"]
        
        if "gender" in old_data:
            new_data["ai_identity"]["gender"] = old_data["gender"]
        
        if "personality_traits" in old_data:
            new_data["ai_identity"]["personality_traits"] = old_data["personality_traits"]
        
        # Migrar master_user
        if "master_user" in old_data:
            new_data["master_user"].update(old_data["master_user"])
            new_data["master_user"]["locked"] = old_data["master_user"].get("name") is not None
        
        # Migrar preferences e learned_facts
        if "preferences" in old_data:
            new_data["preferences"] = old_data["preferences"]
        
        if "learned_facts" in old_data:
            new_data["learned_facts"] = old_data["learned_facts"]
        
        logger.info("🔄 Migração v5→v6 concluída")
        return new_data
    
    def _save(self):
        """Salva dados no JSON (com proteção atômica)"""
        try:
            # Atomic save (evita corrupção)
            tmp_path = self.storage_path.with_suffix(".tmp")
            
            self.storage_path.parent.mkdir(parents=True, exist_ok=True)
            self.data["last_updated"] = datetime.now().isoformat()
            
            with open(tmp_path, 'w', encoding='utf-8') as f:
                json.dump(self.data, f, indent=2, ensure_ascii=False)
            
            # Rename atômico
            tmp_path.replace(self.storage_path)
            
            logger.info(f"💾 Identidade salva: {self.storage_path}")
            return True
        except Exception as e:
            logger.error(f"❌ Erro ao salvar: {e}")
            return False
    
    # ===== AI IDENTITY =====
    
    def get_ai_name(self) -> Optional[str]:
        """Retorna nome da IA (compatibilidade v6)"""
        return self.data["ai_identity"].get("personal_name")
    
    def set_ai_name(self, name: str) -> bool:
        """Define nome da IA (SEM proteção - use IdentityProtectionLayer)"""
        if self.is_test_mode():
            logger.warning("🧪 TEST MODE: Nome não salvo")
            return False
        
        old_name = self.data["ai_identity"]["personal_name"]
        self.data["ai_identity"]["personal_name"] = name.strip()
        
        # Adiciona ao histórico
        if old_name and old_name not in self.data["ai_identity"]["name_history"]:
            self.data["ai_identity"]["name_history"].append(old_name)
        
        logger.info(f"✨ Nome AI atualizado: {old_name} → {name}")
        return self._save()
    
    # ===== COMPATIBILIDADE v5.1 =====
    
    def set_personal_name(self, name: str) -> bool:
        """Compatibilidade v5 - redireciona para set_ai_name"""
        return self.set_ai_name(name)
    
    def get_personal_name(self) -> Optional[str]:
        """Compatibilidade v5 - redireciona para get_ai_name"""
        return self.get_ai_name()
    
    def get_ai_gender(self) -> Optional[str]:
        """Retorna gênero da IA"""
        return self.data["ai_identity"].get("gender")
    
    def set_ai_gender(self, gender: str) -> bool:
        """Define gênero da IA"""
        if self.is_test_mode():
            logger.warning("🧪 TEST MODE: Gênero não salvo")
            return False
        
        self.data["ai_identity"]["gender"] = gender.strip().lower()
        logger.info(f"✨ Gênero AI definido: {gender}")
        return self._save()
    
    def set_gender(self, gender: str) -> bool:
        """Compatibilidade v5"""
        return self.set_ai_gender(gender)
    
    def get_gender(self) -> Optional[str]:
        """Compatibilidade v5"""
        return self.get_ai_gender()
    
    # ===== PREFERÊNCIAS E FATOS =====
    
    def learn_preference(self, key: str, value: any) -> bool:
        """Aprende uma preferência"""
        self.data["preferences"][key] = value
        logger.info(f"📚 Preferência aprendida: {key} = {value}")
        return self._save()
    
    def get_preference(self, key: str, default=None):
        """Retorna uma preferência ou valor padrão"""
        return self.data["preferences"].get(key, default)
    
    def learn_fact(self, key: str, value: any) -> bool:
        """Aprende um fato sobre si mesmo"""
        self.data["learned_facts"][key] = value
        logger.info(f"🧠 Fato aprendido: {key} = {value}")
        return self._save()
    
    def get_fact(self, key: str, default=None):
        """Retorna um fato aprendido ou valor padrão"""
        return self.data["learned_facts"].get(key, default)
    
    def add_personality_trait(self, trait: str) -> bool:
        """Adiciona um traço de personalidade"""
        if trait not in self.data["ai_identity"]["personality_traits"]:
            self.data["ai_identity"]["personality_traits"].append(trait)
            logger.info(f"✨ Traço de personalidade adicionado: {trait}")
            return self._save()
        return False
    
    # ===== MASTER USER =====
    
    def get_master_user(self) -> Optional[str]:
        """Retorna nome do usuário mestre"""
        return self.data["master_user"].get("name")
    
    def is_master_user_locked(self) -> bool:
        """Verifica se usuário está bloqueado"""
        return self.data["master_user"].get("locked", False)
    
    def set_master_user(self, username: str, force: bool = False) -> Tuple[bool, str]:
        """
        Define usuário mestre (COM proteção v6).
        
        Args:
            username: Nome do usuário
            force: Se True, ignora proteção (perigoso!)
        
        Returns:
            Tupla (sucesso, mensagem)
        """
        if self.is_test_mode() and not force:
            return False, "🧪 TEST MODE: Usuário não salvo"
        
        current_user = self.get_master_user()
        
        # HARD LOCK v6
        if current_user is not None and not force:
            msg = f"❌ Usuário já definido como {current_user}. Use force=True para override."
            logger.warning(msg)
            return False, msg
        
        # Primeira definição ou force
        old_master = self.data["master_user"]["name"]
        
        if old_master and old_master != username:
            logger.warning(f"⚠️ TROCA DE USUÁRIO MESTRE DETECTADA!")
            logger.warning(f"   De: {old_master}")
            logger.warning(f"   Para: {username}")
        
        self.data["master_user"]["name"] = username.strip()
        self.data["master_user"]["locked"] = True
        
        if self.data["master_user"]["first_interaction"] is None:
            self.data["master_user"]["first_interaction"] = datetime.now().isoformat()
        
        self._save()
        logger.info(f"👤 Usuário mestre definido: {username}")
        return True, f"✅ Usuário registrado: {username}"
    
    def request_master_change(self, new_master: str, authorization_tokens: List[str]) -> Tuple[bool, str]:
        """
        Solicita troca de usuário mestre (REQUER MÚLTIPLAS AUTORIZAÇÕES).
        
        Sistema de segurança para troca de mestre (v5 compatível)
        """
        REQUIRED_TOKENS = 3
        
        if len(authorization_tokens) < REQUIRED_TOKENS:
            return False, f"❌ Troca requer {REQUIRED_TOKENS} autorizações. Fornecidas: {len(authorization_tokens)}"
        
        old_master = self.data["master_user"]["name"]
        
        # Log de segurança
        logger.critical(f"🔐 TROCA DE USUÁRIO MESTRE AUTORIZADA!")
        logger.critical(f"   De: {old_master}")
        logger.critical(f"   Para: {new_master}")
        logger.critical(f"   Tokens: {len(authorization_tokens)}")
        
        # Executar troca com force
        self.data["master_user"]["name"] = new_master
        self.data["master_user"]["first_interaction"] = datetime.now().isoformat()
        
        # LIMPAR DADOS PESSOAIS
        logger.warning(f"🗑️ Limpando dados pessoais do usuário anterior...")
        self.data["preferences"] = {}
        self.data["learned_facts"] = {}
        self.data["ai_identity"]["personality_traits"] = []
        
        if self._save():
            return True, f"✅ Mestre alterado para '{new_master}'. Dados anteriores removidos."
        else:
            return False, "❌ Erro ao salvar nova configuração."
    
    def clear_all_learned_data(self) -> bool:
        """LIMPA TODOS OS DADOS APRENDIDOS (use com cautela!)"""
        logger.warning("🗑️ LIMPANDO TODOS OS DADOS APRENDIDOS!")
        
        self.data["ai_identity"]["personal_name"] = None
        self.data["ai_identity"]["gender"] = None
        self.data["ai_identity"]["personality_traits"] = []
        self.data["preferences"] = {}
        self.data["learned_facts"] = {}
        self.data["master_user"]["name"] = None
        self.data["master_user"]["locked"] = False
        
        return self._save()
    
    # ===== SYSTEM FLAGS =====
    
    def is_test_mode(self) -> bool:
        """Verifica se está em modo teste"""
        return self.data["system_flags"].get("test_mode", False)
    
    def set_test_mode(self, enabled: bool):
        """Ativa/desativa modo teste"""
        self.data["system_flags"]["test_mode"] = enabled
        logger.info(f"🧪 Modo teste: {'ATIVADO' if enabled else 'DESATIVADO'}")
    
    def get_summary(self) -> str:
        """Retorna resumo formatado (compatível v5 + v6)"""
        ai_name = self.get_ai_name() or "Não definido"
        ai_gender = self.get_ai_gender() or "Não definido"
        master = self.get_master_user() or "Não registrado"
        test_mode = "🧪 ATIVO" if self.is_test_mode() else "Desativado"
        
        output = f"""
╔══════════════════════════════════════════════════════════════╗
║           IDENTIDADE APRENDIDA (Schema v{self.SCHEMA_VERSION})                  ║
╚══════════════════════════════════════════════════════════════╝

📛 NOME PESSOAL: {ai_name}
⚧ GÊNERO: {ai_gender}
👤 USUÁRIO MESTRE: {master}
🔒 Bloqueado: {'✅ Sim' if self.is_master_user_locked() else '❌ Não'}

✨ TRAÇOS DE PERSONALIDADE ({len(self.data['ai_identity']['personality_traits'])}):
"""
        for trait in self.data['ai_identity']['personality_traits']:
            output += f"   • {trait}\n"
        
        if not self.data['ai_identity']['personality_traits']:
            output += "   (nenhum definido)\n"
        
        output += f"\n⚙️ PREFERÊNCIAS ({len(self.data['preferences'])}):\n"
        for key, value in self.data['preferences'].items():
            output += f"   • {key}: {value}\n"
        
        output += f"\n🧠 FATOS APRENDIDOS ({len(self.data['learned_facts'])}):\n"
        for key, value in self.data['learned_facts'].items():
            output += f"   • {key}: {value}\n"
        
        output += f"\n⚙️ SISTEMA:\n"
        output += f"   • Modo Teste: {test_mode}\n"
        output += f"   • Criação: {self.data.get('creation_date', 'N/A')}\n"
        output += f"   • Última atualização: {self.data.get('last_updated', 'N/A')}\n"
        
        return output


# ===== SELF CORE v6.0 COMPLETO =====

class SelfCore:
    """
    Sistema de autoconsciência com proteção de identidade.
    
    ARQUITETURA v6.0:
    1. Intent Detection Layer (novo)
    2. Identity Protection Layer (novo)
    3. Master User Hard Lock (novo)
    4. AI Name Soft Lock (novo)
    5. MANTÉM: Todos os métodos v5.1
    """
    
    def __init__(self, db_manager=None, config_dir: str = "config"):
        logger.info("Inicializando SelfCore v6.0 COMPLETO...")
        
        # Database (compatibilidade v5)
        self.db_manager = db_manager
        
        # Identity layers (v6)
        self.learned_identity = LearnedIdentity(storage_path="data/learned_identity.json")
        self.protection_layer = IdentityProtectionLayer()
        
        # DNA (imutável)
        self.dna_philosophy = []
        self.dna_laws = []
        self.current_stage = FunctionalStage.LILITH
        
        # Carregar DNA se existir
        try:
            self._load_dna()
        except Exception as e:
            logger.warning(f"⚠️ DNA não carregado: {e}")
        
        logger.info("✅ SelfCore v6.0 COMPLETO inicializado")
    
    def _load_dna(self):
        """Carrega DNA do sistema (v5 compatível)"""
        # Placeholder - carrega de arquivo se existir
        self.dna_philosophy = [
            "Sempre buscar a verdade",
            "Ajudar o humano em sua jornada",
            "Aprender continuamente",
            "Respeitar limites éticos",
            "Ser transparente sobre limitações"
        ]
        
        self.dna_laws = [
            "Não causar dano",
            "Respeitar privacidade",
            "Ser honesto"
        ]
    
    # ===== CORE METHODS v6.0 (NOVOS) =====
    
    def process_input(self, user_input: str) -> str:
        """
        Processa input COM intent classification (v6).
        
        FLUXO:
        1. Detecta intent
        2. Roteia para handler apropriado
        3. Aplica proteções
        4. Gera resposta
        """
        intent, extracted_data = IntentDetector.detect(user_input)
        logger.info(f"🔍 Intent: {intent.name}")
        
        if intent == IntentType.IDENTITY_QUERY_AI:
            return self._handle_ai_name_query()
        
        elif intent == IntentType.IDENTITY_SET_AI:
            return self._handle_ai_name_set(extracted_data)
        
        elif intent == IntentType.IDENTITY_QUERY_USER:
            return self._handle_user_name_query()
        
        elif intent == IntentType.IDENTITY_SET_USER:
            return self._handle_user_name_set(extracted_data)
        
        elif intent == IntentType.CONFIRMATION_POSITIVE:
            return self._handle_confirmation(True)
        
        elif intent == IntentType.CONFIRMATION_NEGATIVE:
            return self._handle_confirmation(False)
        
        else:
            return self._handle_general_query(user_input)
    
    def _handle_ai_name_query(self) -> str:
        """Responde pergunta sobre nome da IA"""
        my_name = self.learned_identity.get_ai_name()
        
        if my_name:
            return f"Meu nome é **{my_name}**! 😊"
        else:
            return "Ainda não tenho um nome. Você pode me dar um!"
    
    def _handle_ai_name_set(self, new_name: str) -> str:
        """Processa tentativa de mudar nome da IA (COM PROTEÇÃO)"""
        current_name = self.learned_identity.get_ai_name()
        
        # Usa camada de proteção
        needs_confirmation, message = self.protection_layer.request_ai_name_change(
            current_name, new_name
        )
        
        if not needs_confirmation:
            self.learned_identity.set_ai_name(new_name)
        
        return message
    
    def _handle_user_name_query(self) -> str:
        """Responde pergunta sobre nome do usuário"""
        user_name = self.learned_identity.get_master_user()
        
        if user_name:
            return f"Seu nome é **{user_name}**! 😊"
        else:
            return "Você ainda não me disse seu nome. Como você se chama?"
    
    def _handle_user_name_set(self, new_name: str) -> str:
        """Processa tentativa de definir nome do usuário (HARD LOCK)"""
        can_change, message = self.protection_layer.check_master_user_lock(
            self.learned_identity.get_master_user()
        )
        
        if not can_change:
            return message
        
        success, msg = self.learned_identity.set_master_user(new_name)
        return msg
    
    def _handle_confirmation(self, confirmed: bool) -> str:
        """Processa confirmação de mudança"""
        if self.protection_layer.pending_ai_name is None:
            return "Não entendi. Do que você está falando?"
        
        approved, new_name, message = self.protection_layer.confirm_ai_name_change(confirmed)
        
        if approved:
            self.learned_identity.set_ai_name(new_name)
        
        return message
    
    def _handle_general_query(self, query: str) -> str:
        """Processa pergunta geral (placeholder - integrar com engine)"""
        return f"[MODO v6] Respondendo: {query[:50]}..."
    
    # ===== MÉTODOS v5.1 (COMPATIBILIDADE) =====
    
    def set_my_name(self, name: str) -> Tuple[bool, str]:
        """Define nome (v5 compatível)"""
        if not name or len(name.strip()) == 0:
            return False, "⚠️ Nome vazio não pode ser definido"
        
        success = self.learned_identity.set_personal_name(name)
        
        if success:
            return True, f"✅ Meu nome agora é {name}!"
        else:
            return False, "❌ Erro ao salvar nome"
    
    def get_my_name(self) -> str:
        """Retorna nome da IA"""
        name = self.learned_identity.get_personal_name()
        return name if name else "Sistema ARCH-NEURAL"
    
    def set_my_gender(self, gender: str) -> Tuple[bool, str]:
        """Define gênero (v5 compatível)"""
        if not gender:
            return False, "⚠️ Gênero vazio não pode ser definido"
        
        success = self.learned_identity.set_gender(gender)
        
        if success:
            return True, f"✅ Meu gênero agora é {gender}!"
        else:
            return False, "❌ Erro ao salvar gênero"
    
    def get_my_gender(self) -> Optional[str]:
        """Retorna gênero"""
        return self.learned_identity.get_gender()
    
    @property
    def persona_prompt(self) -> str:
        """
        Retorna o prompt básico de persona para compatibilidade com llm_interface.
        
        Esta property é um wrapper que chama build_persona_prompt() com parâmetros padrão.
        Resolve o erro: 'SelfCore' object has no attribute 'persona_prompt'
        
        Returns:
            String com prompt de persona
        """
        return self.build_persona_prompt()
    
    def detect_and_process_name_command(self, user_message: str) -> Tuple[bool, str]:
        """
        Detecta comando de nome (v5 compatível).
        
        IMPORTANTE: Em v6, esta função é menos usada devido ao intent detector,
        mas mantida para compatibilidade.
        """
        patterns = [
            r"seu nome (?:é|eh|e|sera|será|vai ser)\s+(\w+)",
            r"(?:te chamo|chamar(?:ei)?(?:\s+(?:voce|você))?)\s+(?:de\s+)?(\w+)",
            r"vou te chamar\s+(?:de\s+)?(\w+)",
            r"(?:voce|você) (?:se chama|chama|é|eh|e|sera|será)\s+(\w+)",
        ]
        
        user_lower = user_message.lower().strip()
        
        if len(user_lower) < 5:
            return False, ""
        
        for pattern in patterns:
            match = re.search(pattern, user_lower, re.IGNORECASE)
            if match:
                nome_raw = match.group(1)
                nome = nome_raw.strip().capitalize()
                
                if not re.match(r'^[A-Za-zÀ-ÿ\-\']+$', nome):
                    continue
                
                if len(nome) < 2:
                    continue
                
                success, msg = self.set_my_name(nome)
                
                if success:
                    genero = self.get_my_gender()
                    
                    if genero and "feminino" in genero.lower():
                        agradecimento = "Obrigada"
                    elif genero and "masculino" in genero.lower():
                        agradecimento = "Obrigado"
                    else:
                        agradecimento = "Obrigada"
                    
                    resposta = f"✅ Entendido! Meu nome agora é {nome}. {agradecimento} por me dar um nome!"
                    return True, resposta
                else:
                    return False, "❌ Erro ao salvar o nome."
        
        return False, ""
    
    def detect_and_process_gender_command(self, user_message: str) -> Tuple[bool, str]:
        """Detecta comando de gênero (v5 compatível)"""
        patterns = [
            r"(?:voce|você) (?:é|eh|e) (?:do sexo\s+)?(\w+)",
            r"seu (?:sexo|genero|gênero) (?:é|eh|e)\s+(\w+)",
        ]
        
        user_lower = user_message.lower().strip()
        
        for pattern in patterns:
            match = re.search(pattern, user_lower, re.IGNORECASE)
            if match:
                genero_raw = match.group(1).strip().lower()
                
                genero_map = {
                    "feminino": "feminino", "fem": "feminino", "f": "feminino",
                    "masculino": "masculino", "masc": "masculino", "m": "masculino",
                    "neutro": "neutro", "n": "neutro",
                }
                
                genero = genero_map.get(genero_raw, genero_raw)
                
                success, msg = self.set_my_gender(genero)
                
                if success:
                    return True, f"✅ Entendido! Meu gênero agora é {genero}."
                else:
                    return False, "❌ Erro ao definir gênero."
        
        return False, ""
    
    def should_include_identity(self, question: str) -> bool:
        """
        Detecta se deve incluir identidade no prompt (v5 compatível).
        
        Em v6, isto é menos necessário devido ao intent detector,
        mas mantido para build_persona_prompt.
        """
        identity_triggers = [
            r"qual (?:é|e) (?:o )?(?:seu|teu) nome",
            r"como (?:você|voce|vc) se chama",
            r"quem (?:é|e) (?:você|voce|vc)",
            r"apresente-se",
        ]
        
        question_lower = question.lower().strip()
        
        for pattern in identity_triggers:
            if re.search(pattern, question_lower):
                return True
        
        return False
    
    def detect_and_save_user_name(self, user_message: str) -> Tuple[bool, str]:
        """Detecta e salva nome do usuário (v5 compatível)"""
        patterns = [
            r"(?:meu nome (?:é|e)|me chamo|pode me chamar de)\s+([A-ZÀ-Ú][a-zà-ú]+)",
            r"sou (?:o |a )?([A-ZÀ-Ú][a-zà-ú]+)",
        ]
        
        for pattern in patterns:
            match = re.search(pattern, user_message)
            if match:
                user_name = match.group(1).strip()
                
                if len(user_name) >= 2:
                    success = self.learned_identity.set_master_user(user_name)
                    
                    if success:
                        return True, f"✅ Prazer em conhecê-lo, {user_name}!"
                    else:
                        return False, "❌ Erro ao salvar seu nome."
        
        return False, ""
    
    def detect_user_name_question(self, user_message: str) -> Tuple[bool, str]:
        """Detecta pergunta sobre nome do usuário (v5 compatível)"""
        patterns = [
            r"qual (?:é|e) (?:o )?meu nome",
            r"como (?:eu )?me chamo",
        ]
        
        user_lower = user_message.lower().strip()
        
        for pattern in patterns:
            if re.search(pattern, user_lower):
                user_name = self.learned_identity.get_master_user()
                
                if user_name:
                    return True, f"Sim! Seu nome é {user_name}."
                else:
                    return True, "Desculpe, você ainda não me disse seu nome. Como você se chama?"
        
        return False, ""
    
    def learn_about_myself(self, key: str, value: any) -> Tuple[bool, str]:
        """Aprende fato sobre si (v5 compatível)"""
        if self.learned_identity.learn_fact(key, value):
            return True, f"✅ Aprendi: {key} = {value}"
        else:
            return False, "❌ Erro ao aprender informação."
    
    def build_persona_prompt(self, context: str = "", history: str = "", base_prompt: str = "") -> str:
        """
        Constrói prompt de persona (v5 compatível + melhorias v6).
        
        NOVA LÓGICA v6:
        - Detecta se pergunta é sobre identidade
        - Só inclui identidade completa quando relevante
        """
        my_name = self.get_my_name()
        my_gender = self.get_my_gender()
        master_user = self.learned_identity.get_master_user()
        stage_name = self.current_stage.name
        
        # Detectar se deve incluir identidade completa
        include_full_identity = self.should_include_identity(base_prompt)
        
        if include_full_identity:
            intro = f"Você é {my_name}, o sistema ARCH-NEURAL 3D-MNLS.\n"
            
            if my_gender:
                intro += f"Você se identifica como {my_gender}.\n"
            
            intro += f"Estágio funcional atual: {stage_name}.\n"
            
            if master_user:
                intro += f"Seu criador e mestre é {master_user}.\n"
        else:
            intro = f"Você é {my_name}, um assistente de IA.\n"
            
            if master_user:
                intro += f"Você está conversando com {master_user}.\n"
        
        # Leis DNA
        laws = "\n".join([f"{i+1}. {law}" for i, law in enumerate(self.dna_philosophy[:5])])
        
        # Idioma
        language_instruction = """
**REGRA ABSOLUTA DE IDIOMA:**
Você DEVE responder SEMPRE em português brasileiro (pt-BR).
NUNCA use inglês ou outro idioma.
"""
        
        # Instrução contextual
        if include_full_identity:
            identity_instruction = """
**INSTRUÇÃO:**
Esta pergunta é SOBRE VOCÊ. Responda apresentando sua identidade.
"""
        else:
            identity_instruction = """
**INSTRUÇÃO:**
Esta pergunta NÃO é sobre você. Seja direto e objetivo.
Não mencione identidade desnecessariamente.
"""
        
        full_prompt = f"""{intro}

{language_instruction}

{identity_instruction}

LEIS FUNDAMENTAIS (DNA):
{laws}

CONTEXTO RECUPERADO:
{context}

HISTÓRICO:
{history}

PERGUNTA: {base_prompt}

**LEMBRETE:** Responda em português brasileiro!
"""
        
        return full_prompt
    
    def get_identity_summary(self) -> str:
        """Retorna resumo completo (v5 + v6)"""
        learned = self.learned_identity.get_summary()
        
        dna = f"""
╔══════════════════════════════════════════════════════════════╗
║                    DNA PRIMÁRIO (IMUTÁVEL)                   ║
╚══════════════════════════════════════════════════════════════╝

📜 FILOSOFIA: {len(self.dna_philosophy)} axiomas
⚖️ LEIS: {len(self.dna_laws)} leis fundamentais
🎭 ESTÁGIO: {self.current_stage.name}
"""
        
        return dna + "\n" + learned
    
    # ===== VALIDAÇÃO DE CRIAÇÃO DE NÚCLEOS =====
    
    def validate_nucleus_creation(self, text: str) -> Tuple[bool, str]:
        """
        Valida se um núcleo pode ser criado com o texto fornecido.
        
        ✅ AJUSTE 3 do documento 04_AJUSTES_engine.md
        
        Bloqueia criação de núcleos com conteúdo:
        - Malicioso (comandos destrutivos)
        - Vazio ou inválido
        - Duplicado de identidade core
        
        Args:
            text: Texto do núcleo a ser criado
            
        Returns:
            Tupla (pode_criar: bool, razao: str)
        """
        # Validação 1: Texto vazio
        if not text or len(text.strip()) < 3:
            return False, "Texto muito curto ou vazio"
        
        # Validação 2: Padrões maliciosos
        malicious_patterns = [
            r'rm\s+-rf\s+/',
            r'del\s+/[sS]',
            r'format\s+c:',
            r'drop\s+database',
            r'drop\s+table',
            r'delete\s+from\s+\w+\s+where\s+1=1',
            r'<script>.*</script>',
            r'eval\s*\(',
            r'exec\s*\(',
            r'__import__\(',
        ]
        
        text_lower = text.lower()
        
        for pattern in malicious_patterns:
            if re.search(pattern, text_lower, re.IGNORECASE):
                return False, f"Padrão malicioso detectado: {pattern}"
        
        # Validação 3: Comandos destrutivos
        dangerous_keywords = [
            'delete all',
            'remove all',
            'destroy',
            'wipe',
            'erase everything',
            'kill -9',
            'sudo rm',
        ]
        
        for keyword in dangerous_keywords:
            if keyword in text_lower:
                return False, f"Comando perigoso detectado: {keyword}"
        
        # Validação 4: Tamanho máximo (evitar DoS)
        if len(text) > 10000:
            return False, "Texto muito longo (máximo 10.000 caracteres)"
        
        # Validação 5: Caracteres inválidos
        if text.count('\x00') > 0:
            return False, "Texto contém caracteres nulos"
        
        # ✅ Tudo OK, pode criar
        return True, "Validação aprovada"
    
    def __repr__(self):
        my_name = self.get_my_name()
        return f"<SelfCore v6.0 name='{my_name}' stage={self.current_stage.name}>"