# -*- coding: utf-8 -*-
"""O IMAGINE USANDO o que aprendeu (Claude, 20/11/2026; infraestrutura), pedido do doug de 20/11 06:39:
"o laço de cópia passa a começar do que já aprendeu e a usar de verdade as regras, fórmulas e receitas gravadas, com
registro de cada uso".

Antes (até 19/11) o minerador gravava regras, fórmulas e receitas no grafo, mas NENHUM programa as lia: o desafio sempre
começava das variáveis de fábrica (BASE) e mudava variáveis ao acaso.

Agora:
  - Conhecimento(gf) lê do grafo imagine.gep.sqlite: receitas do clone por classe, variáveis clone_<classe>_*, regras de
    conserto ("se o pior crítico é C, subir/descer V") e fórmulas (nota ≈ a + b·V), junto com a experiência de USO de cada
    regra (aresta 'corrige' regra → crítico: usos, sucessos, falhas, gravados por reforcar()).
  - ponto_de_partida(classe): o 1º ciclo de cada imagem começa da receita da classe (ou das variáveis aprendidas).
  - LacoAprendendo: a cada ciclo, olha o pior crítico do melhor até agora e escolhe a regra que conserta aquele crítico
    (a mais confiável, contando o que já deu certo e errado no uso); se não houver regra, usa a fórmula da classe; uma
    parte dos ciclos (25 %) continua ao acaso, para o minerador ter o que descobrir.
  - Cada uso vai para o registro USO_APRENDIDO.jsonl (imagem, ciclo, fonte, o que mudou, nota antes/depois, subiu) e, quando é
    regra, para a própria aresta do grafo (reforcar com origem uso_programa): a regra que falha perde peso e sai do topo.
"""
import json
import os
import random
import sys
import time

VIDA = r'C:\Users\Douglas\Downloads\VIDA - Criar Videos'
if VIDA not in sys.path:
    sys.path.insert(0, VIDA)
from nucleo import laco as LACO  # noqa: E402  (laço genérico do VID&A, não foi mexido)

from clone import ESPACO, BASE  # noqa: E402

FRACAO_ACASO = 0.25


def _passo(k, direcao, p, forca=1.0):
    """um passo de tamanho razoável na variável k, na direção da regra."""
    t, lo, hi = ESPACO[k]
    v = p.get(k, BASE.get(k))
    s = 1 if direcao == 'subir' else -1
    if k in ('lado',):
        v = v * (1 + s * 0.15 * forca)
    elif k == 'cores_mult':
        v = v * (1 + s * 0.15 * forca)
    elif t == 'inteiro':
        v = v + s * max(1, round(forca))
    else:
        v = v + s * (hi - lo) * 0.08 * forca
    v = min(hi, max(lo, v))
    return int(round(v)) if t == 'inteiro' else float(v)


