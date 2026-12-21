"""
boca_nucleos.py
================================================================================
ARCH-NEURAL 3D-MNLS — Fábrica de Núcleos  (Apêndice F Seções 4, 6, 7, 9, 10)
================================================================================

Responsabilidade: receber texto segmentado + imagens extraídas e produzir
a lista final de dicionários de núcleos prontos para inserção no banco.

SEM DEPENDÊNCIA DE QT — módulo puro, testável, reutilizável.

ESTRUTURA DE UM NÚCLEO
───────────────────────
Apêndice F define os campos obrigatórios de cada núcleo. Este módulo
preenche TODOS eles com valores corretos e defensivos:

  Identificação : nucleus_id (SHA-256), parent_id, version, origin_type
  Classificação : layer, type, memory_type, persist_level, source, status
  Pesos físicos : mass, energy, brightness, importance_score, retention_priority
                  (Apêndice F Seção 6 — "Equities")
  Flags SQL     : is_super, frozen, protected, session_crystal,
                  feedback_positive, is_original
                  (Apêndice F Seção 10)
  Tags          : lista validada pelo ValidadorTags
                  (Apêndice F Seções 7/8)
  Metadados     : fire_id, session_id, token_count, merge_log, etiquetas,
                  origem_fisica (page_num, char_start, etc.)
                  (Apêndice F Seção 4)
  Conteúdo      : text (completo, sem preview truncado), embedding (None)

HIERARQUIA DE NÚCLEOS
──────────────────────
Quando um documento é fragmentado em 2+ chunks, a fábrica cria:

  ┌─ SUPER NÚCLEO PAI (is_super=True, parent_id=None)
  │   Texto: resumo do documento (nome, total de fragmentos, páginas)
  │   É o ponto de ancoragem hierárquico para busca e contexto.
  │
  ├─ Núcleo de texto #1  (parent_id → PAI)
  ├─ Núcleo de texto #2  (parent_id → PAI)
  ├─ ...
  └─ Núcleo de imagem #N (parent_id → PAI, type:imagem, dados base64)

Se o documento tem apenas 1 chunk, não é criado Super Núcleo PAI.

TAGS DE ORIGEM FÍSICA (Apêndice F Seção 9)
───────────────────────────────────────────
  page:N           → número da página do segmento
  page_range:A-B   → quando o segmento cruzaria páginas (nunca ocorre neste design)
  sequence:N-of-M  → posição global no documento inteiro
  chunk:N-of-M     → posição LOCAL do fragmento dentro da mesma página
"""

import hashlib
import re
import time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from boca_segmentador import SegmentoComOrigem
from boca_validador import (
    ONTOLOGIA,
    MASSA_POR_TIPO,
    RETENTION_POR_SOURCE,
    ValidadorTags,
)
from boca_extrator import ImagemExtraida


# ══════════════════════════════════════════════════════════════════════════════
# INFERÊNCIA DE PROPRIEDADES
# Todas as funções são puras (sem estado) para facilitar teste unitário.
# ══════════════════════════════════════════════════════════════════════════════

def inferir_source(nome_arquivo: str) -> str:
    """
    Determina a source do núcleo com base na extensão do arquivo.

    Retorna "book_miner" para todos os formatos de documento e código,
    pois o módulo BOCA só processa arquivos (não user_input direto).
    """
    ext = nome_arquivo.rsplit(".", 1)[-1].lower() if "." in nome_arquivo else ""
    # Qualquer arquivo processado pela BOCA é book_miner
    return "book_miner"


def inferir_layer(source: str, is_super: bool) -> str:
    """
    Determina a camada física (layer) do núcleo.

    Regras:
      - Super Núcleo PAI → "mantle" (nível de indexação)
      - identity_boot, pattern_learned → "core" (protegidos)
      - book_miner, session_crystal, meditation → "mantle"
      - Demais → "surface"
    """
    if is_super:
        return "mantle"
    if source in ("identity_boot", "pattern_learned"):
        return "core"
    if source in ("book_miner", "session_crystal", "meditation"):
        return "mantle"
    return "surface"


