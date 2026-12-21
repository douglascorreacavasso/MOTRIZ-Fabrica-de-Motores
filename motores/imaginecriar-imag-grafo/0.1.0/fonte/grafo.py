# -*- coding: utf-8 -*-
"""Grafo de aprendizado do IMAGINE no contrato GEP V1 (Claude, 16/11/2026; infraestrutura).

Arquivo: E:\\NERAEL_GEP\\imagine.gep.sqlite (um por programa, regra do contrato). Usa a biblioteca única gep.py da FORJA.
O que fica no grafo (nós = ferramentas, parâmetros, estilos, defeitos; arestas = ordem da receita, corrige — item 9 da v7.2):
  imagine:ferr_<L>        procedimento   ferramenta da letra L
  imagine:var_<L>_<nome>  variavel       valor aprendido (histórico dos últimos 200)
  imagine:rec_<hash>      receita        passos em ordem; arestas usa / antes_de
  imagine:estilo_<nome>   conceito       estilo pedido; aresta receita_de (estilo <- receita) com peso
  imagine:palavra_<p>     palavra        palavra do pedido; aresta coativacao com estilo/conceito (a palavra é só um voto)
  imagine:defeito_<d>     estado         defeito marcado; aresta corrige -> variável (com o sinal em fatos)
  imagine:conceito_<c>    conceito       coisa que ele sabe desenhar; aresta exemplo_de <- modelo visual
  imagine:modelo_<sha>    padrao         grafo de regiões aprendido (arquivo próprio); fatos.derivado_de = sha do alvo
  imagine:arq_<sha>       arquivo        imagem-alvo / referência / saída (só caminho e sha; os bytes não entram)
Origens: douglas_feedback (o que o doug disse), uso_programa, simulacao_propria (oficina), claude_infraestrutura (regras
escritas por mim), modelo_externo_alvo (SÓ nó arquivo do alvo da bancada).
"""
import json
import math
import os
import sqlite3
import sys
import threading

sys.path.insert(0, r'C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3\FORJA\CONTRATO_GRAFO_PROGRAMAS')
from gep import GEP, _agora, _slug  # noqa: E402

CAMINHO = os.environ.get('IMAGINE_GEP', r'E:\NERAEL_GEP\imagine.gep.sqlite')
VERSAO = 'IMAGINE_V1_2026-11-16'
TRAVA = threading.RLock()


