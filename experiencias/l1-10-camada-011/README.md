# CAMADA 0.1.1 — candidata de laboratório (L1-10)

Correção do diagnóstico geométrico da primeira deposição. Não é o MATERIA, não controla uma impressora e não certifica fabricação, aderência, topografia, calibração ou suporte físico.

O plano de apoio `apoio_z_mm` e o deslocamento `offset_z_mm` (inclusive zero) são declarados, em milímetros e no mesmo referencial. O offset soma-se ao Z interpretado do G-code. A tolerância padrão é 0,8 × bico; pode ser substituída explicitamente. Quando os dados faltam, a primeira deposição não é plana ou a ordem é inconsistente, o resultado é `desconhecido`, sem inventar uma medida. Uma deposição abaixo do plano declarado é diagnosticada como inconsistência. Perto do plano não significa impressão segura.

- Contraprova Z5 mm, plano 0, offset 0: baseline 0 mm reportados no ar; candidato 40 mm. Offset/apoio declarado legítimo preserva 0 mm.
- 42/42 verificações nativas `motriz.contrato.rodar`, com G90/G91/M82/M83/G92/G20, entradas inválidas e regressões.
- `Fabrica.provar`: 6/6 provas, 4 exemplos, 300 chamadas, leitura e execução no processo guardado; registro `candidata` e `versao_ativa=null`.

Arquivos: aplique `camada-011.patch` somente a uma cópia privada da CAMADA 0.1.0 cujos SHA-256 correspondam ao recibo. Requer arquivos originais legitimamente disponíveis e p_util.py intacto. Não aplicar à base produtiva nem instalar dependências. O patch não contém cópia integral do motor. Em Windows, preserve bytes LF para comparar hashes. O código novo é autoral; a licença da base original é a do autor.

O teste abaixo usa apenas o runtime MOTRIZ auditado que esteja disponível no perfil isolado e o executor guardado desse laboratório; não substitui o executor, não usa hardware, nem faz acesso ao banco. O primeiro argumento é o diretório de perfil candidato e o segundo é o diretório de laboratório contendo a fonte MOTRIZ 0.5, perfil anterior e NumPy auditado. Passe paths específicos autorizados; não use perfil produtivo. O script publica os resultados apenas no stdout.

