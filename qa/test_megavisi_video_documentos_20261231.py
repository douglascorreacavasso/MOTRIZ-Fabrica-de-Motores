import pathlib,importlib.util,json,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
V="trilha-de-quadros";D="eco-documental"
def run(id,e,p=None):
    s=importlib.util.spec_from_file_location(id,ROOT/"motores"/id/"0.1.0"/"motor.py");m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m.executar(e,p)
def vid(ids,dur=10,ts=None):
    return dict(duracao_s=dur,amostras=[dict(tempo_s=(ts[i] if ts else i*dur/(len(ids)-1)),sha256_miniatura=x*64) for i,x in enumerate(ids)])
def video(a,b,p=None):return run(V,dict(video_a=a,video_b=b),p)
TXT="Este documento descreve passos de exemplo para revisar dados de uma oficina didática."
def doc(t=TXT,completa=True,sec="Manual"):return dict(extracao_completa=completa,secoes=[dict(titulo=sec,texto=t)])
def docs(a,b):return run(D,dict(doc_a=a,doc_b=b))
class T(unittest.TestCase):
    def test_contract_examples(self):
        for id in (V,D):
            ex=json.loads((ROOT/"motores"/id/"0.1.0"/"motor.json").read_text())["exemplos"][0]
            q=run(id,ex["entrada"])
            for k,v in ex["esperado"].items():self.assertEqual(q[k],v)
    def test_video_ordem(self):
        q=video(vid("abc"),vid("cba"))
        self.assertEqual(q["amostras_compartilhadas"],3);self.assertEqual(q["casamentos_ordenados"],1)
        self.assertIn("assinaturas_compartilhadas_fora_da_ordem",q["avisos"])
    def test_video_parcial(self):self.assertEqual(video(vid("abcd"),vid("abce"))["estado"],"correspondencia_parcial")
    def test_video_lacuna(self):self.assertIn("lacunas_temporais",video(vid("abc",60),vid("abc",60))["avisos"])
    def test_video_duracao(self):self.assertIn("duracoes_diferentes",video(vid("abc"),vid("abc",20))["avisos"])
    def test_video_repeticao(self):self.assertEqual(video(vid("aaa"),vid("aaa"))["estado"],"evidencia_insuficiente")
    def test_video_disjunto(self):self.assertEqual(video(vid("abc"),vid("def"))["estado"],"sem_correspondencia_amostral")
    def test_video_timestamp(self):self.assertIn("erro",video(vid("abc",ts=[0,5,5]),vid("abc")))
    def test_video_hash(self):self.assertIn("erro",video(vid("xyz"),vid("abc")))
    def test_video_invalid_gap(self):self.assertIn("erro",video(vid("abc"),vid("abc"),{"lacuna_max_s":0}))
    def test_video_delecao(self):self.assertFalse(video(vid("abc"),vid("abc"))["autoriza_exclusao"])
    def test_doc_case_spacing(self):
        q=docs(doc(),doc(TXT.upper().replace(" ","  ")))
        self.assertEqual(q["estado"],"conteudo_normalizado_declarado_igual")
    def test_doc_unicode(self):
        q=docs(doc(TXT),doc(TXT.replace("didática","dida\u0301tica")))
        self.assertEqual(q["estado"],"conteudo_normalizado_declarado_igual")
    def test_doc_parcial(self):
        q=docs(doc(TXT),doc(TXT,False));self.assertEqual(q["estado"],"trecho_normalizado_declarado_igual")
    def test_doc_contencao(self):self.assertEqual(docs(doc(),doc(TXT+" Outra seção extensa com muitos termos novos, totalmente diferentes dos anteriores."))["estado"],"candidato_conteudo_parcial")
    def test_doc_short(self):self.assertEqual(docs(doc("um"),doc("um"))["estado"],"evidencia_insuficiente")
    def test_doc_empty(self):self.assertEqual(docs(doc(""),doc(""))["estado"],"evidencia_insuficiente")
    def test_doc_structure(self):
        q=docs(doc(),doc(TXT,sec="Outro"));self.assertFalse(q["titulos_ordenados_iguais"]);self.assertNotEqual(q["sha256_normalizado_a"],q["sha256_normalizado_b"])
    def test_doc_negation(self):
        q=docs(doc(),doc(TXT.replace("descreve","não descreve")));self.assertNotEqual(q["sha256_normalizado_a"],q["sha256_normalizado_b"])
    def test_doc_invalid(self):self.assertIn("erro",docs(doc(),{"secoes":[]}))
    def test_doc_nunca_integral(self):
        q=docs(doc(),doc());self.assertFalse(q["autoriza_exclusao"]);self.assertFalse(q["equivalencia_integral_comprovada"])
    def test_wrapper(self):
        for id in (V,D):self.assertIn("erro",run(id,None))
if __name__=="__main__":unittest.main()
