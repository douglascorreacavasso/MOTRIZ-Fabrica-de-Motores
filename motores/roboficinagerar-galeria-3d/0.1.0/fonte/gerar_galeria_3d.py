# -*- coding: utf-8 -*-
"""gerar_galeria_3d.py — GALERIA_3D_ROBOS.html: de um lado VÁRIAS fotos do robô (todos os ângulos que há), do outro o robô em 3D que GIRA
(arrastar com o mouse ou o dedo, roda/pinça para aproximar, botões de vista). Uma página só, abre com dois cliques, sem servidor.
Claude, 01/12/2026 (pedido do doug: "agrupe várias fotos de uma vez e do outro lado o robô; o site não me deixa girar em 3D").
Antes: python gerar_galeria_3d.py  (precisa de PROGRAMA\\SAIDA\\galeria3d\\<robo>.json, gerado por web\\exportar3d.js com o programa aberto).
Depois: Feedbacks\\_montar\\padronizar.py (religa o salvar-sozinho).
"""
import base64
import glob
import html
import json
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
PROG = os.path.join(os.path.dirname(AQUI), 'PROGRAMA')
DADOS = os.path.join(PROG, 'SAIDA', 'galeria3d')
THREE = r'E:\PROJETOS\_COMUM\_NUCLEO_ROBOS\web\vendor\three\three.module.min.js'
if not os.path.exists(THREE):
    THREE = r'E:\PROJETOS NERAEL\_NUCLEO_ROBOS\web\vendor\three\three.module.min.js'
SAIDA = os.path.join(AQUI, 'GALERIA_3D_ROBOS.html')
Q = 'quadros'


def viz(pasta, n, passo=3, k=2):
    """quadro n e os vizinhos no tempo (mesmo robô na maioria das vezes)."""
    r = []
    for d in range(-k, k + 1):
        f = f'{Q}/{pasta}/q_{n + d * passo:04d}.jpg'
        if os.path.exists(os.path.join(AQUI, f)):
            r.append(f)
    return r