```python
from pathlib import Path
import sys, json, hashlib, math, time
ROOT=Path(sys.argv[1]).resolve()
BASE=Path(sys.argv[2]).resolve()
SRC=BASE/'perfil-motriz-n0'/'motores'/'camada'/'0.1.0'
DST=ROOT/'motores'/'camada'/'0.1.1'
sys.path[:0]=[str(BASE/'deps-numpy-audit'),str(BASE/'fonte-motriz-050')]
from motriz import contrato as C
def gcode(relative=True,shift=0,initial=.2,layers=2,inch=False,absolute_xyz=True):
    lines=['G20' if inch else 'G21','G90','M83' if relative else 'M82'];e=0;scale=25.4 if inch else 1.
    for k in range(layers):
        x=shift*k; z=initial+.2*k
        lines.extend([f'G0 Z{z/scale:.8f} F{600/scale:.6f}',f'G0 X{x/scale:.8f} Y0 F{6000/scale:.6f}'])
        for px,py in ((x+10,0),(x+10,10),(x,10),(x,0)):
            e+=.5; lines.append(f'G1 X{px/scale:.8f} Y{py/scale:.8f} E{(.5 if relative else e)/scale:.8f} F{1200/scale:.6f}')
    return '\n'.join(lines)+'\n'
def run(path,entries):
    con=C.ler(str(path)); assert C.validar(con)==[]
    out=C.rodar(str(path),[{'entrada':e,'parametros':{**C.parametros_padrao(con),'tempo_min_camada_s':0,**p}} for e,p in entries],limite_s=90)
    if 'erro_carga' in out:raise RuntimeError(out['erro_carga'])
    assert all(x['ok'] for x in out['resultados']),out
    return [r['saida'] for r in out['resultados']]
def e(g,**kw):return {'gcode':g,**kw}
plane={'apoio_z_mm':0,'offset_z_mm':0}; high=gcode(initial=5,layers=1)
cases=[
('normal',e(gcode(),**plane),{},'proximo_do_plano',0.),
('absolute',e(gcode(False),**plane),{},'proximo_do_plano',0.),
('shifted',e(gcode(shift=25),**plane),{},'proximo_do_plano',40.),
('elevated_known',e(high,**plane),{},'no_ar_relativo_ao_plano',40.),
('elevated_unknown',e(high),{},'desconhecido',0.),
('partial_plane',e(high,apoio_z_mm=0),{},'desconhecido',0.),
('partial_offset',e(high,offset_z_mm=0),{},'desconhecido',0.),
('offset_declared',e(high,apoio_z_mm=0,offset_z_mm=-4.8),{},'proximo_do_plano',0.),
('support_declared',e(high,apoio_z_mm=4.8,offset_z_mm=0),{},'proximo_do_plano',0.),
('below_plane',e(high,apoio_z_mm=6,offset_z_mm=0),{},'abaixo_do_plano',0.),
('tol_explicit',e(gcode(initial=.5,layers=1),**plane),{'tolerancia_apoio_mm':.6},'proximo_do_plano',0.),
('tol_default',e(gcode(initial=.5,layers=1),**plane),{},'no_ar_relativo_ao_plano',40.),
('threshold',e(gcode(initial=.32,layers=1),**plane),{},'proximo_do_plano',0.),
('inches',e(gcode(initial=.2,layers=1,inch=True),**plane),{},'proximo_do_plano',0.),
('relative_xyz',e('G21\nG90\nM83\nG0 Z0.2 F600\nG91\nM83\nG1 X10 E.5 F1200\nG1 Y10 E.5\nG1 X-10 E.5\nG1 Y-10 E.5\n',**plane),{},'proximo_do_plano',0.),
('G92_reference',e('G21\nG90\nM83\nG0 Z5 F600\nG92 Z0\nG0 X0 Y0 F6000\nG1 X10 E0.5 F1200\n',**plane),{},'no_ar_relativo_ao_plano',10.),
('nonplanar',e('G21\nG90\nM83\nG1 X10 Z0.2 E.5 F1200\n',**plane),{},'desconhecido',0.),
('bad_offset',e(high,apoio_z_mm=0,offset_z_mm='x'),{},'error',None),
('bad_plane',e(high,apoio_z_mm=True,offset_z_mm=0),{},'error',None),
('bad_tol',e(high,**plane),{'tolerancia_apoio_mm':0},'error',None),
('no_deposit',e('G21\nG90\nG0 X10 Y10 F1200\n',**plane),{},'error',None),
]
old=run(SRC,[(e,p) for n,e,p,st,v in cases]);new=run(DST,[(e,p) for n,e,p,st,v in cases])
rec=[]
for (n,e,p,st,v),a,b in zip(cases,old,new):
    pass_=bool(b.get('erro')) if st=='error' else (b.get('apoio_inicial',{}).get('status')==st and abs(b.get('no_ar_mm',-999)-v)<.02)
    rec.append({'name':n,'expected_status':st,'expected_air_mm':v,'baseline_air_mm':a.get('no_ar_mm'),'candidate_air_mm':b.get('no_ar_mm'),'candidate_status':b.get('apoio_inicial',{}).get('status'),'pass':pass_,'error':b.get('erro')})
core=['volume_mm3','camadas','tempo_min','filamento_m','gramas','vazao_pico_mm3_s','tamanho_mm']
for i in range(17):
    rec.append({'name':'legacy_core_'+cases[i][0],'pass':all(old[i][k]==new[i][k] for k in core)})
rec.append({'name':'relative_absolute_equivalence','pass':all(new[0][k]==new[1][k] for k in core+['no_ar_mm','apoio_inicial'])})
rec.append({'name':'unknown_warns_without_claim','pass':'apoio inicial indeterminado' in str(new[4]['problemas']) and new[4]['apoio_inicial']['delta_mm'] is None})
rec.append({'name':'counterexample_before_after','pass':old[3]['no_ar_mm']==0 and new[3]['no_ar_mm']==40 and bool(new[3]['camadas_no_ar'])})
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
source=json.loads((ROOT/'origem.json').read_text(encoding='utf8'))
rec.append({'name':'original_hash_unchanged','pass':source['original']=={f.name:sha(f) for f in SRC.iterdir() if f.is_file()}})
report={'scope':'synthetic virtual parser; not MATERIA, hardware, manufacturing certification or physical support model','checks':rec,'gate':all(x['pass'] for x in rec),'original':source['original'],'candidate':source['candidate']}
print(json.dumps(report,indent=2,ensure_ascii=True))
print(json.dumps({'gate':report['gate'],'passed':sum(x['pass'] for x in rec),'total':len(rec),'failed':[x for x in rec if not x['pass']],'counterexample':rec[3]},ensure_ascii=True))
if not report['gate']: raise SystemExit(1)

```