class Conhecimento:
    def __init__(self, gf):
        self.gf = gf
        self.recarregar()

    def recarregar(self):
        con = self.gf.con
        self.regras, self.formulas, self.receitas = [], [], {}
        for nid, fatos in con.execute("SELECT id, fatos FROM gep_nos WHERE camada='regra_conserto'"):
            try:
                f = json.loads(fatos or '{}')
            except ValueError:
                continue
            if not f.get('variavel') or f.get('variavel') not in ESPACO:
                continue
            if f.get('ativa') is False:
                continue
            crit = self.gf.id('critico_' + f['pior_critico'])
            uso = self.gf.peso(nid, crit, 'corrige')
            usos, suc, fal = (uso[1], uso[2], uso[3]) if uso else (0, 0, 0)
            f.update(_id=nid, _critico_id=crit, _usos=usos or 0, _sucessos=suc or 0, _falhas=fal or 0)
            self.regras.append(f)
        for nid, fatos in con.execute("SELECT id, fatos FROM gep_nos WHERE camada='formula'"):
            try:
                f = json.loads(fatos or '{}')
            except ValueError:
                continue
            if f.get('variavel') in ESPACO and f.get('ativa') is not False:
                f['_id'] = nid
                f['_var_id'] = self.gf.id(f"clone_{f['classe']}_{f['variavel']}")
                uso = self.gf.peso(nid, f['_var_id'], 'usa')
                f['_usos'], f['_sucessos'], f['_falhas'] = (uso[1] or 0, uso[2] or 0, uso[3] or 0) if uso else (0, 0, 0)
                self.formulas.append(f)
        for nid, fatos in con.execute("SELECT id, fatos FROM gep_nos WHERE tipo='receita' AND camada='clone'"):
            try:
                f = json.loads(fatos or '{}')
            except ValueError:
                continue
            if f.get('classe') and f.get('variaveis'):
                f['_id'] = nid
                self.receitas[f['classe']] = f
        return self

    def resumo(self):
        return {'regras': len(self.regras), 'formulas': len(self.formulas), 'receitas': len(self.receitas)}

    def ponto_de_partida(self, classe):
        """receita da classe (técnica das cópias boas); senão variáveis clone_<classe>_*; senão BASE."""
        rc = self.receitas.get(classe)
        if rc:
            p = dict(BASE)
            for k, v in rc['variaveis'].items():
                if k in ESPACO:
                    p[k] = int(round(v)) if ESPACO[k][0] == 'inteiro' else float(v)
            return p, {'tipo': 'receita', 'id': rc['_id'], 'texto': f"receita do clone ({classe})"}
        p, achou = dict(BASE), False
        for k in ESPACO:
            v = self.gf.valor_variavel(f'clone_{classe}_{k}')
            if v is not None:
                p[k] = int(round(v)) if ESPACO[k][0] == 'inteiro' else float(v)
                achou = True
        if achou:
            return p, {'tipo': 'variaveis', 'id': f'clone_{classe}_*', 'texto': f'variáveis aprendidas ({classe})'}
        return p, {'tipo': 'fabrica', 'id': 'BASE', 'texto': 'variáveis de fábrica'}

    def confianca(self, r):
        """acertos do minerador + acertos no uso (Laplace). Uso conta em dobro: é a prova do mundo real."""
        return (r.get('acertos', 0) + 2 * r['_sucessos'] + 1) / (r.get('tentativas', 0) + 2 * (r['_sucessos'] + r['_falhas']) + 2)

    def reprovada_no_uso(self, item):
        """20/11 (lição do 1º teste): o que já foi usado e sobe MENOS que o acaso (~30 % dos ciclos) sai de cena.
        A fórmula 'descer base_div' foi usada 23 vezes e subiu 0: sem este corte o laço insistia nela."""
        s, f = item.get('_sucessos', 0), item.get('_falhas', 0)
        return s + f >= 4 and (s + 1) / (s + f + 2) < 0.3

    def regras_para(self, classe, pior):
        lst = [r for r in self.regras if r.get('classe') == classe and r.get('pior_critico') == pior and not self.reprovada_no_uso(r)]
        return sorted(lst, key=lambda r: -self.confianca(r))

    def formulas_para(self, classe):
        return sorted([f for f in self.formulas if f.get('classe') == classe and not self.reprovada_no_uso(f)],
                      key=lambda f: -abs(f.get('r', 0)))

    def anotar_uso(self, fonte, subiu):
        """atualiza na hora (sem esperar o fim do lote) a contagem de uso, para a próxima escolha já levar em conta."""
        alvo = next((x for x in self.regras + self.formulas if x['_id'] == fonte.get('id')), None)
        if alvo is not None:
            alvo['_sucessos' if subiu else '_falhas'] += 1
            alvo['_usos'] += 1


