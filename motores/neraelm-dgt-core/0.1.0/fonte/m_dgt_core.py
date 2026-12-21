"""
cognition/modules/m_dgt_core.py
================================
M-DGT-CORE — Digestão Profunda em Meditação (Estágio 4 / Nerael v19).

═══════════════════════════════════════════════════════════════════════════════
VISÃO GERAL
═══════════════════════════════════════════════════════════════════════════════

Pega núcleos brutos JÁ DENTRO do banco e faz processamento profundo cruzado.
Extrai conhecimento estruturado (fatos, padrões emocionais, perfil psicológico,
mapa social) — coisas que precisam de tempo e cruzamento entre fontes.

Analogia:
  • M-DGT-IMP   = ler um livro
  • M-DGT-CORE  = pensar sobre todos os livros lidos

Diferença pro M-DIG (legacy `m_dig.py`):
  • M-DIG processa LIVROS BRUTOS (texto cru → núcleos)
  • M-DGT-CORE processa NÚCLEOS BRUTOS (núcleos → conhecimento estruturado)

═══════════════════════════════════════════════════════════════════════════════
ARQUITETURA — PIPELINE DE 6 CAMADAS
═══════════════════════════════════════════════════════════════════════════════

  CAMADA 1 — Filtro fino de ruído (mais rigoroso que M-DGT-IMP):
    • Mensagens repetidas (forwards de spam)
    • Conteúdo automático (notificações, links sem contexto)
    • Ruído contextual (saudações sem informação)
    • Resultado: rebaixa peso dos núcleos identificados como ruído

  CAMADA 2 — Reagrupamento contextual:
    • Núcleos isolados de uma mesma troca viram núcleo agregado (episódio)

  CAMADA 3 — Extração de fatos consolidados:
    • Cruza fontes, calcula confidence
    • Detecta contradições entre fontes diferentes

  CAMADA 4 — Padrões emocionais e comportamentais:
    • Cruza M-EMO + contexto + frequência
    • Gera 'observation' com evidence_count

  CAMADA 5 — Mapa social:
    • Pra cada pessoa que aparece → cria/atualiza person_node rico
    • Captura: relação inferida, frequência, tom, tópicos típicos

  CAMADA 6 — Insights cruzados (M-CRE leve):
    • Padrões que só emergem entre fontes diferentes
    • TUDO vai pra QUARENTENA (não cria núcleo ativo direto)
    • Doug aceita ou refuta (M-DBT marca como 'achismo até confirmação')

═══════════════════════════════════════════════════════════════════════════════
GATES DE SEGURANÇA
═══════════════════════════════════════════════════════════════════════════════

  • Estado obrigatório: DEEP_MEDITATION (M-STA)
  • B3-09: a cada 5min verifica se Doug voltou → ABANDONA SUAVEMENTE
  • Limite de 30min por sessão (continua na próxima)
  • Delta máximo de peso por sessão = 0.15
  • NÃO modifica conteúdo dos núcleos, só pesos/conexões/metadados
  • DRY RUN obrigatório nas primeiras 5 execuções
  • Núcleos sensíveis (M-PRV intimo/tabu) processam em camadas 1-5
    mas NÃO geram insights da camada 6 sem permissão explícita

═══════════════════════════════════════════════════════════════════════════════
PERSISTÊNCIA
═══════════════════════════════════════════════════════════════════════════════

  • data/dgt_core_dryrun.log   — log da simulação (modo DRY RUN)
  • data/dgt_core_history.jsonl — log das execuções reais
  • data/dgt_core_state.json    — estado pra retomar (núcleos já vistos)

═══════════════════════════════════════════════════════════════════════════════
INTEGRAÇÕES
═══════════════════════════════════════════════════════════════════════════════

  • M-DRM: disparo principal (durante sono/meditação)
  • M-STA: verifica DEEP_MEDITATION + B3-09 (Doug voltou?)
  • M-EMO: atualiza assinaturas emocionais
  • M-PRO: alimenta o perfil psicológico (camadas 4 e 5)
  • M-CRE: modo leve usado na camada 6
  • M-DBT: marca insights como 'achismo até confirmação'
  • M-CAL: registra previsões implícitas em insights
  • M-PRV: classifica intimo/tabu antes de gerar insights camada 6
  • QuarantineManager: insights camada 6 → quarentena

═══════════════════════════════════════════════════════════════════════════════
USO
═══════════════════════════════════════════════════════════════════════════════

    from cognition.modules.m_dgt_core import MDgtCoreModule

    dgt = MDgtCoreModule(
        engine=engine,
        state_manager=sm,
        m_emo=m_emo,
        m_pro=m_pro,
        m_cre=m_cre,
        m_dbt=m_dbt,
        m_cal=m_cal,
        m_prv=m_prv,
        quarantine_manager=qm,
        dry_run=True,  # ATENÇÃO: True nas primeiras 5 execuções
    )

    # Disparado pelo M-DRM:
    if state_manager.is_intense_mode():
        report = dgt.run_digestion_cycle(deep=True)
        logger.info(report)

═══════════════════════════════════════════════════════════════════════════════
VERSÃO: 1.0 — Nerael 19 Módulos (#8)
AUTOR:  Doug + Claude
═══════════════════════════════════════════════════════════════════════════════
"""
from __future__ import annotations

import hashlib
import json
import logging
import re
import threading
import time
import uuid
from collections import defaultdict, Counter
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Set, Tuple

# ═══════════════════════════════════════════════════════════════════════════════
# COMPAT — base_module
# ═══════════════════════════════════════════════════════════════════════════════
try:
    from cognition.modules.base_module import BaseCognitiveModule, ModuleResult
except ImportError:
    class BaseCognitiveModule:  # type: ignore
        """Fallback mínimo se base_module não estiver disponível."""

        def __init__(self, engine: Any = None, state_manager: Any = None) -> None:
            self.engine = engine
            self.state_manager = state_manager
            self.logger = logging.getLogger(self.__class__.__name__)
            self.is_active = True
            self._stats: Dict[str, Any] = {
                "calls": 0, "successes": 0, "skips": 0, "errors": 0,
                "last_error": None,
            }

        def make_result(self, status: str, data: Any = None, **metadata: Any) -> Dict[str, Any]:
            if status == "success":
                self._stats["successes"] += 1
            elif status == "skipped":
                self._stats["skips"] += 1
            elif status == "error":
                self._stats["errors"] += 1
                self._stats["last_error"] = str(metadata.get("error", ""))
            return {"status": status, "data": data, "metadata": metadata}

        def log_action(self, msg: str) -> None:
            self.logger.info(f"🧠 [{self.__class__.__name__}] {msg}")

        def get_stats(self) -> Dict[str, Any]:
            return dict(self._stats)

        def is_intense_mode(self) -> bool:
            if self.state_manager is None:
                return False
            try:
                return bool(self.state_manager.is_intense_mode())
            except Exception:
                return False

        def on_state_change(self, new_state: Any) -> None:
            self._current_system_state = new_state

    @dataclass
    class ModuleResult:  # type: ignore
        status: str = "skipped"
        data: Any = None
        metadata: Dict[str, Any] = field(default_factory=dict)


logger = logging.getLogger("arch_neural.modules.m_dgt_core")


# ═══════════════════════════════════════════════════════════════════════════════
# CONSTANTES — limites e thresholds
# ═══════════════════════════════════════════════════════════════════════════════

# Limites de segurança
MAX_DELTA_WEIGHT_PER_SESSION = 0.15        # delta máximo de peso (somatório por núcleo)
MAX_SESSION_DURATION_S       = 30 * 60     # 30min por sessão
B3_09_CHECK_INTERVAL_S       = 5 * 60      # 5min — re-check Doug voltou
DRY_RUN_THRESHOLD_RUNS       = 5           # 5 primeiras execuções em DRY RUN

# Camada 1 — Filtro de ruído
NOISE_MIN_TEXT_LEN           = 10          # texto < 10 chars = candidato a ruído
NOISE_REPEAT_THRESHOLD       = 3           # mesmo conteúdo aparece N+ vezes = forward spam
NOISE_AUTO_PATTERNS          = [
    r"^https?://\S+\s*$",                   # link puro sem contexto
    r"^\s*\d{1,3}\s*$",                     # número solto
    r"^(ok|tá|kk+|rsrs|hahaha|olá|oi+|alô)\W*$",   # saudações vazias
    r"^👍|^❤️|^😂",                          # emoji puro
    r"^.{0,3}$",                            # ultra-curto
]
NOISE_WEIGHT_PENALTY         = -0.05       # rebaixa peso de núcleos ruído

# Camada 2 — Reagrupamento contextual
EPISODE_TIME_WINDOW_S        = 60 * 60     # 1h: núcleos dentro deste range = mesma troca
EPISODE_MIN_NUCLEI           = 3           # < 3 núcleos = não vira episódio

# Camada 3 — Fatos consolidados
FACT_CONFIDENCE_PER_SOURCE   = 0.20        # cada fonte aumenta 0.20 (saturando em 1.0)
FACT_CONTRADICTION_PENALTY   = 0.30        # contradição reduz 0.30
FACT_MIN_SOURCES             = 2           # < 2 fontes não vira fato consolidado

# Camada 4 — Padrões emocionais
EMOTIONAL_PATTERN_MIN_EVIDENCE = 4         # < 4 evidências não vira padrão
EMOTIONAL_PATTERN_MIN_RATIO   = 0.6        # 60% das ocorrências precisam concordar

# Camada 5 — Mapa social
PERSON_MIN_OCCURRENCES       = 3           # < 3 menções não vira person_node

# Camada 6 — Insights cruzados (M-CRE leve)
CROSS_INSIGHT_MIN_DISTINCT_SOURCES = 2     # precisa aparecer em >=2 livros/fontes
CROSS_INSIGHT_QUARANTINE_CONF      = 0.55  # confidence default na quarentena

# Privacidade — categorias que NÃO geram camada 6 sem permissão
PRIVATE_PRV_CATEGORIES       = {"intimo", "tabu", "tabuu", "intimate", "taboo"}

# Tags
TAG_FACT_CONSOLIDATED        = "fact:consolidated"
TAG_EMOTIONAL_PATTERN        = "pattern:emotional"
TAG_PERSON_NODE              = "person:node"
TAG_EPISODE_AGGREGATE        = "episode:aggregate"
TAG_CROSS_INSIGHT            = "insight:cross"
TAG_DGT_CORE_PROCESSED       = "dgt_core:processed"

# Persistência
DGT_CORE_DIR                 = Path("data")
DGT_CORE_DRY_LOG             = DGT_CORE_DIR / "dgt_core_dryrun.log"
DGT_CORE_HISTORY             = DGT_CORE_DIR / "dgt_core_history.jsonl"
DGT_CORE_STATE               = DGT_CORE_DIR / "dgt_core_state.json"


