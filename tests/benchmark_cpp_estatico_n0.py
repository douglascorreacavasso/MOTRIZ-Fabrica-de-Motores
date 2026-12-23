"""A/B actual pinned original extractor vs new one. Own fixture ground truth.
Optional upstream samples: exact 7 public Git blobs, read-only static analysis only.
"""
import sys,pathlib,json,hashlib,importlib.util,tempfile,argparse,warnings
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from motriz import extrator as B
from test_cpp_estatico_n0 import TestCpp,EXPECTED
BASE_BLOB='b455c5d06f2140e5abb7521ff7a6a9e3a37233ed'
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\x00'+b).hexdigest()
def original(path):
    data=path.read_bytes()
    if blob(data)!=BASE_BLOB:raise ValueError('baseline fora do pin MOTRIZ')
    # This is the audited owner extractor, not candidate/third-party code.
    spec=importlib.util.spec_from_file_location('motriz.extrator_baseline',path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def sigs(v):return {g['assinatura'] for g in v.get('analise_cpp',{}).get('grupos',{}).values()}
def names(v):return {s['qualificado'] for m in v['modulos'] for s in m.get('simbolos',[])}
NEGATIVE={'fake_macro','fake_macro_cont','fake_string','fake_raw','fake_comment','fake_block','private_function','secret','hidden',
          'private_member','sample_value','ambiguous_value','Callback','accept_callback','with_array','variadic','cannot_parse','anonymous_api','third_fake','test_fake','bench_fake','test_hidden','bad'}
def metric(v):
    s=sigs(v);ns=names(v);tp=len(s&EXPECTED);fp=len(s-EXPECTED);fn=len(EXPECTED-s)
    return dict(tp=tp,fp=fp,fn=fn,recall=tp/max(1,tp+fn),precision=tp/(tp+fp) if tp+fp else None,
                negative_named_hits=sum(any(n==k or n.endswith('::'+k) for k in NEGATIVE) for n in ns),
                negative_named_total=len(NEGATIVE),static_eligible_activation=sum(B.elegivel_extracao(m) for m in v['modulos'] if m.get('analise_estatica')))
SAMPLES={
 'ozz-animation/include/ozz/animation/runtime/sampling_job.h':'594a9c64842856a745c8f8117d66399985f9cdb9',
 'ozz-animation/include/ozz/animation/runtime/blending_job.h':'7146400f7a3aa4373ae3634583448d41ef2d482b',
 'ozz-animation/include/ozz/animation/runtime/local_to_model_job.h':'58fa7de7c3ddfc77123ed833f323babc92b34614',
 'ozz-animation/src/animation/runtime/sampling_job.cc':'aa14d8dde9a728da1267e4d899886a9fa27d98b7',
 'recastnavigation/Recast/Include/Recast.h':'30e710e50c5458e115b3aafe70e69438c3c0ecf1',
 'recastnavigation/Detour/Include/DetourNavMeshQuery.h':'dd8150c29d907275f2621b1949bd40154e5890da',
 'recastnavigation/Detour/Source/DetourNavMeshQuery.cpp':'7edbe3b1dc849c40c4478e51cb3695405247c5d8'}
TARGETS={
 'ozz-animation':{f'ozz::animation::{cls}::{fn}' for cls in ('SamplingJob','BlendingJob','LocalToModelJob') for fn in ('Run','Validate')},
 'recastnavigation':{'dtNavMeshQuery::findPath','dtNavMeshQuery::findStraightPath','dtNavMeshQuery::findNearestPoly','rcBuildContours','rcBuildPolyMesh','rcRasterizeTriangles'}}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--baseline',type=pathlib.Path,required=True);p.add_argument('--upstream',type=pathlib.Path);args=p.parse_args()
    A=original(args.baseline);f=TestCpp();f.setUp()
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('ignore',ResourceWarning) # known old unclosed-file warning, now fixed in B
            a,b=A.varrer_programa(f.root),B.varrer_programa(f.root)
        legacy=lambda v:{m['arquivo']:m for m in v['modulos'] if m['lingua'] in ('Python','JavaScript')}
        print(json.dumps({'fixture_autoral':{'A':metric(a),'B':metric(b),'legado_python_js_identico':legacy(a)==legacy(b),'legado_modulos':len(legacy(a))}},ensure_ascii=False))
    finally:f.tearDown()
    if args.upstream:
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp)
            for path,h in SAMPLES.items():
                src=args.upstream/path
                if src.is_symlink() or not src.is_file() or not src.resolve().is_relative_to(args.upstream.resolve()):raise ValueError('entrada inesperada')
                b=src.read_bytes()
                if blob(b)!=h:raise ValueError('hash de amostra não confere')
                dst=root/path;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(b)
            for name,expected in TARGETS.items():
                a=A.varrer_programa(root/name); b=B.varrer_programa(root/name)
                print(json.dumps({'upstream':name,'amostras':sum(k.startswith(name+'/') for k in SAMPLES),'baseline_modulos':a['total'],
                    'novo_modulos':b['total'],'assinaturas_estaticas':len(sigs(b)),
                    'alvos_manuais':len(expected),'alvos_baseline':len(names(a)&expected),'alvos_novo':len(names(b)&expected),
                    'prova_executavel':False,'codigo_terceiro_executado':False},ensure_ascii=False))
