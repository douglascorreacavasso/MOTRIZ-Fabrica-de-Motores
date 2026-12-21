# -*- coding: utf-8 -*-
"""Geração V2 do Feitiço Guiado: conferência que BLOQUEIA, fala sem voz BLOQUEIA, mixagem com ducking, LUFS e pico real.
Reaproveita as funções do motor.py de 15/11 sem alterá-lo. Escrito pelo Claude, 01/12/2026."""
from __future__ import annotations
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
PROG = os.path.dirname(AQUI)
if PROG not in sys.path:
    sys.path.insert(0, PROG)
import motor as M          # noqa: E402  (importa as vozes do HIPNO-LAB)
from . import conferencia as CF, mixagem as MX, catalogo as CAT, tijolos as TJ, config as CFG, vozes_ab as VA, expressao as EX, efeitos_voz as FX, repeticao as REP   # noqa: E402


COMPENSA_MP3_DB = 0.5


class ConferenciaBloqueou(Exception):
    def __init__(self, resultado):
        self.resultado = resultado
        super().__init__("; ".join(f"{b['codigo']} (linha {b['linha']})" for b in resultado["bloqueios"][:5]))


class FalaSemVoz(Exception):
    pass


def _onda(mix, sr, n=800):
    m = np.abs(mix).max(axis=1) if mix.ndim == 2 else np.abs(mix)
    k = max(1, len(m) // n)
    return [round(float(m[i:i + k].max()), 3) for i in range(0, len(m) - k + 1, k)][:n]


def _mp3(wav, destino):
    ff = M._ffmpeg()
    if not ff:
        return None
    r = subprocess.run([ff, "-y", "-v", "error", "-i", wav, "-codec:a", "libmp3lame", "-b:a", "160k", destino],
                       capture_output=True, creationflags=0x08000000 if os.name == "nt" else 0)
    return destino if r.returncode == 0 and os.path.exists(destino) else None


def medir_arquivo(caminho):
    """Mede o ARQUIVO pronto (MP3 inclusive) com o ebur128 do FFmpeg: {'lufs_arquivo', 'pico_arquivo_dbtp'} ou {}."""
    ff = M._ffmpeg()
    if not ff:
        return {}
    r = subprocess.run([ff, "-hide_banner", "-nostats", "-i", caminho, "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True, creationflags=0x08000000 if os.name == "nt" else 0)
    s = r.stderr.split("Summary:")[-1]
    a, b = re.search(r"I:\s+(-?[\d.]+) LUFS", s), re.search(r"Peak:\s+(-?[\d.]+) dBFS", s)
    return {"lufs_arquivo": float(a.group(1)), "pico_arquivo_dbtp": float(b.group(1))} if a and b else {}


def conferir_pedido(p):
    vozes = [v["id"] for v in M.vozes()]
    return CF.conferir(p.get("texto") or "", vozes=vozes, voz=p.get("voz") or "feminina_suave", fundos=list(M.FUNDOS),
                       fundo=p.get("fundo") or "theta", velocidade=p.get("velocidade") or 118, pausa_entre=p.get("pausa_entre") or 2.5)


def _trilha_expressiva(texto, voz, vel, pausa_entre, sintetizador, pasta, log, dic, SR):
    """Caminho das marcações de fala: sintetiza cada trecho, aplica os efeitos dele e monta com pausas e sons.
    Devolve (trilha, blocos, perdidas, n_falas, voz_usada, t_final)."""
    r = EX.analisar(texto)
    nos = r["nos"]
    unidades = [n for n in nos if n["t"] == "fala"]
    textos = [VA.aplicar_pronuncia(n["texto"], dic) if dic else n["texto"] for n in unidades]
    log(f"sintetizando {len(textos)} trechos com marcações")
    wavs, voz_usada = (sintetizador or M._sintetizar)(textos, voz, vel, pasta, log) if textos else ([], voz)
    trilha, blocos, perdidas = [np.zeros((int(4.0 * SR), 2), np.float32)], [], []
    t_atual, k, em_par = 4.0, 0, False

    def poe(x, tipo):
        nonlocal t_atual
        trilha.append(x)
        d = x.shape[0] / SR
        blocos.append({"tipo": tipo, "ini": round(t_atual, 2), "fim": round(t_atual + d, 2)})
        t_atual += d

    def silencio(seg):
        nonlocal t_atual
        if seg > 0:
            trilha.append(np.zeros((int(seg * SR), 2), np.float32)); t_atual += seg

    for n in nos:
        if n["t"] == "fala":
            w = wavs[k]; k += 1
            if not w or not os.path.exists(w):
                perdidas.append(k)
                continue
            x = FX.aplicar(M._wav_stereo(w), n["attrs"], SR)
            poe(x, "fala")
            em_par = True
        elif n["t"] == "pausa":
            blocos.append({"tipo": "silencio", "ini": round(t_atual, 2), "fim": round(t_atual + n["s"], 2)}); silencio(n["s"])
        elif n["t"] == "som":
            poe(FX.som(n["nome"], n["s"], n.get("attrs")), "silencio")
        elif n["t"] == "quebra":
            if em_par:
                silencio(pausa_entre)
            em_par = False
    if em_par:
        silencio(pausa_entre)
    return trilha, blocos, perdidas, len(unidades), voz_usada, t_atual


def gerar_audio_v2(pedido, log=print, sintetizador=None, pasta_saida=None, gravar_no_catalogo=True, fundo_func=None):
    """pedido: titulo, categoria, texto, voz, fundo, velocidade, pausa_entre. Devolve o item com 'medidas' e 'onda'.
    sintetizador(textos, voz, vel, pasta, log) -> (lista de wavs, rotulo) só para teste; no uso real é o do motor."""
    conf = conferir_pedido(pedido)
    if not conf["ok"]:
        raise ConferenciaBloqueou(conf)
    titulo = (pedido.get("titulo") or "").strip() or "Sem título"
    categoria = (pedido.get("categoria") or "").strip() or "Sem categoria"
    texto = REP.para_roteiro(pedido.get("texto") or "")      # «Diga três vezes: X» vira X dito três vezes, com pausa entre elas (06/12)
    voz = pedido.get("voz") or "feminina_suave"
    fundo = pedido.get("fundo") or "theta"
    vel = float(pedido.get("velocidade") or 118)
    pausa_entre = float(pedido.get("pausa_entre") or 2.5)
    usa_expr = EX.usa(texto)
    partes = M.dividir_falas(texto)
    falas = [p[1] for p in partes if p[0] == "fala"]
    destino_dir = pasta_saida or M.AUDIOS
    os.makedirs(destino_dir, exist_ok=True)
    pasta = os.path.join(M.TMP, uuid.uuid4().hex[:10])
    os.makedirs(os.path.join(pasta, "reserva"), exist_ok=True)
    t0 = time.time()
    try:
        dic = VA.ler_pronuncia()                              # grafias de pronúncia só na FALA; a tela e o catálogo guardam o texto original
        SR = M.SR
        if usa_expr:
            trilha, blocos, perdidas, n_falas, voz_usada, _t = _trilha_expressiva(texto, voz, vel, pausa_entre, sintetizador, pasta, log, dic, SR)
            falas = [None] * n_falas
        else:
            log(f"sintetizando {len(falas)} falas")
            dic = VA.ler_pronuncia()                              # grafias de pronúncia só na FALA; a tela e o catálogo guardam o texto original
            falas_voz = [VA.aplicar_pronuncia(f, dic) for f in falas] if dic else falas
            wavs, voz_usada = (sintetizador or M._sintetizar)(falas_voz, voz, vel, pasta, log)
            log("montando o áudio")
            SR = M.SR
            trilha, k, perdidas, t_atual = [np.zeros((int(4.0 * SR), 2), np.float32)], 0, [], 4.0
            blocos = []
            for tipo, val in partes:
                if tipo == "silencio":
                    trilha.append(np.zeros((int(val * SR), 2), np.float32))
                    blocos.append({"tipo": "silencio", "ini": round(t_atual, 2), "fim": round(t_atual + val, 2)}); t_atual += val
                    continue
                w = wavs[k]; k += 1
                if not w or not os.path.exists(w):
                    perdidas.append(k)
                    continue
                a = M._wav_stereo(w)
                trilha.append(a); trilha.append(np.zeros((int(pausa_entre * SR), 2), np.float32))
                d = a.shape[0] / SR
                blocos.append({"tipo": "fala", "ini": round(t_atual, 2), "fim": round(t_atual + d, 2)}); t_atual += d + pausa_entre
        if perdidas and not pedido.get("permitir_fala_sem_voz"):
            raise FalaSemVoz(f"{len(perdidas)} de {len(falas)} falas não receberam voz (falas {perdidas[:10]}). Nada foi gravado.")
        if len(perdidas) == len(falas):
            raise FalaSemVoz("nenhuma fala foi sintetizada")
        trilha.append(np.zeros((int(6.0 * SR), 2), np.float32))
        voz_st = np.concatenate(trilha)
        voz_st = M.AF.reverb_suave(voz_st, quant=0.42 if fundo == "templo" else 0.22, cauda_s=2.2 if fundo == "templo" else 1.4)
        dur = voz_st.shape[0] / SR
        f = (fundo_func or M._fundo)(fundo, dur)
        if f is not None:
            f = f[:voz_st.shape[0]]
        # o MP3 de 160 kbps deixa o arquivo ~0,5 dB mais baixo que o WAV medido (conferido em 40 áudios): compensa no alvo
        cfg = CFG.ler()
        mix, med, pv, pf = MX.mixar(voz_st, f, SR, com_pistas=True, alvo_lufs=cfg['alvo_lufs'] + COMPENSA_MP3_DB, teto_dbtp=cfg['teto_dbtp'], ducking_db=cfg['ducking_db'],
                            ataque_ms=cfg['ataque_ms'], soltura_ms=cfg['soltura_ms'], fade_entrada_s=cfg['fade_entrada_s'], fade_saida_s=cfg['fade_saida_s'])
        base = f"{time.strftime('%Y%m%d_%H%M%S')}_{M._slug(titulo)}"
        wav = os.path.join(pasta, base + ".wav")
        M.AF.salvar_wav(mix, wav)
        destino = _mp3(wav, os.path.join(destino_dir, base + ".mp3"))
        if not destino:
            destino = os.path.join(destino_dir, base + ".wav"); shutil.copy2(wav, destino)
        med.update(medir_arquivo(destino))
        pistas = {}
        if destino.endswith(".mp3"):                          # as duas pistas separadas: voz e fundo (para volumes independentes na prática)
            for nome, sinal in (("voz", pv), ("fundo", pf)):
                if np.abs(sinal).max() < 1e-6:
                    continue
                w2 = os.path.join(pasta, base + "_" + nome + ".wav")
                M.AF.salvar_wav(sinal, w2)
                d2 = _mp3(w2, os.path.join(destino_dir, base + "_" + nome + ".mp3"))
                if d2:
                    pistas[nome] = os.path.basename(d2)
        item = {"id": base, "titulo": titulo, "categoria": categoria, "texto": texto, "voz": voz, "voz_usada": voz_usada,
                "fundo": fundo, "velocidade": vel, "pausa_entre": pausa_entre, "arquivo": os.path.basename(destino),
                "duracao_s": round(dur, 1), "duracao_estimada_s": conf["resumo"]["duracao_estimada_s"],
                "criado": time.strftime("%d/%m/%Y %H:%M"), "origem": pedido.get("origem", "tela"), "versao_motor": "v2",
                "falas_sem_voz": len(perdidas), "segundos_para_gerar": round(time.time() - t0, 1),
                "tecnica": pedido.get("tecnica") or TJ.tecnica_do_texto(texto), "medidas": med, "avisos": conf["avisos"], "onda": _onda(mix, SR), "blocos": blocos, "pistas": pistas}
        item["tijolos"] = TJ.identificar(texto, item["tecnica"])
        if usa_expr:
            item["texto_limpo"] = EX.texto_limpo(texto)
            item["expressao"] = {"usa": True, "sons": sorted(EX.sons_e_efeitos_usados(texto))}
    finally:
        shutil.rmtree(pasta, ignore_errors=True)
    if gravar_no_catalogo:
        with M._TRAVA_CAT:
            CAT.adicionar(M.CATALOGO, item)
    log(f"pronto: {item['arquivo']} ({dur / 60:.1f} min, {med.get('lufs')} LUFS, {med.get('pico_dbtp')} dBTP)")
    return item


def amostra_voz(texto, voz="feminina_suave", vel=112.0, pausa_entre=1.5, sintetizador=None, destino=None, log=print):
    """Ouvir um trecho (até ~600 caracteres) com as marcações, só a voz, sem fundo, sem catálogo. Devolve (caminho do wav, duração em s)."""
    texto = REP.para_roteiro(texto)
    conf = CF.conferir(texto, exigir_saida=False)
    if not conf["ok"]:
        raise ConferenciaBloqueou(conf)
    pasta = os.path.join(M.TMP, "amostra_" + uuid.uuid4().hex[:8])
    os.makedirs(os.path.join(pasta, "reserva"), exist_ok=True)
    try:
        dic = VA.ler_pronuncia()
        SR = M.SR
        if EX.usa(texto):
            trilha, _b, perdidas, n, _v, _t = _trilha_expressiva(texto, voz, vel, pausa_entre, sintetizador, pasta, log, dic, SR)
        else:
            partes = M.dividir_falas(texto)
            falas = [VA.aplicar_pronuncia(p[1], dic) if dic else p[1] for p in partes if p[0] == "fala"]
            wavs, _v = (sintetizador or M._sintetizar)(falas, voz, vel, pasta, log)
            trilha, k, perdidas = [], 0, []
            for tipo, val in partes:
                if tipo == "silencio":
                    trilha.append(np.zeros((int(val * SR), 2), np.float32)); continue
                w = wavs[k]; k += 1
                if not w or not os.path.exists(w):
                    perdidas.append(k); continue
                trilha.append(M._wav_stereo(w)); trilha.append(np.zeros((int(pausa_entre * SR), 2), np.float32))
            n = len(falas)
        if perdidas and len(perdidas) == n and n:
            raise FalaSemVoz("a voz não respondeu")
        x = np.concatenate(trilha) if trilha else np.zeros((SR, 2), np.float32)
        pico = float(np.abs(x).max()) or 1.0
        x = x * np.float32(min(1.0, 0.8 / pico))
        destino = destino or os.path.join(pasta, "amostra.wav")
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        M.AF.salvar_wav(x, destino)
        return destino, x.shape[0] / SR
    finally:
        if destino and not destino.startswith(pasta):
            shutil.rmtree(pasta, ignore_errors=True)


def gerar_roteiros_pendentes_v2(log=print, so_conferir=False):
    """Como o motor.py --roteiros, mas com conferência. Quem falha na conferência é listado e pulado."""
    feitos = {c.get("origem") for c in M.ler_catalogo()}
    ok, pulados = [], []
    for nome in sorted(os.listdir(M.ROTEIROS)):
        if not nome.lower().endswith(".md") or nome.startswith("_") or "roteiro:" + nome in feitos:
            continue
        ped = M.ler_roteiro(os.path.join(M.ROTEIROS, nome))
        c = conferir_pedido(ped)
        if not c["ok"]:
            pulados.append((nome, [b["codigo"] for b in c["bloqueios"]])); log(f"PULADO {nome}: {pulados[-1][1]}")
            continue
        if so_conferir:
            ok.append(nome); continue
        try:
            ok.append(gerar_audio_v2(ped, log)["arquivo"])
        except (FalaSemVoz, ConferenciaBloqueou) as e:
            pulados.append((nome, [str(e)])); log(f"PULADO {nome}: {e}")
    return ok, pulados


if __name__ == "__main__":
    if "--roteiros" in sys.argv:
        ok, pulados = gerar_roteiros_pendentes_v2(so_conferir="--so-conferir" in sys.argv)
        print(f"{len(ok)} ok, {len(pulados)} pulados")
    else:
        print(__doc__)