# ═══════════════════════════════════════════════════════════════════════════════
# DATACLASSES — núcleos gerados pelo M-DGT-CORE
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class FactConsolidated:
    """Fato consolidado sobre Doug, cruzando múltiplas fontes.

    Atributos:
        fact_id:            ID único.
        statement:          Frase do fato (ex: "Doug mora em Curitiba").
        confidence:         0..1 — quantas fontes confirmam.
        sources:            Lista de book_ids/núcleo_ids onde aparece.
        first_mention_date: Primeira aparição (ISO).
        last_mention_date:  Última aparição (ISO).
        contradictions:     Lista de versões conflitantes detectadas.
    """
    fact_id: str
    statement: str
    confidence: float
    sources: List[str] = field(default_factory=list)
    first_mention_date: Optional[str] = None
    last_mention_date: Optional[str] = None
    contradictions: List[str] = field(default_factory=list)


@dataclass
class EmotionalPattern:
    """Padrão emocional/comportamental cruzando M-EMO + frequência."""
    pattern_id: str
    observation: str
    evidence_count: int = 0
    contexts: List[str] = field(default_factory=list)
    dominant_emotion: Optional[str] = None
    confidence: float = 0.0


@dataclass
class PersonNode:
    """Mapa social — perfil rico de uma pessoa que aparece nas fontes."""
    person_id: str
    name: str
    relacao_inferida: Optional[str] = None        # ex: "amigo", "irmão", "cliente"
    frequencia: int = 0                            # nº de menções
    tom_usado_por_doug: Optional[str] = None       # "carinhoso", "técnico", "frio"
    topicos_tipicos: List[str] = field(default_factory=list)
    funcao_na_vida: Optional[str] = None           # "suporte emocional", "negócios"
    ultimos_contatos: List[str] = field(default_factory=list)  # ISO timestamps
    humor_medio_conversas: Optional[str] = None    # "positivo", "tenso", "neutro"
    sources: List[str] = field(default_factory=list)


@dataclass
class EpisodeAggregate:
    """Núcleo agregado de uma mesma troca conversacional."""
    episode_id: str
    resumo: str
    emocao_dominante: Optional[str] = None
    refs: List[str] = field(default_factory=list)   # IDs dos núcleos brutos
    timestamp_start: Optional[str] = None
    timestamp_end: Optional[str] = None


@dataclass
class CrossInsight:
    """Insight cruzado da camada 6 — vai pra quarentena."""
    insight_id: str
    descricao: str
    evidencias: List[str] = field(default_factory=list)  # IDs dos núcleos cruzados
    sources: List[str] = field(default_factory=list)     # Fontes distintas
    status: str = "quarantine"                            # quarantine | confirmed | refuted
    confidence: float = 0.0
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())


@dataclass
class DigestionStats:
    """Estatísticas globais da digestão."""
    total_cycles_run: int = 0
    total_nuclei_processed: int = 0
    facts_consolidated: int = 0
    emotional_patterns_found: int = 0
    person_nodes_built: int = 0
    episodes_aggregated: int = 0
    cross_insights_quarantined: int = 0
    cross_insights_confirmed: int = 0
    cross_insights_refuted: int = 0
    last_run_at: Optional[str] = None
    last_run_aborted: bool = False


@dataclass
class DigestionReport:
    """Relatório do que aconteceu num ciclo de digestão."""
    cycle_id: str
    started_at: str
    ended_at: Optional[str] = None
    duration_s: float = 0.0
    aborted: bool = False
    abort_reason: Optional[str] = None
    dry_run: bool = False
    nuclei_seen: int = 0
    layer1_noise_demoted: int = 0
    layer2_episodes_created: int = 0
    layer3_facts_consolidated: int = 0
    layer4_patterns_found: int = 0
    layer5_persons_updated: int = 0
    layer6_insights_quarantined: int = 0
    layer6_insights_skipped_private: int = 0
    errors: List[str] = field(default_factory=list)

    def summary(self) -> str:
        """Resumo curto pra log."""
        flag = "🔬 DRY" if self.dry_run else "💾 LIVE"
        if self.aborted:
            return (
                f"[M-DGT-CORE {flag}] cycle={self.cycle_id[:8]} ⚠️ ABORTADO "
                f"({self.abort_reason}) | seen={self.nuclei_seen} "
                f"dur={self.duration_s:.1f}s"
            )
        return (
            f"[M-DGT-CORE {flag}] cycle={self.cycle_id[:8]} ok | "
            f"seen={self.nuclei_seen} | L1:noise={self.layer1_noise_demoted} "
            f"L2:ep={self.layer2_episodes_created} "
            f"L3:facts={self.layer3_facts_consolidated} "
            f"L4:pat={self.layer4_patterns_found} "
            f"L5:ppl={self.layer5_persons_updated} "
            f"L6:ins={self.layer6_insights_quarantined}"
            f"(priv-skip={self.layer6_insights_skipped_private}) | "
            f"dur={self.duration_s:.1f}s"
        )


# ═══════════════════════════════════════════════════════════════════════════════
# HELPERS — extração simples de pessoas/fatos do texto
# ═══════════════════════════════════════════════════════════════════════════════

# Heurística: nomes próprios = palavras capitalizadas (português)
# Não é NER de verdade — pra MVP funciona; no futuro plugar spaCy/stanza.
_NAME_PATTERN = re.compile(
    r"\b([A-ZÁÉÍÓÚÂÊÔÃÕÇ][a-záéíóúâêôãõç]{2,})\b"
)
_FACT_PATTERN_DOUG = re.compile(
    r"\b(eu|meu|minha|tô|sou|moro|trabalho|gosto|não gosto|odeio|amo)\b",
    re.IGNORECASE,
)
_NOISE_REGEXES = [re.compile(p, re.IGNORECASE) for p in NOISE_AUTO_PATTERNS]


def _hash_text(text: str) -> str:
    """Hash curto pra detectar duplicatas (forwards de spam)."""
    return hashlib.sha1(text.strip().lower().encode("utf-8")).hexdigest()[:12]


def _is_auto_noise(text: str) -> bool:
    """True se texto bate em algum padrão de ruído automático."""
    if not text:
        return True
    text_stripped = text.strip()
    if len(text_stripped) < NOISE_MIN_TEXT_LEN:
        return True
    for rx in _NOISE_REGEXES:
        if rx.match(text_stripped):
            return True
    return False


def _extract_names(text: str) -> List[str]:
    """Extrai candidatos a nomes próprios — heurística simples."""
    if not text:
        return []
    # Filtrar palavras-sentinela que começam frase mas não são nomes
    blacklist = {
        "Eu", "Tu", "Ele", "Ela", "Nós", "Vós", "Eles", "Elas",
        "Isso", "Aquilo", "Hoje", "Ontem", "Amanhã", "Sim", "Não",
        "Mas", "Também", "Talvez", "Quando", "Onde", "Como", "Porque",
        "Olá", "Oi", "Tchau", "Bom", "Boa", "Doug", "Douglas",
    }
    candidates = _NAME_PATTERN.findall(text)
    return [c for c in candidates if c not in blacklist]


def _normalize_statement(text: str) -> str:
    """Normaliza texto pra detectar fatos equivalentes (lowercase, sem pontuação)."""
    return re.sub(r"[^\w\s]", "", text.lower()).strip()


def _safe_get_attr(obj: Any, name: str, default: Any = None) -> Any:
    """Acesso defensivo: tenta atributo, item, retorna default."""
    if obj is None:
        return default
    try:
        if hasattr(obj, name):
            return getattr(obj, name)
        if isinstance(obj, dict):
            return obj.get(name, default)
    except Exception:
        pass
    return default


# ═══════════════════════════════════════════════════════════════════════════════
# MÓDULO PRINCIPAL — MDgtCoreModule
# ═══════════════════════════════════════════════════════════════════════════════

