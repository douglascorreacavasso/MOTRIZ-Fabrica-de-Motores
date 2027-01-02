"""Source provenance inventory and isolated candidate-only registration for MOTRIZ.
No upstream source is copied or executed; no installed catalog is opened.
"""
from pathlib import Path
import argparse, fnmatch, hashlib, json, subprocess, tempfile, sys, re
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from motriz.servico import Fabrica
from motriz import contrato as C, provas as P
PIN={
 "orca":{"repo":"https://github.com/OrcaSlicer/OrcaSlicer","tag":"v2.5.5","commit":"3c88cf761ea11187b6b7fb48b2e0dd85ddf8a49a","license_path":"LICENSE.txt"},
 "prusa_embedded":{"repo":"https://github.com/prusa3d/PrusaSlicer","tag":"version_2.9.5","commit":"9a583bd438b195856f3bcf7ea99b69ba4003a961","license_path":"LICENSE"},
 "prusa":{"repo":"https://github.com/prusa3d/PrusaSlicer","tag":"version_2.9.8","commit":"9d6d12461f0ac466fa3f923a266a6ba818ef464a","license_path":"LICENSE"},
}
# Families are deduplicated by purpose. Variants remain origins, not separate motors.
FAMILIES=[
 ("malha-triangulada","Malha triangulada","geometria","TriangleMesh.*","Triângulos; topologia e operações da malha"),
 ("reparo-malha","Reparo de malha","geometria","MeshRepair.*|admesh/*","Malha defeituosa para diagnóstico e reparo"),
 ("normais-malha","Normais de malha","geometria","MeshNormals.*","Normais por vértice/face"),
 ("booleanas-malha","Booleanas de malha","geometria","MeshBoolean.*|CSGMesh/PerformCSGMeshBooleans.*","União, diferença, interseção"),
 ("componentes-malha","Componentes conexos","geometria","MeshSplitImpl.*","Partes conectadas de uma malha"),
 ("secao-malha","Interseção de plano e malha","geometria","TriangleMeshSlicer.*|CSGMesh/SliceCSGMesh.*","Contornos de uma secção"),
 ("poligonos-clipping","Polígonos e clipping","geometria","ClipperUtils.*|ExPolygon.*","Operações de polígonos 2D"),
 ("fecho-convexo","Fecho convexo","geometria","Geometry/ConvexHull.*","Casco convexo de pontos"),
 ("eixo-medial","Eixo medial","geometria","Geometry/MedialAxis.*","Esqueleto de regiões"),
 ("voronoi-offset","Voronoi e offset","geometria","Geometry/VoronoiOffset.*|Geometry/Voronoi.*","Diagrama e afastamentos"),
 ("indice-espacial","Índice espacial","geometria","AABBTreeIndirect.*|AABBTreeLines.*|KDTreeIndirect.*","Consultas espaciais e vizinhança"),
 ("corte-geometrico","Corte geométrico","geometria","CutUtils.*|CutSurface.*","Operações de corte em malha"),
 ("importacao-stl","Importação STL","interoperabilidade","Format/STL.*","Leitura e escrita STL"),
 ("importacao-3mf","Importação 3MF","interoperabilidade","Format/3mf.*|Format/bbs_3mf.*","Projeto e malha 3MF"),
 ("importacao-obj","Importação OBJ","interoperabilidade","Format/OBJ.*|Format/objparser.*","Geometria Wavefront"),
 ("importacao-step","Importação STEP","interoperabilidade","Format/STEP.*","Conversão de CAD; dependências OCCT a confirmar"),
 ("suportes-convencionais","Suportes convencionais","fatiamento","Support/SupportMaterial.*|Support/SupportParameters.*","Geometria e parâmetros de suportes"),
 ("suportes-organicos","Suportes orgânicos","fatiamento","Support/TreeSupport.*|Support/OrganicSupport.*|Support/TreeSupport3D.*","Estruturas ramificadas, variantes em ambos"),
 ("perimetros-variaveis","Perímetros Arachne","fatiamento","Arachne/WallToolPaths.*|Arachne/BeadingStrategy/*.hpp","Largura de linha variável"),
 ("perimetros-classicos","Perímetros clássicos","fatiamento","PerimeterGenerator.*","Contornos de deposição"),
 ("preenchimento-reticular","Preenchimento reticular","fatiamento","Fill/FillRectilinear.*|Fill/FillLine.*","Padrões de preenchimento em linhas"),
 ("preenchimento-colmeia","Preenchimento colmeia","fatiamento","Fill/FillHoneycomb.*|Fill/Fill3DHoneycomb.*","Células hexagonais e 3D"),
 ("preenchimento-giroidal","Preenchimento giroidal","fatiamento","Fill/FillGyroid.*","Padrão gyroid"),
 ("preenchimento-adaptativo","Preenchimento adaptativo","fatiamento","Fill/FillAdaptive.*|Fill/AdaptiveInfillField.*","Densidade espacial variável"),
 ("preenchimento-lightning","Preenchimento Lightning","fatiamento","Fill/FillLightning.*|Fill/Lightning/Generator.*","Estruturas internas ramificadas"),
 ("preenchimento-tpms","Preenchimento TPMS adicional","fatiamento","Fill/FillTpmsD.*|Fill/FillTpmsFK.*","Variantes TPMS especiais; distinta da gyroid"),
 ("camadas-adaptativas","Camadas adaptativas","fatiamento","SlicingAdaptive.*","Determinação de alturas variáveis"),
 ("detectar-pontes","Detecção de pontes","fatiamento","BridgeDetector.*","Análise regional de vãos"),
 ("analise-fluxo","Análise de fluxo","fatiamento","Flow.*","Relações entre largura, altura e fluxo"),
 ("arranjo-mesa","Arranjo de mesa","geometria","Arrange.*|ArrangeHelper.*|ModelArrange.*","Posicionamento de peças e colisões"),
 ("rota-sem-cruzamento","Rotas sem cruzamento","planejamento","GCode/AvoidCrossingPerimeters.*|GCode/Travels.*","Trajetórias sem cruzar perímetros"),
 ("costura","Costura de perímetros","planejamento","GCode/SeamPlacer.*|GCode/PreciseSeam.*|GCode/SeamScarf.*","Seleção e suavização de costura"),
 ("arcos","Arcos geométricos","geometria","Geometry/ArcWelder.*|ArcFitter.*","Ajuste geométrico de arcos"),
 ("resfriamento","Modelo de resfriamento","fatiamento","GCode/CoolingBuffer.*","Análise e planejamento de resfriamento"),
 ("estabilizar-fluxo","Estabilização de fluxo","fatiamento","GCode/PressureEqualizer.*|GCode/AdaptivePAProcessor.*","Pressão e transição de fluxo"),
 ("troca-materiais","Planejamento de troca de materiais","planejamento","GCode/ToolOrdering.*|GCode/WipeTower.*","Ordem de ferramentas e torre auxiliar"),
 ("leitura-trajetoria","Leitura de trajetória","interoperabilidade","GCodeReader.*|GCode/GCodeProcessor.*","Parser e representação de trajetória"),
 ("estimativa-impressao","Estimativa de impressão","analise","GCode/GCodeStatistics.*|GCode/GCodeProcessor.*","Tempo, material e estatísticas; não garante duração real"),
 ("miniaturas","Miniaturas de projeto","visual","GCode/ThumbnailData.*|GCode/Thumbnails.*","Representações e miniaturas para visualização"),
 ("perfis-fatiador","Perfis e validação","interoperabilidade","PrintConfig.*|Preset.*|PresetBundle.*","Esquema e herança de configurações"),
 ("alto-relevo","Alto-relevo geométrico","geometria","Emboss.*|EmbossShape.*","Texto e relevo em superfície"),
 ("resina-oco","Cavidades em resina","geometria","SLA/Hollowing.*","Malha oca e cavidades (SLA)"),
 ("resina-suportes","Suportes em resina","fatiamento","SLA/SupportTree.*|SLA/SupportPointGenerator.*","Pontos e árvores SLA"),
 ("resina-raster","Rasterização em resina","visual","SLA/AGGRaster.*|SLA/RasterToPolygons.*|SLA/RasterBase.*","Camadas raster e conversões"),

 ("triangulacao-planar","Triangulação planar","geometria","Triangulation.*","Decomposição em triângulos"),
 ("simplificacao-malha","Simplificação de malha","geometria","QuadricEdgeCollapse.*|ShortEdgeCollapse.*","Redução de polígonos"),
 ("amostragem-malha","Amostragem de malha","geometria","TriangleSetSampling.*","Amostras na superfície"),
 ("caixa-minima","Caixa orientada mínima","geometria","MinAreaBoundingBox.*","Limites orientados de geometria"),
 ("fecho-concavo","Fecho côncavo","geometria","SLA/ConcaveHull.*","Envoltória côncava de pontos"),
 ("segmentacao-materiais","Segmentação de materiais","visual","MultiMaterialSegmentation.*","Regiões por material"),
 ("textura-relevo","Textura em relevo","visual","TextureDisplacement.*|TextureBake/TextureBakePipeline.*","Deslocamento geométrico de textura"),
 ("textura-cor","Textura para cores","visual","TextureToColor/TextureToColor.*|TextureToColor/ColorUtils.*","Conversão de textura em regiões de cor"),
 ("pintura-superficie","Pintura de superfície","visual","TexturePainting.*|TriangleSelector.*","Seleção de faces e aplicação de regiões"),
 ("decomposicao-cor","Decomposição de cor","visual","ColorDecomposeRecipe.*","Combinação de cores em receita; comparar com motor cromático existente"),
 ("preenchimento-concentrico","Preenchimento concêntrico","fatiamento","Fill/FillConcentric.*|Fill/FillConcentricInternal.*","Padrões de anéis concêntricos"),
 ("preenchimento-cruzado","Preenchimento cruzado","fatiamento","Fill/FillCrossHatch.*","Estratégia cruzada distinta"),
 ("preenchimento-espiral","Preenchimento espiral","fatiamento","Fill/FillSpiralInset.*","Padrão espiral interno"),
 ("detector-conflitos","Detecção de conflitos de percurso","analise","GCode/ConflictChecker.*","Diagnóstico de conflitos entre trajetórias"),
 ("extensoes-trajetoria","Extensões de trajetória","analise","GCode/PrintExtents.*","Limites espaciais de trajetórias"),
 ("expansao-regioes","Expansão de regiões","geometria","Algorithm/RegionExpansion.*","Crescimento de regiões poligonais"),
 ("orientacao-resina","Orientação geométrica SLA","geometria","SLA/Rotfinder.*","Análise de orientações de malha"),
 ("base-resina","Base geométrica SLA","geometria","SLA/Pad.*","Geração da base auxiliar"),
 ("importacao-amf","Importação AMF","interoperabilidade","Format/AMF.*","Importação de formato AMF"),
 ("importacao-svg","Importação SVG geométrico","interoperabilidade","Format/SVG.*|Format/svg.*","Conversão de curvas SVG"),
]
def git(path,*args):
 return subprocess.check_output(["git","-C",str(path),*args])
