"""Own source fixtures only. Neither C/C++ code nor subprocesses are executed."""
import json,os,pathlib,tempfile,unittest,sys
from unittest.mock import Mock,patch
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from motriz import extrator as X, cpp_estatico as C
from motriz.servico import Fabrica

HEADER=r'''
#ifndef OWN_H
#define OWN_H
#include "mock.h"
#include <vector>
#include "../../private.h"
#include BAD_NAME
#define GHOST() int fake_macro(int x); \
  int fake_macro_cont(int x);
namespace lab::math {
int add(int a, int b);
int add(double a, double b);
static int private_function(int a);
struct Widget {
  int size() const;
  int count(int start = 0) const;
  static bool check(int v);
private:
  int secret(int x);
protected:
  int hidden(int x);
public:
  void set_value(int x);
};
class Outer {
  int private_member();
public:
  int exposed();
};
template<class T> T scale(T value, double factor);
}
extern "C" { int c_api(int v); }
int sample_value(24);
int ambiguous_value(UNKNOWN);
typedef int (*Callback)(int);
void accept_callback(int (*cb)(int));
void with_array(int a[3]);
int variadic(int x, ...);
int cannot_parse(int x) noexcept(false);
const char* text = "void fake_string(int x);";
auto raw = R"label(void fake_raw(int x); {[]})label";
// void fake_comment(int x);
/* int fake_block(int x); */
namespace { int anonymous_api(int x); }
#endif
'''
IMPL=r'''
namespace lab::math {
int add(int x,int y){ return x+y; }
int add(double x,double y){ return 0; }
int Widget::count(int start) const { return start; }
int Widget::size() const { return 1; }
int Outer::exposed(){ return 2; }
int regular(int k) { if(k){int hidden_statement=2;} return k; }
}
'''
C_SRC=r'''
#include <stdint.h>
double affine(double x, double gain, double bias) { return x*gain+bias; }
int clamp_value(int v, int lo, int hi);
'''
EXPECTED={'lab::math::add(int,int)','lab::math::add(double,double)','lab::math::Widget::size()const',
          'lab::math::Widget::count(int)const','lab::math::Widget::check(int)','lab::math::Widget::set_value(int)',
          'lab::math::Outer::exposed()','lab::math::scale(T,double)','c_api(int)',
          'lab::math::regular(int)','affine(double,double,double)','clamp_value(int,int,int)'}
