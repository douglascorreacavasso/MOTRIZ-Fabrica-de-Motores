# -*- coding: utf-8 -*-
"""Os 16 testes do protótipo V28 portados para a V28.1 (mesmo comportamento) + testes das partes novas."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'original_mcr' / 'MCR_META_V3_FUNCIONAL'))
from mre import MotorRegras, Regra, Observacao, Verdade  # noqa: E402
from mfo import MotorFormulas, Expr, X, C, equivalentes  # noqa: E402
from mrc import MotorReceitas, Acao, aplicar  # noqa: E402
import mcr_melhorias as MM  # noqa: E402


class TestMRE(unittest.TestCase):
    def setUp(self):
        self.m = MotorRegras()

    def test_regra_aplicavel(self):
        self.assertIs(self.m.avaliar(Regra('r', ((('parede', True),),), 'nao_mover'), [Observacao('parede', True, 's')]), Verdade.VERDADEIRO)

    def test_dado_ausente_nao_e_falso(self):
        self.assertIs(self.m.avaliar(Regra('r', ((('parede', True),),), 'nao_mover'), []), Verdade.DESCONHECIDO)

    def test_conflito(self):
        obs = [Observacao('parede', True, 'a'), Observacao('parede', False, 'b')]
        self.assertIs(self.m.avaliar(Regra('r', ((('parede', True),),), 'x'), obs), Verdade.CONFLITANTE)

    def test_prioridade_seguranca(self):
        rs = [Regra('a', ((('aberta', True),),), 'permitir:atravessar', 5, 'validado'),
              Regra('b', ((('risco', True),),), 'proibir:atravessar', 3, 'validado')]
        for r in rs:
            self.m.autorizar(r)
        obs = [Observacao('aberta', True, 's'), Observacao('risco', True, 's')]
        self.assertEqual(self.m.decidir(rs, obs, 'atravessar'), 'proibido')

    def test_inducao_bissexto_com_excecao(self):
        ex = []
        for a in list(range(1600, 2401, 1)):
            at = {'div4': a % 4 == 0, 'div100': a % 100 == 0, 'div400': a % 400 == 0, 'par': a % 2 == 0}
            ex.append((at, a % 4 == 0 and (a % 100 != 0 or a % 400 == 0)))
        h = self.m.induzir(ex[::3] + [e for e in ex if e[0]['div100']], conclusao='SIM')
        self.assertEqual(h.estado, 'validado_holdout')
        f = MotorRegras.funcao(h.regra)
        self.assertTrue(all(f(a) == r for a, r in ex))

    def test_nao_aprova_candidato(self):
        r = Regra('cand', ((('aberta', True),),), 'permitir:atravessar', 8, 'candidato')
        self.m.autorizar(r)
        self.assertEqual(self.m.decidir([r], [Observacao('aberta', True, 's')], 'atravessar'), 'sem_decisao')

    def test_conteudo_adulterado_perde_autorizacao(self):
        r = Regra('x', ((('risco', True),),), 'proibir:atravessar', 3, 'validado')
        self.m.autorizar(r)
        falsa = Regra('x', ((('risco', False),),), 'permitir:atravessar', 1, 'validado')  # mesmo id, outro conteúdo
        self.assertFalse(self.m.autorizada(falsa))
        self.assertEqual(self.m.decidir([falsa], [Observacao('risco', False, 's')], 'atravessar'), 'sem_decisao')


class TestMFO(unittest.TestCase):
    def test_sintese_linear(self):
        h = MotorFormulas().descobrir([(1, 3), (2, 5), (3, 7), (4, 9), (5, 11), (6, 13)])
        self.assertTrue(equivalentes(h.expressao, lambda x: 2 * x + 1, [0, -2, 10.5]))

    def test_celsius_com_erro_do_modelo(self):
        pares = [(x, x * 9 / 5 + 32) for x in range(-40, 101, 5)]
        pares[3] = (pares[3][0], pares[3][1] + 7)  # o modelo errou um
        h = MotorFormulas().descobrir(pares)
        self.assertTrue(equivalentes(h.expressao, lambda x: x * 9 / 5 + 32, [1.5, 77, -3]))
        self.assertIn(pares[3], h.excecoes)

    def test_divisao_zero(self):
        self.assertTrue(np.isnan(Expr('/', (X(), C(0))).avaliar([2.0])[0]))

    def test_nao_comutatividade(self):
        self.assertNotEqual(Expr('-', (X(), C(1))).avaliar([3.0])[0], Expr('-', (C(1), X())).avaliar([3.0])[0])

    def test_poucos_exemplos(self):
        self.assertIsNone(MotorFormulas().descobrir([(1, 2), (2, 4)]))

    def test_racional_por_enumeracao(self):
        h = MotorFormulas().descobrir([(x, 60 / (x + 1)) for x in range(0, 30)])
        self.assertTrue(equivalentes(h.expressao, lambda x: 60 / (x + 1), [2.5, 40]))


class TestMRC(unittest.TestCase):
    def setUp(self):
        self.m = MotorReceitas()
        self.acoes = [Acao('observar', frozenset({'entrada'}), frozenset({'observado'}), custo=1),
                      Acao('mover', frozenset({'observado'}), frozenset({'saida'}), custo=2),
                      Acao('teleporte_caro', frozenset({'entrada'}), frozenset({'saida'}), custo=10)]

    def test_plano_custo_minimo(self):
        r = self.m.planejar({'entrada'}, {'saida'}, self.acoes)
        self.assertEqual((r.passos, r.custo_total, r.estado), (('observar', 'mover'), 3, 'simulada_nao_executada'))

    def test_meta_ja_satisfeita(self):
        self.assertEqual(self.m.planejar({'saida'}, {'saida'}, self.acoes).passos, ())

    def test_meta_inatingivel(self):
        self.assertIsNone(self.m.planejar({'sem_inicio'}, {'saida'}, self.acoes))

    def test_precondicao_ausente(self):
        self.assertIsNone(self.m.planejar({'entrada'}, {'saida'}, [self.acoes[1]]))

    def test_custo_negativo(self):
        with self.assertRaises(ValueError):
            self.m.planejar({'a'}, {'b'}, [Acao('x', frozenset({'a'}), frozenset({'b'}), custo=-1)])

    def test_limite_expansoes(self):
        self.assertIsNone(self.m.planejar({'entrada'}, {'saida'}, self.acoes, max_expansoes=0))

    def test_sintese_receita(self):
        ws = ['banana', 'cadeira', 'tomate', 'janela', 'caneta', 'pipoca', 'sapato', 'gaveta']
        h = self.m.sintetizar([(w, aplicar(('inverter', 'maiusculas'), w)) for w in ws])
        self.assertEqual(aplicar(h.passos, 'formiga'), 'AGIMROF')


class TestMCR31(unittest.TestCase):
    def test_periodo_com_passeio_aleatorio(self):
        rng = np.random.default_rng(5)
        t = np.arange(300)
        x = np.cumsum(rng.normal(0, .3, 300)) + 2 * np.sin(2 * np.pi * t / 12) + rng.normal(0, .5, 300)
        c = MM.periodo_v31(x)
        self.assertTrue(c and c[0]['period'] in (11, 12, 13))

    def test_ruido_nao_e_periodo(self):
        rng = np.random.default_rng(9)
        self.assertEqual(MM.periodo_v31(rng.normal(0, 1, 300)), [])
        self.assertEqual(MM.periodo_v31(np.cumsum(rng.normal(0, 1, 300))), [])


if __name__ == '__main__':
    unittest.main()