def _get_origin_type(tipo: str, source: str) -> str:
    """Determina origin_type com base no tipo classificado."""
    try:
        try:
            from ingestão.boca_llm_classifier import ORIGIN_TYPE_MAP
        except ImportError:
            from boca_llm_classifier import ORIGIN_TYPE_MAP
        return ORIGIN_TYPE_MAP.get(tipo, "BOOK")
    except Exception:
        return "BOOK" if source == "book_miner" else "CHAT"

def inferir_tipo(texto: str, source: str, nome_arquivo: str = "") -> str:
    """
    Infere o tipo ontológico do núcleo.

    Usa LLM (Anthropic API) se disponível para classificação precisa.
    Fallback automático para heurística caso a API falhe.

    Ontologia completa:
      livro, documento, conversa, conversa_exemplo, codigo, email,
      anotacao, resumo, apresentacao, planilha, juridico, cientifico,
      receita, historico, linguagem
    """
    # Tentar classificador LLM
    try:
        try:
            from ingestão.boca_llm_classifier import classificar
        except ImportError:
            from boca_llm_classifier import classificar
        resultado = classificar(texto, nome_arquivo=nome_arquivo)
        tipo = resultado.get("tipo", "documento")
        # Mapear tipos do classificador para nomes válidos no sistema
        _map = {
            "codigo": "código",
            "conversa_exemplo": "conversa_exemplo",
            "conversa": "conversa",
        }
        return _map.get(tipo, tipo)
    except Exception:
        pass

    # Fallback heurístico original
    if re.search(r"(def |class |import |function |=>\s*\{|#include|var |const |let )", texto):
        return "código"
    if source == "book_miner":
        return "documento"
    return "linguagem"


def inferir_persist(source: str) -> str:
    """
    Determina o nível de persistência do núcleo.

    PERSIST_SYSTEM : dados críticos de identidade, nunca removidos
    PERSIST_USER   : dados do usuário, removíveis por pedido
    PERSIST_SESSION: dados efêmeros, apagados ao encerrar sessão
    """
    if source in ("identity_boot", "pattern_learned"):
        return "PERSIST_SYSTEM"
    return "PERSIST_USER"


def inferir_memory_type(source: str) -> str:
    """
    Determina o tipo de memória do núcleo.

    identity   : núcleo de identidade
    episodic   : experiência de sessão
    persistent : conhecimento geral
    """
    if source == "identity_boot":
        return "identity"
    if source == "session_crystal":
        return "episodic"
    return "persistent"


def calcular_brightness(tokens: int, source: str) -> float:
    """
    Calcula brightness dinâmico — Apêndice F Seção 6.

    Brightness reflete relevância/riqueza do fragmento:
      < 50 tok  → 0.4  (fragmento leve, possivelmente capa ou separador)
      50–200    → 0.6  (fragmento médio)
      200–500   → 0.8  (fragmento rico)
      > 500     → 1.0  (fragmento denso)
      book_miner: +0.1 bônus (conteúdo de livro é mais relevante)
    """
    if tokens < 50:
        base = 0.4
    elif tokens < 200:
        base = 0.6
    elif tokens < 500:
        base = 0.8
    else:
        base = 1.0
    bonus = 0.1 if source == "book_miner" else 0.0
    return round(min(1.0, base + bonus), 2)


def calcular_importance(tokens: int, source: str, is_super: bool) -> float:
    """
    Calcula importance_score — Apêndice F Seção 6.

    Super Núcleo PAI → sempre 1.0 (ponto de ancoragem do documento).
    book_miner:
      < 30 tok  → 0.4  (capa, separador, página quase vazia)
      30–100    → 0.6
      100–400   → 0.75
      > 400     → 0.9
    Outras sources:
      < 50 tok  → 0.2
      50–200    → 0.4
      > 200     → 0.6
    """
    if is_super:
        return 1.0
    if source == "book_miner":
        if tokens < 30:   return 0.4
        if tokens < 100:  return 0.6
        if tokens < 400:  return 0.75
        return 0.9
    if tokens < 50:   return 0.2
    if tokens < 200:  return 0.4
    return 0.6


def calcular_length(tokens: int) -> str:
    """
    Classifica o tamanho do núcleo em tokens estimados.
    Mapeado para a ontologia de 'length' do Apêndice F.
    """
    if tokens < 150:   return "short"
    if tokens < 400:   return "medium"
    if tokens < 600:   return "long"
    return "chunk"