class LacoAprendendo(LACO.Laco):
    """o laço genérico, com a mutação guiada pelo conhecimento e o registro de cada uso."""

    def __init__(self, *a, conhecimento=None, classe=None, gf=None, registro=None, imagem='', usar=True, inicio=None, **k):
        super().__init__(*a, **k)
        self.con, self.classe, self.gf, self.registro, self.imagem, self.usar = conhecimento, classe, gf, registro, imagem, usar
        self.fonte = inicio if (inicio and self.estado.get('melhor') is None) else {'tipo': 'acaso'}
        self.falhas_aqui = {}           # regra -> falhas seguidas nesta imagem (não insiste no que não está funcionando aqui)

    def _pior(self):
        m = self.estado.get('melhor') or {}
        for c in m.get('criticas') or []:
            if c.get('peso', 1) > 0:
                return c.get('critico')
        return None

    def mutar(self, p):
        if not (self.usar and self.con) or self.rnd.random() < FRACAO_ACASO:
            self.fonte = {'tipo': 'acaso'}
            return super().mutar(p)
        pior = self._pior()
        for r in self.con.regras_para(self.classe, pior):
            if self.falhas_aqui.get(r['_id'], 0) >= 2:
                continue
            q = dict(p)
            forca = 1.0 + 0.5 * self.falhas_aqui.get(r['_id'], 0)
            q[r['variavel']] = _passo(r['variavel'], r['direcao'], p, forca)
            if q[r['variavel']] == p.get(r['variavel']):
                continue                   # já está no limite: a regra não tem o que fazer aqui
            self.fonte = {'tipo': 'regra', 'id': r['_id'], 'critico_id': r['_critico_id'], 'variavel': r['variavel'],
                          'direcao': r['direcao'], 'pior': pior, 'confianca': round(self.con.confianca(r), 3)}
            return q
        for f in self.con.formulas_para(self.classe):
            k = f['variavel']
            q = dict(p)
            q[k] = _passo(k, 'subir' if f.get('b', 0) > 0 else 'descer', p)
            if q[k] != p.get(k):
                self.fonte = {'tipo': 'formula', 'id': f['_id'], 'var_id': f['_var_id'], 'variavel': k,
                              'direcao': 'subir' if f.get('b', 0) > 0 else 'descer', 'pior': pior}
                return q
        self.fonte = {'tipo': 'acaso', 'motivo': f'sem regra nem fórmula para "{pior}" ({self.classe})'}
        return super().mutar(p)

    def ciclo(self):
        antes = (self.estado.get('melhor') or {}).get('nota')
        if self.estado.get('melhor') is not None and not (self.usar and self.con):
            self.fonte = {'tipo': 'acaso'}
        linha = super().ciclo()          # chama self.mutar() (que escolhe a fonte) e julga
        fonte = dict(self.fonte)
        reg = {'quando': time.strftime('%Y-%m-%d %H:%M:%S'), 'imagem': self.imagem, 'classe': self.classe, 'ciclo': linha['ciclo'],
               'fonte': fonte, 'nota_antes': antes, 'nota': linha['nota'], 'subiu': linha['subiu'], 'aprendendo': self.usar}
        if self.registro:
            with open(self.registro, 'a', encoding='utf-8') as f:
                f.write(json.dumps(reg, ensure_ascii=False) + '\n')
        if fonte.get('tipo') in ('regra', 'formula') and self.gf is not None:
            try:
                if fonte['tipo'] == 'regra':
                    self.gf.reforcar(fonte['id'], fonte['critico_id'], 'corrige', 1.0 if linha['subiu'] else 0.0, origem='uso_programa', criar=True)
                else:
                    self.gf.reforcar(fonte['id'], fonte['var_id'], 'usa', 1.0 if linha['subiu'] else 0.0, origem='uso_programa', criar=True)
            except Exception:
                pass
            if self.con is not None:
                self.con.anotar_uso(fonte, linha['subiu'])
            if linha['subiu']:
                self.falhas_aqui[fonte['id']] = 0
            else:
                self.falhas_aqui[fonte['id']] = self.falhas_aqui.get(fonte['id'], 0) + 1
        self.fonte = {'tipo': 'acaso'}
        return linha


def semente_de(nome):
    return sum(ord(c) * (i + 1) for i, c in enumerate(str(nome))) % 100003
