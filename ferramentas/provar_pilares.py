"""Executa as provas em processos isolados e grava apenas relatórios aprovados."""
import sys,json,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from motriz import provas
def run(row):
    path=root/'motores'/row['slug']/'1.0.0'
    proof=provas.rodar_provas(str(path))
    if not proof['aprovado']:raise RuntimeError((row['slug'],proof))
    proof.update(quando=time.time(),estado_distribuicao='ativa')
    (path/'prova_de_fabrica.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(row['slug'],len(proof['provas']),flush=True)
if __name__=='__main__':
    index=json.loads((root/'dados/player_pilares.json').read_bytes())
    with ThreadPoolExecutor(3) as pool:list(pool.map(run,index))