def extrair_topics(texto: str) -> List[str]:
    """
    Extrai os 3 tópicos mais frequentes do texto (sem stopwords PT-BR/EN).

    Usa apenas frequência de palavras com 4+ letras, sem dependência de NLTK.
    Retorna no máximo 3 tópicos.
    """
    stopwords = {
        # PT-BR
        "de","do","da","dos","das","o","a","os","as","e","é","em","um","uma",
        "uns","umas","no","na","nos","nas","ao","aos","à","às","pelo","pela",
        "pelos","pelas","num","numa","para","com","que","se","não","por","como",
        "mais","mas","ou","eu","você","ele","ela","isso","este","esta","esse",
        "essa","isto","aquele","aquela","seu","sua","seus","suas","meu","minha",
        "nós","eles","elas","lhe","quando","cada","também","além","sobre","entre",
        "após","antes","desde","até","sob","ser","ter","fazer","estar","muito",
        "bem","ainda","já","assim","mesmo","todo","toda","todos","todas","novo",
        "nova","qual","quais","quem","onde","porque","apenas","tanto","durante",
        "sendo","tendo","foram","seria","pode","podem","deve","devem","será",
        # EN
        "the","is","to","and","of","in","that","it","was","for","on","are",
        "as","with","at","by","from","this","these","those","been","have","has",
    }
    palavras = re.findall(r"\b[a-záéíóúãõâêîôûç]{4,}\b", texto.lower())
    freq: Dict[str, int] = {}
    for p in palavras:
        if p not in stopwords:
            freq[p] = freq.get(p, 0) + 1
    return [k for k, v in sorted(freq.items(), key=lambda x: -x[1]) if v > 1][:3]


def extrair_tech(texto: str) -> List[str]:
    """
    Detecta termos tecnológicos no texto (máximo 3).
    Busca por palavra-limite (\b) para evitar falsos positivos.
    """
    termos = [
        "python", "javascript", "typescript", "java", "golang", "rust",
        r"c\+\+", "csharp", "ruby", "kotlin", "swift",
        "sql", "sqlite", "postgresql", "mysql", "mongodb",
        "api", "rest", "json", "xml", "html", "css",
        "docker", "kubernetes", "git", "linux", "bash",
        "react", "vue", "angular", "node", "fastapi", "django", "flask",
        "numpy", "pandas", "tensorflow", "pytorch", "sklearn",
        "llm", "embedding", "transformer", "gpt", "llama",
    ]
    encontrados: List[str] = []
    texto_low = texto.lower()
    for t in termos:
        if re.search(r"\b" + t + r"\b", texto_low):
            encontrados.append(t.replace(r"\+\+", "++"))
        if len(encontrados) >= 3:
            break
    return encontrados


def inferir_content(texto: str) -> str:
    """
    Infere o subtipo de conteúdo do texto.
    Retorna um valor válido da ontologia 'content'.
    """
    if re.search(r"\[TABELA", texto, re.IGNORECASE):
        return "referência"
    if re.search(r"(def |class |function |=>|\{\s*$)", texto):
        return "código"
    if re.search(r"^\s*[-*•]\s", texto, re.MULTILINE):
        return "lista"
    if "?" in texto:
        return "pergunta"
    if re.search(r"(por exemplo|exemplo:|e\.g\.|e\.x\.)", texto, re.I):
        return "exemplo"
    if re.search(r"(tabela|colunas?|linhas?|\|\s*\w)", texto, re.I):
        return "referência"
    return "explicação"


def gerar_slug(nome_arquivo: str) -> str:
    """
    Gera slug do nome do arquivo para a tag book:.

    Remove extensão, converte para minúsculas, substitui espaços por hifens,
    remove caracteres especiais, limita a 50 caracteres.
    """
    nome = re.sub(r"\.[a-z]{1,5}$", "", nome_arquivo.lower())
    nome = re.sub(r"[^\w\s-]", "", nome)
    nome = re.sub(r"\s+", "-", nome.strip())
    return nome[:50] or "documento"