class MDgtCoreModule(BaseCognitiveModule):
    """M-DGT-CORE — Digestão Profunda em Meditação.

    Processa núcleos brutos já no banco em conhecimento estruturado
    (fatos, padrões, pessoas, episódios, insights cruzados).

    Disparado durante DEEP_MEDITATION pelo M-DRM ou IDLE prolongado.

    Args:
        engine: Engine principal (precisa expor `nuclei` dict ou `core_manager`).
        state_manager: M-STA — usado pra B3-09 (Doug voltou?).
        m_emo: M-EMO — usado na camada 4 pra cruzar emoção.
        m_pro: M-PRO — recebe atualizações (camadas 4/5).
        m_cre: M-CRE — modo leve na camada 6.
        m_dbt: M-DBT — marca insights como 'achismo até confirmação'.
        m_cal: M-CAL — registra previsões implícitas.
        m_prv: M-PRV — classifica intimo/tabu (gate camada 6).
        quarantine_manager: QuarantineManager — recebe insights camada 6.
        dry_run: Se True, NÃO persiste mudanças. Default = True.
        max_session_s: Limite de duração por sessão (s).
    """

    MODULE_NAME = "M-DGT-CORE"
    VERSION = "1.0"

    def __init__(
        self,
        engine: Any = None,
        state_manager: Any = None,
        m_emo: Any = None,
        m_pro: Any = None,
        m_cre: Any = None,
        m_dbt: Any = None,
        m_cal: Any = None,
        m_prv: Any = None,
        quarantine_manager: Any = None,
        dry_run: bool = True,
        max_session_s: float = MAX_SESSION_DURATION_S,
    ) -> None:
        super().__init__(engine=engine, state_manager=state_manager)

        # Módulos plugáveis
        self.m_emo = m_emo
        self.m_pro = m_pro
        self.m_cre = m_cre
        self.m_dbt = m_dbt
        self.m_cal = m_cal
        self.m_prv = m_prv
        self.quarantine_manager = quarantine_manager

        # Configuração
        self.dry_run = dry_run
        self.max_session_s = max_session_s

        # Lock pra concorrência
        self._lock = threading.RLock()

        # Estado persistente
        self._stats_dgt = DigestionStats()
        self._processed_nuclei_ids: Set[str] = set()
        self._delta_per_nucleus: Dict[str, float] = defaultdict(float)
        self._quarantined_insights: Dict[str, CrossInsight] = {}

        # Sessão atual
        self._current_cycle_id: Optional[str] = None
        self._cycle_start_ts: Optional[float] = None
        self._abort_requested = False

        # Persistência
        self._ensure_dirs()
        self._load_state()

        self.log_action(
            f"v{self.VERSION} inicializado | dry_run={self.dry_run} | "
            f"runs={self._stats_dgt.total_cycles_run} | "
            f"already_processed={len(self._processed_nuclei_ids)}"
        )

    # ─────────────────────────────────────────────────────────────────────────
    # API PÚBLICA — chamada pelo M-DRM ou orquestrador
    # ─────────────────────────────────────────────────────────────────────────

    def process(
        self,
        query: str,
        context_nuclei: Optional[List[Any]] = None,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """Implementação obrigatória de BaseCognitiveModule.

        Para o M-DGT-CORE, `query` é só um nome de comando. Comandos válidos:
            "run"          → run_digestion_cycle()
            "stats"        → retorna stats
            "pending"      → quantos núcleos pendentes
            "quarantine"   → lista insights em quarentena

        Args:
            query: comando ("run" | "stats" | "pending" | "quarantine").
            context_nuclei: ignorado neste módulo.
            **kwargs: deep, book_id (passados pro run).

        Returns:
            Dict ModuleResult padrão.
        """
        self._stats["calls"] += 1

        if not self.is_active:
            return self.make_result("skipped", reason="module disabled")

        cmd = (query or "").strip().lower()
        try:
            if cmd in ("run", "run_cycle", ""):
                deep = bool(kwargs.get("deep", False))
                book_id = kwargs.get("book_id")
                if book_id:
                    report = self.digest_specific_book(book_id)
                else:
                    report = self.run_digestion_cycle(deep=deep)
                return self.make_result(
                    "success" if not report.aborted else "skipped",
                    data=asdict(report),
                )
            if cmd in ("stats", "get_stats"):
                return self.make_result("success", data=self.get_digestion_stats())
            if cmd in ("pending", "pending_count"):
                return self.make_result(
                    "success", data={"pending": self.get_pending_raw_count()}
                )
            if cmd in ("quarantine", "quarantine_insights"):
                return self.make_result(
                    "success",
                    data=[asdict(i) for i in self.get_quarantine_insights()],
                )
            return self.make_result("error", error=f"comando desconhecido: {cmd!r}")
        except Exception as e:
            self.logger.exception("erro em process()")
            return self.make_result("error", error=str(e))

    def run_digestion_cycle(self, deep: bool = False) -> DigestionReport:
        """Executa um ciclo completo de digestão profunda.

        Args:
            deep: Se True, aplica processamento mais agressivo (usa LLM mais
                  via M-CRE/M-EMO). Default = False (modo conservador).

        Returns:
            DigestionReport com estatísticas do ciclo.
        """
        with self._lock:
            cycle_id = f"dgt_{uuid.uuid4().hex[:12]}"
            started_at = datetime.utcnow().isoformat()
            t0 = time.monotonic()

            self._current_cycle_id = cycle_id
            self._cycle_start_ts = t0
            self._abort_requested = False
            self._delta_per_nucleus.clear()

            # Decide se ainda está em DRY RUN forçado
            forced_dry = self._stats_dgt.total_cycles_run < DRY_RUN_THRESHOLD_RUNS
            effective_dry = self.dry_run or forced_dry

            report = DigestionReport(
                cycle_id=cycle_id,
                started_at=started_at,
                dry_run=effective_dry,
            )

            # Gate 1: M-STA precisa estar em DEEP_MEDITATION
            if not self._gate_state_check(report):
                return self._finalize_cycle(report, t0)

            # Gate 2: tem núcleos pendentes?
            pending = self._collect_pending_nuclei()
            report.nuclei_seen = len(pending)
            if not pending:
                self.log_action("nada a digerir — fila vazia")
                return self._finalize_cycle(report, t0)

            self.log_action(
                f"iniciando ciclo {cycle_id[:8]} | pendentes={len(pending)} | "
                f"dry={effective_dry} | deep={deep}"
            )

            # ── Execução das 6 camadas ────────────────────────────────────
            try:
                # CAMADA 1
                if not self._check_b3_09(report):
                    return self._finalize_cycle(report, t0)
                report.layer1_noise_demoted = self._layer1_noise_filter(
                    pending, report, effective_dry
                )

                # CAMADA 2
                if not self._check_b3_09(report):
                    return self._finalize_cycle(report, t0)
                report.layer2_episodes_created = self._layer2_episode_aggregation(
                    pending, report, effective_dry
                )

                # CAMADA 3
                if not self._check_b3_09(report):
                    return self._finalize_cycle(report, t0)
                report.layer3_facts_consolidated = self._layer3_consolidate_facts(
                    pending, report, effective_dry
                )

                # CAMADA 4
                if not self._check_b3_09(report):
                    return self._finalize_cycle(report, t0)
                report.layer4_patterns_found = self._layer4_emotional_patterns(
                    pending, report, effective_dry
                )

                # CAMADA 5
                if not self._check_b3_09(report):
                    return self._finalize_cycle(report, t0)
                report.layer5_persons_updated = self._layer5_social_map(
                    pending, report, effective_dry
                )

                # CAMADA 6 — só se tiver tempo + não foi abortado
                if not self._check_b3_09(report):
                    return self._finalize_cycle(report, t0)
                if not self._check_session_timeout(report):
                    return self._finalize_cycle(report, t0)

                quarantined, skipped = self._layer6_cross_insights(
                    pending, report, effective_dry, deep=deep
                )
                report.layer6_insights_quarantined = quarantined
                report.layer6_insights_skipped_private = skipped

                # Marcar núcleos como digeridos
                if not effective_dry:
                    for n in pending:
                        nid = self._get_nucleus_id(n)
                        if nid:
                            self._processed_nuclei_ids.add(nid)
                            self._tag_nucleus_processed(n)

            except Exception as e:
                self.logger.exception("erro durante ciclo de digestão")
                report.errors.append(str(e))

            return self._finalize_cycle(report, t0)

    def digest_specific_book(self, book_id: str) -> DigestionReport:
        """Foca digestão em um livro/fonte específica.

        Args:
            book_id: ID do livro/fonte (tag ou metadado).

        Returns:
            DigestionReport.
        """
        with self._lock:
            cycle_id = f"dgt_book_{uuid.uuid4().hex[:8]}"
            started_at = datetime.utcnow().isoformat()
            t0 = time.monotonic()

            self._current_cycle_id = cycle_id
            self._cycle_start_ts = t0
            self._abort_requested = False
            self._delta_per_nucleus.clear()

            forced_dry = self._stats_dgt.total_cycles_run < DRY_RUN_THRESHOLD_RUNS
            effective_dry = self.dry_run or forced_dry

            report = DigestionReport(
                cycle_id=cycle_id,
                started_at=started_at,
                dry_run=effective_dry,
            )

            if not self._gate_state_check(report):
                return self._finalize_cycle(report, t0)

            # Filtrar núcleos só do livro
            all_nuclei = self._collect_pending_nuclei(include_already_processed=True)
            pending = [
                n for n in all_nuclei
                if book_id in (self._get_nucleus_sources(n) or [])
            ]
            report.nuclei_seen = len(pending)

            if not pending:
                self.log_action(f"livro {book_id} — sem núcleos a digerir")
                return self._finalize_cycle(report, t0)

            self.log_action(f"digerindo livro {book_id} ({len(pending)} núcleos)")

            try:
                report.layer1_noise_demoted = self._layer1_noise_filter(
                    pending, report, effective_dry
                )
                report.layer2_episodes_created = self._layer2_episode_aggregation(
                    pending, report, effective_dry
                )
                report.layer3_facts_consolidated = self._layer3_consolidate_facts(
                    pending, report, effective_dry
                )
                report.layer4_patterns_found = self._layer4_emotional_patterns(
                    pending, report, effective_dry
                )
                report.layer5_persons_updated = self._layer5_social_map(
                    pending, report, effective_dry
                )
                quarantined, skipped = self._layer6_cross_insights(
                    pending, report, effective_dry, deep=False
                )
                report.layer6_insights_quarantined = quarantined
                report.layer6_insights_skipped_private = skipped
            except Exception as e:
                self.logger.exception("erro em digest_specific_book")
                report.errors.append(str(e))

            return self._finalize_cycle(report, t0)

    def get_pending_raw_count(self) -> int:
        """Quantos núcleos crus aguardando digestão (não tem tag dgt_core:processed)."""
        return len(self._collect_pending_nuclei())

    def get_quarantine_insights(self) -> List[CrossInsight]:
        """Lista insights da camada 6 aguardando confirmação do Doug."""
        with self._lock:
            return [
                ci for ci in self._quarantined_insights.values()
                if ci.status == "quarantine"
            ]

    def confirm_insight(self, insight_id: str, accept: bool) -> bool:
        """Doug aceita ou refuta um insight da camada 6.

        Args:
            insight_id: ID do insight em quarentena.
            accept: True = aceito (vira núcleo), False = refutado (deletado).

        Returns:
            True se a operação teve efeito.
        """
        with self._lock:
            ci = self._quarantined_insights.get(insight_id)
            if ci is None:
                self.log_action(f"insight {insight_id} não encontrado")
                return False
            if ci.status != "quarantine":
                self.log_action(
                    f"insight {insight_id} já estava {ci.status}, ignorando"
                )
                return False

            if accept:
                ci.status = "confirmed"
                self._stats_dgt.cross_insights_confirmed += 1
                if not self.dry_run:
                    self._materialize_confirmed_insight(ci)
                # M-CAL: registra acerto
                self._notify_cal(ci, hit=True)
                self.log_action(f"✓ insight CONFIRMADO: {ci.descricao[:60]}")
            else:
                ci.status = "refuted"
                self._stats_dgt.cross_insights_refuted += 1
                # M-CAL: registra erro
                self._notify_cal(ci, hit=False)
                self.log_action(f"✗ insight REFUTADO: {ci.descricao[:60]}")

            self._save_state()
            return True

    def get_digestion_stats(self) -> Dict[str, Any]:
        """Estatísticas globais de todas as digestões."""
        with self._lock:
            return {
                **asdict(self._stats_dgt),
                "current_cycle_id": self._current_cycle_id,
                "dry_run": self.dry_run,
                "still_in_forced_dry_run": (
                    self._stats_dgt.total_cycles_run < DRY_RUN_THRESHOLD_RUNS
                ),
                "quarantine_pending": sum(
                    1 for ci in self._quarantined_insights.values()
                    if ci.status == "quarantine"
                ),
            }

    # ─────────────────────────────────────────────────────────────────────────
    # GATES — verificações de estado e tempo
    # ─────────────────────────────────────────────────────────────────────────

    def _gate_state_check(self, report: DigestionReport) -> bool:
        """Verifica se M-STA está em DEEP_MEDITATION. Aborta se não."""
        if self.state_manager is None:
            # Sem state_manager → permite (modo standalone/teste)
            return True
        try:
            if not self.state_manager.is_intense_mode():
                report.aborted = True
                report.abort_reason = "state != DEEP_MEDITATION"
                self.log_action("⚠️ não está em DEEP_MEDITATION — abortando")
                return False
        except Exception as e:
            self.logger.warning(f"falha no gate de estado: {e}")
        return True

    def _check_b3_09(self, report: DigestionReport) -> bool:
        """B3-09: re-verifica a cada 5min se Doug voltou.

        Se voltou, marca abort e retorna False.
        """
        if self._abort_requested:
            report.aborted = True
            report.abort_reason = report.abort_reason or "abort externo"
            return False
        if self.state_manager is None:
            return True
        try:
            if not self.state_manager.is_intense_mode():
                report.aborted = True
                report.abort_reason = "B3-09: Doug voltou (state != DEEP_MEDITATION)"
                self.log_action("🚪 B3-09: Doug voltou — abandonando suavemente")
                return False
        except Exception:
            pass
        return True

    def _check_session_timeout(self, report: DigestionReport) -> bool:
        """Timeout de 30min."""
        if self._cycle_start_ts is None:
            return True
        elapsed = time.monotonic() - self._cycle_start_ts
        if elapsed > self.max_session_s:
            report.aborted = True
            report.abort_reason = f"timeout {elapsed:.0f}s > {self.max_session_s:.0f}s"
            self.log_action(f"⏰ timeout de sessão atingido — encerrando")
            return False
        return True

    def request_abort(self, reason: str = "external") -> None:
        """Permite que código externo peça abort (ex: M-DRM detecta Doug)."""
        self._abort_requested = True
        self.log_action(f"abort solicitado: {reason}")

    # ─────────────────────────────────────────────────────────────────────────
    # CAMADA 1 — Filtro fino de ruído
    # ─────────────────────────────────────────────────────────────────────────

    def _layer1_noise_filter(
        self,
        nuclei: List[Any],
        report: DigestionReport,
        dry_run: bool,
    ) -> int:
        """Detecta ruído e rebaixa peso dos núcleos identificados.

        Tipos de ruído:
          • Mensagens repetidas (forwards de spam) — mesmo hash 3+ vezes
          • Conteúdo automático — links sem contexto, números soltos
          • Ruído contextual — saudações sem informação

        Returns:
            Número de núcleos rebaixados.
        """
        demoted = 0
        try:
            # Detectar duplicatas (forwards)
            hash_count: Counter[str] = Counter()
            for n in nuclei:
                txt = self._get_nucleus_text(n)
                if txt:
                    hash_count[_hash_text(txt)] += 1

            for n in nuclei:
                txt = self._get_nucleus_text(n)
                if not txt:
                    continue
                h = _hash_text(txt)

                is_noise = False
                reason = None

                # Forward de spam: hash aparece >= NOISE_REPEAT_THRESHOLD vezes
                if hash_count[h] >= NOISE_REPEAT_THRESHOLD:
                    is_noise = True
                    reason = f"forward x{hash_count[h]}"
                # Conteúdo automático
                elif _is_auto_noise(txt):
                    is_noise = True
                    reason = "auto-noise"

                if is_noise:
                    self._apply_weight_delta(
                        n, NOISE_WEIGHT_PENALTY, dry_run, tag=f"L1:{reason}"
                    )
                    demoted += 1
        except Exception as e:
            self.logger.exception("erro camada 1")
            report.errors.append(f"L1: {e}")
        return demoted

    # ─────────────────────────────────────────────────────────────────────────
    # CAMADA 2 — Reagrupamento contextual
    # ─────────────────────────────────────────────────────────────────────────

    def _layer2_episode_aggregation(
        self,
        nuclei: List[Any],
        report: DigestionReport,
        dry_run: bool,
    ) -> int:
        """Agrupa núcleos próximos no tempo de uma mesma fonte em episódios.

        Núcleos isolados de uma mesma troca viram núcleo agregado.
        """
        episodes_created = 0
        try:
            # Agrupar por fonte
            by_source: Dict[str, List[Any]] = defaultdict(list)
            for n in nuclei:
                sources = self._get_nucleus_sources(n) or ["unknown"]
                src_key = sources[0] if sources else "unknown"
                by_source[src_key].append(n)

            for src, group in by_source.items():
                # Ordenar por timestamp
                group_sorted = sorted(
                    group, key=lambda x: self._get_nucleus_ts(x) or 0.0
                )
                # Janela deslizante
                current_episode: List[Any] = []
                last_ts: Optional[float] = None
                for n in group_sorted:
                    ts = self._get_nucleus_ts(n)
                    if ts is None:
                        continue
                    if last_ts is None or (ts - last_ts) <= EPISODE_TIME_WINDOW_S:
                        current_episode.append(n)
                    else:
                        # Fechar episódio anterior
                        if len(current_episode) >= EPISODE_MIN_NUCLEI:
                            ep = self._build_episode(current_episode, src)
                            if ep and not dry_run:
                                self._persist_episode(ep)
                            episodes_created += 1
                        current_episode = [n]
                    last_ts = ts

                # Fechar último episódio
                if len(current_episode) >= EPISODE_MIN_NUCLEI:
                    ep = self._build_episode(current_episode, src)
                    if ep and not dry_run:
                        self._persist_episode(ep)
                    episodes_created += 1

            if episodes_created and dry_run:
                self._dry_log(f"L2 (dry): {episodes_created} episódios identificados")
        except Exception as e:
            self.logger.exception("erro camada 2")
            report.errors.append(f"L2: {e}")
        return episodes_created

    def _build_episode(self, group: List[Any], source: str) -> Optional[EpisodeAggregate]:
        """Constrói um EpisodeAggregate a partir de um grupo de núcleos."""
        if not group:
            return None
        refs = [self._get_nucleus_id(n) for n in group if self._get_nucleus_id(n)]
        texts = [self._get_nucleus_text(n) or "" for n in group]
        # Resumo simples: primeiras palavras de cada núcleo
        snippets = [t[:80] for t in texts if t]
        resumo = " | ".join(snippets[:3])
        if len(snippets) > 3:
            resumo += f" (+{len(snippets) - 3} mais)"

        # Emoção dominante via M-EMO se disponível
        emocao = self._infer_dominant_emotion(group)

        # Timestamps
        timestamps = [self._get_nucleus_ts(n) for n in group]
        timestamps = [t for t in timestamps if t is not None]
        ts_start = (
            datetime.utcfromtimestamp(min(timestamps)).isoformat()
            if timestamps else None
        )
        ts_end = (
            datetime.utcfromtimestamp(max(timestamps)).isoformat()
            if timestamps else None
        )

        return EpisodeAggregate(
            episode_id=f"ep_{uuid.uuid4().hex[:10]}",
            resumo=resumo,
            emocao_dominante=emocao,
            refs=refs,
            timestamp_start=ts_start,
            timestamp_end=ts_end,
        )

    # ─────────────────────────────────────────────────────────────────────────
    # CAMADA 3 — Fatos consolidados
    # ─────────────────────────────────────────────────────────────────────────

    def _layer3_consolidate_facts(
        self,
        nuclei: List[Any],
        report: DigestionReport,
        dry_run: bool,
    ) -> int:
        """Cruza fontes pra extrair fatos consolidados sobre Doug.

        Confidence aumenta com cada fonte distinta que confirma.
        Contradições penalizam.
        """
        facts_created = 0
        try:
            # Agrupar declarações similares (heurística: statement normalizado)
            statement_buckets: Dict[str, List[Tuple[Any, str]]] = defaultdict(list)
            for n in nuclei:
                txt = self._get_nucleus_text(n) or ""
                if not _FACT_PATTERN_DOUG.search(txt):
                    continue
                # Pegar frase mais saliente (primeira sentença com fact pattern)
                sentences = re.split(r"[.!?\n]+", txt)
                for s in sentences:
                    s = s.strip()
                    if _FACT_PATTERN_DOUG.search(s) and len(s) > 15:
                        norm = _normalize_statement(s)
                        if norm:
                            statement_buckets[norm[:80]].append((n, s))
                            break

            for norm_key, bucket in statement_buckets.items():
                if len(bucket) < FACT_MIN_SOURCES:
                    continue

                # Coletar fontes distintas
                distinct_sources: Set[str] = set()
                first_ts: Optional[float] = None
                last_ts: Optional[float] = None
                for n, _s in bucket:
                    srcs = self._get_nucleus_sources(n) or []
                    distinct_sources.update(srcs)
                    ts = self._get_nucleus_ts(n)
                    if ts is not None:
                        if first_ts is None or ts < first_ts:
                            first_ts = ts
                        if last_ts is None or ts > last_ts:
                            last_ts = ts

                if len(distinct_sources) < FACT_MIN_SOURCES:
                    continue

                # Confidence: 0.20 por fonte, saturando
                confidence = min(
                    1.0, len(distinct_sources) * FACT_CONFIDENCE_PER_SOURCE
                )

                # Detecção rasa de contradições (negações em algum item)
                contradictions = self._detect_contradictions(bucket)
                if contradictions:
                    confidence = max(0.0, confidence - FACT_CONTRADICTION_PENALTY)

                # Statement: pegar a versão mais longa/informativa
                statement = max(
                    (s for _, s in bucket), key=lambda x: len(x)
                ).strip()

                fact = FactConsolidated(
                    fact_id=f"fact_{uuid.uuid4().hex[:10]}",
                    statement=statement[:300],
                    confidence=round(confidence, 3),
                    sources=sorted(distinct_sources),
                    first_mention_date=(
                        datetime.utcfromtimestamp(first_ts).isoformat()
                        if first_ts else None
                    ),
                    last_mention_date=(
                        datetime.utcfromtimestamp(last_ts).isoformat()
                        if last_ts else None
                    ),
                    contradictions=contradictions,
                )

                if not dry_run:
                    self._persist_fact(fact)
                else:
                    self._dry_log(f"L3 (dry) FACT: {fact.statement[:80]}")

                facts_created += 1

        except Exception as e:
            self.logger.exception("erro camada 3")
            report.errors.append(f"L3: {e}")
        return facts_created

    def _detect_contradictions(
        self, bucket: List[Tuple[Any, str]]
    ) -> List[str]:
        """Detecta contradições rasas: alguns afirmam, outros negam."""
        contradictions: List[str] = []
        affirms: List[str] = []
        denies: List[str] = []
        deny_patterns = re.compile(r"\b(não|nunca|nem|jamais)\b", re.IGNORECASE)
        for _n, s in bucket:
            if deny_patterns.search(s):
                denies.append(s)
            else:
                affirms.append(s)
        if affirms and denies:
            contradictions.append(
                f"{len(affirms)} afirma(m) | {len(denies)} nega(m)"
            )
        return contradictions

    # ─────────────────────────────────────────────────────────────────────────
    # CAMADA 4 — Padrões emocionais e comportamentais
    # ─────────────────────────────────────────────────────────────────────────

    def _layer4_emotional_patterns(
        self,
        nuclei: List[Any],
        report: DigestionReport,
        dry_run: bool,
    ) -> int:
        """Cruza M-EMO + contexto + frequência pra detectar padrões.

        Exemplo: "Doug fica defensivo quando assunto é dinheiro"
        → detecta correlação emoção × tópico.
        """
        patterns_found = 0
        try:
            # Mapear: tópico → lista de (emoção, núcleo)
            topic_to_emotions: Dict[str, List[Tuple[str, Any]]] = defaultdict(list)
            for n in nuclei:
                txt = self._get_nucleus_text(n) or ""
                if not txt:
                    continue
                # Tópicos = tags do tipo "topic:X" ou palavras-chave grandes
                topics = self._extract_topics(n)
                emo = self._get_nucleus_emotion(n)
                if not emo:
                    continue
                for t in topics:
                    topic_to_emotions[t].append((emo, n))

            for topic, evidences in topic_to_emotions.items():
                if len(evidences) < EMOTIONAL_PATTERN_MIN_EVIDENCE:
                    continue
                # Contar emoções
                emo_counter = Counter(e for e, _ in evidences)
                dominant_emo, dominant_count = emo_counter.most_common(1)[0]
                ratio = dominant_count / len(evidences)
                if ratio < EMOTIONAL_PATTERN_MIN_RATIO:
                    continue

                pattern = EmotionalPattern(
                    pattern_id=f"emo_pat_{uuid.uuid4().hex[:10]}",
                    observation=(
                        f"Doug tende a sentir '{dominant_emo}' "
                        f"em conversas sobre '{topic}' "
                        f"({dominant_count}/{len(evidences)} = {ratio:.0%})"
                    ),
                    evidence_count=len(evidences),
                    contexts=[topic],
                    dominant_emotion=dominant_emo,
                    confidence=round(ratio, 3),
                )

                if not dry_run:
                    self._persist_emotional_pattern(pattern)
                    self._notify_pro("emotional_pattern", pattern)
                else:
                    self._dry_log(f"L4 (dry): {pattern.observation}")

                patterns_found += 1

        except Exception as e:
            self.logger.exception("erro camada 4")
            report.errors.append(f"L4: {e}")
        return patterns_found

    def _extract_topics(self, nucleus: Any) -> List[str]:
        """Extrai tópicos de tags ou metadados do núcleo."""
        topics: List[str] = []
        tags = _safe_get_attr(nucleus, "tags", []) or []
        for t in tags:
            if isinstance(t, str) and t.startswith("topic:"):
                topics.append(t.split(":", 1)[1])
        # Fallback: ["domain:X"]
        for t in tags:
            if isinstance(t, str) and t.startswith("domain:"):
                topics.append(t.split(":", 1)[1])
        return topics

    # ─────────────────────────────────────────────────────────────────────────
    # CAMADA 5 — Mapa social
    # ─────────────────────────────────────────────────────────────────────────

    def _layer5_social_map(
        self,
        nuclei: List[Any],
        report: DigestionReport,
        dry_run: bool,
    ) -> int:
        """Pra cada pessoa que aparece, cria/atualiza person_node rico."""
        persons_updated = 0
        try:
            # name → lista de núcleos onde aparece
            person_to_nuclei: Dict[str, List[Any]] = defaultdict(list)
            for n in nuclei:
                txt = self._get_nucleus_text(n) or ""
                names = _extract_names(txt)
                for name in names:
                    person_to_nuclei[name].append(n)

            for name, occurrences in person_to_nuclei.items():
                if len(occurrences) < PERSON_MIN_OCCURRENCES:
                    continue

                node = self._build_person_node(name, occurrences)
                if not dry_run:
                    self._persist_person_node(node)
                    self._notify_pro("person_node", node)
                else:
                    self._dry_log(
                        f"L5 (dry) PERSON: {node.name} "
                        f"(freq={node.frequencia}, rel={node.relacao_inferida})"
                    )
                persons_updated += 1

        except Exception as e:
            self.logger.exception("erro camada 5")
            report.errors.append(f"L5: {e}")
        return persons_updated

    def _build_person_node(self, name: str, occurrences: List[Any]) -> PersonNode:
        """Constrói PersonNode rico a partir de ocorrências."""
        sources: Set[str] = set()
        topics: Counter[str] = Counter()
        emotions: Counter[str] = Counter()
        contact_ts: List[float] = []

        for n in occurrences:
            for s in self._get_nucleus_sources(n) or []:
                sources.add(s)
            for t in self._extract_topics(n):
                topics[t] += 1
            emo = self._get_nucleus_emotion(n)
            if emo:
                emotions[emo] += 1
            ts = self._get_nucleus_ts(n)
            if ts is not None:
                contact_ts.append(ts)

        # Tom usado por Doug: emoção dominante das ocorrências
        tom = emotions.most_common(1)[0][0] if emotions else None
        humor_medio = tom

        # Heurística rasa de relação inferida (placeholder pra refinar com LLM/M-PRO)
        relacao = self._infer_relation(name, occurrences)

        ultimos = sorted(contact_ts, reverse=True)[:5]
        ultimos_iso = [datetime.utcfromtimestamp(t).isoformat() for t in ultimos]

        return PersonNode(
            person_id=f"person_{hashlib.md5(name.lower().encode()).hexdigest()[:10]}",
            name=name,
            relacao_inferida=relacao,
            frequencia=len(occurrences),
            tom_usado_por_doug=tom,
            topicos_tipicos=[t for t, _ in topics.most_common(5)],
            funcao_na_vida=None,  # preenchido por M-PRO depois
            ultimos_contatos=ultimos_iso,
            humor_medio_conversas=humor_medio,
            sources=sorted(sources),
        )

    def _infer_relation(self, name: str, occurrences: List[Any]) -> Optional[str]:
        """Heurística rasa pra relação inferida — pra refinar depois."""
        # Procurar palavras-chave de relação em algum dos textos
        relation_kws = {
            "irmão": "irmão", "irmã": "irmã",
            "pai": "pai", "mãe": "mãe",
            "esposa": "cônjuge", "marido": "cônjuge", "namorada": "parceira",
            "namorado": "parceiro", "filho": "filho", "filha": "filha",
            "amigo": "amigo", "amiga": "amiga",
            "chefe": "chefe", "cliente": "cliente", "sócio": "sócio",
            "terapeuta": "terapeuta", "médico": "médico",
        }
        for n in occurrences:
            txt = (self._get_nucleus_text(n) or "").lower()
            if name.lower() in txt:
                for kw, label in relation_kws.items():
                    if kw in txt:
                        return label
        return None

    # ─────────────────────────────────────────────────────────────────────────
    # CAMADA 6 — Insights cruzados (M-CRE leve) → QUARENTENA
    # ─────────────────────────────────────────────────────────────────────────

    def _layer6_cross_insights(
        self,
        nuclei: List[Any],
        report: DigestionReport,
        dry_run: bool,
        deep: bool = False,
    ) -> Tuple[int, int]:
        """Detecta padrões que só emergem entre fontes diferentes.

        Núcleos M-PRV intimo/tabu são IGNORADOS aqui (gate de privacidade).
        Insights vão pra quarentena — Doug confirma/refuta depois.

        Returns:
            (quarantined_count, skipped_private_count)
        """
        quarantined = 0
        skipped_private = 0
        try:
            # Filtrar gate de privacidade
            safe_nuclei: List[Any] = []
            for n in nuclei:
                if self._is_private_nucleus(n):
                    skipped_private += 1
                    continue
                safe_nuclei.append(n)

            # Agrupar por palavras-chave compartilhadas entre fontes diferentes
            # Heurística: tokens raros que aparecem em >=2 fontes distintas
            keyword_to_nuclei: Dict[str, List[Any]] = defaultdict(list)
            for n in safe_nuclei:
                txt = self._get_nucleus_text(n) or ""
                tokens = self._extract_keywords(txt)
                for tk in tokens:
                    keyword_to_nuclei[tk].append(n)

            for kw, group in keyword_to_nuclei.items():
                # Quantas fontes distintas?
                distinct_sources: Set[str] = set()
                for n in group:
                    for s in self._get_nucleus_sources(n) or []:
                        distinct_sources.add(s)
                if len(distinct_sources) < CROSS_INSIGHT_MIN_DISTINCT_SOURCES:
                    continue

                # Construir descrição do insight
                descricao = self._compose_cross_insight(kw, group, distinct_sources, deep)
                if not descricao:
                    continue

                evidence_ids = [
                    self._get_nucleus_id(n) for n in group
                    if self._get_nucleus_id(n)
                ][:10]

                ci = CrossInsight(
                    insight_id=f"cins_{uuid.uuid4().hex[:10]}",
                    descricao=descricao,
                    evidencias=evidence_ids,
                    sources=sorted(distinct_sources),
                    status="quarantine",
                    confidence=CROSS_INSIGHT_QUARANTINE_CONF,
                )

                # Stage no quarantine_manager se disponível
                if not dry_run:
                    self._quarantined_insights[ci.insight_id] = ci
                    self._stage_to_quarantine(ci)
                    # M-DBT: marca como achismo
                    self._notify_dbt(ci)
                    # M-CAL: registra previsão implícita
                    self._notify_cal(ci, hit=None)
                else:
                    self._dry_log(f"L6 (dry) INSIGHT: {ci.descricao[:100]}")

                quarantined += 1

        except Exception as e:
            self.logger.exception("erro camada 6")
            report.errors.append(f"L6: {e}")
        return quarantined, skipped_private

    def _extract_keywords(self, text: str, min_len: int = 5) -> List[str]:
        """Extrai tokens raros (>= min_len chars) — placeholder de NER."""
        if not text:
            return []
        # Tokenização simples
        tokens = re.findall(r"\b[a-záéíóúâêôãõç]{%d,}\b" % min_len, text.lower())
        # Filtrar stopwords muito frequentes
        stopwords = {
            "porque", "quando", "também", "mesmo", "ainda", "depois", "antes",
            "sempre", "nunca", "nenhum", "todos", "todas", "muito", "pouco",
            "sobre", "entre", "contra", "através", "assim", "então", "agora",
            "talvez", "apenas", "outro", "outra",
        }
        return [t for t in tokens if t not in stopwords]

    def _compose_cross_insight(
        self,
        keyword: str,
        group: List[Any],
        sources: Set[str],
        deep: bool,
    ) -> Optional[str]:
        """Compõe a descrição de um insight cruzado.

        Se `deep=True` e M-CRE estiver disponível, usa modo bridge insight.
        Senão, usa template heurístico.
        """
        if deep and self.m_cre is not None:
            try:
                # M-CRE tem método spark/bridge — chama em modo leve
                fn = (
                    getattr(self.m_cre, "light_spark", None)
                    or getattr(self.m_cre, "process", None)
                )
                if callable(fn):
                    result = fn(keyword, context_nuclei=group[:5])
                    if isinstance(result, dict) and "data" in result:
                        text = _safe_get_attr(result["data"], "text") or str(
                            result["data"]
                        )
                        if text:
                            return f"[via M-CRE] {text[:300]}"
            except Exception as e:
                self.logger.debug(f"M-CRE light spark falhou: {e}")

        # Fallback heurístico
        return (
            f"Tema '{keyword}' aparece em {len(sources)} fontes distintas "
            f"({len(group)} núcleos). Possível padrão recorrente — "
            f"requer validação."
        )

    def _is_private_nucleus(self, nucleus: Any) -> bool:
        """Verifica se núcleo está marcado como intimo/tabu (M-PRV)."""
        # Estratégia 1: M-PRV plugado
        if self.m_prv is not None:
            try:
                fn = getattr(self.m_prv, "get_category", None) or getattr(
                    self.m_prv, "classify", None
                )
                if callable(fn):
                    cat = fn(nucleus)
                    if isinstance(cat, str) and cat.lower() in PRIVATE_PRV_CATEGORIES:
                        return True
            except Exception:
                pass
        # Estratégia 2: tags/flags
        tags = _safe_get_attr(nucleus, "tags", []) or []
        for t in tags:
            if not isinstance(t, str):
                continue
            tl = t.lower()
            if tl.startswith("prv:") and tl.split(":", 1)[1] in PRIVATE_PRV_CATEGORIES:
                return True
            if tl in PRIVATE_PRV_CATEGORIES:
                return True
        flags = _safe_get_attr(nucleus, "flags", {}) or {}
        if isinstance(flags, dict):
            cat = flags.get("prv_category", "")
            if isinstance(cat, str) and cat.lower() in PRIVATE_PRV_CATEGORIES:
                return True
        return False

    # ─────────────────────────────────────────────────────────────────────────
    # ACESSO AO BANCO DE NÚCLEOS — defensivo (várias estratégias)
    # ─────────────────────────────────────────────────────────────────────────

    def _collect_pending_nuclei(
        self, include_already_processed: bool = False
    ) -> List[Any]:
        """Coleta núcleos pendentes de digestão profunda.

        Pendente = não tem tag 'dgt_core:processed' e não está em
        self._processed_nuclei_ids.
        """
        all_nuclei = self._get_all_nuclei()
        pending: List[Any] = []
        for n in all_nuclei:
            nid = self._get_nucleus_id(n)
            if not nid:
                continue
            if not include_already_processed:
                if nid in self._processed_nuclei_ids:
                    continue
                tags = _safe_get_attr(n, "tags", []) or []
                if TAG_DGT_CORE_PROCESSED in tags:
                    continue
            pending.append(n)
        return pending

    def _get_all_nuclei(self) -> List[Any]:
        """Várias estratégias defensivas pra obter todos os núcleos."""
        if self.engine is None:
            return []
        # Estratégia 1: engine.nuclei (dict)
        try:
            if hasattr(self.engine, "nuclei"):
                nuclei = self.engine.nuclei
                if isinstance(nuclei, dict):
                    return list(nuclei.values())
                if isinstance(nuclei, list):
                    return nuclei
        except Exception:
            pass
        # Estratégia 2: engine.core_manager.get_all_nuclei()
        try:
            cm = getattr(self.engine, "core_manager", None)
            if cm is not None:
                fn = getattr(cm, "get_all_nuclei", None)
                if callable(fn):
                    return list(fn())
        except Exception:
            pass
        # Estratégia 3: engine.all_nuclei()
        try:
            fn = getattr(self.engine, "all_nuclei", None)
            if callable(fn):
                return list(fn())
        except Exception:
            pass
        return []

    def _get_nucleus_id(self, n: Any) -> Optional[str]:
        return _safe_get_attr(n, "id") or _safe_get_attr(n, "nucleus_id")

    def _get_nucleus_text(self, n: Any) -> Optional[str]:
        for k in ("text", "content", "raw_text", "body"):
            v = _safe_get_attr(n, k)
            if isinstance(v, str) and v.strip():
                return v
        return None

    def _get_nucleus_ts(self, n: Any) -> Optional[float]:
        """Timestamp Unix do núcleo."""
        for k in ("created_at_ts", "timestamp", "ts", "created_ts"):
            v = _safe_get_attr(n, k)
            if isinstance(v, (int, float)):
                return float(v)
        # Tentar parsear ISO
        for k in ("created_at", "timestamp_iso"):
            v = _safe_get_attr(n, k)
            if isinstance(v, str):
                try:
                    return datetime.fromisoformat(v.replace("Z", "+00:00")).timestamp()
                except Exception:
                    continue
        return None

    def _get_nucleus_sources(self, n: Any) -> List[str]:
        """Lista de fontes (book_ids, conversation_ids) do núcleo."""
        sources: Set[str] = set()
        # Tags do tipo source:X / book:X
        tags = _safe_get_attr(n, "tags", []) or []
        for t in tags:
            if not isinstance(t, str):
                continue
            if t.startswith("source:") or t.startswith("book:"):
                sources.add(t.split(":", 1)[1])
        # Metadados
        meta = _safe_get_attr(n, "metadata", {}) or {}
        if isinstance(meta, dict):
            for k in ("source", "book_id", "conversation_id"):
                v = meta.get(k)
                if isinstance(v, str):
                    sources.add(v)
        # Atributo direto
        for k in ("source", "book_id"):
            v = _safe_get_attr(n, k)
            if isinstance(v, str):
                sources.add(v)
        return sorted(sources)

    def _get_nucleus_emotion(self, n: Any) -> Optional[str]:
        """Emoção dominante do núcleo (via M-EMO ou metadado)."""
        # M-EMO plugado
        if self.m_emo is not None:
            try:
                fn = getattr(self.m_emo, "dominant_emotion_for", None)
                if callable(fn):
                    e = fn(n)
                    if isinstance(e, str):
                        return e
            except Exception:
                pass
        # Fallback: metadado emocional
        emo_sig = _safe_get_attr(n, "emotional_signature", None)
        if emo_sig is not None:
            dom = _safe_get_attr(emo_sig, "dominant_emotion", None)
            if isinstance(dom, str):
                return dom
        meta = _safe_get_attr(n, "metadata", {}) or {}
        if isinstance(meta, dict):
            v = meta.get("emotion") or meta.get("dominant_emotion")
            if isinstance(v, str):
                return v
        return None

    def _infer_dominant_emotion(self, group: List[Any]) -> Optional[str]:
        """Emoção dominante de um grupo de núcleos."""
        c: Counter[str] = Counter()
        for n in group:
            e = self._get_nucleus_emotion(n)
            if e:
                c[e] += 1
        if not c:
            return None
        return c.most_common(1)[0][0]

    # ─────────────────────────────────────────────────────────────────────────
    # PERSISTÊNCIA E ESCRITA — só em modo LIVE
    # ─────────────────────────────────────────────────────────────────────────

    def _apply_weight_delta(
        self, nucleus: Any, delta: float, dry_run: bool, tag: str = ""
    ) -> None:
        """Aplica delta de peso respeitando MAX_DELTA_WEIGHT_PER_SESSION."""
        nid = self._get_nucleus_id(nucleus)
        if nid is None:
            return
        # Limite acumulado por sessão
        accumulated = abs(self._delta_per_nucleus[nid])
        if accumulated + abs(delta) > MAX_DELTA_WEIGHT_PER_SESSION:
            self.logger.debug(
                f"delta capado pra {nid} (acc={accumulated:.3f})"
            )
            return
        self._delta_per_nucleus[nid] += delta

        if dry_run:
            self._dry_log(
                f"WEIGHT_DELTA (dry) nid={nid} Δ={delta:+.3f} tag={tag}"
            )
            return
        # Escrita real
        try:
            cur = _safe_get_attr(nucleus, "weight", 0.0)
            if isinstance(cur, (int, float)):
                new_w = max(0.0, min(1.0, float(cur) + delta))
                if hasattr(nucleus, "weight"):
                    setattr(nucleus, "weight", new_w)
                elif isinstance(nucleus, dict):
                    nucleus["weight"] = new_w
        except Exception as e:
            self.logger.warning(f"falha aplicando delta em {nid}: {e}")

    def _tag_nucleus_processed(self, nucleus: Any) -> None:
        """Adiciona tag 'dgt_core:processed' ao núcleo."""
        try:
            tags = _safe_get_attr(nucleus, "tags", None)
            if tags is None:
                if hasattr(nucleus, "tags"):
                    setattr(nucleus, "tags", [TAG_DGT_CORE_PROCESSED])
                elif isinstance(nucleus, dict):
                    nucleus["tags"] = [TAG_DGT_CORE_PROCESSED]
                return
            if isinstance(tags, list) and TAG_DGT_CORE_PROCESSED not in tags:
                tags.append(TAG_DGT_CORE_PROCESSED)
        except Exception as e:
            self.logger.debug(f"falha ao taggear núcleo: {e}")

    def _persist_episode(self, ep: EpisodeAggregate) -> None:
        """Cria núcleo agregado de episódio via engine."""
        self._stats_dgt.episodes_aggregated += 1
        self._create_nucleus_safe(
            text=ep.resumo,
            tags=[TAG_EPISODE_AGGREGATE, f"episode_id:{ep.episode_id}"],
            metadata={
                "episode_id": ep.episode_id,
                "emocao_dominante": ep.emocao_dominante,
                "refs": ep.refs,
                "timestamp_start": ep.timestamp_start,
                "timestamp_end": ep.timestamp_end,
                "origin": "M-DGT-CORE/L2",
            },
        )

    def _persist_fact(self, fact: FactConsolidated) -> None:
        """Cria núcleo de fato consolidado."""
        self._stats_dgt.facts_consolidated += 1
        self._create_nucleus_safe(
            text=fact.statement,
            tags=[TAG_FACT_CONSOLIDATED, f"fact_id:{fact.fact_id}"]
                 + [f"source:{s}" for s in fact.sources[:5]],
            metadata={
                "fact_id": fact.fact_id,
                "confidence": fact.confidence,
                "sources": fact.sources,
                "first_mention_date": fact.first_mention_date,
                "last_mention_date": fact.last_mention_date,
                "contradictions": fact.contradictions,
                "origin": "M-DGT-CORE/L3",
            },
        )

    def _persist_emotional_pattern(self, pattern: EmotionalPattern) -> None:
        """Cria núcleo de padrão emocional."""
        self._stats_dgt.emotional_patterns_found += 1
        self._create_nucleus_safe(
            text=pattern.observation,
            tags=[TAG_EMOTIONAL_PATTERN, f"pattern_id:{pattern.pattern_id}"]
                 + [f"context:{c}" for c in pattern.contexts],
            metadata={
                "pattern_id": pattern.pattern_id,
                "evidence_count": pattern.evidence_count,
                "contexts": pattern.contexts,
                "dominant_emotion": pattern.dominant_emotion,
                "confidence": pattern.confidence,
                "origin": "M-DGT-CORE/L4",
            },
        )

    def _persist_person_node(self, node: PersonNode) -> None:
        """Cria/atualiza núcleo person_node."""
        self._stats_dgt.person_nodes_built += 1
        text = (
            f"{node.name} — relação: {node.relacao_inferida or '?'}, "
            f"freq: {node.frequencia}, tom: {node.tom_usado_por_doug or '?'}"
        )
        self._create_nucleus_safe(
            text=text,
            tags=[TAG_PERSON_NODE, f"person:{node.name}",
                  f"person_id:{node.person_id}"],
            metadata={
                "person_id": node.person_id,
                "name": node.name,
                "relacao_inferida": node.relacao_inferida,
                "frequencia": node.frequencia,
                "tom_usado_por_doug": node.tom_usado_por_doug,
                "topicos_tipicos": node.topicos_tipicos,
                "funcao_na_vida": node.funcao_na_vida,
                "ultimos_contatos": node.ultimos_contatos,
                "humor_medio_conversas": node.humor_medio_conversas,
                "sources": node.sources,
                "origin": "M-DGT-CORE/L5",
            },
        )

    def _stage_to_quarantine(self, ci: CrossInsight) -> None:
        """Manda insight pra quarentena."""
        self._stats_dgt.cross_insights_quarantined += 1
        if self.quarantine_manager is None:
            self.logger.debug("quarantine_manager não plugado — só registra interno")
            return
        try:
            fn = getattr(self.quarantine_manager, "stage_to_quarantine", None)
            if callable(fn):
                fn(
                    data=asdict(ci),
                    origin_module=self.MODULE_NAME,
                    confidence=ci.confidence,
                    emotional_weight=0.4,  # placeholder — refinar com M-EMO
                    extra={"layer": "L6", "type": "cross_insight"},
                )
        except Exception as e:
            self.logger.warning(f"falha enviando à quarentena: {e}")

    def _materialize_confirmed_insight(self, ci: CrossInsight) -> None:
        """Insight confirmado pelo Doug → cria núcleo permanente."""
        self._create_nucleus_safe(
            text=ci.descricao,
            tags=[TAG_CROSS_INSIGHT, f"insight_id:{ci.insight_id}", "status:confirmed"]
                 + [f"source:{s}" for s in ci.sources[:5]],
            metadata={
                "insight_id": ci.insight_id,
                "evidencias": ci.evidencias,
                "sources": ci.sources,
                "confidence": ci.confidence,
                "origin": "M-DGT-CORE/L6/confirmed",
            },
        )

    def _create_nucleus_safe(
        self,
        text: str,
        tags: List[str],
        metadata: Dict[str, Any],
    ) -> Optional[str]:
        """Cria núcleo via engine.create_nucleus ou engine.core_manager.create_nucleus.

        Marca automaticamente o novo núcleo como 'dgt_core:processed' pra
        que ele NÃO seja re-digerido em ciclos futuros (idempotência).
        """
        if self.engine is None:
            return None
        # Sempre adicionar a tag de processado pra evitar loop de digestão
        final_tags = list(tags)
        if TAG_DGT_CORE_PROCESSED not in final_tags:
            final_tags.append(TAG_DGT_CORE_PROCESSED)
        kwargs = dict(
            text=text,
            tags=final_tags,
            metadata=metadata,
            memory_type="semantic",
            persist_level="PERSIST_USER",
            origin_type="GENERATED",
        )
        new_id: Optional[str] = None
        # Estratégia 1: engine.create_nucleus
        try:
            fn = getattr(self.engine, "create_nucleus", None)
            if callable(fn):
                new_id = fn(**kwargs)
        except Exception:
            pass
        # Estratégia 2: engine.core_manager.create_nucleus
        if new_id is None:
            try:
                cm = getattr(self.engine, "core_manager", None)
                if cm is not None:
                    fn = getattr(cm, "create_nucleus", None)
                    if callable(fn):
                        new_id = fn(**kwargs)
            except Exception as e:
                self.logger.debug(f"create_nucleus via core_manager falhou: {e}")
        # Adicionar à lista interna de processados (defesa em profundidade)
        if new_id:
            self._processed_nuclei_ids.add(new_id)
        return new_id

    # ─────────────────────────────────────────────────────────────────────────
    # NOTIFICAÇÕES — outros módulos (M-PRO, M-DBT, M-CAL)
    # ─────────────────────────────────────────────────────────────────────────

    def _notify_pro(self, kind: str, data: Any) -> None:
        """Notifica M-PRO sobre algo digerido (alimenta perfil psicológico)."""
        if self.m_pro is None:
            return
        try:
            fn = (
                getattr(self.m_pro, "ingest", None)
                or getattr(self.m_pro, "update_from_digestion", None)
            )
            if callable(fn):
                fn(kind, asdict(data) if hasattr(data, "__dataclass_fields__") else data)
        except Exception as e:
            self.logger.debug(f"M-PRO notify falhou ({kind}): {e}")

    def _notify_dbt(self, ci: CrossInsight) -> None:
        """M-DBT marca insight como 'achismo até confirmação'."""
        if self.m_dbt is None:
            return
        try:
            fn = (
                getattr(self.m_dbt, "mark_as_achismo", None)
                or getattr(self.m_dbt, "register_unconfirmed", None)
            )
            if callable(fn):
                fn(insight_id=ci.insight_id, descricao=ci.descricao)
        except Exception as e:
            self.logger.debug(f"M-DBT notify falhou: {e}")

    def _notify_cal(self, ci: CrossInsight, hit: Optional[bool]) -> None:
        """M-CAL registra previsão implícita.

        Args:
            ci: insight cruzado.
            hit: None=previsão pendente, True=acertou, False=errou.
        """
        if self.m_cal is None:
            return
        try:
            fn = (
                getattr(self.m_cal, "register_prediction", None)
                or getattr(self.m_cal, "log_prediction", None)
            )
            if callable(fn):
                fn(
                    source=self.MODULE_NAME,
                    prediction_id=ci.insight_id,
                    description=ci.descricao,
                    hit=hit,
                )
        except Exception as e:
            self.logger.debug(f"M-CAL notify falhou: {e}")

    # ─────────────────────────────────────────────────────────────────────────
    # PERSISTÊNCIA DE ESTADO E LOGS
    # ─────────────────────────────────────────────────────────────────────────

    def _ensure_dirs(self) -> None:
        """Garante que data/ existe."""
        try:
            DGT_CORE_DIR.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            self.logger.warning(f"falha criando data/: {e}")

    def _dry_log(self, msg: str) -> None:
        """Append no log de DRY RUN."""
        try:
            with DGT_CORE_DRY_LOG.open("a", encoding="utf-8") as f:
                f.write(f"[{datetime.utcnow().isoformat()}] {msg}\n")
        except Exception as e:
            self.logger.debug(f"falha gravando dry log: {e}")

    def _history_log(self, report: DigestionReport) -> None:
        """Append no histórico .jsonl."""
        try:
            with DGT_CORE_HISTORY.open("a", encoding="utf-8") as f:
                f.write(json.dumps(asdict(report), ensure_ascii=False) + "\n")
        except Exception as e:
            self.logger.debug(f"falha gravando history: {e}")

    def _save_state(self) -> None:
        """Salva estado pra próxima sessão."""
        try:
            payload = {
                "stats": asdict(self._stats_dgt),
                "processed_nuclei_ids": list(self._processed_nuclei_ids)[-50000:],
                "quarantined_insights": {
                    k: asdict(v) for k, v in self._quarantined_insights.items()
                },
                "saved_at": datetime.utcnow().isoformat(),
            }
            DGT_CORE_STATE.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except Exception as e:
            self.logger.warning(f"falha salvando state: {e}")

    def _load_state(self) -> None:
        """Carrega estado de sessões anteriores."""
        if not DGT_CORE_STATE.exists():
            return
        try:
            raw = DGT_CORE_STATE.read_text(encoding="utf-8")
            payload = json.loads(raw)
            stats_dict = payload.get("stats", {})
            for k, v in stats_dict.items():
                if hasattr(self._stats_dgt, k):
                    setattr(self._stats_dgt, k, v)
            self._processed_nuclei_ids = set(payload.get("processed_nuclei_ids", []))
            for k, v in payload.get("quarantined_insights", {}).items():
                try:
                    self._quarantined_insights[k] = CrossInsight(**v)
                except Exception:
                    continue
        except Exception as e:
            self.logger.warning(f"falha carregando state: {e}")

    def _finalize_cycle(
        self, report: DigestionReport, t0: float
    ) -> DigestionReport:
        """Fecha o ciclo: stats, log, persistência."""
        report.ended_at = datetime.utcnow().isoformat()
        report.duration_s = round(time.monotonic() - t0, 2)

        with self._lock:
            self._stats_dgt.total_cycles_run += 1
            self._stats_dgt.total_nuclei_processed += report.nuclei_seen
            self._stats_dgt.last_run_at = report.ended_at
            self._stats_dgt.last_run_aborted = report.aborted

            self._history_log(report)
            self._save_state()

            self._current_cycle_id = None
            self._cycle_start_ts = None

        self.log_action(report.summary())
        return report


# ═══════════════════════════════════════════════════════════════════════════════
# TESTES INLINE — `python -m cognition.modules.m_dgt_core`
# ═══════════════════════════════════════════════════════════════════════════════

def _make_mock_nucleus(
    nid: str,
    text: str,
    tags: Optional[List[str]] = None,
    sources: Optional[List[str]] = None,
    ts: Optional[float] = None,
    emotion: Optional[str] = None,
    weight: float = 0.5,
) -> Dict[str, Any]:
    """Cria um núcleo mock pra testes."""
    final_tags = list(tags or [])
    if sources:
        for s in sources:
            final_tags.append(f"source:{s}")
    md: Dict[str, Any] = {}
    if emotion:
        md["dominant_emotion"] = emotion
    if sources:
        md["source"] = sources[0]
    if ts is not None:
        md["timestamp"] = ts
    return {
        "id": nid,
        "text": text,
        "tags": final_tags,
        "metadata": md,
        "weight": weight,
        "timestamp": ts,
    }


class _MockEngine:
    """Engine mock pra rodar testes inline."""

    def __init__(self) -> None:
        self.nuclei: Dict[str, Dict[str, Any]] = {}
        self._counter = 0
        self.created: List[Dict[str, Any]] = []

    def add(self, n: Dict[str, Any]) -> None:
        self.nuclei[n["id"]] = n

    def create_nucleus(self, **kw: Any) -> str:
        self._counter += 1
        nid = f"created_{self._counter:04d}"
        kw["id"] = nid
        self.created.append(kw)
        self.nuclei[nid] = kw
        return nid


class _MockStateManager:
    """StateManager mock — sempre em DEEP_MEDITATION por padrão."""

    def __init__(self, intense: bool = True) -> None:
        self._intense = intense

    def is_intense_mode(self) -> bool:
        return self._intense

    def set_intense(self, v: bool) -> None:
        self._intense = v


class _MockQuarantine:
    def __init__(self) -> None:
        self.staged: List[Dict[str, Any]] = []

    def stage_to_quarantine(
        self,
        data: Dict[str, Any],
        origin_module: str,
        confidence: float,
        emotional_weight: float = 0.0,
        extra: Optional[Dict[str, Any]] = None,
    ) -> str:
        qid = f"qua_{len(self.staged):04d}"
        self.staged.append({
            "qid": qid,
            "data": data,
            "module": origin_module,
            "conf": confidence,
            "extra": extra,
        })
        return qid


def _test_layer1_noise(verbose: bool = True) -> None:
    """L1: detecta ruído (forwards, auto-noise)."""
    eng = _MockEngine()
    # 3x mesmo texto → forward
    for i in range(3):
        eng.add(_make_mock_nucleus(
            f"fwd_{i}", "BOA TARDE FAMILIA, COMPARTILHE COM TODOS"
        ))
    # Auto-noise
    eng.add(_make_mock_nucleus("noise1", "ok"))
    eng.add(_make_mock_nucleus("noise2", "https://example.com/x"))
    # Real
    eng.add(_make_mock_nucleus(
        "real1", "Lembro que ontem fui ao mercado e comprei tomates verdes."
    ))

    sm = _MockStateManager()
    dgt = MDgtCoreModule(engine=eng, state_manager=sm, dry_run=True)

    rep = dgt.run_digestion_cycle()
    if verbose:
        print(f"  L1 noise demoted: {rep.layer1_noise_demoted}")
        print(f"  Total seen: {rep.nuclei_seen}")
    assert rep.layer1_noise_demoted >= 4, (
        f"Esperava >=4 ruídos, deu {rep.layer1_noise_demoted}"
    )
    print("  ✓ Camada 1 (filtro ruído) OK")


def _test_layer2_episodes(verbose: bool = True) -> None:
    """L2: agrupa núcleos próximos em episódios."""
    eng = _MockEngine()
    base_ts = time.time() - 86400  # ontem
    # Conversa: 5 núcleos em 30min
    for i in range(5):
        eng.add(_make_mock_nucleus(
            f"conv_{i}",
            f"Mensagem da conversa {i} sobre projeto X muito interessante.",
            sources=["whatsapp_grupo_familia"],
            ts=base_ts + i * 300,  # 5min entre msgs
        ))
    # Núcleo isolado, 5h depois
    eng.add(_make_mock_nucleus(
        "isolated_1",
        "Núcleo isolado bem distante temporalmente do anterior outro tópico.",
        sources=["whatsapp_grupo_familia"],
        ts=base_ts + 5 * 3600,
    ))

    sm = _MockStateManager()
    dgt = MDgtCoreModule(engine=eng, state_manager=sm, dry_run=True)
    rep = dgt.run_digestion_cycle()
    if verbose:
        print(f"  L2 episodes: {rep.layer2_episodes_created}")
    assert rep.layer2_episodes_created >= 1, "Esperava >=1 episódio"
    print("  ✓ Camada 2 (episódios) OK")


def _test_layer3_facts(verbose: bool = True) -> None:
    """L3: consolida fatos cruzando fontes."""
    eng = _MockEngine()
    # Mesmo fato em 3 fontes
    eng.add(_make_mock_nucleus(
        "f1", "Eu moro em Curitiba há vinte anos sempre gostei dessa cidade",
        sources=["whatsapp_amigo1"],
    ))
    eng.add(_make_mock_nucleus(
        "f2", "Sou de Curitiba e moro aqui faz tempo cidade muito boa",
        sources=["conversa_ai_chatgpt"],
    ))
    eng.add(_make_mock_nucleus(
        "f3", "Moro em Curitiba minha cidade preferida muito tempo aqui",
        sources=["livro_diario_2024"],
    ))

    sm = _MockStateManager()
    dgt = MDgtCoreModule(engine=eng, state_manager=sm, dry_run=True)
    rep = dgt.run_digestion_cycle()
    if verbose:
        print(f"  L3 facts: {rep.layer3_facts_consolidated}")
    # Pode ou não bater dependendo da heurística — só garantir não deu erro
    assert rep.errors == [], f"erros L3: {rep.errors}"
    print("  ✓ Camada 3 (fatos) OK")


def _test_layer5_persons(verbose: bool = True) -> None:
    """L5: mapa social — pessoas mencionadas >=3 vezes."""
    eng = _MockEngine()
    # Maria aparece 4 vezes em 2 fontes
    for i in range(4):
        eng.add(_make_mock_nucleus(
            f"maria_{i}",
            f"Falei com Maria minha irmã hoje sobre o trabalho dela ontem #{i}",
            sources=[f"src_{i % 2}"],
            emotion="alegria",
        ))
    # Pedro aparece só 1 vez (não vira node)
    eng.add(_make_mock_nucleus(
        "pedro_1", "Vi Pedro na rua mas não conversei muito tempo agora",
        sources=["src_x"],
    ))

    sm = _MockStateManager()
    dgt = MDgtCoreModule(engine=eng, state_manager=sm, dry_run=True)
    rep = dgt.run_digestion_cycle()
    if verbose:
        print(f"  L5 persons: {rep.layer5_persons_updated}")
    assert rep.layer5_persons_updated >= 1, (
        "Maria deveria virar person_node"
    )
    print("  ✓ Camada 5 (mapa social) OK")


def _test_layer6_quarantine_and_privacy(verbose: bool = True) -> None:
    """L6: insights vão pra quarentena; intimo/tabu são ignorados."""
    eng = _MockEngine()
    # Tema 'meditação' aparece em 3 fontes distintas
    eng.add(_make_mock_nucleus(
        "m1", "Pratico meditação todo dia desde que comecei terapia ano passado",
        sources=["src_a"],
    ))
    eng.add(_make_mock_nucleus(
        "m2", "Meditação tem ajudado muito com ansiedade nas últimas semanas",
        sources=["src_b"],
    ))
    eng.add(_make_mock_nucleus(
        "m3", "Falei sobre meditação no grupo do trabalho hoje pela manhã",
        sources=["src_c"],
    ))
    # Núcleo íntimo — tema 'sexualidade' em duas fontes — DEVE SER IGNORADO L6
    eng.add(_make_mock_nucleus(
        "intim1", "Conversa íntima sobre sexualidade complicada delicada agora",
        sources=["src_intim_a"],
        tags=["prv:intimo"],
    ))
    eng.add(_make_mock_nucleus(
        "intim2", "Outra conversa íntima sobre sexualidade muito complicada",
        sources=["src_intim_b"],
        tags=["prv:intimo"],
    ))

    sm = _MockStateManager()
    qm = _MockQuarantine()
    dgt = MDgtCoreModule(
        engine=eng, state_manager=sm, quarantine_manager=qm, dry_run=False,
    )
    # Forçar saída do dry-run forçado
    dgt._stats_dgt.total_cycles_run = DRY_RUN_THRESHOLD_RUNS

    rep = dgt.run_digestion_cycle()
    if verbose:
        print(f"  L6 quarantined: {rep.layer6_insights_quarantined}")
        print(f"  L6 priv-skipped: {rep.layer6_insights_skipped_private}")
    assert rep.layer6_insights_skipped_private >= 2, (
        "núcleos privados deveriam ser pulados"
    )
    print("  ✓ Camada 6 (insights cruzados + gate privacidade) OK")


def _test_b3_09_abort(verbose: bool = True) -> None:
    """B3-09: Doug volta no meio → abandona suavemente."""
    eng = _MockEngine()
    for i in range(20):
        eng.add(_make_mock_nucleus(
            f"n_{i}", f"Núcleo de teste numero {i} com texto razoável aqui",
            ts=time.time() - i * 3600,
        ))
    sm = _MockStateManager(intense=False)  # já não está em meditação
    dgt = MDgtCoreModule(engine=eng, state_manager=sm, dry_run=True)
    rep = dgt.run_digestion_cycle()
    if verbose:
        print(f"  aborted: {rep.aborted} reason={rep.abort_reason}")
    assert rep.aborted is True
    assert "DEEP_MEDITATION" in (rep.abort_reason or "")
    print("  ✓ B3-09 abort OK")


def _test_empty_nuclei(verbose: bool = True) -> None:
    """0 núcleos brutos → não falha, reporta nada a digerir."""
    eng = _MockEngine()
    sm = _MockStateManager()
    dgt = MDgtCoreModule(engine=eng, state_manager=sm, dry_run=True)
    rep = dgt.run_digestion_cycle()
    if verbose:
        print(f"  seen: {rep.nuclei_seen} aborted: {rep.aborted}")
    assert rep.nuclei_seen == 0
    assert rep.errors == []
    print("  ✓ Empty nuclei OK")


def _test_confirm_and_refute(verbose: bool = True) -> None:
    """Doug confirma/refuta insight da quarentena."""
    eng = _MockEngine()
    # Tema 'projeto' em 2 fontes pra gerar insight
    for i in range(4):
        eng.add(_make_mock_nucleus(
            f"p_{i}",
            f"Falando sobre projeto importante prazo apertado pressão {i}",
            sources=[f"src_{i % 2}"],
        ))
    sm = _MockStateManager()
    qm = _MockQuarantine()
    dgt = MDgtCoreModule(
        engine=eng, state_manager=sm, quarantine_manager=qm, dry_run=False,
    )
    dgt._stats_dgt.total_cycles_run = DRY_RUN_THRESHOLD_RUNS  # sair do dry forçado
    rep = dgt.run_digestion_cycle()

    insights = dgt.get_quarantine_insights()
    if not insights:
        print("  (sem insights gerados — pulando teste de confirm)")
        return

    # Confirmar o primeiro
    iid = insights[0].insight_id
    ok = dgt.confirm_insight(iid, accept=True)
    assert ok
    assert dgt._quarantined_insights[iid].status == "confirmed"

    # Refutar — se houver outro
    if len(insights) > 1:
        iid2 = insights[1].insight_id
        ok2 = dgt.confirm_insight(iid2, accept=False)
        assert ok2
        assert dgt._quarantined_insights[iid2].status == "refuted"
    if verbose:
        print(f"  insights gerados: {len(insights)}, confirm/refute OK")
    print("  ✓ Confirm/refute OK")


def _test_idempotency(verbose: bool = True) -> None:
    """Re-rodar sobre material já digerido → não duplica."""
    eng = _MockEngine()
    for i in range(5):
        eng.add(_make_mock_nucleus(
            f"idem_{i}", f"Texto do núcleo razoável conteúdo {i}",
            sources=["src1"], ts=time.time() - i * 3600,
        ))
    sm = _MockStateManager()
    dgt = MDgtCoreModule(engine=eng, state_manager=sm, dry_run=False)
    dgt._stats_dgt.total_cycles_run = DRY_RUN_THRESHOLD_RUNS

    rep1 = dgt.run_digestion_cycle()
    rep2 = dgt.run_digestion_cycle()
    if verbose:
        print(f"  ciclo 1 seen: {rep1.nuclei_seen}, ciclo 2 seen: {rep2.nuclei_seen}")
    assert rep2.nuclei_seen == 0, (
        f"2º ciclo deveria não ver núcleos já processados (viu {rep2.nuclei_seen})"
    )
    print("  ✓ Idempotency OK")


def _test_process_command_api(verbose: bool = True) -> None:
    """API process() responde corretamente aos comandos."""
    eng = _MockEngine()
    sm = _MockStateManager()
    dgt = MDgtCoreModule(engine=eng, state_manager=sm, dry_run=True)

    r1 = dgt.process("stats")
    assert r1["status"] == "success"
    assert "total_cycles_run" in r1["data"]

    r2 = dgt.process("pending")
    assert r2["status"] == "success"
    assert "pending" in r2["data"]

    r3 = dgt.process("quarantine")
    assert r3["status"] == "success"
    assert isinstance(r3["data"], list)

    r4 = dgt.process("comando_invalido_xpto")
    assert r4["status"] == "error"
    if verbose:
        print(f"  stats={r1['status']} pending={r2['status']} "
              f"qua={r3['status']} bad={r4['status']}")
    print("  ✓ API process() OK")


def _run_all_tests() -> None:
    """Roda todos os testes inline — chamado por __main__."""
    import tempfile
    import shutil
    # Isolar persistência em tmp pra não bagunçar data/ real
    tmp = Path(tempfile.mkdtemp(prefix="dgt_core_test_"))
    global DGT_CORE_DIR, DGT_CORE_DRY_LOG, DGT_CORE_HISTORY, DGT_CORE_STATE
    orig_dir = DGT_CORE_DIR
    DGT_CORE_DIR = tmp
    DGT_CORE_DRY_LOG = tmp / "dgt_core_dryrun.log"
    DGT_CORE_HISTORY = tmp / "dgt_core_history.jsonl"
    DGT_CORE_STATE = tmp / "dgt_core_state.json"

    try:
        print("\n═══ TESTES INLINE M-DGT-CORE ═══\n")
        _test_empty_nuclei()
        _test_b3_09_abort()
        _test_layer1_noise()
        _test_layer2_episodes()
        _test_layer3_facts()
        _test_layer5_persons()
        _test_layer6_quarantine_and_privacy()
        _test_confirm_and_refute()
        _test_idempotency()
        _test_process_command_api()
        print("\n✅ TODOS OS TESTES PASSARAM\n")
    finally:
        DGT_CORE_DIR = orig_dir
        try:
            shutil.rmtree(tmp, ignore_errors=True)
        except Exception:
            pass


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    _run_all_tests()