def inventory(paths):
 origins={}
 for key,folder in paths.items():
  pin=PIN[key]
  assert git(folder,"rev-parse","HEAD").decode().strip()==pin["commit"], key
  raw=git(folder,"ls-tree","-r","HEAD","src/libslic3r")
  tree={}
  for line in raw.decode().splitlines():
   fields,name=line.split("\t",1); mode,typ,digest=fields.split()
   if typ=="blob": tree[name.removeprefix("src/libslic3r/")]=digest
  lic=git(folder,"show","HEAD:"+pin["license_path"])
  assert b"GNU AFFERO GENERAL PUBLIC LICENSE" in lic[:200], key
  origins[key]=dict(pin,licenca_raiz="AGPL-3.0",licenca_sha256=hashlib.sha256(lic).hexdigest(),arquivos_indexados=len(tree),tree=tree)
 out=[]
 for slug,name,cat,patterns,goal in FAMILIES:
  sources=[]
  for key,o in origins.items():
   matching=[dict(path="src/libslic3r/"+n,git_blob=h) for n,h in sorted(o["tree"].items()) if any(fnmatch.fnmatchcase(n,p) for p in patterns.split("|")) and n.endswith((".cpp",".hpp",".h",".c"))]
   if matching: sources.append(dict(upstream=key,commit=o["commit"],arquivos=matching))
  if sources: out.append(dict(slug="slicer-"+slug,nome=name,categoria=cat,descricao=goal,origens=sources,estado="fonte_identificada",executavel=False))
 comparisons=[]
 for item in out:
  versions={a["upstream"]:{v["path"]:v["git_blob"] for v in a["arquivos"]} for a in item["origens"]}
  old,new=versions.get("prusa_embedded",{}),versions.get("prusa",{})
  if old or new:
   comparisons.append(dict(slug=item["slug"],iguais=sum(old[k]==new[k] for k in old.keys() & new.keys()),alterados=sum(old[k]!=new[k] for k in old.keys() & new.keys()),adicionados=len(new.keys()-old.keys()),removidos=len(old.keys()-new.keys())))
 return dict(schema="motriz.slicer.provenance.v1",comparacao_prusa=comparisons,origins={k:{x:y for x,y in v.items() if x!="tree"} for k,v in origins.items()},familias=out,limites=["A presença da fonte não prova extração executável.","Separar CLI do executor MOTRIZ; não relaxar guarda.","Licença raiz AGPL; confirmar avisos por arquivo e dependências antes de redistribuir.","Nenhum comando físico, envio, perfil real ou código proprietário."])
