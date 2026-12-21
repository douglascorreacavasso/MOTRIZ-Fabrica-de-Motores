# -*- coding: utf-8 -*-
"""Feitiço Guiado - motor (escrito por Claude, 15/11/2026).

Transforma um texto guiado (meditação, ritual, visualização) em áudio pronto e
guarda na biblioteca com a categoria. Reaproveita o HIPNO-LAB (AutoHipnose) sem
alterar nada nele: as vozes (OneCore, Piper, XTTS neural), o reverb e os fundos
sonoros (binaural, isocrônico, ruído rosa, tom 432).

Marcas que podem ir no texto:
    linha em branco   -> nova fala, com a pausa entre falas escolhida
    ...               -> pausa curta (1,2 s)
    [pausa 5]         -> pausa de 5 s dentro da fala
    [pausa 20] sozinho num parágrafo -> silêncio de 20 s (respirar, visualizar)
    {palavra}         -> comando embutido: falado mais lento e grave

Uso por linha de comando (sem abrir a tela):
    python motor.py --roteiros            gera todos os .md da pasta roteiros/ que ainda não viraram áudio
    python motor.py --arquivo roteiros/x.md
"""
from __future__ import annotations
import json, os, re, sys, time, uuid, wave, shutil, subprocess, tempfile, threading, unicodedata

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
HIPNO = os.environ.get("FEITICO_HIPNOLAB") or next((c for c in [
    "E:/PROJETOS/HEM - HIPNOSE E MEDITACAO/PROGRAMA/app",
    "E:/PROJETOS/HEM - HIPNOSE E MEDITACAO/ORIGEM_D_MY_AI/AutoHipnose/AutoHipnose/app",
    "D:/PROGRAMAS/MY_AI/02_MODELOS_MOTORES_E_GERACAO/AutoHipnose/AutoHipnose/app",
] if os.path.isdir(c)), "")
sys.path.insert(0, HIPNO)
import tts_voz as TTS          # noqa: E402
import audio_freq as AF        # noqa: E402

SR = AF.SR
BIB = os.path.join(AQUI, "biblioteca")
AUDIOS = os.path.join(BIB, "audios")
CATALOGO = os.path.join(BIB, "biblioteca.json")
ROTEIROS = os.path.join(AQUI, "roteiros")
TMP = os.path.join(tempfile.gettempdir(), "feitico_guiado")
_TRAVA_CAT = threading.Lock()

CATEGORIAS_PADRAO = ["Proteção", "Limpeza energética", "Abertura de caminhos", "Prosperidade", "Amor-próprio",
                     "Rituais lunares", "Banimento", "Manifestação", "Sono e descanso", "Conexão espiritual",
                     # 15/11 noite, pedido do doug:
                     "Workflow", "Possibilidade", "Institucional", "Gestão", "Ataques", "Amarrar", "Desamarrar"]

FUNDOS = {
    "nenhum":         "Sem fundo (só a voz)",
    "ruido_rosa":     "Chuva suave (ruído rosa)",
    "theta":          "Transe leve: binaural theta 6 Hz (fones)",
    "delta":          "Sono profundo: binaural delta 2,5 Hz (fones)",
    "alfa_iso":       "Relaxado e atento: pulso alfa 10 Hz (caixa de som)",
    "tom_432":        "Tom 432 Hz contínuo",
    "templo":         "Templo: theta + chuva + eco maior na voz",
}


