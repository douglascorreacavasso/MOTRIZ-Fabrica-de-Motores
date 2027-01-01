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
   self.assertEqual(actual['motores'],479);self.assertEqual(actual['extraidos'],320)
   pillars=json.loads((R/'dados/player_pilares.json').read_bytes())
   self.assertEqual(len(set(r['slug'] for r in pillars)),30)
   for name in ['textura','complexidade','historia']:
    self.assertEqual(sum(r['pilar']==name for r in pillars),10)
   for row in pillars:
    slug=row['slug']
    self.assertEqual(f.b.q('SELECT versao_ativa FROM motores WHERE slug=?',(slug,)),[{'versao_ativa':'1.0.0'}])
    self.assertEqual(f.b.q('SELECT aprovado FROM provas WHERE slug=?',(slug,)),[{'aprovado':1}])
    self.assertTrue((pathlib.Path(f.versao_pasta(slug)[1])/'motor.py').exists())
   ondas=json.loads((R/'dados/player_ondas.json').read_bytes())
   self.assertEqual(len(ondas),6)
   self.assertEqual(sum(d['tipo']=='supermotor' for d in ondas),2)
   from motriz import provas
   vigia=json.loads((R/'dados/player_vigia.json').read_bytes())
   self.assertEqual(len(vigia),6)
   self.assertEqual(sum(d['tipo']=='supermotor' for d in vigia),2)
   cronicas=json.loads((R/'dados/player_cronicas.json').read_bytes())
   self.assertEqual(len(cronicas),6)
   self.assertEqual(sum(d['tipo']=='supermotor' for d in cronicas),2)
   resgate=json.loads((R/'dados/player_resgate.json').read_bytes())
   self.assertEqual(len(resgate),6)
   self.assertEqual(sum(d['tipo']=='supermotor' for d in resgate),2)
   estandarte=json.loads((R/'dados/player_estandarte.json').read_bytes())
   self.assertEqual(len(estandarte),6)
   self.assertEqual(sum(d['tipo']=='supermotor' for d in estandarte),2)
   ferro=json.loads((R/'dados/player_ferro.json').read_bytes())
   self.assertEqual(len(ferro),6)
   self.assertEqual(sum(d['tipo']=='supermotor' for d in ferro),2)
   cais=json.loads((R/'dados/player_cais.json').read_bytes())
   self.assertEqual(len(cais),6)
   self.assertEqual(sum(d['tipo']=='supermotor' for d in cais),2)
   palco=json.loads((R/'dados/player_palco.json').read_bytes())
   self.assertEqual(len(palco),6)
   self.assertEqual(sum(d['tipo']=='supermotor' for d in palco),2)
   asa=json.loads((R/'dados/player_asa.json').read_bytes())
   self.assertEqual(len(asa),3)
   self.assertEqual(sum(d['tipo']=='supermotor' for d in asa),1)
   ilha=json.loads((R/'dados/player_ilha.json').read_bytes())
   self.assertEqual(len(ilha),3)
   self.assertEqual(sum(d['tipo']=='supermotor' for d in ilha),1)
   mare=json.loads((R/'dados/player_mare.json').read_bytes())
   self.assertEqual(len(mare),6)
   self.assertEqual(sum(d['tipo']=='supermotor' for d in mare),2)
   ramal=json.loads((R/'dados/player_ramal.json').read_bytes())
   self.assertEqual(len(ramal),6)
   self.assertEqual(sum(d['tipo']=='supermotor' for d in ramal),2)
   margens=json.loads((R/'dados/player_margens.json').read_bytes())
   self.assertEqual(len(margens),6)
   self.assertEqual(sum(d['tipo']=='supermotor' for d in margens),2)
   sal=json.loads((R/'dados/player_sal.json').read_bytes())
   self.assertEqual(len(sal),6)
   self.assertEqual(sum(d['tipo']=='supermotor' for d in sal),2)
   for d in ondas+vigia+cronicas+resgate+estandarte+ferro+cais+palco+asa+ilha+mare+ramal+margens+sal:
    slug=d['slug']
    version,folder=f.versao_pasta(slug)
    self.assertEqual(version,'1.0.0')
    self.assertTrue(provas.rodar_provas(folder)['aprovado'],slug)
    self.assertEqual(f.b.q('SELECT versao_ativa FROM motores WHERE slug=?',(slug,)),[{'versao_ativa':version}])
   version,folder=f.versao_pasta("brasa")
   self.assertEqual(version,"0.1.0")
   self.assertEqual(f.b.q("SELECT estado FROM versoes WHERE slug='brasa'"),[{"estado":"ativa"}])
   self.assertEqual(f.b.q("SELECT versao_ativa FROM motores WHERE slug='brasa'"),[{"versao_ativa":"0.1.0"}])
   from motriz import provas
   self.assertTrue(provas.rodar_provas(folder)["aprovado"])
   links=f.b.q("SELECT b.nome,b.dados FROM nos a JOIN arestas e ON e.origem=a.id JOIN nos b ON b.id=e.destino WHERE a.tipo='motor' AND a.nome='BRASA' AND e.tipo='evidencia'")
   self.assertEqual({x['nome'] for x in links},{'PLAYER R7 · motriz_brasa','PLAYER R7 · regras_corpo_fogo'})
   for link in links:
    doc=pathlib.Path(folder)/(link['nome'].split(' · ')[1]+'.json')
    self.assertEqual(json.loads(link['dados']),json.loads(doc.read_bytes()))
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
