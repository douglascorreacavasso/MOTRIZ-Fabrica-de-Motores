"""Roda um motor em processo separado. Uso: python -I executor.py <pasta_do_motor>  (JSON no stdin)
stdin: {"lote":[{"entrada":{...},"parametros":{...}}, ...]}  ->  stdout: {"resultados":[{"ok":bool,"saida":...,"erro":str,"ms":float}], "memoria_kb":int}"""
import sys, json, time, tracemalloc, importlib.util, os, traceback
def main():
    pasta = sys.argv[1]
    dados = json.loads(sys.stdin.buffer.read().decode("utf-8") or "{}")  # sempre UTF-8 (no Windows o padrão é cp1252)
    sys.path.insert(0, pasta)
    tracemalloc.start()
    try:
        spec = importlib.util.spec_from_file_location("motor_alvo", os.path.join(pasta, "motor.py"))
        mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    except Exception as e:
        _sai({"erro_carga": f"{type(e).__name__}: {e}"}); return
    res = []
    for item in dados.get("lote", []):
        t = time.perf_counter()
        try:
            s = mod.executar(item.get("entrada", {}), item.get("parametros", {}))
            res.append({"ok": True, "saida": s, "ms": (time.perf_counter() - t) * 1000})
        except Exception as e:
            res.append({"ok": False, "erro": f"{type(e).__name__}: {e}", "ms": (time.perf_counter() - t) * 1000})
    pico = tracemalloc.get_traced_memory()[1] // 1024
    _sai({"resultados": res, "memoria_kb": pico})
def _sai(obj):
    sys.stdout.flush(); sys.stdout.buffer.write(("\n" + json.dumps(obj, ensure_ascii=False, default=str) + "\n").encode("utf-8")); sys.stdout.buffer.flush()
def _para_empacotar():
    """Nunca é chamada: só faz o empacotador (PyInstaller) levar junto as bibliotecas que os motores costumam usar."""
    import math, cmath, statistics, random, itertools, functools, operator, collections, heapq, bisect, array, re, string, json, dataclasses
    import typing, enum, fractions, decimal, numbers, copy, abc, textwrap, unicodedata, hashlib, colorsys, datetime, calendar, time, base64
    import binascii, struct, hmac, html, difflib, ast, keyword, contextlib, weakref, pprint, secrets, uuid, zlib, graphlib, csv, io, pathlib
    from html.parser import HTMLParser  # GARIMPO: parser de HTML local, sem rede
    import ipaddress, urllib.parse  # validação textual de endereços e URLs
    import numpy  # KAIRÓS, ESFINGE, QUIMERA e MÉTRON usam
    import glob, logging, argparse, tempfile, shutil, queue, threading, sqlite3, xml.etree.ElementTree, gzip, zipfile, configparser, inspect
if __name__ == "__main__":
    main()