# ------------------------------------------------------------------ catálogo
def ler_catalogo():
    try:
        with open(CATALOGO, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return []


def gravar_catalogo(itens):
    os.makedirs(BIB, exist_ok=True)
    tmp = CATALOGO + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(itens, f, ensure_ascii=False, indent=1)
    if os.path.exists(CATALOGO):
        shutil.copy2(CATALOGO, CATALOGO + ".bak")
    os.replace(tmp, CATALOGO)


def categorias():
    vistas = list(CATEGORIAS_PADRAO)
    for it in ler_catalogo():
        if it.get("categoria") and it["categoria"] not in vistas:
            vistas.append(it["categoria"])
    return vistas


def vozes():
    return [{"id": k, "rotulo": v.get("rotulo", k), "neural": v.get("motor") in ("xtts", "piper")} for k, v in TTS.PERFIS.items()]


def _slug(t):
    t = unicodedata.normalize("NFD", t or "").encode("ascii", "ignore").decode()
    return re.sub(r"[^a-zA-Z0-9]+", "_", t).strip("_").lower()[:50] or "feitico"


# ------------------------------------------------------------------ áudio
_RE_SO_PAUSA = re.compile(r"^\s*\[\s*pausa\s+([0-9]+(?:[.,][0-9]+)?)\s*s?\s*\]\s*$", re.I)


def dividir_falas(texto):
    """Parágrafos -> lista de ('fala', texto) ou ('silencio', segundos)."""
    blocos = [b.strip() for b in re.split(r"\n\s*\n", (texto or "").replace("\r", "")) if b.strip()]
    out = []
    for b in blocos:
        m = _RE_SO_PAUSA.match(b)
        out.append(("silencio", float(m.group(1).replace(",", "."))) if m else ("fala", b))
    return out


def _wav_stereo(caminho):
    with wave.open(caminho, "rb") as w:
        nch, sw, fr, nf = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        raw = w.readframes(nf)
    if sw != 2:
        raise ValueError(f"WAV com {8 * sw} bits não suportado: {caminho}")
    d = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32767.0
    d = d.reshape(-1, 2) if nch == 2 else np.stack([d, d], axis=1)
    return AF.reamostrar_fft(d, fr, SR)


def _sintetizar(textos, voz, velocidade, pasta, log):
    perfil = TTS.PERFIS.get(voz) or TTS.PERFIS["feminina_suave"]
    itens = [(t, os.path.join(pasta, f"fala_{i:03d}.wav")) for i, t in enumerate(textos)]
    res = [None] * len(itens)
    usada = perfil.get("rotulo", voz)
    if perfil.get("motor") == "xtts":
        log("voz neural XTTS: pode esperar a placa de vídeo ficar livre")
        try:
            res = TTS._lote_xtts(itens, voz, velocidade, espera_trava=3600)
        except Exception as e:
            log(f"XTTS falhou ({e}); usando a voz do Windows no lugar")
    faltam = [i for i, r in enumerate(res) if not r]
    if faltam:
        if perfil.get("motor") in ("xtts", "piper") and len(faltam) < len(itens):
            usada += " (algumas falas com voz reserva)"
        elif perfil.get("motor") == "xtts":
            usada = "reserva do Windows (XTTS indisponível)"
        modelo = voz if perfil.get("motor") != "xtts" else ("feminina_suave" if perfil.get("genero") == "female" else "masculina_hipnose")
        sub = TTS.sintetizar_lote([itens[i][0] for i in faltam], modelo, velocidade, 0.9, pasta=os.path.join(pasta, "reserva"))
        for i, r in zip(faltam, sub):
            res[i] = r
    return res, usada


def _fundo(tipo, dur):
    if tipo == "ruido_rosa":
        return AF.ruido_rosa(dur, vol=0.05, semente=3)
    if tipo == "theta":
        return AF.misturar(AF.gerar_binaural(dur, 6.0, 200.0, 0.07), AF.ruido_rosa(dur, vol=0.02, semente=3))
    if tipo == "delta":
        return AF.misturar(AF.gerar_binaural(dur, 2.5, 160.0, 0.07), AF.ruido_rosa(dur, vol=0.025, semente=3))
    if tipo == "alfa_iso":
        return AF.gerar_isocronico(dur, 10.0, 220.0, 0.035)
    if tipo == "tom_432":
        return AF.gerar_tom(dur, 432.0, 0.03)
    if tipo == "templo":
        return AF.misturar(AF.gerar_binaural(dur, 6.0, 136.1, 0.06), AF.ruido_rosa(dur, vol=0.035, semente=5))
    return None


def _ffmpeg():
    for c in (shutil.which("ffmpeg"),):
        if c:
            return c
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def gerar_audio(pedido, log=print):
    """pedido: titulo, categoria, texto, voz, fundo, velocidade (palavras/min), pausa_entre (s).
    Devolve o item gravado na biblioteca."""
    titulo = (pedido.get("titulo") or "").strip() or "Sem título"
    categoria = (pedido.get("categoria") or "").strip() or "Sem categoria"
    texto = pedido.get("texto") or ""
    voz = pedido.get("voz") or "feminina_suave"
    fundo = pedido.get("fundo") or "theta"
    vel = float(pedido.get("velocidade") or 118)
    pausa_entre = float(pedido.get("pausa_entre") or 2.5)
    partes = dividir_falas(texto)
    falas = [p[1] for p in partes if p[0] == "fala"]
    if not falas:
        raise ValueError("o texto está vazio")
    os.makedirs(AUDIOS, exist_ok=True)
    pasta = os.path.join(TMP, uuid.uuid4().hex[:10])
    os.makedirs(os.path.join(pasta, "reserva"), exist_ok=True)
    t0 = time.time()
    log(f"sintetizando {len(falas)} falas")
    wavs, voz_usada = _sintetizar(falas, voz, vel, pasta, log)
    log("montando o áudio")
    trilha, k = [np.zeros((int(4.0 * SR), 2), np.float32)], 0   # 4 s de entrada
    perdidas = 0
    for tipo, val in partes:
        if tipo == "silencio":
            trilha.append(np.zeros((int(val * SR), 2), np.float32))
            continue
        w = wavs[k]; k += 1
        if not w or not os.path.exists(w):
            perdidas += 1
            continue
        trilha.append(_wav_stereo(w))
        trilha.append(np.zeros((int(pausa_entre * SR), 2), np.float32))
    if perdidas == len(falas):
        raise RuntimeError("nenhuma fala foi sintetizada (nenhuma voz respondeu)")
    trilha.append(np.zeros((int(6.0 * SR), 2), np.float32))         # 6 s de saída
    voz_st = np.concatenate(trilha)
    voz_st = AF.reverb_suave(voz_st, quant=0.42 if fundo == "templo" else 0.22, cauda_s=2.2 if fundo == "templo" else 1.4)
    dur = voz_st.shape[0] / SR
    camadas = [voz_st]
    f = _fundo(fundo, dur)
    if f is not None:
        camadas.append(f[:voz_st.shape[0]])
    mix = AF.misturar(*camadas)
    # nível final: voz em -16 dBFS, sem estourar
    ativo = np.sqrt((voz_st ** 2).mean(axis=1))
    ref = ativo[ativo > max(1e-4, np.percentile(ativo, 95) * 0.1)]
    if ref.size:
        ganho = 10 ** ((-16.0 - 20 * np.log10(np.sqrt(np.mean(ref ** 2)) + 1e-12)) / 20)
        mix *= np.float32(min(ganho, 8.0))
    pico = float(np.abs(mix).max()) + 1e-9
    if pico > 0.97:
        mix *= np.float32(0.97 / pico)
    base = f"{time.strftime('%Y%m%d_%H%M%S')}_{_slug(titulo)}"
    wav = os.path.join(pasta, base + ".wav")
    AF.salvar_wav(mix, wav)
    ff = _ffmpeg()
    destino = os.path.join(AUDIOS, base + ".mp3")
    if ff:
        r = subprocess.run([ff, "-y", "-v", "error", "-i", wav, "-codec:a", "libmp3lame", "-b:a", "160k", destino],
                           capture_output=True, creationflags=0x08000000 if os.name == "nt" else 0)
        if r.returncode != 0 or not os.path.exists(destino):
            destino = os.path.join(AUDIOS, base + ".wav"); shutil.copy2(wav, destino)
    else:
        destino = os.path.join(AUDIOS, base + ".wav"); shutil.copy2(wav, destino)
    shutil.rmtree(pasta, ignore_errors=True)
    item = {"id": base, "titulo": titulo, "categoria": categoria, "texto": texto, "voz": voz, "voz_usada": voz_usada,
            "fundo": fundo, "velocidade": vel, "pausa_entre": pausa_entre, "arquivo": os.path.basename(destino),
            "duracao_s": round(dur, 1), "criado": time.strftime("%d/%m/%Y %H:%M"), "origem": pedido.get("origem", "tela"),
            "falas_sem_voz": perdidas, "segundos_para_gerar": round(time.time() - t0, 1)}
    with _TRAVA_CAT:
        cat = ler_catalogo()
        cat = [c for c in cat if c.get("id") != item["id"]] + [item]
        gravar_catalogo(cat)
    log(f"pronto: {item['arquivo']} ({dur / 60:.1f} min)")
    return item


# ------------------------------------------------------------------ roteiros .md (lote)
def ler_roteiro(caminho):
    """Arquivo .md com cabeçalho:
        titulo: ...
        categoria: ...
        voz: xtts_ana            (opcional)
        fundo: templo            (opcional)
        velocidade: 115          (opcional)
        pausa_entre: 3           (opcional)
        ---
        texto guiado...
    """
    bruto = open(caminho, encoding="utf-8").read().replace("\r", "")
    cab, _, corpo = bruto.partition("\n---\n")
    if not corpo:
        cab, corpo = "", bruto
    ped = {"origem": "roteiro:" + os.path.basename(caminho)}
    for ln in cab.splitlines():
        if ":" in ln:
            k, v = ln.split(":", 1)
            ped[k.strip().lower()] = v.strip()
    ped["texto"] = corpo.strip()
    ped.setdefault("titulo", os.path.splitext(os.path.basename(caminho))[0].replace("_", " "))
    return ped


def gerar_roteiros_pendentes(log=print):
    feitos = {c.get("origem") for c in ler_catalogo()}
    os.makedirs(ROTEIROS, exist_ok=True)
    novos = []
    for nome in sorted(os.listdir(ROTEIROS)):
        if nome.lower().endswith(".md") and not nome.startswith("_") and "roteiro:" + nome not in feitos:
            novos.append(gerar_audio(ler_roteiro(os.path.join(ROTEIROS, nome)), log))
    return novos


if __name__ == "__main__":
    if "--roteiros" in sys.argv:
        r = gerar_roteiros_pendentes()
        print(f"{len(r)} áudio(s) novo(s)")
    elif "--arquivo" in sys.argv:
        print(gerar_audio(ler_roteiro(sys.argv[sys.argv.index("--arquivo") + 1]))["arquivo"])
    else:
        print(__doc__)
