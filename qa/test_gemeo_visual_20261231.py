import pathlib,importlib.util,json,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
s=importlib.util.spec_from_file_location("gemeo_visual",ROOT/"motores/gemeo-visual/0.1.0/motor.py");m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def im(fn,dims=(100,100),sha=None):
    d={"pixels_rgb":[[list(fn(r,c)) for c in range(8)] for r in range(8)],"dimensoes_origem":list(dims)}
    if sha:d["sha256_arquivo"]=sha
    return d
def comp(a,b,p=None):return m.executar({"imagem_a":a,"imagem_b":b},p)
def uniforme(c):return im(lambda r,k:c)
def grad(r,c):return (r*20+c*5,r*10+c*6,r*8+c*8)
class Test(unittest.TestCase):
    def test_contract(self):
        ex=json.loads((ROOT/"motores/gemeo-visual/0.1.0/motor.json").read_text())["exemplos"][0]
        a=m.executar(ex["entrada"])
        for k,v in ex["esperado"].items():self.assertEqual(v,a[k])
    def test_resized(self):
        r=comp(im(grad,(80,100)),im(grad,(160,200)))
        self.assertEqual(r["estado"],"miniatura_igual");self.assertTrue(r["candidato_visual"])
    def test_perturbation(self):
        a=im(grad);b=im(lambda r,c:tuple(x+3 for x in grad(r,c)));q=comp(a,b)
        self.assertEqual(q["estado"],"candidato_visual");self.assertFalse(q["miniatura_igual"])
    def test_uniform_distinct(self):
        r=comp(uniforme((0,0,0)),uniforme((255,255,255)))
        self.assertEqual(r["distancia_estrutural"],0);self.assertFalse(r["candidato_visual"])
    def test_same_hist_distinct(self):
        a=im(lambda r,c:(255,255,255) if c<4 else (0,0,0))
        b=im(lambda r,c:(255,255,255) if c>=4 else (0,0,0))
        q=comp(a,b);self.assertEqual(q["distancia_cdf"],0);self.assertFalse(q["candidato_visual"])
    def test_sha_conflict(self):
        a=im(grad,sha="a"*64);b=im(lambda r,c:(255,255,255),sha="a"*64)
        q=comp(a,b);self.assertEqual(q["estado"],"conflito_metadados");self.assertFalse(q["candidato_visual"])
    def test_sha_distinct_thumbnail_equal(self):
        a=im(grad,sha="a"*64);b=im(grad,sha="b"*64);q=comp(a,b)
        self.assertTrue(q["miniatura_igual"]);self.assertFalse(q["sha256_declarado_igual"])
    def test_aspect(self):
        q=comp(im(grad,(100,100)),im(grad,(200,100)))
        self.assertFalse(q["candidato_visual"]);self.assertTrue(q["miniatura_igual"])
    def test_quality(self):
        q=comp(im(grad,(100,100)),im(grad,(200,200)))
        self.assertEqual(q["qualidade_b"]["pixels_origem"],40000); self.assertGreater(q["qualidade_a"]["contraste_miniatura"],0)
    def test_bad_rgb(self):
        for value in (-1,256,True,1.0):
            self.assertIn("erro",comp(im(lambda r,c:(value,0,0)),im(grad)))
    def test_bad_dims(self):self.assertIn("erro",comp(im(grad,(0,10)),im(grad)))
    def test_bad_sha(self):self.assertIn("erro",comp(im(grad,sha="bad"),im(grad)))
    def test_bad_shape(self):self.assertIn("erro",comp({"pixels_rgb":[]},im(grad)))
    def test_bad_threshold(self):self.assertIn("erro",comp(im(grad),im(grad),{"mae_max":-1}))
    def test_strict_threshold(self):
        q=comp(im(grad),im(lambda r,c:tuple(x+3 for x in grad(r,c))),{"mae_max":0})
        self.assertFalse(q["candidato_visual"])
    def test_never_delete(self):
        for q in (comp(im(grad),im(grad)),comp(uniforme((0,0,0)),uniforme((255,255,255)))):
            self.assertTrue(q["exige_revisao_humana"]);self.assertFalse(q["autoriza_exclusao"])
    def test_symmetry(self):
        a,b=im(grad),im(lambda r,c:tuple(x+3 for x in grad(r,c)))
        for key in ("distancia_estrutural","mae_normalizado","distancia_cdf","estado"):
            self.assertEqual(comp(a,b)[key],comp(b,a)[key])
if __name__=="__main__":unittest.main()