def validate_manifest(manifest):
 if not isinstance(manifest,dict) or manifest.get("schema")!="motriz.slicer.provenance.v1": raise ValueError("schema")
 origins=manifest.get("origins",{})
 if set(origins)!=set(PIN): raise ValueError("origens")
 for k,pin in PIN.items():
  if any(origins[k].get(field)!=v for field,v in pin.items()): raise ValueError("pin inválido")
  if origins[k].get("licenca_raiz")!="AGPL-3.0" or not re.fullmatch("[0-9a-f]{64}",origins[k].get("licenca_sha256","")): raise ValueError("licença")
 families=manifest.get("familias",[])
 if not isinstance(families,list) or not 1<=len(families)<=len(FAMILIES): raise ValueError("famílias")
 expected={"slicer-"+m[0] for m in FAMILIES}; seen=set()
 for item in families:
  slug=item.get("slug")
  if slug not in expected or slug in seen or not re.fullmatch(r"[a-z0-9-]{1,80}",slug): raise ValueError("slug inválido ou repetido")
  seen.add(slug)
  if item.get("executavel") is not False or item.get("estado")!="fonte_identificada": raise ValueError("estado inválido")
  keys=set()
  for source in item["origens"]:
   k=source["upstream"]
   if k not in PIN or k in keys or source["commit"]!=PIN[k]["commit"]: raise ValueError("referência inválida")
   keys.add(k)
   if not source["arquivos"]: raise ValueError("arquivos ausentes")
   for ref in source["arquivos"]:
    path=ref["path"]
    if not re.fullmatch(r"src/libslic3r/[a-zA-Z0-9_./+-]+\.(cpp|hpp|h|c)",path) or any(p in (".","..","") for p in path.split("/")) or not re.fullmatch("[0-9a-f]{40}",ref["git_blob"]): raise ValueError("blob/path inválido")
  if not keys: raise ValueError("sem origem")
 return True
