"""Catalog import, rollback and visible real-status regressions."""
import pathlib,sys,tempfile,json,unittest
R=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(R))
from motriz.servico import Fabrica
from motriz.banco import Banco
class CatalogTests(unittest.TestCase):
 def test_catalog_atomic_and_summary(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d);f=Fabrica.__new__(Fabrica);f.raiz=str(R);f.b=Banco(str(p/'motriz.db'));f.trabalhos={}
   self.assertTrue(f.importar_base(str(R/'dados/base_aprendida.json')))
   data=json.loads((R/'dados/base_aprendida.json').read_bytes())
   for t,rows in data.items():
    self.assertEqual(len(f.b.q('SELECT * FROM '+t)),len(rows))
   actual=f.resumo_catalogo()
   self.assertEqual(actual['motores'],370);self.assertEqual(actual['extraidos'],320)
   self.assertEqual(actual['rodando'],0);self.assertGreater(actual['executaveis'],0)
   f.trabalhos={'teste':{'estado':'rodando','tipo':'teste','slug':'comparador-audio'}}
   self.assertEqual(f.resumo_catalogo()['rodando'],1)
   before=f.b.q('SELECT * FROM nos ORDER BY id')
   q=p/'bad.json';q.write_text(json.dumps({'nos':[{'id':999999,'tipo':'conceito','nome':'transient-test','dados':'{}','peso':1,'criado':0}],'motores':[{'bad_column':'x'}]}),encoding='utf8')
   with self.assertRaises(ValueError):f.importar_base(str(q))
   self.assertEqual(before,f.b.q('SELECT * FROM nos ORDER BY id'))
   self.assertEqual(f.b.q('PRAGMA integrity_check')[0]['integrity_check'],'ok')
   f.b.con.close()
if __name__=='__main__':unittest.main()