class Grafo:
    def __init__(self, caminho=CAMINHO):
        self.caminho = caminho
        with TRAVA:
            self.g = GEP('imagine', caminho, versao_programa=VERSAO, autor='imagine')
            # o servidor é multi-fio: uma conexão só, sempre debaixo da TRAVA
            self.g.con.close()
            self.g.con = sqlite3.connect(caminho, check_same_thread=False, timeout=30)
            self.g.con.execute('PRAGMA journal_mode=WAL')
        self.con = self.g.con

    # ------------------------------------------------------------------ atalhos
    def id(self, nome):
        return self.g._id(nome)

    def no(self, *a, **k):
        with TRAVA:
            return self.g.no(*a, **k)

    def aresta(self, *a, **k):
        with TRAVA:
            return self.g.aresta(*a, **k)

    def no_arquivo(self, *a, **k):
        with TRAVA:
            return self.g.no_arquivo(*a, **k)

    def episodio(self, *a, **k):
        with TRAVA:
            return self.g.episodio(*a, **k)

    def variavel(self, *a, **k):
        with TRAVA:
            return self.g.variavel(*a, **k)

    def lote(self):
        """lote com a TRAVA segura do começo ao fim (o servidor é multi-fio: outro fio não pode gravar no meio do lote)."""
        dentro = self.g.lote()

        class _L:
            def __enter__(s_):
                TRAVA.acquire()
                try:
                    return dentro.__enter__()
                except Exception:
                    TRAVA.release()
                    raise

            def __exit__(s_, *a):
                try:
                    return dentro.__exit__(*a)
                finally:
                    TRAVA.release()
        return _L()

    def definir_peso(self, de, para, tipo, peso, origem='simulacao_propria'):
        with TRAVA:
            eid = self.g.aresta(de, para, tipo, peso, origem=origem)
            self.con.execute('UPDATE gep_arestas SET peso=?, ultimo_uso=? WHERE id=?', (float(peso), _agora(), eid))
            self.con.commit()
            return eid

    def fatos(self, nid):
        with TRAVA:
            r = self.con.execute('SELECT fatos FROM gep_nos WHERE id=?', (nid,)).fetchone()
        return json.loads(r[0]) if r else None

    def atualizar_fatos(self, nid, novos):
        with TRAVA:
            f = self.fatos(nid) or {}
            f.update(novos)
            self.con.execute('UPDATE gep_nos SET fatos=? WHERE id=?', (json.dumps(f, ensure_ascii=False), nid))
            self.con.commit()

    def reforcar(self, de, para, tipo, nota, origem='douglas_feedback', peso_novo=0.5, passo=0.25, criar=True):
        """experiência numa ligação: nota de 0 a 1. Acima de 0,5 sucesso, abaixo falha. Nada se apaga.
        criar=False: só mexe se a ligação já existe (nota ruim não pode criar ligação nova, senão a coisa ruim entra no sorteio)."""
        with TRAVA:
            r = self.con.execute('SELECT id FROM gep_arestas WHERE de=? AND para=? AND tipo=?', (de, para, tipo)).fetchone()
            if not r and not criar:
                return None
            eid = r[0] if r else self.g.aresta(de, para, tipo, peso_novo, origem=origem)
            d = float(nota) - 0.5
            col = 'sucessos' if d >= 0 else 'falhas'
            self.con.execute(f'UPDATE gep_arestas SET usos=usos+1, {col}={col}+1, energia=energia+?, peso=MAX(0.0, MIN(5.0, peso+?)), '
                             'ultimo_uso=? WHERE id=?', (abs(d), d * passo * 2, _agora(), eid))
            self.con.commit()
            return eid

    def usar(self, de, para, tipo, origem='uso_programa', peso_novo=0.5):
        with TRAVA:
            eid = self.g.aresta(de, para, tipo, peso_novo, origem=origem)
            self.con.execute('UPDATE gep_arestas SET usos=usos+1, ultimo_uso=? WHERE id=?', (_agora(), eid))
            self.con.commit()
            return eid

    def peso(self, de, para, tipo):
        with TRAVA:
            r = self.con.execute('SELECT peso, usos, sucessos, falhas FROM gep_arestas WHERE de=? AND para=? AND tipo=?',
                                 (de, para, tipo)).fetchone()
        return r

    def saindo(self, de, tipo):
        with TRAVA:
            return self.con.execute('SELECT para, peso, usos, sucessos, falhas, fatos FROM gep_arestas WHERE de=? AND tipo=? '
                                    'ORDER BY peso DESC', (de, tipo)).fetchall()

    def chegando(self, para, tipo):
        with TRAVA:
            return self.con.execute('SELECT de, peso, usos, sucessos, falhas, fatos FROM gep_arestas WHERE para=? AND tipo=? '
                                    'ORDER BY peso DESC', (para, tipo)).fetchall()

    def valor_variavel(self, nome, padrao=None):
        with TRAVA:
            r = self.con.execute('SELECT valor FROM gep_variaveis WHERE no_id=?', (self.id('var_' + nome),)).fetchone()
        return padrao if r is None or r[0] is None else float(r[0])

    def mover_variavel(self, nome, delta, minimo, maximo, origem='douglas_feedback', de=None):
        atual = self.valor_variavel(nome)
        if atual is None:
            return None
        novo = float(min(maximo, max(minimo, atual + delta)))
        self.variavel(nome, novo, minimo, maximo, de=de, origem=origem)
        return novo

    def nota_episodio(self, ep, nota, texto, origem='douglas_feedback'):
        with TRAVA:
            self.g.feedback(ep, nota, texto, origem=origem)

    def contar(self):
        with TRAVA:
            c = self.con
            tipos = dict(c.execute('SELECT tipo, COUNT(*) FROM gep_nos GROUP BY tipo').fetchall())
            ar = c.execute('SELECT COUNT(*) FROM gep_arestas').fetchone()[0]
            ep = c.execute('SELECT COUNT(*), AVG(nota), SUM(nota IS NOT NULL) FROM gep_episodios').fetchone()
            doug = c.execute("SELECT AVG(nota), COUNT(*) FROM gep_episodios WHERE nota IS NOT NULL AND origem='uso_programa' "
                             "AND feedback LIKE 'doug:%'").fetchone()
        return {'nos': tipos, 'arestas': ar, 'episodios': ep[0], 'com_nota': int(ep[2] or 0),
                'nota_media_doug': None if doug[0] is None else round(10 * doug[0], 1), 'notas_doug': doug[1]}

    def episodio_info(self, ep):
        with TRAVA:
            r = self.con.execute('SELECT entrada, saida_arquivo, nos, nota, feedback FROM gep_episodios WHERE id=?', (ep,)).fetchone()
        if not r:
            return None
        return {'entrada': r[0], 'saida': r[1], 'nos': json.loads(r[2]), 'nota': r[3], 'feedback': r[4]}

    def fechar(self):
        with TRAVA:
            try:
                self.con.commit()
            finally:
                self.con.close()


def slug(s):
    return _slug(s)


def sigmoide(x):
    return 1 / (1 + math.exp(-x))
