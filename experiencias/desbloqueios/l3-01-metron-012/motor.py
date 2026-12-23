"""Execute four bounded CPU metrics directly; no acquisition or production claims."""
from legacy_receipts import executar as old
from audio_cpu import executar as audio
from video_cpu import executar as video
from image_cpu import executar as image
from silhouette_cpu import executar as silhouette
EXPECTED=('audio','video','imagem','3d')
ENGINES=dict(zip(EXPECTED,(audio,video,image,silhouette)))
def executar(e,p=None):
    if not isinstance(e,dict) or e.get('tipo')!='multimodal_sintetico':return old(e,p)
    d=e.get('dado')
    if not isinstance(d,dict) or any(k not in EXPECTED for k in d):return {'erro':'filhos desconhecidos ou objeto invalido'}
    by={}
    for k in EXPECTED:
        if k not in d:continue
        q=d[k]
        if not isinstance(q,dict) or q.get('origem')!='sintetica' or 'boxes' in q:return {'erro':'origem sintetica exigida; sem rastreamento nesta interface'}
        try:r=ENGINES[k](q)
        except (ValueError,TypeError,IndexError,OverflowError):r={'erro':'entrada invalida'}
        if not isinstance(r,dict):return {'erro':'resultado filho invalido'}
        by[k]=r
    missing=[k for k in EXPECTED if k not in d]
    failed=[k for k,r in by.items() if r.get('erro') or r.get('estado')=='abster']
    return {'tipo':'multimodal_sintetico','filhos':by,'faltantes':missing,'limitados':failed,'estado':'incompleto' if missing else 'abster' if failed else 'fixture_medido','homologado':False,'device_capture':False}