def amostra(pasta, quantas=6, pular=()):
    fs = sorted(glob.glob(os.path.join(AQUI, Q, pasta, '*.jpg')))
    if not fs:
        return []
    passo = max(1, len(fs) // quantas)
    return [f'{Q}/{pasta}/{os.path.basename(f)}' for f in fs[passo // 2::passo][:quantas] if os.path.basename(f) not in pular]


def unico(l):
    v, r = set(), []
    for x in l:
        if x not in v:
            v.add(x); r.append(x)
    return r


ROBOS = [
    ('emo', 'EMO Go Home (branco)', unico(['quadros/v02_emo_gohome/q_0111.jpg', 'quadros/v02_emo_gohome/q_0126.jpg'] + amostra('v02_emo_gohome', 8)),
     'fone com curva perfeita, painel de vidro preto, pernas em placa com janela (agora pelo STL real do EMO)'),
    ('emo_original', 'EMO original (com skate)', unico(['fotos_doug/emo_original_skate.png', 'fotos_doug/emo_tiktok.png'] + amostra('v01_tiktok_emo', 6)),
     'pés presos por ímã no skate; o STL real não tem skate, ele segue a foto'),
    ('eilik', 'Eilik', unico(['fotos_doug/eilik_branco.png', 'fotos_doug/eilik_dupla_rindo.png'] + viz('v05_top5_pets', 161, 1, 1)),
     '2 braços curvos que só giram na base; babador pintado, sem relevo'),
    ('eilik_dq', 'Eilik DQ (laranja)', ['fotos_doug/eilik_dq_laranja.png'], 'bravo, parafusadeira numa mão e espátula na outra'),
    ('aibi', 'AIBI Pocket', unico(viz('v05_top5_pets', 65, 1, 1) + viz('v04_aibi_vs_emo_ru', 62, 1, 1)), 'mãos como bolsos no corpo, câmera pequena'),
    ('loona', 'Loona', unico(viz('v05_top5_pets', 97, 1, 1) + viz('v05_top5_pets', 73, 1, 1)), 'orelhas giram, sensores, inclina para carregar'),
    ('looi', 'LOOI', unico(viz('v05_top5_pets', 13, 1, 1) + viz('v05_top5_pets', 37, 1, 1)), 'plataforma atrás onde o celular encaixa; esteiras'),
    ('bmo', 'BMO caseiro (Bren Poly)', unico(['quadros/v07_bmo_build/q_0253.jpg', 'quadros/v07_bmo_build/q_0050.jpg'] + amostra('v07_bmo_build', 8)),
     'carcaça grande com tampa encaixada; olhos abertos'),
    ('walle', 'Mini WALL-E (HVT Lab)', unico(['quadros/v06_walle_diy/q_0206.jpg', 'quadros/v06_walle_diy/q_0196.jpg'] + amostra('v06_walle_diy', 8)),
     'estrutura de fio, 1 pilha, rodas de corrente de bicicleta'),
    ('bmo_brux', 'BMO portátil do Brux', unico(['quadros/v09_bmo_handheld/q_0058.jpg', 'quadros/v09_bmo_handheld/q_0053.jpg'] + amostra('v09_bmo_handheld', 6)),
     'caixa funda e tela quase quadrada'),
    ('moflin', 'Casio Moflin', viz('v10_top10_pets', 32, 1, 1), 'bicho de pelo'),
    ('ortomi_umi', 'Ortomi Umi', viz('v10_top10_pets', 124, 1, 1), ''),
    ('linkiki', 'Linkiki', viz('v10_top10_pets', 156, 1, 1), ''),
    ('kata', 'SwitchBot KATA Friends', unico(viz('v10_top10_pets', 184, 1, 1) + viz('v10_top10_pets', 194, 1, 1)), 'ovo de pelo sobre rodas'),
    ('pophie', 'Pophie', viz('v10_top10_pets', 220, 1, 1), ''),
]

VISTAS = '''
<div class="btns">
 <button data-v="frente">Frente</button><button data-v="lado">Lado</button><button data-v="tras">Trás</button><button data-v="cima">Cima</button><button data-v="tres4">3/4</button>
 <button data-v="gira" class="on">↻ girar sozinho</button><button data-v="foto">📷 foto</button>
</div>'''


def main():
    lib = open(THREE, encoding='utf-8').read()
    assert '</script' not in lib
    secoes = []
    for i, (rid, nome, fotos, obs) in enumerate(ROBOS, 1):
        arq = os.path.join(DADOS, rid + '.json')
        if not os.path.exists(arq):
            print('sem 3D:', rid); continue
        dados = open(arq, encoding='utf-8').read()
        fotos_html = ''.join(f'<a href="{html.escape(f)}" class="foto"><img src="{html.escape(f)}" loading="lazy"></a>' for f in fotos if os.path.exists(os.path.join(AQUI, f)))
        secoes.append(f'''<section class="item" id="s_{rid}"><h2>{i:02d}. {html.escape(nome)}</h2>
<p class="obs">{html.escape(obs)} · {len(fotos)} foto(s) de referência</p>
<div class="par"><figure class="lado"><figcaption>FOTOS DO ORIGINAL (clique para ampliar)</figcaption><div class="fotos">{fotos_html}</div></figure>
<figure class="lado"><figcaption>RÉPLICA EM 3D — arraste para girar, roda do mouse ou pinça para aproximar, duplo clique volta</figcaption>
<div class="v3d" data-robo="{rid}"><canvas></canvas><div class="carregando">3D aparece quando esta parte da página entra na tela…</div></div>{VISTAS}</figure></div>
<script type="application/json" id="d_{rid}">{dados}</script></section>''')
    css = '''
:root{color-scheme:light dark;--fundo:#f3f4f7;--cartao:#fff;--txt:#23262d;--sub:#5b6270;--bd:#d6d9e0}
@media(prefers-color-scheme:dark){:root{--fundo:#1d2026;--cartao:#272b33;--txt:#e8eaee;--sub:#aab0bb;--bd:#3a3f49}}
body{margin:0;font:16px/1.45 "Segoe UI",system-ui,sans-serif;background:var(--fundo);color:var(--txt)}
header{padding:14px 18px;border-bottom:1px solid var(--bd)}h1{font-size:20px;margin:0 0 4px}header p{margin:0;color:var(--sub);font-size:14px}
section.item{background:var(--cartao);border:1px solid var(--bd);border-radius:14px;margin:16px;padding:14px}
h2{margin:0 0 4px;font-size:18px}.obs{margin:0 0 10px;color:var(--sub);font-size:14px}
.par{display:grid;grid-template-columns:1fr 1fr;gap:14px}@media(max-width:900px){.par{grid-template-columns:1fr}}
figure{margin:0}figcaption{font-size:13px;color:var(--sub);margin-bottom:6px}
.fotos{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:6px}
.foto img{width:100%;height:130px;object-fit:cover;border-radius:8px;border:1px solid var(--bd);background:#ddd}
.v3d{position:relative;height:430px;border-radius:12px;overflow:hidden;background:#e9ebf0;border:1px solid var(--bd);touch-action:none;cursor:grab}
.v3d canvas{width:100%;height:100%;display:block}.carregando{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;color:#667;font-size:14px;text-align:center;padding:20px}
.btns{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}.btns button{padding:7px 11px;border-radius:9px;border:1px solid var(--bd);background:var(--cartao);color:var(--txt);font-size:14px;cursor:pointer}.btns button.on{background:#cfe9d6;color:#1f3d2a}
#luz{position:fixed;inset:0;background:rgba(0,0,0,.85);display:none;align-items:center;justify-content:center;z-index:9;cursor:zoom-out}#luz img{max-width:96vw;max-height:94vh}
'''
    js = r'''
const lib = document.getElementById('lib').textContent;
const THREE = await import(URL.createObjectURL(new Blob([lib], {type: 'text/javascript'})));
const d64 = (s, T) => { const b = atob(s), u = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); return new T(u.buffer); };
const VISTAS = {frente: [0, 8], lado: [Math.PI / 2, 8], tras: [Math.PI, 8], cima: [0.6, 85], tres4: [0.6, 18]};   // [giro (rad), elevação (graus)]
function montar(el) {
  const rid = el.dataset.robo, dados = JSON.parse(document.getElementById('d_' + rid).textContent);
  const cv = el.querySelector('canvas'), sec = el.closest('section');
  const R = new THREE.WebGLRenderer({canvas: cv, antialias: true, preserveDrawingBuffer: true}); R.outputColorSpace = THREE.SRGBColorSpace;
  const E = new THREE.Scene(); E.background = new THREE.Color(0xe9ebf0);
  E.add(new THREE.HemisphereLight(0xffffff, 0xaab0bd, 1.9));
  const L1 = new THREE.DirectionalLight(0xffffff, 2.6); L1.position.set(0.5, 1, 1.2); E.add(L1);
  const L2 = new THREE.DirectionalLight(0xdfe8ff, 1.3); L2.position.set(-1, 0.4, -1); E.add(L2);
  const grupo = new THREE.Group(); E.add(grupo);
  for (const m of dados.meshes) {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(d64(m.pos, Float32Array), 3));
    g.setIndex(new THREE.BufferAttribute(m.i16 ? d64(m.idx, Uint16Array) : d64(m.idx, Uint32Array), 1));
    let mat;
    if (m.tex) {
      g.setAttribute('uv', new THREE.BufferAttribute(d64(m.uv, Float32Array), 2));
      const im = new Image(); im.src = m.tex; const t = new THREE.Texture(im); t.colorSpace = THREE.SRGBColorSpace; im.onload = () => { t.needsUpdate = true; };
      mat = new THREE.MeshBasicMaterial({map: t, toneMapped: false});
    } else {
      g.computeVertexNormals();
      mat = new THREE.MeshStandardMaterial({color: m.cor, roughness: Math.max(0.35, m.rug), metalness: m.metal, emissive: m.emis, emissiveIntensity: m.emisInt,
        transparent: m.opac < 1, opacity: m.opac, side: THREE.DoubleSide});
    }
    grupo.add(new THREE.Mesh(g, mat));
  }
  const c = dados.centro, T = dados.tamanho, raio = Math.max(T[0], T[1], T[2]) * 0.95;
  grupo.position.set(-c[0], -c[1], -c[2]);
  const cam = new THREE.PerspectiveCamera(32, 1, 1, 5000);
  let giro = 0.6, elev = 14, dist = raio * 2.6, auto = true, alvoV = null;
  const pos = () => { const e = elev * Math.PI / 180; cam.position.set(Math.sin(giro) * Math.cos(e) * dist, Math.sin(e) * dist, Math.cos(giro) * Math.cos(e) * dist); cam.lookAt(0, 0, 0); };
  const ajusta = () => { const w = cv.clientWidth, h = cv.clientHeight; if (!w || !h) return; if (cv.width !== w * devicePixelRatio) R.setSize(w, h, false), R.setPixelRatio(Math.min(2, devicePixelRatio)); cam.aspect = w / h; cam.updateProjectionMatrix(); };
  const ptr = new Map(); let ult = 0;
  el.addEventListener('pointerdown', e => { el.setPointerCapture(e.pointerId); ptr.set(e.pointerId, [e.clientX, e.clientY]); auto = false; marca(false); alvoV = null; el.style.cursor = 'grabbing'; });
  el.addEventListener('pointerup', e => { ptr.delete(e.pointerId); el.style.cursor = 'grab'; });
  el.addEventListener('pointercancel', e => ptr.delete(e.pointerId));
  el.addEventListener('pointermove', e => {
    if (!ptr.has(e.pointerId)) return; const a = ptr.get(e.pointerId);
    if (ptr.size === 1) { giro -= (e.clientX - a[0]) * 0.008; elev = Math.max(-80, Math.min(88, elev + (e.clientY - a[1]) * 0.5)); }
    else if (ptr.size === 2) { const o = [...ptr.entries()].find(([k]) => k !== e.pointerId)[1]; const d0 = Math.hypot(a[0] - o[0], a[1] - o[1]), d1 = Math.hypot(e.clientX - o[0], e.clientY - o[1]); dist = Math.max(raio * 0.8, Math.min(raio * 8, dist * d0 / Math.max(1, d1))); }
    ptr.set(e.pointerId, [e.clientX, e.clientY]);
  });
  el.addEventListener('wheel', e => { e.preventDefault(); dist = Math.max(raio * 0.8, Math.min(raio * 8, dist * Math.exp(e.deltaY * 0.0012))); }, {passive: false});
  el.addEventListener('dblclick', () => { giro = 0.6; elev = 14; dist = raio * 2.6; });
  const bts = sec.querySelectorAll('.btns button');
  const marca = on => bts.forEach(b => { if (b.dataset.v === 'gira') b.classList.toggle('on', on); });
  bts.forEach(b => b.onclick = () => {
    const v = b.dataset.v;
    if (v === 'gira') { auto = !auto; marca(auto); }
    else if (v === 'foto') { R.render(E, cam); const a = document.createElement('a'); a.download = rid + '_3d.png'; a.href = cv.toDataURL('image/png'); a.click(); }
    else { auto = false; marca(false); alvoV = VISTAS[v]; }
  });
  let vivo = true;
  function quadro(t) {
    if (!vivo) return; requestAnimationFrame(quadro); const dt = Math.min(0.1, (t - ult) / 1000); ult = t;
    ajusta();
    if (auto) giro += dt * 0.6;
    if (alvoV) { const dg = Math.atan2(Math.sin(alvoV[0] - giro), Math.cos(alvoV[0] - giro)); giro += dg * Math.min(1, dt * 7); elev += (alvoV[1] - elev) * Math.min(1, dt * 7); if (Math.abs(dg) < 0.01 && Math.abs(alvoV[1] - elev) < 0.3) alvoV = null; }
    pos(); R.render(E, cam);
  }
  requestAnimationFrame(quadro);
  el.querySelector('.carregando')?.remove();
  return () => { vivo = false; R.dispose(); R.forceContextLoss(); grupo.traverse(o => { o.geometry?.dispose(); o.material?.dispose?.(); }); };
}
const ativos = new Map();
const obs = new IntersectionObserver(es => es.forEach(e => {
  const el = e.target;
  if (e.isIntersecting && !ativos.has(el)) { try { ativos.set(el, montar(el)); } catch (err) { el.innerHTML = '<div class="carregando">o 3D não abriu neste navegador (' + err.message + ')</div>'; } }
  else if (!e.isIntersecting && ativos.has(el)) { ativos.get(el)(); ativos.delete(el); el.innerHTML = '<canvas></canvas><div class="carregando">volte aqui para ver o 3D</div>'; }
}), {rootMargin: '150px'});
document.querySelectorAll('.v3d').forEach(el => obs.observe(el));
document.querySelectorAll('.foto').forEach(a => a.addEventListener('click', ev => { ev.preventDefault(); const l = document.getElementById('luz'); l.firstChild.src = a.href; l.style.display = 'flex'; }));
document.getElementById('luz').onclick = () => { document.getElementById('luz').style.display = 'none'; };
'''
    pagina = f'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ROBOFICINA — robôs: fotos × 3D que gira</title><style>{css}</style></head><body>
<header><h1>ROBOFICINA — fotos do original × réplica em 3D que gira</h1>
<p>Gerada em 01/12/2026. Cada robô: várias fotos de vários ângulos de um lado, o modelo 3D do outro (arraste para girar). Marque cada item (✅ ❌ 🟡) e escreva o que está diferente da foto: tudo é salvo sozinho.</p></header>
{''.join(secoes)}
<div id="luz"><img alt=""></div>
<script id="lib" type="text/plain">{lib}</script>
<script type="module">{js}</script></body></html>'''
    open(SAIDA, 'w', encoding='utf-8').write(pagina)
    print(SAIDA, round(len(pagina) / 1e6, 1), 'MB,', len(secoes), 'robôs')


if __name__ == '__main__':
    main()