def contar_tokens(texto: str) -> int:
    """Estimativa: ~1 token a cada 4 chars (sem tiktoken)."""
    return max(1, len(texto) // 4)


# ══════════════════════════════════════════════════════════════════════════════
# FÁBRICA DE NÚCLEOS
# ══════════════════════════════════════════════════════════════════════════════

class FabricaNucleos:
    """
    Constrói a lista completa de núcleos a partir de segmentos e imagens.

    Uso:
        fabrica = FabricaNucleos()
        nucleos = fabrica.fabricar(
            segmentos=segmentos,        # List[SegmentoComOrigem]
            nome_arquivo="livro.pdf",
            imagens=[],                 # List[ImagemExtraida], opcional
            session_id="sess-0001",
        )

    Cada núcleo é um dict compatível com o schema do banco de dados
    (Apêndice F Seções 4, 6, 7, 9, 10).
    """

    def fabricar(
        self,
        segmentos: List[SegmentoComOrigem],
        nome_arquivo: str,
        imagens: Optional[List[ImagemExtraida]] = None,
        session_id: str = "sess-0001",
        user_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Produz a lista final de núcleos (texto + imagens).

        Args:
            segmentos    : saída do Segmentador.segmentar_com_origem()
            nome_arquivo : nome do arquivo de origem (para slug e source)
            imagens      : saída do ExtratorImagensPDF.extrair() (pode ser [])
            session_id   : identificador da sessão atual
            user_id      : identificador do usuário (opcional)

        Returns:
            Lista de dicts no formato de núcleo completo.
            Ordem: [PAI (se necessário), chunks de texto, núcleos de imagem]
        """
        if not segmentos:
            return []

        imagens = imagens or []
        agora = time.time()
        slug = gerar_slug(nome_arquivo)
        source = inferir_source(nome_arquivo)
        # fire_id identifica este "lote" de importação (todos os chunks têm o mesmo)
        fire_id = hashlib.md5(
            f"{nome_arquivo}{agora}".encode()
        ).hexdigest()[:10]

        total_texto = len(segmentos)
        total_imagens = len(imagens)
        total_geral = total_texto + total_imagens

        # ── Calcular posição local de cada segmento dentro da sua página ──────
        # chunk:N-of-M = índice LOCAL na página (Apêndice F Seção 7)
        # sequence:N-of-M = índice GLOBAL no documento
        contagem_por_pagina: Dict[int, int] = defaultdict(int)
        for s in segmentos:
            contagem_por_pagina[s.page_num] += 1

        cursor_por_pagina: Dict[int, int] = defaultdict(int)
        chunk_local_list: List[Tuple[int, int]] = []
        for s in segmentos:
            cursor_por_pagina[s.page_num] += 1
            chunk_local_list.append((
                cursor_por_pagina[s.page_num],
                contagem_por_pagina[s.page_num],
            ))

        nucleos: List[Dict[str, Any]] = []

        # ── Super Núcleo PAI (apenas quando fragmentado em 2+ chunks) ─────────
        parent_id: Optional[str] = None
        if total_texto > 1:
            page_total_doc = max((s.page_total for s in segmentos), default=1)
            resumo = "\n".join([
                f"[DOCUMENTO PAI] {nome_arquivo}",
                f"Total de fragmentos: {total_texto}",
                f"Páginas detectadas: {page_total_doc}",
                f"Fonte: {source}",
            ])
            pai = self._criar_nucleo_texto(
                segmento=SegmentoComOrigem(
                    texto=resumo,
                    page_num=0,
                    page_total=page_total_doc,
                    page_range_start=1,
                    page_range_end=page_total_doc,
                    char_start=0,
                    char_end=len(resumo),
                ),
                idx_global=0,
                total_global=total_geral,
                chunk_local_idx=1,
                chunk_local_total=1,
                source=source,
                slug=slug,
                session_id=session_id,
                fire_id=fire_id,
                agora=agora,
                is_super=True,
                parent_id=None,
            )
            nucleos.append(pai)
            parent_id = pai["nucleus_id"]

        # ── Núcleos de texto ───────────────────────────────────────────────────
        for idx, (seg, (chunk_local_idx, chunk_local_total)) in enumerate(
            zip(segmentos, chunk_local_list), start=1
        ):
            nucleo = self._criar_nucleo_texto(
                segmento=seg,
                idx_global=idx,
                total_global=total_geral,
                chunk_local_idx=chunk_local_idx,
                chunk_local_total=chunk_local_total,
                source=source,
                slug=slug,
                session_id=session_id,
                fire_id=fire_id,
                agora=agora + idx * 0.001,
                is_super=False,
                parent_id=parent_id,
            )
            nucleos.append(nucleo)

        # ── Núcleos de imagem ─────────────────────────────────────────────────
        # Só são criados se houver parent_id (documento fragmentado)
        # ou se o documento tem pelo menos 1 segmento de texto
        if imagens and (parent_id or nucleos):
            seq_base = total_texto  # sequence continua após os de texto
            for i_img, img in enumerate(imagens, start=1):
                seq_global = seq_base + i_img
                nucleo_img = self._criar_nucleo_imagem(
                    img=img,
                    seq_global=seq_global,
                    seq_total=total_geral,
                    slug=slug,
                    session_id=session_id,
                    fire_id=fire_id,
                    agora=agora + (total_texto + i_img) * 0.001,
                    parent_id=parent_id,
                )
                nucleos.append(nucleo_img)

        return nucleos

    # ──────────────────────────────────────────────────────────────────────────
    # CONSTRUÇÃO DE NÚCLEO DE TEXTO
    # ──────────────────────────────────────────────────────────────────────────

    def _criar_nucleo_texto(
        self,
        segmento: SegmentoComOrigem,
        idx_global: int,
        total_global: int,
        chunk_local_idx: int,
        chunk_local_total: int,
        source: str,
        slug: str,
        session_id: str,
        fire_id: str,
        agora: float,
        is_super: bool,
        parent_id: Optional[str],
    ) -> Dict[str, Any]:
        """Constrói um dict de núcleo de texto completo."""
        texto = segmento.texto
        tokens = contar_tokens(texto)
        layer = inferir_layer(source, is_super)
        tipo = "documento" if is_super else inferir_tipo(texto, source)
        persist_level = inferir_persist(source)
        memory_type = inferir_memory_type(source)
        massa = MASSA_POR_TIPO.get(tipo, 1.0) * (3.0 if is_super else 1.0)
        ret_prio = RETENTION_POR_SOURCE.get(source, 5)

        # nucleus_id = SHA-256 do texto normalizado (determinístico)
        nucleus_id = hashlib.sha256(
            re.sub(r"\s+", " ", texto.strip().lower()).encode()
        ).hexdigest()

        # ── Montar lista de tags bruta ─────────────────────────────────────
        tags_raw = [
            f"layer:{layer}",
            f"type:{tipo}",
            f"source:{source}",
            f"length:{calcular_length(tokens)}",
            f"persist:{persist_level.replace('PERSIST_', '').lower()}",
            f"session:{session_id[:6]}",
        ]
        if slug:
            tags_raw.append(f"book:{slug}")

        # Tags de origem física (Apêndice F Seção 9)
        if not is_super and segmento.page_num > 0:
            tags_raw.append(f"page:{segmento.page_num}")
            if segmento.page_range_start != segmento.page_range_end:
                tags_raw.append(
                    f"page_range:{segmento.page_range_start}-{segmento.page_range_end}"
                )

        # Tags de fragmentação
        if total_global > 1 and not is_super:
            tags_raw.append(f"sequence:{idx_global}-of-{total_global}")
            if chunk_local_total > 1:
                tags_raw.append(f"chunk:{chunk_local_idx}-of-{chunk_local_total}")

        # Tags semânticas automáticas
        for t in extrair_topics(texto):
            tags_raw.append(f"topic:{t}")
        for t in extrair_tech(texto):
            tags_raw.append(f"tech:{t}")
        tags_raw.append(f"content:{inferir_content(texto)}")

        tags = ValidadorTags.validar_lista(tags_raw)

        # ── Metadados de origem física em metadata{} ───────────────────────
        origem_fisica: Dict[str, Any] = {}
        if not is_super and segmento.page_num > 0:
            origem_fisica.update({
                "page_num":         segmento.page_num,
                "page_total":       segmento.page_total,
                "page_range_start": segmento.page_range_start,
                "page_range_end":   segmento.page_range_end,
            })
        if segmento.char_start >= 0 and segmento.char_end > segmento.char_start:
            origem_fisica.update({
                "char_start": segmento.char_start,
                "char_end":   segmento.char_end,
            })

        return {
            # ── Identificação ─────────────────────────────────────────────
            "nucleus_id":   nucleus_id,
            "parent_id":    parent_id,
            "version":      1,
            "diff_log":     "",
            "origin_type":  _get_origin_type(tipo, source),

            # ── Classificação ─────────────────────────────────────────────
            "layer":          layer,
            "type":           tipo,
            "memory_type":    memory_type,
            "persist_level":  persist_level,
            "source":         source,
            "status":         "ATIVO",

            # ── Pesos físicos (Apêndice F Seção 6) ────────────────────────
            "mass":               round(massa, 2),
            "energy":             0.0,
            "brightness":         1.0 if is_super else calcular_brightness(tokens, source),
            "importance_score":   calcular_importance(tokens, source, is_super),
            "retention_priority": ret_prio,
            "access_count":       0,

            # ── Flags SQL (Apêndice F Seção 10) ───────────────────────────
            "is_super":          is_super,
            "frozen":            False,
            "protected":         False,
            "session_crystal":   False,
            "feedback_positive": None,    # NULL = sem feedback
            "is_original":       True,

            # ── Tags ───────────────────────────────────────────────────────
            "tags": tags,

            # ── Metadados (Apêndice F Seção 4) ────────────────────────────
            "metadata": {
                "fire_id":      fire_id,
                "session_id":   session_id,
                "token_count":  tokens,
                "merge_log":    [],
                "etiquetas":    [],          # preenchido pela Meditação
                "origem_fisica": origem_fisica,
            },

            # ── Conteúdo ───────────────────────────────────────────────────
            "text":          texto,         # completo, sem truncamento
            "embedding":     None,          # preenchido pelo motor de embedding

            # ── Temporal ──────────────────────────────────────────────────
            "creation_time": agora,
            "last_access":   agora,
        }

    # ──────────────────────────────────────────────────────────────────────────
    # CONSTRUÇÃO DE NÚCLEO DE IMAGEM
    # ──────────────────────────────────────────────────────────────────────────

    def _criar_nucleo_imagem(
        self,
        img: ImagemExtraida,
        seq_global: int,
        seq_total: int,
        slug: str,
        session_id: str,
        fire_id: str,
        agora: float,
        parent_id: Optional[str],
    ) -> Dict[str, Any]:
        """
        Constrói um dict de núcleo type:imagem — Apêndice F Seção 9.

        Tags: type:imagem · page:N · sequence:N-of-M · about:capa/figura/diagrama
        metadata.imagem_bytes: base64 da imagem (PNG/JPEG)
        """
        rotulo = "capa" if img.is_capa else (
            "diagrama" if img.largura > img.altura * 2 else "figura"
        )

        texto_desc = (
            f"[IMAGEM {rotulo.upper()}] "
            f"página:{img.page_num} · índice:{img.img_index} · "
            f"{img.largura}x{img.altura}px · formato:{img.formato} · "
            f"livro:{slug}"
        )

        # nucleus_id inclui dados da imagem para ser único mesmo em documentos diferentes
        nucleus_id = hashlib.sha256(
            f"{parent_id}:img:p{img.page_num}:i{img.img_index}:{img.dados_base64[:64]}".encode()
        ).hexdigest()

        tags_raw = [
            "layer:mantle",
            "type:imagem",
            "source:book_miner",
            "length:short",
            "persist:user",
            f"session:{session_id[:6]}",
            f"book:{slug}",
            f"page:{img.page_num}",
            f"sequence:{seq_global}-of-{seq_total}",
            f"about:{rotulo}",
        ]

        tags = ValidadorTags.validar_lista(tags_raw)

        return {
            # ── Identificação ─────────────────────────────────────────────
            "nucleus_id":  nucleus_id,
            "parent_id":   parent_id,
            "version":     1,
            "diff_log":    "",
            "origin_type": "BOOK",

            # ── Classificação ─────────────────────────────────────────────
            "layer":         "mantle",
            "type":          "imagem",
            "memory_type":   "persistent",
            "persist_level": "PERSIST_USER",
            "source":        "book_miner",
            "status":        "ATIVO",

            # ── Pesos físicos ──────────────────────────────────────────────
            "mass":               MASSA_POR_TIPO.get("imagem", 3.0),
            "energy":             0.0,
            "brightness":         0.8 if not img.is_capa else 0.9,
            "importance_score":   0.85 if img.is_capa else 0.7,
            "retention_priority": RETENTION_POR_SOURCE.get("book_miner", 8),
            "access_count":       0,

            # ── Flags SQL ─────────────────────────────────────────────────
            "is_super":          False,
            "frozen":            False,
            "protected":         False,
            "session_crystal":   False,
            "feedback_positive": None,
            "is_original":       True,

            # ── Tags ───────────────────────────────────────────────────────
            "tags": tags,

            # ── Metadados ─────────────────────────────────────────────────
            "metadata": {
                "fire_id":    fire_id,
                "session_id": session_id,
                "token_count": max(1, len(texto_desc) // 4),
                "merge_log":  [],
                "etiquetas":  [],
                "origem_fisica": {
                    "page_num":       img.page_num,
                    "page_total":     img.page_total,
                    "imagem_index":   img.img_index,
                    "imagem_width":   img.largura,
                    "imagem_height":  img.altura,
                    "imagem_formato": img.formato,
                },
                "imagem_bytes": img.dados_base64,   # base64 completo
            },

            # ── Conteúdo ───────────────────────────────────────────────────
            "text":      texto_desc,
            "embedding": None,

            # ── Temporal ──────────────────────────────────────────────────
            "creation_time": agora,
            "last_access":   agora,
        }


# ══════════════════════════════════════════════════════════════════════════════
# SMOKE TEST — executar direto: python boca_nucleos.py
# ══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    from boca_segmentador import Segmentador

    seg = Segmentador(base_limit=500)
    fabrica = FabricaNucleos()

    # Caso 1: documento simples (1 chunk → sem PAI)
    texto = "Este é um documento de teste com conteúdo suficiente para um núcleo."
    segmentos = seg.segmentar_com_origem(texto)
    nucleos = fabrica.fabricar(
        segmentos=segmentos,
        nome_arquivo="teste.txt",
        session_id="sess-0001",
    )
    assert len(nucleos) == 1, f"Esperado 1 núcleo, obtido {len(nucleos)}"
    assert nucleos[0]["is_super"] is False
    assert nucleos[0]["type"] in ("documento", "linguagem", "código")
    print(f"✅ Caso 1 (1 chunk): {len(nucleos)} núcleo(s), type={nucleos[0]['type']}")

    # Caso 2: texto com 2 páginas → deve criar PAI + 2 filhos
    texto_2pag = (
        "\n--- PÁGINA 1/2 ---\n"
        + "A " * 300  # ~75 tokens
        + "\n--- PÁGINA 2/2 ---\n"
        + "B " * 300
    )
    segmentos_2 = seg.segmentar_com_origem(texto_2pag)
    nucleos_2 = fabrica.fabricar(
        segmentos=segmentos_2,
        nome_arquivo="livro.pdf",
        session_id="sess-0002",
    )
    # PAI + 2 filhos
    assert len(nucleos_2) == 3, f"Esperado 3 núcleos, obtido {len(nucleos_2)}"
    assert nucleos_2[0]["is_super"] is True, "Primeiro deve ser PAI"
    assert nucleos_2[1]["parent_id"] == nucleos_2[0]["nucleus_id"]
    print(f"✅ Caso 2 (2 páginas): {len(nucleos_2)} núcleos — PAI + 2 filhos")

    # Caso 3: verificar tags obrigatórias
    n = nucleos_2[1]
    prefixos = {t.split(":")[0] for t in n["tags"]}
    assert "layer" in prefixos, "tag layer: ausente"
    assert "type" in prefixos, "tag type: ausente"
    assert "source" in prefixos, "tag source: ausente"
    assert "page" in prefixos, "tag page: ausente"
    print(f"✅ Caso 3 (tags): prefixos presentes = {sorted(prefixos)}")

    print("\n✅ Todos os smoke tests passaram.")
