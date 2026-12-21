"""Roda um motor em processo separado. Uso: python -I executor.py <pasta_do_motor>  (JSON no stdin)
stdin: {"lote":[{"entrada":{...},"parametros":{...}}, ...]}  ->  stdout: {"resultados":[{"ok":bool,"saida":...,"erro":str,"ms":float}], "memoria_kb":int}"""
import sys, json, time, tracemalloc, importlib.util, os, traceback
def main():
    pasta = sys.argv[1]
    dados = json.loads(sys.stdin.read() or "{}")
    sys.path.insert(0, pasta)
    tracemalloc.start()
    try:
        spec = importlib.util.spec_from_file_location("motor_alvo", os.path.join(pasta, "motor.py"))
        mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    except Exception as e:
        print(json.dumps({"erro_carga": f"{type(e).__name__}: {e}"})); return
    res = []
    for item in dados.get("lote", []):
        t = time.perf_counter()
        try:
            s = mod.executar(item.get("entrada", {}), item.get("parametros", {}))
            res.append({"ok": True, "saida": s, "ms": (time.perf_counter() - t) * 1000})
        except Exception as e:
            res.append({"ok": False, "erro": f"{type(e).__name__}: {e}", "ms": (time.perf_counter() - t) * 1000})
    pico = tracemalloc.get_traced_memory()[1] // 1024
    print(json.dumps({"resultados": res, "memoria_kb": pico}, ensure_ascii=False, default=str))
if __name__ == "__main__":
    main()