def catalogar(manifest):
 validate_manifest(manifest)
 # Always fresh temporary sandbox; no options for installed paths.
 with tempfile.TemporaryDirectory(prefix="motriz-slicers-isolated-") as t:
  root=Path(t); dados=root/"dados"; dados.mkdir()
  (dados/"base_aprendida.json").write_text("{}")
  (dados/"config.json").write_text('{"motores_embarcados_autorizados":[]}')
  f=Fabrica(str(root))
  contracts=[]
  for item in manifest["familias"]:
   sl=item["slug"]
   pasta=root/"motores"/sl/"0.1.0"
   c={"nome":item["nome"],"versao":"0.1.0","categoria":item["categoria"],"descricao":item["descricao"],"origem":"registrado","estado_registro":"fonte externa identificada; não executável","entradas":[],"saidas":[],"parametros":[],"dependencias":["C++ libslic3r upstream; dependências específicas ainda não isoladas"],"capacidades":[item["descricao"]],"exemplos":[],"limites":{"rede":False},"licenca":"AGPL-3.0 (raiz upstream); revisão individual pendente; nenhuma fonte redistribuída","proveniencia":item["origens"],"nota_versao":"Somente registro candidato por fonte. Sem promoção ou execução do código upstream."}
   assert not C.validar(c)
   C.gravar(str(pasta),c)
   f.registrar(sl,c,"0.1.0",str(pasta),estado="candidata")
   proof=P.rodar_provas(str(pasta))
   assert not proof["aprovado"] and proof["provas"][-1]["ok"] is None
   contracts.append(dict(slug=sl,contrato_valido=True,prova=proof))
  states=f.b.q("SELECT estado,count(*) AS n FROM versoes GROUP BY estado")
  active=f.b.q("SELECT count(*) AS n FROM motores WHERE versao_ativa IS NOT NULL")[0]["n"]
  assert states==[{"estado":"candidata","n":len(contracts)}] and active==0
  assert len(f.b.q("SELECT * FROM provas"))==0
  f.b.con.close()
  return {"registrados":len(contracts),"ativos":active,"provas_aprovadas":0,"estados":states,"contratos":contracts}
def main():
 p=argparse.ArgumentParser()
 p.add_argument("--orca",type=Path);p.add_argument("--prusa",type=Path);p.add_argument("--prusa-embedded",type=Path)
 p.add_argument("--manifest",type=Path,required=True);p.add_argument("--proof",type=Path,required=True)
 a=p.parse_args()
 if any([a.orca,a.prusa,a.prusa_embedded]) and not all([a.orca,a.prusa,a.prusa_embedded]): p.error("os três upstream ou nenhum")
 if a.orca:
  manifest=inventory({"orca":a.orca,"prusa":a.prusa,"prusa_embedded":a.prusa_embedded})
  a.manifest.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n")
 else: manifest=json.loads(a.manifest.read_text())
 proof=catalogar(manifest)
 a.proof.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+"\n")
 print(json.dumps({k:v for k,v in proof.items() if k!="contratos"},ensure_ascii=False))
if __name__=="__main__":main()
