import pathlib,importlib.util,json,random,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
sp=importlib.util.spec_from_file_location("angular",ROOT/"motores/espelho-angular/0.1.0/motor.py")
m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
def px(seed=28):
    g=random.Random(seed);return [[[g.randrange(256) for _ in range(3)] for c in range(8)] for r in range(8)]
def im(p,d=(80,120)):return {"pixels_rgb":p,"dimensoes_origem":list(d)}
def q(a,b,pa=None):return m.executar({"imagem_a":a,"imagem_b":b},pa)
def transform(a,deg):
    f={90:lambda r,c:(7-c,r),180:lambda r,c:(7-r,7-c),270:lambda r,c:(c,7-r)}[deg]
    return [[a[f(r,c)[0]][f(r,c)[1]] for c in range(8)] for r in range(8)]
def crop4(a,x,y):
    return [[a[y+i//2][x+j//2] for j in range(8)] for i in range(8)]
class Test(unittest.TestCase):
    def test_contract(self):
        ex=json.loads((ROOT/"motores/espelho-angular/0.1.0/motor.json").read_text())["exemplos"][0];r=m.executar(ex["entrada"])
        for k,v in ex["esperado"].items():self.assertEqual(r[k],v)
    def test_rotacoes(self):
        a=px()
        for deg in (90,180,270):
            r=q(im(a),im(transform(a,deg),(120,80) if deg in (90,270) else (80,120)))
            self.assertEqual(r["estado"],"candidato_rotacao");self.assertEqual(r["destaque"],"rotacao_"+str(deg))
    def test_identity(self):
        r=q(im(px()),im(px()));self.assertEqual(r["estado"],"candidato_sem_rotacao")
    def test_mirror(self):
        a=px();b=[[row[7-c] for c in range(8)] for row in a]
        r=q(im(a),im(b));self.assertEqual(r["estado"],"candidato_espelhamento");self.assertEqual(r["destaque"],"espelho_horizontal_rotacao_0")
    def test_mirror_rotated(self):
        a=px();b=transform([[row[7-c] for c in range(8)] for row in a],90)
        r=q(im(a),im(b,(120,80)));self.assertEqual(r["estado"],"candidato_espelhamento");self.assertEqual(r["destaque"],"espelho_horizontal_rotacao_90")
    def test_crop(self):
        a=px();b=crop4(a,2,1);r=q(im(a),im(b))
        self.assertEqual(r["estado"],"candidato_recorte");self.assertEqual(r["destaque"]["janela_grade"],[2,1,4,4])
    def test_crop_reverse(self):
        a=px();b=crop4(a,2,1);r=q(im(b),im(a))
        self.assertEqual(r["estado"],"candidato_recorte");self.assertEqual(r["destaque"]["sentido"],"B_para_A")
    def test_ambiguity(self):
        p=[[[80,50,120] for c in range(8)] for r in range(8)]
        self.assertEqual(q(im(p,(80,80)),im(p,(80,80)))["estado"],"orientacao_ambigua")
    def test_random_unrelated(self):
        self.assertEqual(q(im(px()),im(px(32)))["estado"],"sem_hipotese_compativel")
    def test_aspect_mismatch(self):
        a=px();r=q(im(a),im(transform(a,90),(80,120)))
        self.assertNotEqual(r["estado"],"candidato_rotacao")
    def test_small_noise(self):
        a=px();b=transform(a,180);b=[[[min(255,v+2) for v in c] for c in row] for row in b]
        self.assertEqual(q(im(a),im(b))["estado"],"candidato_rotacao")
    def test_threshold_strict(self):
        a=px();b=transform(a,180);b=[[[min(255,v+2) for v in c] for c in row] for row in b]
        self.assertNotEqual(q(im(a),im(b),{"distancia_max":0})["estado"],"candidato_rotacao")
    def test_invalid_parameter(self):self.assertIn("erro",q(im(px()),im(px()),{"distancia_max":True}))
    def test_invalid_pixel(self):
        a=px();a[0][0]=[False,2,3];self.assertIn("erro",q(im(a),im(px())))
    def test_invalid_dimensions(self):self.assertIn("erro",q(im(px(),(0,80)),im(px())))
    def test_never_authorize(self):
        for r in (q(im(px()),im(px())),q(im(px()),im(px(32)))):
            self.assertFalse(r["autoriza_exclusao"]);self.assertFalse(r["equivalencia_integral_comprovada"])
if __name__=="__main__":unittest.main()