class TestCpp(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=pathlib.Path(self.tmp.name)
  for name,txt in [('api.hpp',HEADER),('duplicate.hpp',HEADER),('api.cpp',IMPL),('meter.c',C_SRC),('tests/test_fake.cpp','int test_fake(int a);'),('third_party/third.hpp','int third_fake(int a);'),('benchmark/bench.cpp','int bench_fake(int a);'),('src/unit_test.cpp','int test_hidden(int a);'),('broken.hpp','namespace broken { int bad(int x);'),('motor_py.py','def calcular(x):\n    return x+1\n'),('core_js.js','function calcular(x) { return x+1; }')]:
   p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(txt)
 def tearDown(self):self.tmp.cleanup()
 def test_exact_signatures_fixture(self):
  v=X.varrer_programa(self.root);self.assertEqual({g['assinatura'] for g in v['analise_cpp']['grupos'].values()},EXPECTED)
  self.assertEqual(v['analise_cpp']['assinaturas'],len(EXPECTED))
 def test_no_activation_and_dedupe(self):
  v=X.varrer_programa(self.root);statics=[m for m in v['modulos'] if m.get('analise_estatica')]
  self.assertTrue(statics);self.assertTrue(all(not m['apto_extracao'] and not m['prova_executavel'] and m['licenca']=='nao_verificada' and not m['texto'] for m in statics))
  self.assertTrue(all(not m.get('analise_estatica') for m in X.candidatos(v,100)))
  rev=X.candidatos_estaticos(v,100);self.assertEqual(len(rev),3);self.assertEqual(len({m['hash_fonte_sha256'] for m in rev}),3)
  self.assertEqual(X.candidatos_estaticos(v,0),[])
  x=next(m for m in statics if m['simbolos'])
  with self.assertRaisesRegex(ValueError,'revisão obrigatória'):X.extrair('fixture',self.root,x,self.root/'no-write')
  self.assertFalse((self.root/'no-write').exists())
  self.assertFalse(X.elegivel_extracao(dict(arquivo="fake.cpp",lingua="Python")))
  f=Fabrica.__new__(Fabrica);f._varredura=lambda p:(str(self.root),v,[],{});f.b=Mock(side_effect=AssertionError('sem banco'))
  out=f.extrair('fixture',[x['arquivo']]);self.assertEqual(out,{'extraidos':[],'copias':[],'recusados_estaticos':[x['arquivo']]})
 def test_no_include_io(self):
  # A source may name missing/forbidden includes; parser never opens any of them.
  v=X.varrer_programa(self.root);m=next(m for m in v['modulos'] if m['arquivo']=='api.hpp')
  self.assertEqual({d['nome'] for d in m['dependencias_declaradas']},{'mock.h','vector'})
  self.assertTrue(all(not d['resolvido'] for d in m['dependencias_declaradas']))
  self.assertIn('include_nao_resolvido',m['avisos_analise'])
 def test_conditional_overload_visibility(self):
  info=C.analisar_arquivo(self.root/'api.hpp',self.root)
  rows=[z for z in info['simbolos'] if z['nome']=='add']
  self.assertEqual(len(rows),2);self.assertTrue(all(z['condicional'] for z in rows))
  self.assertTrue(all(z['linha_fim']>=z['linha_inicio'] and not z['executavel'] for z in rows))
  self.assertEqual(len({z['assinatura_sha256'] for z in rows}),2)
  self.assertTrue(any(z['template'] for z in info['simbolos']))
 def test_broken_exclusion_limits(self):
  v=X.varrer_programa(self.root);self.assertTrue(any(m['estado_analise']=='incompleta' for m in v['modulos'] if m.get('analise_estatica')))
  self.assertTrue(all('vendor' not in m['arquivo'] and 'third_party' not in m['arquivo'] and 'unit_test' not in m['arquivo'] for m in v['modulos']))
  p=self.root/'too_big.cpp';p.write_bytes(b' '* (C.MAX_BYTES+1))
  with self.assertRaises(C.LimiteAnalise): C.analisar_arquivo(p,self.root)
  with self.assertRaises(C.LimiteAnalise): C.analisar_texto('int x(/* never closed')
 def test_link_rejected(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'outside.cpp';p.write_text('int forbidden(int x);')
   link=self.root/'link.cpp'
   try:link.symlink_to(p)
   except OSError:self.skipTest('symlink unavailable')
   with self.assertRaises(C.LimiteAnalise):C.analisar_arquivo(link,self.root)
   v=X.varrer_programa(self.root);self.assertNotIn('link.cpp',[m['arquivo'] for m in v['modulos']])
 def test_old_py_js_fields(self):
  after=X.varrer_programa(self.root)
  legacy={m['arquivo']:m for m in after['modulos'] if m['lingua'] in ('Python','JavaScript')}
  self.assertEqual(set(legacy),{'motor_py.py','core_js.js'})
  for name,lang,read in [('motor_py.py','Python',X._py),('core_js.js','JavaScript',X._js)]:
   info=read(self.root/name);info.update(arquivo=name,lingua=lang);info['nota']=X.nota_modulo(name,info)
   self.assertEqual(info,legacy[name])
  self.assertEqual(after['total_extracao_legada'],2)
 def test_service_review_projection_no_database(self):
  f=Fabrica.__new__(Fabrica);f.cfg={'limite_s':30,'max_arquivos':100};f.raiz=str(self.root/'not-a-product');f._caminho=lambda p:str(self.root);f.b=Mock()
  r=f.varrer_sync('fixture')
  self.assertGreater(r['analise_cpp']['assinaturas'],0);self.assertFalse(r['analise_cpp']['prova_executavel'])
  self.assertTrue(all(z['estado']=='revisao_estatica' and not z['prova_executavel'] for z in r['candidatos_estaticos']))
  self.assertTrue(all(z['lingua'] in ('Python','JavaScript') for z in r['candidatos']))
 def test_no_compiler_process(self):
  with patch('subprocess.Popen',side_effect=AssertionError('proibido executar')):
   X.varrer_programa(self.root)
 def test_no_attribution_without_license(self):
  info=C.analisar_arquivo(self.root/'api.hpp',self.root);self.assertEqual(info['licenca'],'nao_verificada')
  self.assertEqual(info['proveniencia']['sha256'],info['hash_fonte_sha256'])
if __name__=='__main__':unittest.main()
