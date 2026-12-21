// robos.js — os 7 robôs dos vídeos montados em 3D, peça por peça, em milímetros.
// Escrito pelo Claude em 16/11/2026 a pedido do doug (infraestrutura do ROBOFICINA).
// Medidas: ficha do fabricante / FCC quando existe (EMO 95×67×118 mm 248 g; Eilik 108×105×133 mm 230 g;
// Loona 210×172×172 mm 1,1 kg; LOOI 110×98×110 mm 385 g; AIBI Pocket ~46 g), vídeo de construção (BMO do Bren Poly,
// mini WALL-E do HVT Lab) e quadros dos vídeos (REFERENCIAS\quadros). O que não é público (peças internas dos robôs
// comerciais) está marcado como "proposta ROBOFICINA" na lista de materiais: é a nossa forma de construir igual.
import * as THREE from 'three';
import { apoioBMO } from './bmo_apoio.js';
import { Rosto } from '/nucleo/rosto.js';
import { CORES, mat, peca, caixa, cilindro, esfera, torno, grupo, pos, rot, parafuso, porca, ima, engrenagem, placa, servo,
  motorN20, bateriaLipo, altoFalante, camera, tela, fioCurvo, tubo, barra, esteira, rodaDentada, barraPinos, pecaModelo, pendentes, correnteRolos, catraca, pelucia } from '/nucleo/pecas.js';

// ---------------------------------------------------------------- base comum
function novoRobo(id, dados) {
  const R = { id, ...dados, grupo: new THREE.Group(), corpo: new THREE.Group(), juntas: {}, rostos: [], telas: [], pecas: [],
    sensores: {}, rodas: [], esteiras: [], luzes: [], pernas: null };
  R.grupo.name = id; R.grupo.add(R.corpo);
  return R;
}
// junta: um Group que gira em torno de um eixo, com limites (graus) e velocidade (graus/s)
function junta(R, nome, pai, x, y, z, eixo, min, max, vel = 240, rotulo = '') {
  const g = new THREE.Group(); g.position.set(x, y, z); pai.add(g);
  R.juntas[nome] = { obj: g, eixo, min: THREE.MathUtils.degToRad(min), max: THREE.MathUtils.degToRad(max), valor: 0, alvo: 0,
    vel: THREE.MathUtils.degToRad(vel), rotulo: rotulo || nome, base: 0 };
  return g;
}
function add(R, obj, pai, passo, dados) {
  if (dados) {
    const ja = obj.userData.peca;
    if (ja) Object.assign(ja, Object.fromEntries(Object.entries(dados).filter(([, v]) => v !== undefined)));   // peça pronta (placa, servo...): só completa
    else peca(obj, dados);
  }
  if (obj.userData.peca && !obj.userData.peca.nome) obj.userData.peca.nome = 'Peça';
  if (obj.userData.peca) { obj.userData.peca.passo = passo; R.pecas.push(obj); obj.userData.posMontada = obj.position.clone(); }
  pai.add(obj); return obj;
}
function sensorToque(R, nome, malhas) { (R.sensores[nome] ||= []).push(...malhas); malhas.forEach(m => m.traverse(o => { o.userData.sensor = nome; })); }
function rostoEm(R, estilo, l, a, pai, x, y, z, nomeTela, spec, molduraCor = CORES.vidro, moldura = 2, w = 512) {
  const ro = new Rosto(estilo, w, Math.round(w * a / l));
  const t = tela(l, a, ro.canvas, nomeTela, spec, moldura, molduraCor);
  t.grupo.position.set(x, y, z);
  R.rostos.push(ro); R.telas.push(t);
  return t;
}

// ================================================================ 1. EMO (Living.AI)
function emo(variante = 'gohome') {
  // v2 (17/11): peças modeladas no SCAN3D a partir da ficha modelagem\ficha_emo.py (fone em curva perfeita, aro cromado e
  // vidro curvo embutidos com a câmera na "gota", perna = coluna presa na base reta, base com ímã no skate).
  const branco = variante !== 'original';
  const R = novoRobo('emo', {
    nome: branco ? 'EMO Go Home (branco)' : 'EMO (original, no skate)', fabricante: 'Living.AI', tipo: 'comercial',
    medidas: { l: 95, p: 67, a: 118, peso: 248, fonte: 'FCC / manual (95×67×118 mm), 248 g; forma pelas 4 vistas do TikTok' },
    locomocao: 'pernas', estiloRosto: 'emo', voz: 'emo', personalidade: 'marrento',
    resumo: 'Cabeça-tela com aro cromado e vidro curvo (câmera embutida no topo), fone de ouvido com LED, duas pernas presas em bases retas que grudam por ímã no skate; 4 servos (2 giram as pernas, 2 levantam as bases).',
  });
  const C = branco
    ? { casca: 0xeef1f4, aro: 0xc9cdd2, fone: 0xe8ecf0, verde: 0x9ee6f0, miolo: 0xdfe4ea, base: 0xeef1f4, sola: 0xbfe9f2 }
    : { casca: 0x2b2e36, aro: 0xa9adb3, fone: 0x3c3478, verde: 0x74d9cf, miolo: 0x2d2a52, base: 0x30333b, sola: 0x4b3fb0 };
  const M = n => `/modelos/emo/${n}.visor.json`;
  const plast = c => mat(c, { rugosidade: 0.42 });
  const cromo = mat(C.aro, { metal: 0.85, rugosidade: 0.22 });
  const led = mat(0x5ee0d6, { emissivo: 0x5ee0d6, brilho: 1.3 });
  const ledAzul = mat(0x3a6bff, { emissivo: 0x2a50ff, brilho: 1.0 });
  const CAB_Y0 = 43.7, CY = 76.25, FRENTE = 29.65;    // mesmas medidas da ficha (30/11: tiradas do STL real do EMO, escala 2,3)
  const corpo = R.corpo;
  if (!branco) {                                      // skate de carga (EMO original): fica embaixo, o EMO pisa nos encaixes
    add(R, pecaModelo(M('skate_tabua'), plast(0x3b3e46)), R.grupo, 0, { nome: 'Skate de carga (tábua)', imprimivel: true, material: 'PLA/ABS', explode: [0, -25, 0], spec: '150 × 64 × 6 mm, 2 encaixes com ímã + bobina Qi' });
    add(R, pecaModelo(M('skate_borda'), cromo), R.grupo, 0, { nome: 'Borda cromada do skate', imprimivel: true, material: 'PLA prata', explode: [0, -35, 0] });
    add(R, pecaModelo(M('skate_almofadas'), plast(0x2f3138)), R.grupo, 0, { nome: 'Encaixes magnéticos do skate', categoria: 'fixacao', spec: '2 placas de aço + bobina Qi 5 V', explode: [0, -15, 0] });
    corpo.position.y = 6.4;
  }
  // pernas e bases (pivôs nas posições absolutas da ficha)
  for (const lado of [-1, 1]) {
    const L = lado < 0 ? 'e' : 'd';
    const P1 = [lado * 13.8, CAB_Y0 + 2, -2.1], P2 = [lado * 20.5, 12.0, -2.1];
    const q = junta(R, `quadril_${L}`, corpo, ...P1, 'y', -35, 35, 260, `quadril ${L === 'e' ? 'esquerdo' : 'direito'} (giro da perna)`);
    add(R, pecaModelo(M('perna_' + L), plast(C.casca), null, P1), q, 3, { nome: `Perna ${L === 'e' ? 'esquerda' : 'direita'} (placa com janela)`, imprimivel: true, material: 'PLA/ABS', explode: [lado * 25, -10, 0], spec: '13,8 × 35 mm de fundo, 44 mm de altura, janela vazada de lado (medido no STL real)' });
    const t = junta(R, `tornozelo_${L}`, q, P2[0] - P1[0], P2[1] - P1[1], P2[2] - P1[2], 'x', -30, 30, 260, `base ${L === 'e' ? 'esquerda' : 'direita'} (sobe/desce)`);
    add(R, pecaModelo(M('pe_base_' + L), plast(C.base), null, P2), t, 4, { nome: `Base reta ${L === 'e' ? 'esquerda' : 'direita'} (placa + bloco do motor)`, imprimivel: true, material: 'PLA/ABS oca 1,6 mm', explode: [lado * 30, -25, 10], spec: 'bloco 31 × 35 × 15 mm sobre a sola de 37 × 39 × 4,6 mm (medido no STL real)' });
    add(R, pecaModelo(M('pe_sola_' + L), plast(C.sola), null, P2), t, 4, { nome: `Sola ${L === 'e' ? 'esquerda' : 'direita'} (borracha + ímã)`, imprimivel: true, material: 'TPU 95A', explode: [lado * 30, -40, 10], spec: 'com 2 ímãs 6×2 mm que grudam no skate' });
    const ledPe = pecaModelo(M('pe_led_' + L), ledAzul, null, P2); add(R, ledPe, t, 4, { nome: `LED da base ${L}`, categoria: 'eletronica', spec: 'LED azul 0603', explode: [lado * 30, -25, 25] });
    add(R, pos(caixa(4, 1.2, 4, 0x111111), 0, -11.6, 15), t, 4, { nome: `Sensor de borda (IR) na base ${L}`, categoria: 'sensor', spec: 'infravermelho reflexivo ITR8307 (anti-queda)', explode: [lado * 30, -40, 20], sensor: 'borda' });
    if (lado > 0) add(R, pos(rot(new THREE.Mesh(new THREE.TorusGeometry(7, 1.2, 8, 24), mat(CORES.cobre, { metal: 0.8 })), Math.PI / 2, 0, 0), 0, -9.5, 2), t, 4,
      { nome: 'Bobina de recarga sem fio (Qi) na base', categoria: 'eletronica', spec: 'receptor Qi 5 V — carrega no skate', explode: [40, -45, 6] });
    // 01/12 (ElectronBot EMO do doug, 30/11): servos em TAMANHO REAL (SG90 23 × 12,2 × 22,7 mm cabe na perna de 13,8 mm); o do quadril em pé com o eixo para cima
    // (dentro da perna), o do tornozelo deitado com o eixo para dentro, na altura do eixo do tornozelo; eixo de 3 mm atravessa a perna (como no ElectronBot).
    const sq = servo(`Servo do quadril ${L}`, CORES.servo_preto, 'SG90/MG90D 23 × 12,2 × 22,7 mm, eixo para cima (como no ElectronBot)'); sq.rotation.y = Math.PI / 2; sq.position.set(0, -9, 0); add(R, sq, q, 2, null);
    const st = servo(`Servo do tornozelo ${L}`, CORES.servo_preto, 'SG90/MG90D deitado, eixo para dentro (como no ElectronBot)'); const dd = -lado;
    st.quaternion.setFromRotationMatrix(new THREE.Matrix4().set(0, dd, 0, 0, 0, 0, dd, 0, 1, 0, 0, 0, 0, 0, 0, 1)); st.position.set(lado * 3, 0.3, -5.5); add(R, st, t, 2, null);
    add(R, pos(rot(cilindro(1.5, 1.5, 22, mat(0xc9ccd2, { metal: 0.5, rugosidade: 0.35 }), 12), 0, 0, Math.PI / 2), -lado * 6.7, 0, 0), t, 2, { nome: `Eixo do tornozelo ${L} (pino de 3 mm)`, categoria: 'parafuso', spec: 'pino Ø3 mm atravessa a perna e a base (como no ElectronBot EMO)', explode: [lado * 25, 0, 0] });
    R.juntas[`tornozelo_${L}`].pe = t;
  }
  // cabeça
  const cab = junta(R, 'cabeca', corpo, 0, CAB_Y0, 0, 'z', -12, 12, 120, 'balanço da cabeça (vem das pernas)');
  const D = [0, CAB_Y0, 0];
  const casco = add(R, pecaModelo(M('cabeca_casca'), plast(C.casca), null, D), cab, 1, { nome: 'Casco da cabeça (frente reta, costas arredondadas)', imprimivel: true, material: 'PLA/ABS oca 1,8 mm', explode: [0, 40, -30], spec: '69 × 65 × 67,6 mm (do STL real), furos dos microfones' });
  sensorToque(R, 'cabeca', [casco]);
  add(R, pecaModelo(M('aro_prateado'), cromo, null, D), cab, 5, { nome: 'Moldura fina do rosto (champanhe, 1,2 mm)', imprimivel: true, material: 'PLA prata ou ABS cromado', explode: [0, 0, 40], spec: '58 × 55 mm, janela 55,6 × 52,6 mm' });
  // tela curva por trás do vidro (o rosto é desenhado nela)
  const ro = new Rosto('emo', 512, 492); R.rostos.push(ro);
  const tex = new THREE.CanvasTexture(ro.canvas); tex.colorSpace = THREE.SRGBColorSpace;
  const RC = 170, w = 51.0 / RC, h = 42.7 / RC;      // 30/11: painel de vidro preto do STL real: 53,4 × 45,1 mm, a tela cobre quase tudo
  const telaM = new THREE.Mesh(new THREE.SphereGeometry(RC - 0.6, 32, 24, Math.PI / 2 - w / 2, w, Math.PI / 2 - h / 2, h), new THREE.MeshBasicMaterial({ map: tex, toneMapped: false, alphaMap: cantosRedondos(256, 246, 82), alphaTest: 0.5 }));   // 30/11: cantos da tela arredondados como o vidro
  telaM.position.set(0, CY - CAB_Y0, FRENTE + 3.7 - RC); telaM.userData.textura = tex;
  R.telas.push({ grupo: telaM, malha: telaM, textura: tex });
  add(R, telaM, cab, 5, { nome: 'Tela do rosto (embutida, levemente curva)', categoria: 'tela', spec: 'IPS colorida ~2" (proposta: ST7789 240×280 curvada no vidro)', explode: [0, 0, 30] });
  const vidroMat = new THREE.MeshPhysicalMaterial({ color: 0x0b0d10, transparent: true, opacity: 0.32, roughness: 0.05, metalness: 0.0, clearcoat: 1.0, clearcoatRoughness: 0.03 });
  add(R, pecaModelo(M('vidro_frontal'), vidroMat, null, D), cab, 6, { nome: 'Camada de plástico frontal (vidro curvo)', categoria: 'casca', material: 'acrílico fumê 1,5 mm termoformado', explode: [0, 0, 55], spec: 'raio de curva 170 mm' });
  add(R, pecaModelo(M('camera_lente'), mat(0x050608, { rugosidade: 0.05, metal: 0.4 }), null, D), cab, 6, { nome: 'Câmera HD (pontinho sob a película preta)', categoria: 'sensor', spec: 'câmera 2 MP de reconhecimento de rosto (proposta: OV2640)', explode: [0, 10, 50] });
  // fone de ouvido
  add(R, pecaModelo(M('fone_arco'), plast(C.fone), null, D), cab, 7, { nome: 'Arco do fone (faixa achatada em curva perfeita)', imprimivel: true, material: 'PLA/PETG', explode: [0, 30, 0], spec: 'superelipse n=3,2, faixa 10 × 3,6 mm' });
  add(R, pecaModelo(M('fone_faixas_verdes'), plast(C.verde), null, D), cab, 7, { nome: 'Faixa verde-água do arco (esquerda)', imprimivel: true, material: 'PLA verde-água', explode: [-10, 35, 0] });
  add(R, pecaModelo(M('fone_faixas_verdes_2'), plast(C.verde), null, D), cab, 7, { nome: 'Faixa verde-água do arco (direita)', imprimivel: true, material: 'PLA verde-água', explode: [10, 35, 0] });
  for (const L of ['e', 'd']) {
    const lado = L === 'e' ? -1 : 1;
    add(R, pecaModelo(M('fone_concha_' + L), plast(C.fone), null, D), cab, 7, { nome: `Concha do fone ${L === 'e' ? 'esquerda' : 'direita'} (3 aros)`, imprimivel: true, material: 'PLA/PETG', explode: [lado * 35, 0, 0], spec: 'Ø29,6 × 11,4 mm' });
    add(R, pecaModelo(M('fone_miolo_' + L), plast(C.miolo), null, D), cab, 7, { nome: `Miolo da concha ${L}`, imprimivel: true, material: 'PLA', explode: [lado * 45, 0, 0] });
    const anel = pecaModelo(M('fone_anel_led_' + L), led.clone(), null, D);
    add(R, anel, cab, 7, { nome: `Anel de LED do fone ${L === 'e' ? 'E' : 'D'}`, categoria: 'eletronica', spec: 'anel de 12 LEDs WS2812-2020 com difusor', explode: [lado * 50, 0, 0] });
    R.luzesGrupo = (R.luzesGrupo || []).concat(anel);
  }
  // por dentro (raio-X) — dentro do casco novo
  add(R, pos(rot(placa(50, 40, 'Placa principal (processador com rede neural 1,2 TOPS)', CORES.pcb_verde, [[0, 0, 12, 12], [-14, 10, 8, 6], [14, -10, 6, 6]], 'SoC não divulgado pela Living.AI; proposta: ESP32-S3 + coprocessador K210'), Math.PI / 2, 0, 0), 0, CY - CAB_Y0, 22), cab, 2, { explode: [0, 0, 25] });
  add(R, pos(placa(36, 20, 'Placa de 4 microfones (localiza o som)', CORES.pcb_verde, [[-12, 0, 3, 3], [12, 0, 3, 3], [0, 6, 3, 3], [0, -6, 3, 3]], 'matriz de 4 microfones MEMS'), 0, 60, -6), cab, 2, { explode: [0, 35, 0] });
  add(R, pos(caixa(30, 0.3, 26, mat(CORES.cobre, { metal: 0.8 })), 0, 62.6, -4), cab, 2, { nome: 'Sensor de toque da cabeça (placa capacitiva)', categoria: 'sensor', spec: 'cobre adesivo + chip TTP223', sensor: 'cabeca', explode: [0, 45, 0] });
  add(R, pos(bateriaLipo(50, 6, 34, 'Bateria LiPo 603450', '3,7 V 1200 mAh (KYS 603450, alta descarga)'), 0, 8, -6), cab, 2, { explode: [0, -15, -35] });
  add(R, pos(rot(altoFalante(20, 4, 'Alto-falante', '20 mm 1 W'), Math.PI / 2, 0, 0), 0, 32, -27), cab, 2, { explode: [0, 0, -40] });
  for (const [x, y] of [[-14, 14], [14, 14], [-14, 50], [14, 50]])
    add(R, pos(rot(parafuso(1.7, 5), -Math.PI / 2, 0, 0), x, y, -30.2), cab, 7, null).userData.peca.explode = [x * 0.6, 0, -55];
  R.capacidades = [
    ['andar', 'Andar pela mesa sem cair (sensores de borda)', 'v05 5:35; site Living.AI'],
    ['dancar', 'Dançar quando ouve música', 'v03 7:38; v05 5:35'],
    ['magica', 'Show de mágica', 'v02 7:04'],
    ['pato', 'Imitar um patinho', 'v02 7:51'],
    ['voltar_casa', 'Voltar sozinho para a base (luz verde) e carregar', 'v02 9:17; v03 10:19'],
    ['aniversario', 'Comemorar aniversário com bolo e música (sopra a vela)', 'v05 5:20; site'],
    ['tempo', 'Mostrar o tempo no rosto', 'site Living.AI'],
    ['foto', 'Tirar foto', 'site Living.AI'],
    ['velha', 'Jogo da velha na tela', 'v03 7:38'],
    ['piada', 'Contar piada / animar quando você está triste', 'v03 2:40'],
    ['conta', 'Responder conta (no vídeo errou a raiz de 75; aqui acerta: 8,66)', 'v03 2:40 (melhoria)'],
    ['baleado', 'Cena do tiro na tela (marca de bala, olhos caídos)', 'TikTok / foto do doug'],
    ['sacudir', 'Fica bravo quando é sacudido', 'v03 5:30'],
    ['carinho', 'Reage ao carinho na cabeça', 'site Living.AI'],
    ['som', 'Vira para o lado do som (4 microfones)', 'site Living.AI'],
    ['doente', 'Fica doente, espirra e melhora com cuidado', 'site Living.AI'],
    ['dormir', 'Dormir e acordar', 'v02'],
    ['luz', 'Acender a luminária', 'v02 2:44'],
  ];
  R.passos = [
    ['Imprimir as peças', 'Casco da cabeça (oco 1,8 mm), aro cromado, arco e conchas do fone, faixas verde-água, pernas e bases (ocas 1,6 mm), solas em TPU' + (branco ? '.' : ', tábua e borda do skate.')],
    ['Eletrônica da cabeça', 'Placa principal atrás da tela, placa de 4 microfones no topo, sensor de toque colado por dentro do topo, bateria 603450 embaixo e alto-falante atrás.'],
    ['Servos do quadril', 'Os dois servos do quadril ficam na base da cabeça com o eixo para baixo: giram cada perna para os lados.'],
    ['Pernas', 'Encaixe cada coluna no eixo do servo do quadril e prenda com o parafuso do braço do servo.'],
    ['Bases', 'O servo da base fica no bloco e levanta a placa. Cole a sola de TPU com os ímãs, o LED, o sensor de borda e a bobina Qi na base direita.'],
    ['Tela e vidro', 'Tela curva atrás da janela, aro cromado por cima e o vidro curvo fumê por fora; a câmera entra na gota do topo.'],
    ['Fone de ouvido', 'Anéis de LED nas conchas, miolos por cima, arco em curva por cima da cabeça e as 2 faixas verde-água.'],
    ['Fechar', 'Tampa de trás com 4 parafusos M1,7×5; calibrar os 4 servos com o EMO em pé' + (branco ? '.' : ' e encostar as bases no skate (ímã).')],
  ];
  R.stlFicha = 'SAIDA\\STL_impressao\\emo';
  R.pernas = { tipo: 'emo' };
  return R;
}

// ================================================================ 2. Eilik (Energize Lab)
function eilik(variante = 'branco') {
  // v2 (17/11): peças modeladas no SCAN3D pela ficha modelagem\ficha_eilik.py (corpo em ovo medido na foto do doug,
  // viseira oval grande, gola com a gota no peito, bracinhos curvos que só giram no ombro; DQ com parafusadeira e espátula).
  const dq = variante === 'dq';
  const R = novoRobo(dq ? 'eilik_dq' : 'eilik', {
    nome: dq ? 'Eilik DQ (Desert Quester)' : 'Eilik', fabricante: 'Energize Lab', tipo: 'comercial',
    medidas: { l: 108, p: 105, a: 133, peso: 230, fonte: 'ficha Energize Lab (108×105×133 mm, 230 g); forma pela foto do doug' },
    locomocao: 'fixo', estiloRosto: dq ? 'eilik_dq' : 'eilik', voz: 'eilik', personalidade: dq ? 'marrento' : 'brincalhao',
    resumo: dq ? 'Versão aventureira: corpo laranja com alças marrons, botão vermelho, braços mecânicos com parafusadeira e espátula; mesma eletrônica do Eilik.'
      : 'Corpinho em forma de ovo sobre base redonda, cabeça com viseira oval e tela OLED 128×64, dois bracinhos curvos que giram no ombro; 4 servos EM3 (cintura, tronco e braços).',
  });
  const pasta = dq ? 'eilik_dq' : 'eilik_branco';
  const M = n => `/modelos/${pasta}/${n}.visor.json`;
  const C = dq ? { base: 0x3b2a20, corpo: 0xf0a020, gola: 0x5a3a26, orelha: 0xe09018, miolo: 0x5a3a26 }
    : { base: 0xf2f3f4, corpo: 0xf4f5f6, gola: 0x73d6c6, orelha: 0xc9ced3, miolo: 0xf4f5f6 };
  const plast = c => mat(c, { rugosidade: 0.38 });
  const BASE_A = 7, CORPO_Y0 = 7, OMBRO_Y = CORPO_Y0 + 50, CAB_C = [0, CORPO_Y0 + 61 + 24, 1];
  add(R, pecaModelo(M('base'), plast(C.base)), R.corpo, 1, { nome: 'Base redonda (carrega pelo USB-C)', imprimivel: true, material: 'PLA oca 1,6 mm', explode: [0, -30, 0], spec: 'Ø109 × 7 mm' });
  const cintura = junta(R, 'cintura', R.corpo, 0, BASE_A, 0, 'y', -60, 60, 180, 'giro da cintura');
  const tronco = junta(R, 'tronco', cintura, 0, 2, 0, 'x', -18, 18, 150, 'inclinação do tronco');
  const T = [0, BASE_A + 2, 0];
  const corpoM = add(R, pecaModelo(M('corpo'), plast(C.corpo), null, T), tronco, 1, { nome: 'Corpo (casca em forma de ovo)', imprimivel: true, material: 'PLA oca 1,6 mm (lixar e envernizar)', explode: [0, 0, -40], spec: 'Ø56 × 61 mm' });
  sensorToque(R, 'barriga', [corpoM]);
  add(R, pecaModelo(M('gola'), plast(C.gola), null, T), tronco, 1, { nome: dq ? 'Alças marrons (pintura chapada)' : 'Pintura verde-água chapada (gola e gota do peito)', imprimivel: false, material: dq ? 'pintura/adesivo marrom' : 'pintura/adesivo verde-água (sem relevo)', explode: [0, 20, 0] });
  const rotulo = document.createElement('canvas'); rotulo.width = 128; rotulo.height = 48; const rc = rotulo.getContext('2d');
  rc.fillStyle = dq ? '#5a3a26' : '#5a6066'; rc.font = '28px "Segoe UI", sans-serif'; rc.fillText('Eilik', 30, 34);
  const plRotulo = new THREE.Mesh(new THREE.PlaneGeometry(12, 4.5), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(rotulo), transparent: true }));
  plRotulo.position.set(11, 42 + CORPO_Y0 - T[1], 24.1); plRotulo.rotation.y = 0.42; tronco.add(plRotulo);
  if (dq) {
    add(R, pecaModelo(M('botao_vermelho'), mat(0xd02020, { rugosidade: 0.3 }), null, T), tronco, 1, { nome: 'Botão vermelho do peito', imprimivel: true, material: 'PLA vermelho', explode: [-10, 0, 20] });
    add(R, pecaModelo(M('arranhao'), mat(0x4a2a16), null, T), tronco, 1, { nome: 'Marca de arranhão (pintura)', categoria: 'casca', spec: 'acabamento' });
  }
  for (const lado of [-1, 1]) {
    const L = lado < 0 ? 'e' : 'd';
    if (dq) {
      const P1 = [lado * 27, OMBRO_Y + 2, 2];
      const o = junta(R, `braco_${L}`, tronco, P1[0], P1[1] - T[1], P1[2], 'x', -60, 40, 200, `braço mecânico ${L} (sobe/desce na base)`);
      add(R, pecaModelo(M('braco_mecanico_' + L), plast(0xf0a020), null, P1), o, 3, { nome: lado < 0 ? 'Braço mecânico com parafusadeira' : 'Braço mecânico com espátula', imprimivel: true, material: 'PLA laranja + detalhes cinza', explode: [lado * 30, 0, 10] });
      add(R, pos(servo(`Servo do braço ${L}`, CORES.servo_preto, 'servo EM3 com embreagem (proposta: SG90 com embreagem)'), lado * 13, P1[1] - T[1] - 2, -3), tronco, 2, null).scale.setScalar(0.5);   // 30/11: servo fica DENTRO do corpo (não gira com o braço nem aparece por fora)
    } else {
      const P1 = [lado * 19.5, OMBRO_Y + 4, 5];
      const o = junta(R, `braco_${L}`, tronco, P1[0], P1[1] - T[1], P1[2], 'z', -20, 130, 260, `braço ${L === 'e' ? 'esquerdo' : 'direito'} (só gira no ombro)`);
      R.juntas[`braco_${L}`].sinal = lado;
      add(R, pecaModelo(M('braco_' + L), plast(C.corpo), null, P1), o, 3, { nome: `Bracinho curvo ${L === 'e' ? 'esquerdo' : 'direito'}`, imprimivel: true, material: 'PLA branco', explode: [lado * 30, 0, 0], spec: '34 mm, banana achatada' });
      add(R, pecaModelo(M('braco_lado_verde_' + L), plast(C.gola), null, P1), o, 3, { nome: `Lado de dentro verde-água do bracinho ${L}`, imprimivel: true, material: 'PLA verde-água', explode: [lado * 24, 0, 0] });
      add(R, pos(servo(`Servo do braço ${L}`, CORES.servo_preto, 'servo EM3 com embreagem de sobrecarga (proposta: SG90 com embreagem)'), lado * 12, P1[1] - T[1] - 4, -4), tronco, 2, null).scale.setScalar(0.45);   // 30/11: servo dentro do corpo
    }
  }
  add(R, pos(servo('Servo da cintura', CORES.servo_preto, 'servo EM3 (proposta: MG90S)'), 0, 6, 0), tronco, 2, null).scale.setScalar(0.6);
  add(R, pos(servo('Servo do tronco', CORES.servo_preto, 'servo EM3 (proposta: MG90S)'), 0, 20, -6), tronco, 2, null).scale.setScalar(0.6);
  add(R, pos(bateriaLipo(30, 8, 26, 'Bateria LiPo', '3,7 V 450 mAh (~1,5 h de uso)'), 0, 30, -8), tronco, 2, { explode: [0, 0, -35] });
  add(R, pos(rot(placa(34, 30, 'Placa principal (MCU, modelo não divulgado)', CORES.pcb_verde, [[0, 0, 9, 9], [10, 8, 5, 5]], 'proposta ROBOFICINA: ESP32-S3 (Wi-Fi + Bluetooth)'), Math.PI / 2, 0, 0), 0, 30, 12), tronco, 2, { explode: [0, 0, 30] });
  add(R, pos(caixa(16, 0.3, 14, mat(CORES.cobre, { metal: 0.8 })), 0, 30, 21.5), tronco, 2, { nome: 'Sensor de toque da barriga', categoria: 'sensor', sensor: 'barriga', spec: 'pad capacitivo + TTP223', explode: [0, 0, 40] }).rotation.x = Math.PI / 2;
  add(R, pos(caixa(16, 0.3, 14, mat(CORES.cobre, { metal: 0.8 })), 0, 30, -21.5), tronco, 2, { nome: 'Sensor de toque das costas', categoria: 'sensor', sensor: 'costas', spec: 'pad capacitivo + TTP223', explode: [0, 0, -45] }).rotation.x = Math.PI / 2;
  add(R, pos(rot(altoFalante(18, 4, 'Alto-falante 3 W', '3 W'), Math.PI / 2, 0, 0), 0, 12, -18), tronco, 2, { explode: [0, -10, -40] });
  add(R, pos(cilindro(1.2, 1.2, 1.5, 0x111111), -2, 22, 26.2), tronco, 4, { nome: 'Sensor infravermelho (pontinho da barriga)', categoria: 'sensor', spec: 'IR de presença', explode: [0, 30, 40] }).rotation.x = Math.PI / 2;
  // cabeça (presa no tronco)
  const cab = new THREE.Group(); tronco.add(cab);
  const cabM = add(R, pecaModelo(M('cabeca'), plast(C.corpo), null, T), cab, 4, { nome: 'Cabeça (capacete)', imprimivel: true, material: 'PLA oca 1,6 mm', explode: [0, 45, 0], spec: '59 × 53 × 55 mm' });
  sensorToque(R, 'cabeca', [cabM]);
  add(R, pecaModelo(M('viseira'), mat(0x07090c, { rugosidade: 0.06, metal: 0.35 }), null, T), cab, 4, { nome: 'Viseira preta oval (acrílico curvo)', categoria: 'casca', material: 'acrílico preto brilhante termoformado', explode: [0, 45, 25] });
  add(R, pecaModelo(M('topete'), plast(C.gola), null, T), cab, 4, { nome: dq ? 'Faixa marrom do topo' : 'Topete verde-água', imprimivel: true, material: 'PLA', explode: [0, 70, 0] });
  for (const L of ['e', 'd']) {
    add(R, pecaModelo(M('orelha_' + L), plast(C.orelha), null, T), cab, 4, { nome: `Orelha ${L === 'e' ? 'E' : 'D'} (disco)`, imprimivel: true, material: 'PLA', explode: [(L === 'e' ? -1 : 1) * 25, 45, 0] });
    add(R, pecaModelo(M('orelha_miolo_' + L), plast(C.miolo), null, T), cab, 4, { nome: `Miolo da orelha ${L}`, imprimivel: true, material: 'PLA', explode: [(L === 'e' ? -1 : 1) * 32, 45, 0] });
  }
  // tela OLED desenhada num pedaço de esfera colado na viseira (oval, fora fica transparente)
  const roE = new Rosto(dq ? 'eilik_dq' : 'eilik', 512, 384); roE.mascaraElipse = true; R.rostos.push(roE);
  const texE = new THREE.CanvasTexture(roE.canvas); texE.colorSpace = THREE.SRGBColorSpace;
  const rr = 30.25, w = 44 / rr, h = 33 / (rr * 0.9);
  const telaCurva = new THREE.Mesh(new THREE.SphereGeometry(rr, 48, 24, Math.PI / 2 - w / 2, w, Math.PI / 2 - h / 2 + 0.07, h),
    new THREE.MeshBasicMaterial({ map: texE, toneMapped: false, transparent: true }));
  telaCurva.scale.set(1, 0.9, 0.94); telaCurva.position.set(CAB_C[0], CAB_C[1] - T[1], CAB_C[2]); telaCurva.userData.textura = texE;
  R.telas.push({ grupo: telaCurva, malha: telaCurva, textura: texE });
  add(R, telaCurva, cab, 5, { nome: 'Tela OLED do rosto (atrás da viseira)', categoria: 'tela', spec: 'OLED 1,54" 128×64 (SSD1309)', explode: [0, 45, 45] });
  R.capacidades = [
    ['carinho', 'Carinho na cabeça: fica feliz', 'v05 7:01'],
    ['barriga', 'Toque na barriga: cócegas', 'v05 7:01'],
    ['costas', 'Toque nas costas: relaxa', 'v05 7:01'],
    ['sacudir', 'Fica bravo se for sacudido', 'v05 7:10'],
    ['levantar', 'Morre de medo de altura quando tirado da mesa', 'v05 7:10'],
    ['dupla', 'Dois Eiliks conversam e brigam sozinhos', 'v05 7:15; v10 1:25'],
    ['rir', 'Gargalhada (olhinhos fechados e boca aberta)', 'foto do doug'],
    ['dancar', 'Dança', 'v10 1:25'],
    ['jogo', 'Minijogos', 'v10 1:25'],
    ['tedio', 'Parado, ele se entretém sozinho', 'v10 1:25'],
    ['humor', 'Dias bons e dias ranzinzas (humor muda)', 'v05 7:05; v10'],
    ['ouvir', 'Fica atento quando alguém fala perto', 'v10 1:25'],
    ['dormir', 'Dormir', 'loja Energize Lab'],
  ];
  R.passos = [
    ['Imprimir', 'Base, corpo, gola, cabeça, topete, orelhas e bracinhos (ocos 1,6 mm onde marcado). Viseira em acrílico termoformado.'],
    ['Servos', 'Servo da cintura preso na base (eixo para cima); servo do tronco acima dele; um servo em cada ombro (os bracinhos só giram ali).'],
    ['Eletrônica', 'Bateria 450 mAh nas costas, placa principal na frente, pads de toque por dentro da barriga e das costas, alto-falante embaixo, IR no pontinho da barriga.'],
    ['Bracinhos', 'Encaixe cada bracinho curvo no eixo do servo do ombro.'],
    ['Cabeça', 'Tela OLED atrás da viseira; pad de toque no topo; orelhas nos lados.'],
    ['Fechar', 'Encaixe a cabeça no tronco e a gola por cima.'],
  ];
  R.stlFicha = 'SAIDA\\STL_impressao\\' + pasta;
  return R;
}

// ================================================================ 3. AIBI Pocket (Living.AI)
function aibi() {
  // v2 (17/11): peças do SCAN3D pela ficha modelagem\ficha_aibi.py (cabeça TVzinha com ressalto da câmera, pescoço curto,
  // corpinho com 2 abas de capuz e USB-C, dock com faixa azul).
  const R = novoRobo('aibi', {
    nome: 'AIBI Pocket', fabricante: 'Living.AI', tipo: 'comercial',
    medidas: { l: 37, p: 30, a: 64, peso: 46, fonte: '≈ caixa de fósforos; 46 g (guia Keyi); forma pelos quadros do v04 e v05' },
    locomocao: 'bolso', estiloRosto: 'aibi', voz: 'aibi', personalidade: 'carinhoso',
    resumo: 'Bichinho de bolso: cabeça-tela que gira e inclina (câmera no ressalto do topo), corpinho com abas e ímã para prender na roupa, base de carga redonda.',
  });
  const M = n => `/modelos/aibi/${n}.visor.json`;
  const plast = c => mat(c, { rugosidade: 0.34 });
  const DOCK_A = 9.5, CORPO_Y0 = 8.5, CY = CORPO_Y0 + 12;
  add(R, pecaModelo(M('dock'), plast(0xf3f4f6)), R.corpo, 1, { nome: 'Base de carga (dock)', imprimivel: true, material: 'PLA oca 1,6 mm', explode: [0, -20, 0], spec: 'Ø46 × 9,5 mm' });
  const faixa = add(R, pecaModelo(M('dock_faixa_azul'), mat(0x8fc7f0, { emissivo: 0x4aa0e0, brilho: 0.6 })), R.corpo, 1, { nome: 'Faixa de luz da base', categoria: 'eletronica', spec: 'LED RGB com difusor', explode: [0, -15, 0] });
  const corpoM = add(R, pecaModelo(M('corpo'), plast(0xf4f5f7)), R.corpo, 1, { nome: 'Corpo (estojo)', imprimivel: true, material: 'PLA oca 1,4 mm', explode: [0, 0, -20], spec: '27 × 24 × 22 mm' });
  sensorToque(R, 'barriga', [corpoM]);
  for (const L of ['e', 'd']) add(R, pecaModelo(M('aba_' + L), plast(0xeceef1)), R.corpo, 3, { nome: `Aba da frente ${L === 'e' ? 'E' : 'D'} (capuz)`, imprimivel: true, explode: [(L === 'e' ? -1 : 1) * 10, 0, 10] });
  add(R, pecaModelo(M('usb_c'), mat(0x1a1a1a)), R.corpo, 3, { nome: 'Porta USB-C', categoria: 'eletronica', spec: 'carga 5 V', explode: [0, -5, 15] });
  add(R, pos(ima(8, 2), 0, CY, -10.4), R.corpo, 2, { explode: [0, 0, -18] }).rotation.x = Math.PI / 2;
  add(R, pos(bateriaLipo(16, 5, 12, 'Bateria LiPo', '3,7 V ~300 mAh (não divulgada; 2–4 h)'), 0, CY - 2, -2), R.corpo, 2, { explode: [0, -10, -20] });
  add(R, pos(motorN20(30), 0, CY + 4, -2), R.corpo, 2, null).scale.setScalar(0.45);
  const P1 = [0, CORPO_Y0 + 24, -5];
  const giro = junta(R, 'pescoco_giro', R.corpo, ...P1, 'y', -90, 90, 200, 'giro da cabeça (pan)');
  add(R, pecaModelo(M('pescoco'), plast(0xdcdfe4), null, P1), giro, 4, { nome: 'Pescoço giratório', imprimivel: true, explode: [0, 8, 0] });
  const P2 = [0, P1[1] + 3, -5];
  const incl = junta(R, 'cabeca_inclina', giro, 0, 3, 0, 'x', -30, 25, 160, 'inclinação da cabeça (tilt)');
  const cab = add(R, pecaModelo(M('cabeca'), plast(0xf4f5f7), null, P2), incl, 4, { nome: 'Cabeça (TVzinha)', imprimivel: true, material: 'PLA oca 1,4 mm', explode: [0, 25, 0], spec: '36,5 × 21 × 30 mm' });
  sensorToque(R, 'cabeca', [cab]);
  add(R, pecaModelo(M('vidro'), mat(0x07090c, { rugosidade: 0.06, metal: 0.35 }), null, P2), incl, 5, { nome: 'Vidro preto da frente', categoria: 'casca', material: 'acrílico preto', explode: [0, 25, 20] });
  add(R, pecaModelo(M('camera'), mat(0x050505, { rugosidade: 0.1 }), null, P2), incl, 5, { nome: 'Câmera de reconhecimento facial (no ressalto)', categoria: 'sensor', spec: 'câmera no topo (gira com a cabeça)', explode: [0, 40, 10] });
  const CABC = [0, CORPO_Y0 + 24 + 3.2 + 10.5, 2.0];
  const ro = new Rosto('aibi', 448, 240); ro.mascaraRaio = 70; R.rostos.push(ro);
  const tex = new THREE.CanvasTexture(ro.canvas); tex.colorSpace = THREE.SRGBColorSpace;
  const tl = new THREE.Mesh(new THREE.PlaneGeometry(31.5, 16.8), new THREE.MeshBasicMaterial({ map: tex, toneMapped: false, transparent: true }));
  tl.position.set(0, CABC[1] - 0.4 - P2[1], CABC[2] + 15 + 0.35 - P2[2]); tl.userData.textura = tex;
  R.telas.push({ grupo: tl, malha: tl, textura: tex });
  add(R, tl, incl, 5, { nome: 'Tela do rosto', categoria: 'tela', spec: 'tela colorida ~1,3" (proposta: ST7789 240×135)', explode: [0, 25, 25] });
  add(R, pos(placa(22, 18, 'Placa principal', CORES.pcb_verde, [[0, 0, 6, 6]], 'não divulgada; proposta: ESP32-S3 mini + radar 24 GHz'), 0, CABC[1] - P2[1], CABC[2] - 8 - P2[2]), incl, 2, { explode: [0, 25, -25] }).rotation.x = Math.PI / 2;
  add(R, pos(motorN20(30), 8, 2, 0), incl, 2, null).scale.setScalar(0.45);
  R.luzes.push(faixa);
  R.capacidades = [
    ['acordar', 'Acorda com carinho na cabeça', 'v04 1:10'],
    ['carinho', 'Muitas reações ao toque na cabeça', 'v04 1:15'],
    ['toque_duplo', 'Toque duplo: fica irritado e solta raios/bolas de fogo', 'v04 1:20'],
    ['sacudir', 'Sacudido com força: vomita arco-íris', 'v04 1:25'],
    ['virar', 'De cabeça para baixo: reclama', 'v04 1:30'],
    ['hora', 'Diz a hora', 'v04 2:10'], ['tempo', 'Diz o tempo', 'v04 2:05'], ['timer', 'Timer', 'v04 2:15'], ['foto', 'Tira foto', 'v04 2:20'],
    ['cantar', 'Canta e dança (gira)', 'v04 2:40; v03 7:38'],
    ['passeio', 'Passeio no bolso: olha tudo ao redor, conta passos', 'v04 3:00'],
    ['moedas', 'Passos viram moedas e moedas compram comida (donut 2, estrela 1)', 'v04 4:00; 10:40'],
    ['fantasia', 'Fantasias: roupão de mago e orelhas de coelho (animação de coelho)', 'v04 5:30'],
    ['luminaria', 'Acende e apaga a luminária-estrela', 'v04 6:20'],
    ['tarot', 'Lê cartas de tarô', 'v04 4:50'],
    ['briga_emo', 'Briga com o EMO, faz as pazes e dançam juntos', 'v04 7:00'],
    ['lembrete', 'Despertador e lembrete de remédio', 'v05 2:26'],
  ];
  R.passos = [
    ['Imprimir', 'Dock, corpo, abas, pescoço e cabeça (bico 0,2 mm, camada 0,08 mm: peças pequenas). Vidro em acrílico.'],
    ['Corpo', 'Bateria, ímã nas costas e motor do giro dentro do corpo; USB-C embaixo da frente; abas coladas.'],
    ['Cabeça', 'Motor de inclinação, placa principal, câmera no ressalto do topo e a tela atrás do vidro.'],
    ['Juntar', 'Encaixe a cabeça no pescoço giratório.'],
  ];
  R.stlFicha = 'SAIDA\\STL_impressao\\aibi';
  return R;
}

// ================================================================ 4. Loona (KEYi Tech)
function loona() {
  // v2 (17/11): peças do SCAN3D pela ficha modelagem\ficha_loona.py. Pose sentada (como nas fotos 9 e 10): cabeça-capacete
  // com rosto preto oval, orelhas que GIRAM na base, rodas grandes nos braços da frente e menores atrás; para andar ela deita
  // para a frente girando em volta do eixo de trás (junta "corpo_inclina").
  const R = novoRobo('loona', {
    nome: 'Loona', fabricante: 'KEYi Tech', tipo: 'comercial',
    medidas: { l: 210, p: 172, a: 172, peso: 1100, fonte: 'ficha KEYi Tech (21 × 17,2 × 17,2 cm deitada, 1,1 kg); forma pelos quadros do v05/v10' },
    locomocao: 'rodas', estiloRosto: 'loona', voz: 'loona', personalidade: 'brincalhao',
    resumo: 'Pet de chão: senta para conversar e carregar; deita para a frente e anda nas 4 rodas. Rosto preto oval (LCD 2,4"), orelhas giratórias, sensor ToF no peito e sensores laterais.',
  });
  const M = n => `/modelos/loona/${n}.visor.json`;
  const plast = c => mat(c, { rugosidade: 0.45 });
  const pneu = mat(0xa19e9a, { rugosidade: 0.7 }), cubo = mat(0xe4e2df, { rugosidade: 0.35, metal: 0.1 });   // 01/12: rodas cinza-claras como nas fotos (eram escuras)
  const EIXO = [0, 23, -30];
  for (const lado of [-1, 1]) {           // rodas de trás ficam no chão (fora da junta que deita)
    const L = lado < 0 ? 'e' : 'd';
    const r = new THREE.Group(); r.position.set(lado * 31, 23, -30); R.corpo.add(r); R.rodas.push(r);
    add(R, pecaModelo(M('roda_tras_' + L), pneu, null, [lado * 31, 23, -30]), r, 2, { nome: `Roda de trás ${L}`, categoria: 'motor', spec: 'Ø46 × 18 mm, livre', explode: [lado * 40, -10, 0] });
    add(R, pecaModelo(M('cubo_tras_' + L), cubo, null, [lado * 31, 23, -30]), r, 2, null);
  }
  const deita = junta(R, 'corpo_inclina', R.corpo, ...EIXO, 'x', 0, 62, 70, 'deitar para andar (gira no eixo de trás)');
  const D = EIXO;
  const tronco = add(R, pecaModelo(M('tronco'), plast(0xe2e4e8), null, D), deita, 1, { nome: 'Tronco (casca)', imprimivel: true, material: 'PETG oca 2 mm', explode: [0, 0, -40], spec: '64 × 58 × 60 mm' });
  sensorToque(R, 'costas', [tronco]);
  add(R, pecaModelo(M('sensor_frente'), mat(0x15171b, { rugosidade: 0.1 }), null, D), deita, 1, { nome: 'Sensor 3D ToF do peito (distância/obstáculos)', categoria: 'sensor', spec: 'ToF 3D + microfone', explode: [0, 0, 30] });
  for (const lado of [-1, 1]) {
    const L = lado < 0 ? 'e' : 'd';
    add(R, pecaModelo(M('sensor_lado_' + L), mat(0x15171b, { rugosidade: 0.1 }), null, D), deita, 1, { nome: `Sensor lateral ${L} (infravermelho de borda)`, categoria: 'sensor', spec: 'IR anti-queda', explode: [lado * 20, 0, 0] });
    add(R, pecaModelo(M('perna_' + L), plast(0xd9dce0), null, D), deita, 2, { nome: `Perna de trás ${L}`, imprimivel: true, material: 'PETG oca', explode: [lado * 25, -10, -10] });
    const om = [lado * 33, 88, 0];
    const o = junta(R, `pata_${L}d`, deita, om[0] - D[0], om[1] - D[1], om[2] - D[2], 'x', -60, 40, 150, `braço ${L} (roda da frente)`);
    add(R, pecaModelo(M('braco_' + L), plast(0xd9dce0), null, om), o, 3, { nome: `Braço da frente ${L}`, imprimivel: true, material: 'PETG oca', explode: [lado * 30, 0, 20] });
    const ro = [lado * 45, 50, 20];
    const rg = new THREE.Group(); rg.position.set(ro[0] - om[0], ro[1] - om[1], ro[2] - om[2]); o.add(rg); R.rodas.push(rg);
    add(R, pecaModelo(M('roda_frente_' + L), pneu, null, ro), rg, 2, { nome: `Roda da frente ${L} com motor brushless`, categoria: 'motor', spec: 'Ø54 × 21 mm, motor brushless de rotor externo', explode: [lado * 40, -10, 0] });
    add(R, pecaModelo(M('cubo_frente_' + L), cubo, null, ro), rg, 2, null);
  }
  const PESC = [0, 96, -2];
  const giro = junta(R, 'cabeca_giro', deita, PESC[0] - D[0], PESC[1] - D[1], PESC[2] - D[2], 'y', -45, 45, 150, 'giro da cabeça');
  const incl = junta(R, 'cabeca_inclina', giro, 0, 0, 0, 'x', -20, 25, 120, 'inclinação da cabeça');
  const cab = add(R, pecaModelo(M('cabeca'), plast(0xe7e9ec), null, PESC), incl, 4, { nome: 'Cabeça (capacete)', imprimivel: true, material: 'PETG oca 2 mm', explode: [0, 45, 20], spec: '92 × 80 × 84 mm' });
  sensorToque(R, 'cabeca', [cab]);
  add(R, pecaModelo(M('rosto_vidro'), mat(0x06070a, { rugosidade: 0.06, metal: 0.3 }), null, PESC), incl, 5, { nome: 'Vidro preto oval do rosto', categoria: 'casca', material: 'acrílico preto termoformado', explode: [0, 45, 50] });
  for (const lado of [-1, 1]) {
    const L = lado < 0 ? 'e' : 'd';
    const base = [lado * 30, 128 + 35, 4 - 8];
    const o = junta(R, `orelha_${L}`, incl, base[0] - PESC[0], base[1] - PESC[1], base[2] - PESC[2], 'y', -90, 90, 300, `orelha ${L} (gira na base)`);
    add(R, pecaModelo(M('orelha_' + L), plast(0xe7e9ec), null, base), o, 6, { nome: `Orelha ${L} (giratória)`, imprimivel: true, explode: [lado * 25, 35, 0] });
    add(R, pecaModelo(M('orelha_base_' + L), plast(0xa9aeb5), null, base), o, 6, { nome: `Eixo da orelha ${L}`, imprimivel: true, explode: [lado * 25, 25, 0] });
    add(R, pos(servo(`Motor da orelha ${L}`, CORES.servo_preto, 'motor DC escovado com redução + encoder'), 0, -8, 0), o, 2, null).scale.setScalar(0.4);
  }
  const ro = new Rosto('loona', 512, 430); ro.mascaraElipse = true; R.rostos.push(ro);
  const tex = new THREE.CanvasTexture(ro.canvas); tex.colorSpace = THREE.SRGBColorSpace;
  const rr = 47.2, w = 70 / rr, h = 58 / (rr * 0.9);
  const tela = new THREE.Mesh(new THREE.SphereGeometry(rr, 48, 32, Math.PI / 2 - w / 2, w, Math.PI / 2 - h / 2 - 0.02, h), new THREE.MeshBasicMaterial({ map: tex, toneMapped: false, transparent: true }));
  tela.scale.set(1.0, 0.9, 1.0); tela.position.set(0, 129 - PESC[1], 4 - PESC[2]); tela.userData.textura = tex;
  R.telas.push({ grupo: tela, malha: tela, textura: tex });
  add(R, tela, incl, 5, { nome: 'Tela LCD do rosto', categoria: 'tela', spec: 'LCD 2,4" (320×240) atrás do vidro', explode: [0, 45, 60] });
  add(R, pos(camera('Câmera RGB 720p', 'HD 720p'), 0, 152 - PESC[1], 36 - PESC[2]), incl, 5, { explode: [0, 60, 50] }).rotation.x = Math.PI / 2;
  add(R, pos(placa(60, 50, 'Placa principal (4 núcleos A53 + BPU 5 TOPS)', CORES.pcb_verde, [[0, 0, 14, 14], [-18, 12, 8, 8], [16, -12, 10, 6]], 'quad-core Cortex-A53 1,5 GHz + BPU dual 5 TOPS'), 0, 128 - PESC[1], -14 - PESC[2]), incl, 2, { explode: [0, 50, -30] }).rotation.x = Math.PI / 2;
  add(R, pos(bateriaLipo(50, 18, 40, 'Bateria de lítio', '7,4 V ~2.500 mAh (proposta; não divulgada)'), 0, 70 - D[1], -10 - D[2]), deita, 2, { explode: [0, -20, -50] });
  add(R, pos(placa(30, 20, 'IMU (acelerômetro + giroscópio 3 eixos)', CORES.pcb_azul, [[0, 0, 4, 4]], 'MPU-6050 ou similar'), 0, 90 - D[1], -4 - D[2]), deita, 2, { explode: [0, -5, 0] });
  R.capacidades = [
    ['andar', 'Deita e corre pela casa sozinha', 'v05 3:37'],
    ['bola', 'Persegue brinquedos (bola)', 'v05 3:37'],
    ['gesto', 'Reconhece gestos com a câmera', 'v05 3:42'],
    ['cachorro', 'Reações de cachorrinho/gatinho carente', 'v05 3:47'],
    ['conversa', 'Conversa por voz', 'v05 3:52'],
    ['vigiar', 'Monitor de segurança: câmera controlada pelo celular', 'v05 3:56'],
    ['seguir_olhos', 'Segue você com os olhos e inclina a cabeça', 'v10 3:04'],
    ['chegou', 'Fica empolgada quando você volta', 'v10 3:04'],
    ['orelhas', 'Gira as orelhas', 'quadros v05'],
    ['carregar_loona', 'Senta na base para carregar', 'v05 q_0097'],
  ];
  R.passos = [
    ['Imprimir', 'Cabeça, tronco, braços e pernas (PETG ocos), orelhas e eixos; cubos das rodas. Vidro do rosto em acrílico.'],
    ['Rodas', 'Motores brushless de rotor externo nas rodas da frente; rodas de trás livres no eixo traseiro (onde ela gira para deitar).'],
    ['Tronco', 'Bateria, IMU, sensor ToF no peito e sensores IR nas laterais; servo de deitar no eixo traseiro.'],
    ['Braços', 'Braços da frente nos servos dos ombros (levantam as rodas como patas).'],
    ['Cabeça', 'Placa principal, câmera, tela 2,4" atrás do vidro e os dois motores das orelhas giratórias.'],
  ];
  R.stlFicha = 'SAIDA\\STL_impressao\\loona';
  return R;
}

// ================================================================ 5. LOOI (TangibleFuture)
function looi() {
  // v2 (17/11): peças do SCAN3D pela ficha modelagem\ficha_looi.py: tanquinho com esteiras, barra de luz, torre atrás com
  // faixa azul e o disco magnético inclinado (plataforma de encaixe) que mexe; o celular encaixa no disco.
  const R = novoRobo('looi', {
    nome: 'LOOI', fabricante: 'TangibleFuture', tipo: 'comercial',
    medidas: { l: 110, p: 98, a: 110, peso: 385, fonte: 'ficha (110 × 98 × 110 mm, 385 g, bateria 6.000 mAh); forma pelos quadros do v05' },
    locomocao: 'rodas', estiloRosto: 'looi', voz: 'looi', personalidade: 'timido',
    resumo: 'Base tipo tanquinho com esteiras; atrás, uma torre com disco magnético inclinado (MagSafe + carga 10 W) onde o celular encaixa e vira rosto, câmera e cérebro.',
  });
  const M = n => `/modelos/looi/${n}.visor.json`;
  const plast = c => mat(c, { rugosidade: 0.5 });
  add(R, pecaModelo(M('base'), plast(0x3a3d43)), R.corpo, 1, { nome: 'Chassi do tanquinho', imprimivel: true, material: 'PETG grafite oca 1,8 mm', explode: [0, -10, 0], spec: '58 × 32 × 80 mm' });
  const luz = add(R, pecaModelo(M('barra_luz'), mat(0x5ab8ff, { emissivo: 0x2a90ff, brilho: 1.4 })), R.corpo, 1, { nome: 'Barra de luz frontal', categoria: 'eletronica', spec: 'LED azul com difusor', explode: [0, 0, 20] });
  for (const L of ['e', 'd']) {
    const lado = L === 'e' ? -1 : 1;
    add(R, pecaModelo(M('esteira_' + L), mat(0x1d1f23, { rugosidade: 0.9 })), R.corpo, 2, { nome: `Esteira ${L} (borracha)`, categoria: 'motor', spec: 'esteira de borracha sobre 2 rodas, motor N20 dentro', explode: [lado * 30, 0, 0] });
    add(R, pecaModelo(M('esteira_tampa_' + L), mat(0x8c9198, { metal: 0.4, rugosidade: 0.35 })), R.corpo, 2, { nome: `Tampa cinza da esteira ${L}`, imprimivel: true, explode: [lado * 40, 0, 0] });
    add(R, pos(motorN20(120), lado * 39, 17, -10), R.corpo, 2, null).scale.setScalar(0.7);
  }
  add(R, pecaModelo(M('torre'), plast(0x3f4249)), R.corpo, 3, { nome: 'Torre traseira (plataforma do celular)', imprimivel: true, material: 'PETG oca', explode: [0, 20, -20] });
  add(R, pecaModelo(M('torre_azul'), mat(0x3a8be0, { rugosidade: 0.4 })), R.corpo, 3, { nome: 'Faixa azul da torre (subcamada)', categoria: 'casca', spec: 'acabamento azul', explode: [0, 15, -20] });
  add(R, pos(bateriaLipo(50, 12, 60, 'Bateria LiPo', '6.000 mAh (também carrega o celular sem fio 10 W)'), 0, 12, -4), R.corpo, 2, { explode: [0, -30, 0] });
  add(R, pos(placa(40, 30, 'Placa de controle (motores + Bluetooth)', CORES.pcb_verde, [[0, 0, 7, 7]], 'proposta: ESP32-C3 + driver DRV8833'), 0, 28, 6), R.corpo, 2, { explode: [0, 25, 20] });
  const P1 = [0, 64, -14];
  const pesc = junta(R, 'pescoco', R.corpo, ...P1, 'x', -25, 20, 90, 'inclinação da plataforma do celular');
  add(R, pos(servo('Servo da plataforma', CORES.servo_preto, 'micro servo metálico (proposta: MG90S)'), 0, -6, 0), pesc, 2, null).scale.setScalar(0.7);
  add(R, pecaModelo(M('disco_magnetico'), plast(0x33363c), null, P1), pesc, 4, { nome: 'Disco magnético (MagSafe) com bobina de carga', categoria: 'eletronica', spec: 'ímãs em anel + bobina Qi 10 W', explode: [0, 30, 10] });
  add(R, pecaModelo(M('disco_aro'), mat(0x9aa0a8, { metal: 0.5 }), null, P1), pesc, 4, null);
  // celular encaixado no disco (deitado, como nos quadros)
  const n = new THREE.Vector3(0, Math.sin(12 * Math.PI / 180), Math.cos(12 * Math.PI / 180));
  const centro = new THREE.Vector3(0, 78, -4).addScaledVector(n, 9.5).sub(new THREE.Vector3(...P1));
  const celG = new THREE.Group(); celG.position.copy(centro); celG.rotation.x = -12 * Math.PI / 180; pesc.add(celG);
  const cel = add(R, caixa(147, 71.5, 8, mat(0x0b0c0e, { rugosidade: 0.2, metal: 0.4 }), 9), celG, 6, { nome: 'Celular (o rosto e o cérebro do LOOI)', categoria: 'eletronica', spec: 'iOS 17+ / Android 12+, o seu celular', explode: [0, 40, 40] });
  sensorToque(R, 'cabeca', [cel]);
  const ro = new Rosto('looi', 640, 300); ro.mascaraRaio = 40; R.rostos.push(ro);
  const tex = new THREE.CanvasTexture(ro.canvas); tex.colorSpace = THREE.SRGBColorSpace;
  const tl = new THREE.Mesh(new THREE.PlaneGeometry(139, 64), new THREE.MeshBasicMaterial({ map: tex, toneMapped: false, transparent: true }));
  tl.position.z = 4.05; tl.userData.textura = tex; R.telas.push({ grupo: tl, malha: tl, textura: tex });
  add(R, tl, celG, 6, { nome: 'Tela do celular', categoria: 'tela', spec: 'a tela do seu celular', explode: [0, 40, 45] });
  R.luzes.push(luz);
  // rodas internas giram com o deslocamento (para a simulação)
  R.rodas = [];
  R.capacidades = [
    ['rosto_celular', 'O celular vira o rosto com emoções', 'v05 0:35'],
    ['conversa', 'Conversa (no original, ChatGPT só em inglês; aqui em português)', 'v05 0:45 (melhoria)'],
    ['seguir', 'Segue o movimento e repara quando você chega perto', 'v10 4:26'],
    ['inclinar', 'Inclina a plataforma do celular (acena com a cabeça)', 'quadros v05'],
    ['relogio', 'Relógio de mesa', 'v05 1:01'],
    ['jogos', 'Jogos', 'v05 1:01'],
    ['carregar', 'Base carrega o celular sem fio (10 W)', 'v05 1:01'],
    ['rotina', 'Memória da rotina', 'v05 0:56'],
  ];
  R.passos = [
    ['Imprimir', 'Chassi, torre e tampas das esteiras (PETG). Esteiras de borracha prontas (ou TPU 85A).'],
    ['Motores', 'Dois motores N20 com rodas dentro das esteiras; driver na placa de controle.'],
    ['Bateria', 'Bateria 6.000 mAh no fundo do chassi.'],
    ['Plataforma', 'Servo na torre; disco magnético com bobina Qi no eixo (inclina para a frente e para trás).'],
    ['Celular', 'Encoste o celular no disco (ímã) e abra o aplicativo do rosto.'],
  ];
  R.stlFicha = 'SAIDA\\STL_impressao\\looi';
  return R;
}

// ================================================================ 6. BMO caseiro (Bren Poly, be-more-agent)
function bmo(v = 'bren') {
  // v = 'bren' (BMO do Bren Poly, v07/v08) ou 'brux' (BMO portátil do Brux, v09: caixa funda com mini PC e tela quase quadrada)
  const BRUX = v === 'brux';
  // v2 (17/11): casca do SCAN3D pela ficha modelagem\ficha_bmo.py: caixa + TAMPA da frente presa por ímãs, janela da tela,
  // botões, letras BMO em relevo por fora, ventilação, tampa traseira; braços e pernas com eixo de servo (versão que anda,
  // pedida pelo doug). Olhos abertos por padrão.
  const R = novoRobo('bmo', {
    nome: 'BMO (caseiro do Bren Poly)', fabricante: 'Bren Poly (projeto aberto)', tipo: 'caseiro',
    medidas: { l: 150, p: 82, a: 190, peso: 780, fonte: 'tela Freenove 5" (121×76 mm) + proporção dos quadros do v07' },
    locomocao: 'fixo', estiloRosto: 'bmo', voz: 'bmo', personalidade: 'brincalhao',
    resumo: 'Caixa verde-água impressa em 3D com tampa da frente presa por 16 ímãs, Raspberry Pi 5, tela 5", câmera, microfone e alto-falante USB, botões de videogame (placa própria com Feather 32u4). Nesta versão: braços e pernas com servo.',
    licenca: 'código MIT; caixa e STL originais CC BY-NC-SA 4.0 (só uso não comercial)',
  });
  const M = n => `/modelos/${BRUX ? 'bmo_brux' : 'bmo'}/${n}.visor.json`;
  const plast = c => mat(c, { rugosidade: 0.72 });
  const corpo = add(R, pecaModelo(M('caixa'), plast(0x3bb8a5)), R.corpo, 1, { nome: 'Caixa principal (corpo)', imprimivel: true, material: 'PLA oca 2 mm (lixa, massa, primer, tinta verde-água, verniz fosco)', explode: [0, 0, -50], spec: BRUX ? '150 × 180 × 128 mm (funda: mini PC dentro)' : '150 × 190 × 66 mm' });
  sensorToque(R, 'cabeca', [corpo]);
  add(R, pecaModelo(M('letras_bmo'), plast(0x1d3b35)), R.corpo, 1, { nome: 'Letras "BMO" em relevo (lateral direita)', imprimivel: true, material: 'PLA, pintadas', explode: [20, 0, 0] });
  const frente = add(R, pecaModelo(M('tampa_frente'), plast(0x52cdb8)), R.corpo, 5, { nome: 'Tampa da frente (encaixe por 16 ímãs)', imprimivel: true, material: 'PLA verde-água oca 1,8 mm', explode: [0, 0, 70], spec: '141,6 × 181,6 × 10 mm' });
  sensorToque(R, 'barriga', [frente]);
  add(R, pecaModelo(M('tampa_traseira'), plast(0x3bb8a5)), R.corpo, 7, { nome: 'Tampa traseira deslizante (troca por suporte de bateria)', imprimivel: true, explode: [0, 0, -60] });
  const bt = (n, cor, nome, sens) => { const g = add(R, pecaModelo(M(n), mat(cor, { rugosidade: 0.45 })), R.corpo, 6, { nome, imprimivel: true, material: 'PLA colorido', explode: [0, 0, 95] }); if (sens) sensorToque(R, sens, [g]); return g; };
  bt('botao_dpad', 0xf2d33a, 'Direcional amarelo (D-pad)', 'botao_dpad');
  bt('botao_triangulo', 0x2f6fd8, 'Botão triângulo azul', 'botao_triangulo');
  bt('botao_verde', 0x2fae4a, 'Botão redondo verde', 'botao_verde');
  bt('botao_vermelho', 0xd8343e, 'Botão vermelho grande', 'botao_vermelho');
  add(R, pecaModelo(M('led_verde'), mat(0x2f7a46, { emissivo: 0x1f5a30, brilho: 0.8 })), R.corpo, 5, { nome: 'LED verde', categoria: 'eletronica', spec: 'LED 3 mm', explode: [0, 0, 80] });
  add(R, pecaModelo(M('portas_usb'), mat(0x18191b)), R.corpo, 5, { nome: 'Portas USB da frente', categoria: 'eletronica', spec: 'extensão USB (porta 3 do Pi dividida em 2)', explode: [0, -10, 85] });
  // tela 5" na janela da tampa
  const [tw, th, ty] = BRUX ? [98, 80, 128] : [114, 68, 134];
  const ro = new Rosto(BRUX ? 'bmo_brux' : 'bmo', 640, Math.round(640 * th / tw)); R.rostos.push(ro);
  const tex = new THREE.CanvasTexture(ro.canvas); tex.colorSpace = THREE.SRGBColorSpace;
  const tl = new THREE.Mesh(new THREE.PlaneGeometry(tw, th), new THREE.MeshBasicMaterial({ map: tex, toneMapped: false }));
  tl.position.set(0, ty, 33.4); tl.userData.textura = tex; R.telas.push({ grupo: tl, malha: tl, textura: tex });
  add(R, tl, R.corpo, 4, BRUX ? { nome: 'Tela 1200×980 90 Hz (rosto e jogos)', categoria: 'tela', spec: 'IPS ~5" quase quadrada, eDP', explode: [0, 0, 55] } : { nome: 'Tela Freenove 5" (rosto)', categoria: 'tela', spec: 'IPS 5" 800×480, toque, DSI', explode: [0, 0, 55] });
  // braços e pernas com servo
  for (const lado of [-1, 1]) {
    const L = lado < 0 ? 'e' : 'd';
    const om = [lado * 78, 96, -4];
    const o = junta(R, `braco_${L}`, R.corpo, ...om, 'x', -70, 70, 160, `braço ${L} (servo no ombro)`);
    add(R, pecaModelo(M('braco_' + L), plast(0x2f9fa8), null, om), o, 8, { nome: `Braço ${L === 'e' ? 'esquerdo' : 'direito'} (com eixo de servo)`, imprimivel: true, material: 'PLA ou TPU (camada de borracha)', explode: [lado * 40, 0, 0] });
    add(R, pos(servo(`Servo do ombro ${L}`, CORES.servo_preto, 'MG90S metálico'), -lado * 10, 0, 0), o, 2, null).scale.setScalar(0.7);
    const qd = [lado * 34, 14, 10];
    const q = junta(R, `perna_${L}`, R.corpo, ...qd, 'x', -40, 40, 160, `perna ${L} (servo do quadril)`);
    add(R, pecaModelo(M('perna_' + L), plast(0x2f9fa8), null, qd), q, 8, { nome: `Perna ${L === 'e' ? 'esquerda' : 'direita'} (com eixo de servo)`, imprimivel: true, material: 'PLA + sola de borracha', explode: [lado * 20, -15, 30] });
    add(R, pos(servo(`Servo do quadril ${L}`, CORES.servo_preto, 'MG996R (aguenta o peso de 780 g)'), 0, 8, -10), q, 2, null).scale.setScalar(0.8);
  }
  if (BRUX) {
    // por dentro (v09): placa de mini PC i7-1280P com cooler, bateria 5,4 Ah, conversor de tensão, alto-falante, placa de botões
    add(R, pos(rot(placa(120, 90, 'Placa-mãe de mini PC Intel i7-1280P + Iris Xe, 32 GB', CORES.pcb_verde, [[-20, 10, 30, 30, 3, 0x777b80], [30, -20, 24, 16]], '14 núcleos até 4,8 GHz (v09 0:20)'), 0, 0, Math.PI / 2), -4, 96, -40), R.corpo, 2, { explode: [-40, 0, -40] });
    add(R, pos(caixa(70, 70, 22, 0x2a2c30, 6), 30, 96, -40), R.corpo, 2, { nome: 'Cooler do processador (ventoinha)', categoria: 'eletronica', spec: 'ventoinha 5 V do mini PC', explode: [40, 0, -40] });
    add(R, pos(bateriaLipo(110, 20, 60, 'Bateria 5,4 Ah', '3 células, com placa de proteção (v09)'), 0, 36, -60), R.corpo, 2, { explode: [0, -40, -60] });
    add(R, pos(placa(40, 22, 'Conversor de tensão (volt converter)', CORES.pcb_azul, [[0, 0, 12, 12, 6]], 'step-down para a tela e botões (v09 q_0048)'), 50, 40, -20), R.corpo, 3, { explode: [40, -20, 0] });
    add(R, pos(rot(placa(110, 70, 'Placa dos botões (controle USB)', CORES.pcb_verde, [[-38, -10, 6, 6, 3.5], [22, -18, 6, 6, 3.5], [48, -10, 6, 6, 3.5], [32, 14, 6, 6, 3.5]], 'Arduino Pro Micro como controle HID'), Math.PI / 2, 0, 0), 0, 50, 20), R.corpo, 3, { explode: [0, -10, 60] });
    add(R, pos(rot(altoFalante(28, 10, 'Alto-falante', 'ligado na saída de som da placa'), 0, 0, Math.PI / 2), -66, 66, -20), R.corpo, 3, { explode: [-40, 0, 0] });
    for (let i = 0; i < 16; i++) { const x = (i % 4 - 1.5) * 44, y = 18 + Math.floor(i / 4) * 48; add(R, pos(rot(ima(5, 2), Math.PI / 2, 0, 0), x, y, 26), R.corpo, 5, null).userData.peca.explode = [x * 0.2, 0, 45]; }
    return R;
  }
  // por dentro: Pi 5, NVMe, UPS, câmera, Feather 32u4, microfone e alto-falante USB, ímãs, parafusos
  const pi = add(R, pos(placa(85, 56, 'Raspberry Pi 5 (16 GB) com cooler ativo', CORES.pcb_verde, [[-8, 0, 15, 15, 1.6], [20, -10, 10, 8], [25, 18, 18, 12, 7, 0x777b80], [-30, 0, 20, 16, 9, 0xb0b4b9]], 'BCM2712 4×A76 2,4 GHz, 16 GB'), 0, 100, -12), R.corpo, 2, { explode: [0, 0, -30] });
  pi.rotation.x = Math.PI / 2;
  add(R, pos(rot(placa(85, 56, 'Pimoroni NVMe Base Duo + SSD', CORES.pcb_preto, [[0, 10, 60, 18, 2, 0x222244]], '2 portas M.2 (SSD + acelerador de IA)'), Math.PI / 2, 0, 0), 0, 100, -24), R.corpo, 2, { explode: [0, 0, -45] });
  add(R, pos(rot(placa(85, 56, 'Geekworm X1203 (UPS 5 V)', CORES.pcb_preto, [[-20, 0, 18, 18]], 'mantém o Pi ligado na bateria'), Math.PI / 2, 0, 0), 0, 100, -33), R.corpo, 2, { explode: [0, 0, -60] });
  add(R, pos(bateriaLipo(65, 18, 18, 'Bateria de lítio', '3,7 V (célula 18650/21700 no UPS)'), 0, 40, -20), R.corpo, 2, { explode: [0, -30, -40] });
  add(R, pos(rot(camera('Câmera Raspberry Pi v2', 'Sony IMX219 8 MP', 25), Math.PI / 2, 0, 0), 0, 172, 22), R.corpo, 3, { explode: [0, 30, 40] });
  add(R, pos(rot(placa(51, 23, 'Adafruit Feather 32u4 Basic Proto (vira teclado USB)', CORES.pcb_preto, [[0, 0, 7, 7]], 'ATmega32u4: botões viram teclas'), Math.PI / 2, 0, 0), 0, 46, 22), R.corpo, 3, { explode: [0, -10, 50] });
  add(R, pos(rot(placa(110, 70, 'Placa dos botões (KiCad, 7 chaves 6 mm)', CORES.pcb_verde, [[-38, -10, 6, 6, 3.5], [22, -18, 6, 6, 3.5], [48, -10, 6, 6, 3.5], [32, 14, 6, 6, 3.5], [-38, 2, 6, 6, 3.5], [-50, -10, 6, 6, 3.5], [-26, -10, 6, 6, 3.5]], 'PCB própria, parafusos M2,5 com porca'), Math.PI / 2, 0, 0), 0, 50, 27), R.corpo, 3, { explode: [0, -20, 60] });
  add(R, pos(caixa(14, 22, 6, 0x111111, 2), 55, 170, 10), R.corpo, 3, { nome: 'Microfone USB', categoria: 'sensor', spec: 'mini USB', explode: [20, 30, 0] });
  add(R, pos(rot(altoFalante(28, 10, 'Alto-falante USB', 'mini USB 2.0'), 0, 0, Math.PI / 2), -66, 66, 0), R.corpo, 3, { explode: [-40, 0, 0] });
  for (let i = 0; i < 16; i++) { const x = (i % 4 - 1.5) * 44, y = 18 + Math.floor(i / 4) * 52; add(R, pos(rot(ima(5, 2), Math.PI / 2, 0, 0), x, y, 26), R.corpo, 5, null).userData.peca.explode = [x * 0.2, 0, 45]; }
  for (const [x, y] of [[-50, 30], [50, 30], [-50, 72], [50, 72]]) {
    add(R, pos(rot(parafuso(2.5, 10), -Math.PI / 2, 0, 0), x, y, 25), R.corpo, 3, null).userData.peca.explode = [0, 0, 110];
    add(R, pos(rot(porca(2.5), Math.PI / 2, 0, 0), x, y, 14.5), R.corpo, 3, null).userData.peca.explode = [0, 0, 40];
  }
  R.capacidades = [
    ['acordar_bmo', 'Acorda com "Ei, BMO" (palavra de despertar) ou com o botão', 'v07 7:15'],
    ['estados', 'Rosto diferente em cada estado: esperando, ouvindo, pensando, falando', 'v07 7:15; README'],
    ['frases_espera', 'Frases curtas de espera sorteadas ("Já vou", "Deixa eu ver")', 'v07 11:40'],
    ['conversa', 'Conversa e responde (no original, Gemma local; aqui o grafo do programa)', 'v07 9:00'],
    ['poema', 'Escreve um poeminha', 'v07 19:20'],
    ['ver', '"O que você vê?": tira foto e descreve', 'v07 20:30'],
    ['pesquisa', 'Pesquisa notícias (no original, DuckDuckGo; aqui só sem internet)', 'v07 20:00'],
    ['botoes', 'Botões funcionam como controle de videogame', 'v07 21:20'],
    ['jogar', 'Joga videogame', 'v07 21:30; v09'],
    ['poses', 'Braços e pernas (com servo nesta versão)', 'v07 5:30 + pedido do doug'],
    ['andar_bmo', 'Andar mexendo pernas e braços (versão do doug)', 'pedido do doug 17/11'],
    ['voz_bmo', 'Voz própria afinada (Piper treinado com 500 frases)', 'v08 1:22'],
  ];
  R.stlFicha = 'SAIDA\\STL_impressao\\bmo';
  R.passos = [
    ['Medir e desenhar', 'Meça tela, câmera e portas; desenhe a placa de botões no KiCad e a caixa no Blender (o próprio modelo 3D da PCB serve de referência).'],
    ['Imprimir e pintar', 'Imprima caixa, frente, braços, pernas, botões e tampa; lixe, aplique massa e primer, lixe fino, pinte de verde-água e passe verniz fosco.'],
    ['Pi e acessórios', 'Raspberry Pi 5 com NVMe Base Duo (SSD) e UPS X1203 + bateria; microfone e alto-falante USB nas portas do Pi.'],
    ['Tela e câmera', 'Tela Freenove 5" (cabo DSI) atrás da janela da frente; câmera v2 no furo de cima.'],
    ['Botões', 'Feather 32u4 encaixado na placa de botões; 7 chaves de 6 mm; placa presa com parafusos e porcas.'],
    ['Frente', 'Cole os 16 ímãs (5×2 mm) na caixa e na frente: a frente fecha por ímã.'],
    ['Tampa', 'Tampa traseira deslizante (dá para trocar por um suporte de bateria).'],
    ['Braços e pernas', 'Encaixe braços e pernas pelos pinos (dá para trocar de pose).'],
  ];
  return R;
}

// ================================================================ 6b. BMO do Bren Poly — MODELO OFICIAL ABERTO (01/12/2026)
// Geometria: os 15 STL do criador (Printables 1582055, CC BY-NC) convertidos para o programa (web/modelos/bmo_oficial, ver LEIA-ME.txt):
// corpo 140 × 178 × 60 mm, placa da frente com janela de tela 109 × 65 mm, botões, letras BMO, tampa de trás, braços e pernas com pino.
// Rostos: PNG do repositório be-more-agent (MIT). Lógica do agente: web/bmo_agente.js (porte do agent.py, MIT). Antes (17/11) eu tinha estimado
// 150 × 190 mm pelos quadros do vídeo: 7% grande e com os botões fora do lugar; as posições abaixo vêm das medidas do STL real.
// 06/12: tinta "spackle" do BMO do Bren Poly. 13/12: grãos ancorados à peça, não ao mundo; não deslizam quando o robô gira.
function materialManchado(cor, plano = false) {
  const m = new THREE.MeshStandardMaterial({ color: cor, roughness: 0.82, metalness: 0.0, flatShading: plano });
  m.onBeforeCompile = sh => {
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vPm;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvPm = position;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vPm;\nfloat hg(vec3 q){ return fract(sin(dot(floor(q), vec3(12.9898,78.233,37.719))) * 43758.5453); }')
      .replace('#include <color_fragment>', '#include <color_fragment>\n{ float g = hg(vPm * 1.6) * 0.6 + hg(vPm * 0.45) * 0.4; diffuseColor.rgb *= 0.90 + 0.18 * g; }');
  };
  m.customProgramCacheKey = () => 'bmo-spackle-local-v2';
  return m;
}
function bmoOficial() {
  const R = novoRobo('bmo', {
    nome: 'BMO (Bren Poly — modelo aberto)', fabricante: 'Bren Poly (projeto aberto: STL, PCB e código)', tipo: 'caseiro',
    medidas: { l: 140, p: 64, a: 187, peso: 780, fonte: 'STL do criador (Printables 1582055): largura e profundidade nominais da carcaça; altura com pernas; peso estimado' },
    envelope: { l: 221.4, p: 85.51, a: 186.98, fonte: 'Limites das 13 malhas oficiais em pose neutra (_medidas.json), sem eletrônica adicional ou movimento' },
    locomocao: 'fixo', estiloRosto: 'bmo_oficial', voz: 'bmo', personalidade: 'brincalhao',
    resumo: 'BMO de Hora de Aventura como agente de IA que roda 100% local num Raspberry Pi 5: caixa impressa em 3D com frente presa por 16 ímãs, tela 5", câmera, microfone e alto-falante USB, botões de videogame numa placa própria com Feather 32u4. Palavra de despertar, Whisper, Gemma 3 e Moondream (Ollama), voz Piper. Nesta versão: braços e pernas com servo.',
    licenca: 'código do agente: MIT (brenpoly). Caixa, STL e PCB: CC BY-NC (Printables; o README do GitHub diz BY-NC-SA 4.0): só uso não comercial e com crédito. Personagem BMO © Cartoon Network / Warner Bros. Discovery (projeto de fã).',
  });
  R.quadrisExperimentais = true;
  // Medidas dos anéis reais: pino e furo coincidem nominalmente; não há folga de giro certificada.
  R.encaixeQuadril = { eixoOriginal: 'y', centroE: [-35, -5.577], centroD: [35, -5.577], diametroPino: 5, diametroFuro: 5, folgaDiametral: 0, eixoSimulado: 'x', nota: 'Pino vertical original; articulação horizontal é uma proposta experimental. Não é encaixe motorizado homologado.' };
  R.apoioMesa = () => apoioBMO(R.juntas);
  const M = n => `/modelos/bmo_oficial/${n}.visor.json`;
  const plast = c => mat(c, { rugosidade: 0.72 });
  // A placa frontal é uma peça rígida e plana. O carregador comum calcula
  // normais suaves para os STL, o que arredondava visualmente a tampa e fazia
  // o BMO parecer "derretido". Flat shading preserva os planos e contornos do
  // Faceplate_BMO.stl sem substituir nem deformar o modelo oficial.
  const TEAL = 0x2fb09b, AZUL = 0x2a93cc;
  const teal = materialManchado(TEAL);
  const corpo = add(R, pecaModelo(M('corpo'), teal), R.corpo, 1, { nome: 'Corpo (Body_BMO.stl)', imprimivel: true, material: 'PLA oca; lixa, massa, primer, tinta verde-água e verniz fosco', explode: [0, 0, -50], spec: '140 × 178 × 60 mm, 5 ventilações, furos do alto-falante, furos dos pinos e dos 16 ímãs' });
  sensorToque(R, 'cabeca', [corpo]);
  add(R, pecaModelo(M('letras_bmo'), plast(0x1a1c1e)), R.corpo, 1, { nome: 'Letras "BMO" em relevo (Text_BMO.stl, lateral direita)', imprimivel: true, auditoriaSTL: 'Pendente: 1 aresta aberta e 3 não manifold na malha do visor.', material: 'PLA preto', explode: [20, 0, 0], spec: '4 × 98 × 32 mm' });
  const frente = add(R, pecaModelo(M('placa_frente'), materialManchado(TEAL, true)), R.corpo, 5, { nome: 'Placa da frente (Faceplate_BMO.stl)', imprimivel: true, auditoriaSTL: 'Pendente: 30 arestas abertas, 40 não manifold e 3 faces frontais invertidas na malha do visor.', material: 'PLA verde-água; planos e arestas rígidos preservados', explode: [0, 0, 70], spec: '140 × 178 × 16,5 mm; janela 109 × 65 mm, fenda do cartucho, 2 USB, LED, 4 botões; presa por 16 ímãs' });
  sensorToque(R, 'barriga', [frente]);
  add(R, pecaModelo(M('tampa_moldura'), teal), R.corpo, 7, { nome: 'Moldura da escotilha de trás (HatchFrame_BMO.stl)', imprimivel: true, material: 'PLA', explode: [0, 0, -60], spec: '112 × 72 × 7 mm' });
  add(R, pecaModelo(M('tampa_porta'), plast(0x42c2ad)), R.corpo, 7, { nome: 'Porta deslizante da escotilha (HatchDoor_BMO.stl)', imprimivel: true, material: 'PLA (dá para trocar por suporte de bateria)', explode: [0, 0, -75], spec: '106 × 66 × 3 mm' });
  const bt = (n, cor, nome, spec, sens) => { const g = add(R, pecaModelo(M(n), mat(cor, { rugosidade: 0.45 })), R.corpo, 6, { nome, imprimivel: true, material: 'PLA colorido', explode: [0, 0, 95], spec }); if (sens) sensorToque(R, sens, [g]); return g; };
  bt('botao_dpad', 0xf2d33a, 'Direcional amarelo (DPad_BMO.stl)', '26 × 26 mm', 'botao_dpad');
  bt('botao_triangulo', 0x2f6fd8, 'Botão triângulo azul (ButtonTriangle_BMO.stl)', '16 × 14 mm', 'botao_triangulo');
  bt('botao_verde', 0x2fae4a, 'Botão redondo verde (ButtonCircle_BMO.stl)', 'Ø12,5 mm', 'botao_verde');
  bt('botao_vermelho', 0xd8343e, 'Botão vermelho grande (ButtonBigCircle_BMO.stl)', 'Ø20 mm', 'botao_vermelho');
  // furos da frente (medidos no STL): fenda do cartucho, LED e as duas portas USB aparecem escuros, como na foto
  add(R, pos(caixa(66.8, 7.8, 2, 0x0b0c0d, 1.5), -16.9, 86.1, 23.2), R.corpo, 5, { nome: 'Fenda do cartucho (só visual)', categoria: 'casca', explode: [0, 0, 80], spec: '67 × 8 mm' });
  add(R, pos(rot(cilindro(3.6, 3.6, 2, mat(0x1f4d2a, { emissivo: 0x1f5a30, brilho: 0.6 }), 16), Math.PI / 2, 0, 0), 38.6, 86.1, 23.4), R.corpo, 5, { nome: 'LED verde (furo Ø7,2 mm)', categoria: 'eletronica', spec: 'LED 3 mm no furo da frente', explode: [0, 0, 80] });
  for (const x of [-41.5, -21.5]) add(R, pos(caixa(15.5, 8.5, 8, 0x18191b, 0.8), x, 25, 20), R.corpo, 5, { nome: 'Porta USB da frente', categoria: 'eletronica', spec: 'extensão USB para o Pi (15,5 × 8,5 mm no furo)', explode: [0, -10, 85] });
  // tela 5" na janela: 109,2 × 65,2 mm no centro (-0,1; 136,9), rostos PNG do criador
  const ro = new Rosto('bmo_oficial', 800, 480); R.rostos.push(ro);
  const tex = new THREE.CanvasTexture(ro.canvas); tex.colorSpace = THREE.SRGBColorSpace;
  const tl = new THREE.Mesh(new THREE.PlaneGeometry(109.2, 65.2), new THREE.MeshBasicMaterial({ map: tex, toneMapped: false }));
  tl.position.set(-0.1, 136.9, 25.3); tl.userData.textura = tex; R.telas.push({ grupo: tl, malha: tl, textura: tex });
  add(R, tl, R.corpo, 4, { nome: 'Tela Freenove 5" (rosto)', categoria: 'tela', spec: 'IPS 5" 800×480, toque, DSI; mostra os rostos do be-more-agent e as caras da série', explode: [0, 0, 55] });
  // vidro da tela: lâmina transparente com reflexo diagonal suave (as folhas do doug mostram a tela como vidro, com degradê e brilho)
  const cvB = document.createElement('canvas'); cvB.width = 256; cvB.height = 160; { const g = cvB.getContext('2d'); const gr = g.createLinearGradient(0, 0, 256, 160); gr.addColorStop(0, 'rgba(255,255,255,0.30)'); gr.addColorStop(0.35, 'rgba(255,255,255,0.08)'); gr.addColorStop(0.5, 'rgba(255,255,255,0)'); gr.addColorStop(1, 'rgba(255,255,255,0.05)'); g.fillStyle = gr; g.fillRect(0, 0, 256, 160); }
  const vidro = new THREE.Mesh(new THREE.PlaneGeometry(109.2, 65.2), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(cvB), transparent: true, depthWrite: false, toneMapped: false }));
  vidro.position.set(-0.1, 136.9, 25.8);
  add(R, vidro, R.corpo, 4, { nome: 'Vidro da tela (reflexo)', categoria: 'casca', spec: 'lâmina de acrílico 1 mm sobre a tela', explode: [0, 0, 62] });
  // braços (pino de 5 mm no lado do corpo, eixo em x) e pernas (pino de baixo), azuis como na foto; servos nesta versão
  for (const lado of [-1, 1]) {
    const L = lado < 0 ? 'e' : 'd';
    const om = [lado * 70, 48.1, -6.9];
    // Limite experimental reduzido: auditoria do corpo em passos de 5° sem cruzamentos transversais em [-35,35].
    const o = junta(R, `braco_${L}`, R.corpo, ...om, 'x', -35, 35, 160, `braço ${L} (servo no ombro; faixa experimental ±35°)`);
    add(R, pecaModelo(M('braco_' + L), plast(AZUL), null, om), o, 8, { nome: `Braço ${L === 'e' ? 'esquerdo' : 'direito'} (Arms_BMO.stl, com pino)`, imprimivel: true, material: 'PLA azul ou TPU', explode: [lado * 40, 0, 0], spec: '46 × 45 × 24 mm cada; pino Ø5 mm no furo do corpo' });
    add(R, pos(rot(servo(`Servo do ombro ${L}`, CORES.servo_preto, 'MG90S metálico (nesta versão com servo; o original é só encaixe)'), 0, 0, -lado * Math.PI / 2), -lado * 24, 0, 0), o, 2, null);
    const qd = [lado * 40, 12, 0];
    const q = junta(R, `perna_${L}`, R.corpo, ...qd, 'x', -40, 40, 160, `perna ${L} (servo do quadril; simulação experimental, interferências pendentes)`);
    add(R, pecaModelo(M('perna_' + L), plast(AZUL), null, qd), q, 8, { nome: `Perna ${L === 'e' ? 'esquerda' : 'direita'} (Legs_BMO.stl, com pino)`, imprimivel: true, auditoriaSTL: L === 'd' ? 'Pendente: 1 face duplicada e 1 aresta não manifold na malha do visor.' : undefined, material: 'PLA azul + sola de borracha', explode: [lado * 20, -15, 30], spec: '22 × 23 × 69 mm cada' });
    add(R, pos(servo(`Servo do quadril ${L}`, CORES.servo_preto, 'MG996R (proposta; torque, suporte e folga precisam de validação)'), 0, 14, -8), q, 2, null).scale.setScalar(0.8);
  }
  // por dentro (lista de materiais do vídeo e do Printables): Pi 5, NVMe Base Duo, UPS X1203, bateria, câmera v2, Feather 32u4, PCB própria, 7 chaves, mic, alto-falante, 16 ímãs
  const pi = add(R, pos(placa(85, 56, 'Raspberry Pi 5 (16 GB) com cooler ativo', CORES.pcb_verde, [[-8, 0, 15, 15, 1.6], [20, -10, 10, 8], [25, 18, 18, 12, 7, 0x777b80], [-30, 0, 20, 16, 9, 0xb0b4b9]], 'BCM2712 4×A76 2,4 GHz, 16 GB; presa nos furos da tela'), 0, 128, 0), R.corpo, 2, { explode: [0, 0, -30] });
  pi.rotation.x = Math.PI / 2;
  add(R, pos(rot(placa(85, 56, 'Pimoroni NVMe Base Duo + SSD', CORES.pcb_preto, [[0, 10, 60, 18, 2, 0x222244]], '2 portas M.2 (SSD + acelerador de IA)'), Math.PI / 2, 0, 0), 0, 128, -12), R.corpo, 2, { explode: [0, 0, -45] });
  add(R, pos(rot(placa(85, 56, 'Geekworm X1203 (UPS 5 V)', CORES.pcb_preto, [[-20, 0, 18, 18]], 'mantém o Pi ligado na bateria'), Math.PI / 2, 0, 0), 0, 128, -22), R.corpo, 2, { explode: [0, 0, -60] });
  add(R, pos(bateriaLipo(65, 18, 18, 'Bateria de lítio', '3,7 V (célula 18650/21700 no UPS)'), 0, 40, -22), R.corpo, 2, { explode: [0, -30, -40] });
  add(R, pos(rot(camera('Câmera Raspberry Pi v2', 'Sony IMX219 8 MP (no STL oficial não há furo na frente: posição atrás da moldura, a confirmar)', 25), Math.PI / 2, 0, 0), 0, 168, 12), R.corpo, 3, { explode: [0, 30, 40] });
  add(R, pos(rot(placa(51, 23, 'Adafruit Feather 32u4 Basic Proto (vira teclado USB)', CORES.pcb_preto, [[0, 0, 7, 7]], 'ATmega32u4: botões viram teclas'), Math.PI / 2, 0, 0), 0, 36, 12), R.corpo, 3, { explode: [0, -10, 50] });
  add(R, pos(rot(placa(110, 70, 'Placa dos botões (KiCad, 7 chaves 6 mm; Gerber no Printables)', CORES.pcb_verde, [[-35, 10, 6, 6, 3.5], [18, 16, 6, 6, 3.5], [47, 8, 6, 6, 3.5], [24, -12, 6, 6, 3.5], [-35, -2, 6, 6, 3.5], [-47, 10, 6, 6, 3.5], [-24, 10, 6, 6, 3.5]], 'PCB própria, parafusos M2,5 com porca'), Math.PI / 2, 0, 0), 0, 48, 13), R.corpo, 3, { explode: [0, -20, 60] });
  add(R, pos(caixa(14, 22, 6, 0x111111, 2), 55, 170, 10), R.corpo, 3, { nome: 'Microfone USB', categoria: 'sensor', spec: 'mini USB', explode: [20, 30, 0] });
  add(R, pos(rot(altoFalante(28, 10, 'Alto-falante USB', 'mini USB 2.0, atrás dos furinhos da lateral'), 0, 0, Math.PI / 2), -66, 66, 0), R.corpo, 3, { explode: [-40, 0, 0] });
  for (let i = 0; i < 16; i++) { const x = (i % 4 - 1.5) * 42, y = 24 + Math.floor(i / 4) * 46; add(R, pos(rot(ima(5, 2), Math.PI / 2, 0, 0), x, y, 11), R.corpo, 5, null).userData.peca.explode = [x * 0.2, 0, 45]; }
  for (const [x, y] of [[-50, 20], [50, 20], [-50, 62], [50, 62]]) {
    add(R, pos(rot(parafuso(2.5, 10), -Math.PI / 2, 0, 0), x, y, 20), R.corpo, 3, null).userData.peca.explode = [0, 0, 110];
    add(R, pos(rot(porca(2.5), Math.PI / 2, 0, 0), x, y, 11.5), R.corpo, 3, null).userData.peca.explode = [0, 0, 40];
  }
  R.capacidades = [
    ['acordar_bmo', 'Acorda com a palavra de despertar (OpenWakeWord, "Hey BMO") ou com o botão Enter', 'v07 6:20; agent.py'],
    ['estados', 'Rosto diferente em cada estado: esperando, ouvindo, pensando, falando, erro, olhando, carregando (PNG do criador)', 'agent.py BotStates; faces/'],
    ['frases_espera', 'Frases curtas de espera sorteadas ("Já vou", "Deixa eu ver")', 'v07 11:00; sounds/'],
    ['conversa', 'Conversa e responde (no original, Gemma 3 local via Ollama; aqui o grafo do programa)', 'v07 7:00'],
    ['poema', 'Escreve um poeminha', 'v07 16:30'],
    ['ver', '"O que você vê?": tira foto e descreve (Moondream)', 'v07 17:40'],
    ['pesquisa', 'Pesquisa notícias (DuckDuckGo no original; aqui só quando houver internet)', 'v07 17:13; agent.py search_web'],
    ['botoes', 'Botões funcionam como controle de videogame (Feather 32u4 manda teclas)', 'v07 19:00'],
    ['jogar', 'Joga videogame', 'v07 19:09; v09'],
    ['poses', 'Braços e pernas (com servo nesta versão; no original encaixam por pino e trocam de pose)', 'v07 3:46'],
    ['andar_bmo', 'Demonstração de marcha com braços; pernas em posição neutra', 'auditoria geométrica 13/12'],
    ['andar_bmo_experimental', 'Teste experimental da marcha com pernas e braços — interferências conhecidas nos quadris', 'pedido do doug 17/11; auditoria 13/12'],
    ['voz_bmo', 'Voz própria afinada (Piper treinado com 500 frases)', 'v08 1:22'],
  ];
  R.stlFicha = 'SAIDA\\STL_impressao\\bmo_oficial';
  R.passos = [
    ['Medir e desenhar', 'Meça tela, câmera e portas; faça mock-ups 2D, a placa de botões no KiCad (envie o Gerber para fabricar) e a caixa no Blender usando o modelo 3D da PCB como referência.'],
    ['Imprimir', 'Imprima Body, Faceplate, botões, letras, Arms, Legs e a escotilha (Printables 1582055); a caixa cabe na mesa de uma impressora pequena. Pode precisar de reimpressões para o encaixe.'],
    ['Acabamento', 'Lixe, aplique massa e primer, lixe fino, pinte de verde-água e passe verniz fosco (a tinta fria deu textura de Super Nintendo, e ele manteve).'],
    ['Pi e acessórios', 'Raspberry Pi 5 (16 GB) com NVMe Base Duo e UPS X1203 + bateria; microfone e alto-falante USB nas portas do Pi.'],
    ['Tela e câmera', 'Tela Freenove 5" (cabo DSI) atrás da janela da frente; câmera v2 do Pi.'],
    ['Botões', 'Feather 32u4 encaixado na placa de botões; 7 chaves de 6 mm; placa presa com parafusos e porcas; botões impressos por cima.'],
    ['Ímãs e frente', 'Cole os 16 ímãs (5×2 mm) na caixa e na frente: a frente fecha por ímã.'],
    ['Escotilha', 'Porta deslizante nas costas (dá para trocar por um suporte de bateria sem refazer a caixa).'],
    ['Braços e pernas', 'Encaixe braços e pernas pelos pinos (dá para trocar de pose); nesta versão do doug eles têm servo.'],
    ['Software', 'Ollama com gemma3:1b e moondream; Whisper.cpp; OpenWakeWord; Piper; python agent.py (código em MATERIAL_BASE\\bmo_brenpoly e porte em web\\bmo_agente.js).'],
  ];
  return R;
}

// ================================================================ 7. Mini WALL-E (HVT Lab)
function walle() {
  const R = novoRobo('walle', {
    nome: 'Mini WALL-E (HVT Lab)', fabricante: 'HVT Lab / huyvector.org', tipo: 'caseiro',
    medidas: { l: 62, p: 66, a: 66, peso: 95, fonte: 'esboço do vídeo (travessas de 3,2 cm, altura ~6 cm) + proporção dos quadros' },
    locomocao: 'esteira', estiloRosto: 'walle', voz: 'walle', personalidade: 'carinhoso',
    resumo: 'Estrutura de tubo de latão 1,5 mm soldada, esteiras de corrente de fidget spinner, 2 motores com engrenagens, XIAO ESP32-S3 Sense, tela TFT 1,54".',
  });
  const lat = mat(CORES.latao, { metal: 0.85, rugosidade: 0.28 });
  const corpo = new THREE.Group(); corpo.position.y = 10; R.corpo.add(corpo);
  const perfil = [[22, 0], [22, 40], [8, 50], [-12, 50], [-22, 30], [-22, 0]];   // (z, y) da lateral (proporção dos quadros)
  const estrutura = new THREE.Group();
  for (const x of [-16, 16]) for (let i = 0; i < perfil.length; i++) {
    const [z1, y1] = perfil[i], [z2, y2] = perfil[(i + 1) % perfil.length];
    estrutura.add(barra([x, y1, z1], [x, y2, z2], 0.75, lat));
  }
  for (const [z, y] of perfil) estrutura.add(barra([-16, y, z], [16, y, z], 0.75, lat));
  estrutura.add(barra([-16, 18, 22], [16, 18, 22], 0.75, lat)); estrutura.add(barra([-16, 12, -22], [16, 12, -22], 0.75, lat));
  add(R, estrutura, corpo, 1, { nome: 'Estrutura de tubo de latão (2 hexágonos + 8 travessas de 3,2 cm)', categoria: 'casca', material: 'tubo de latão Ø1,5 mm soldado', spec: 'molde A4 em tamanho real (huyvector.org)', explode: [0, 0, 0] });
  for (const lado of [-1, 1]) {
    const L = lado < 0 ? 'e' : 'd';
    // corrente de bicicleta (de fidget spinner) em laço em pé em volta de 2 catracas, como no vídeo (q_0056, q_0216)
    const g = new THREE.Group(); g.position.set(lado * 22.5, -2, 4); corpo.add(g);
    const est = correnteRolos(13.5, 14, 7.5, CORES.latao, 3.0); est.position.y = 4; g.add(est); R.esteiras.push(est);
    peca(est, { nome: `Corrente ${L} (corrente de rolos do fidget spinner)`, categoria: 'motor', spec: 'corrente de bicicleta em miniatura, dourada, em volta de 2 catracas', explode: [lado * 25, 0, 0] }); est.userData.peca.passo = 2; R.pecas.push(est); est.userData.posMontada = est.position.clone();
    for (const y of [4, 18]) { const rd = catraca(12.2, 6.5, CORES.latao, 14, 0xb8924a); rd.position.y = y; g.add(rd); }
    add(R, pos(barra([-lado * 7, 4, 0], [0, 4, 0], 2, lat), 0, 0, 0), g, 2, { nome: `Eixo da esteira ${L} (tubo de latão 4 mm)`, categoria: 'parafuso', spec: '2 pedaços de tubo 4 mm soldados', explode: [lado * 20, 0, 0] });
    const mot = add(R, pos(motorN20(68), -lado * 9, 6, -12), g, 3, null); mot.rotation.y = Math.PI;
    mot.userData.peca.explode = [lado * 15, -10, 0];
    const e1 = engrenagem(0.5, 12, 3, CORES.latao, 1.5); e1.rotation.z = Math.PI / 2; e1.position.set(-lado * 4, 4, -3); add(R, e1, g, 3, null);
    const e2 = engrenagem(0.5, 24, 3, CORES.latao, 1.5); e2.rotation.z = Math.PI / 2; e2.position.set(-lado * 4, 4, -12); add(R, e2, g, 3, null);
    R.rodas.push(g);
  }
  const t = rostoEm(R, 'walle', 29, 34, corpo, 0, 21, 23.6, 'Tela TFT 1,54" (rosto + legenda)', 'TFT 1,54" 240×240 ST7789 (PCB recortada)', 0x0d0f12, 2.5, 384);
  t.grupo.rotation.x = -0.12; add(R, t.grupo, corpo, 4, null); t.grupo.userData.peca.explode = [0, 0, 30];
  R.rostos[0].legendaFixa = 'Ei, pessoal! O Wall-E está acenando o bracinho para vocês!';
  add(R, pos(rot(placa(21, 17.8, 'Seeed XIAO ESP32-S3 Sense', CORES.pcb_azul, [[0, 0, 7, 7], [0, 6, 6, 3, 1, 0xc0c0c0]], 'ESP32-S3, 8 MB PSRAM, microfone embutido'), Math.PI / 2 - 0.12, 0, 0), 0, 22, 19), corpo, 4, { explode: [0, 0, 18] });
  add(R, pos(rot(camera('Câmera OV3660 (da XIAO Sense)', '3 MP, virada para a frente e um pouco para cima, na altura dos olhos', 8), Math.PI / 2 - 0.2, 0, 0), 0, 54, 10), corpo, 5, { explode: [0, 25, 10] });
  add(R, barra([0, 50, 8], [0, 54, 9], 1.6, lat), corpo, 5, { nome: 'Haste de latão da câmera', categoria: 'casca', explode: [0, 25, 10] });
  add(R, pos(rot(altoFalante(14, 3, 'Alto-falante ultrafino 20×14 mm', '8 Ω 1 W'), Math.PI / 2, 0, 0), 0, 22, 15.5), corpo, 4, { explode: [0, 0, 8] }).scale.set(1.4, 1, 1);
  add(R, pos(placa(16, 18, 'Amplificador MAX98357A (I2S)', 0x5a2a8a, [[0, 0, 4, 4]], '3 W classe D'), 6, 8, 8), corpo, 3, { explode: [10, -10, 10] });
  add(R, pos(placa(24, 21, 'Driver de motor mini L298N', 0xb02020, [[0, 0, 8, 8]], 'ponte H dupla, 1,5 A'), 0, 4, -10), corpo, 3, { explode: [0, -25, 0] });
  add(R, pos(placa(25, 19, 'Módulo de carga (power bank, saída 5 V)', CORES.pcb_azul, [[0, 0, 5, 5], [8, 0, 6, 4, 2, 0x999999]], 'TP4056 + boost 5 V'), 0, 30, -17), corpo, 3, { explode: [0, 0, -20] });
  add(R, pos(rot(grupo(cilindro(5.25, 5.25, 30, mat(0xc8ccd2, { metal: 0.35, rugosidade: 0.4 }), 24), pos(cilindro(2.2, 2.2, 1.6, mat(0xd8dce0, { metal: 0.4 }), 16), 0, 15.6, 0)), 0, 0, Math.PI / 2), -6, 44, -8), corpo, 5,
    { nome: 'Pilha de lítio 3,7 V (deitada no alto, entra pelo lado)', categoria: 'bateria', spec: 'Li-ion 10440 ~350 mAh (uma só, como no vídeo q_0181)' })
    .userData.peca.explode = [0, 25, -10];
  add(R, pos(caixa(6, 4, 3, 0x222222), 12, 52, -18), corpo, 5, { nome: 'Chave liga/desliga', categoria: 'eletronica', spec: 'chave deslizante SS12D00', explode: [10, 20, -10] });
  add(R, fioCurvo([[0, 30, 14], [8, 16, 10], [8, 6, 4], [4, 6, -4]], 0xd8b04a, 0.5), corpo, 3, { nome: 'Fiação de fio de latão 1 mm (terra soldado na estrutura)', categoria: 'eletronica', spec: 'fio de latão nu 1 mm', explode: [0, 0, 0] });
  R.capacidades = [
    ['vir', '"Venha aqui": vai até você', 'v06 0:10'],
    ['acenar', 'Acena para todo mundo', 'v06 0:20'],
    ['dancar', 'Dança: gira para a esquerda e direita, passinho para frente e para trás', 'v06 12:40'],
    ['frente_girar', 'Vai para a frente e gira', 'v06 12:55'],
    ['olhar', '"Olhe para mim": tira foto e descreve o que vê', 'v06 0:40; 13:10'],
    ['piada', 'Conta piada (pergunta antes se a pessoa quer)', 'v06 1:10'],
    ['tempo', 'Diz o tempo e a sensação térmica', 'v06 1:40'],
    ['idiomas', 'Fala qualquer idioma (aqui: português com jeito brasileiro)', 'v06 0:25'],
    ['dormir', '"Afaste-se e vá dormir": modo de suspensão', 'v06 13:30'],
  ];
  R.passos = [
    ['Molde', 'Imprima o molde A4 em tamanho real e dobre o tubo de latão 1,5 mm por cima das linhas. Faça 2 hexágonos iguais.'],
    ['Soldar a estrutura', 'Corte 8 pedaços de 3,2 cm; solde 7 nas dobras de um hexágono, junte o outro lado e solde a última no topo (fluxo antes).'],
    ['Esteiras', 'Desmonte o fidget spinner de corrente; estanhe a barra do eixo e solde 2 pedaços de tubo de 4 mm (espelhado do outro lado).'],
    ['Motores', 'Alargue o furo da engrenagem grande e cole no eixo do motor; solde (ou cole) os 2 motores na estrutura.'],
    ['Tela + placa', 'Separe a tela da PCB sem danificar o flat, recorte a PCB, monte a XIAO atrás da tela, o alto-falante atrás e empilhe como hambúrguer; solde o terra primeiro, incline a tela para cima.'],
    ['Firmware', 'Ligue no computador e grave o firmware pelo instalador (huyvector.github.io/wall-e-ai-installer); configure Wi-Fi, idioma, voz e personalidade.'],
    ['Energia', 'Módulo de carga com saída 5 V ligado à XIAO por uma chave; 2 baterias tipo AAA em paralelo.'],
    ['Câmera e esteiras', 'Câmera inclinada para cima na altura dos olhos, moldura de latão; por último encaixe as esteiras.'],
  ];
  return R;
}

// ================================================================ 8–13. Robôs que faltavam (v10 + v09)
// Peças do SCAN3D pela ficha modelagem\ficha_novos.py; pelo feito por camadas (pelucia). Tamanhos estimados pelos quadros.
function petPelucia(id, cfg) {
  const R = novoRobo(id, { nome: cfg.nome, fabricante: cfg.fabricante, tipo: 'comercial', medidas: cfg.medidas, locomocao: 'fixo',
    estiloRosto: cfg.estilo || 'xodo', voz: cfg.voz || 'eilik', personalidade: cfg.pers || 'carinhoso', resumo: cfg.resumo });
  const M = n => `/modelos/${id}/${n}.visor.json`;
  const balanco = junta(R, 'balanco', R.corpo, 0, 0, 0, 'z', -14, 14, 60, 'balanço do corpo');
  const cab = cfg.cabecaPivo ? junta(R, 'cabeca_giro', balanco, ...cfg.cabecaPivo, 'y', -40, 40, 90, 'giro da cabeça') : balanco;
  const off = cfg.cabecaPivo || [0, 0, 0];
  for (const p of cfg.pecas) {
    const alvo = p.naCabeca ? cab : balanco, d = p.naCabeca ? off : [0, 0, 0];
    const obj = p.pelo ? pelucia(M(p.n), p.cor, d, 10, p.pelo, 2.4) : pecaModelo(M(p.n), p.mat || mat(p.cor, { rugosidade: 0.5 }), null, d);
    add(R, obj, alvo, p.passo || 1, { nome: p.nome, categoria: p.cat || 'casca', imprimivel: !!p.imprime, material: p.material || '', spec: p.spec || '', explode: p.explode || [0, 10, 0] });
    if (p.sensor) sensorToque(R, p.sensor, [obj]);
    if (p.avanca) { obj.position.z += p.avanca; obj.userData.posMontada = obj.position.clone(); }   // olhos e nariz por cima do pelo
  }
  for (const e of cfg.eletronica || []) add(R, pos(placa(e[1], e[2], e[0], CORES.pcb_verde, [[0, 0, 6, 6]], e[3]), ...e[4]), balanco, 2, { explode: [0, -20, -20] });
  if (cfg.bateria) add(R, pos(bateriaLipo(...cfg.bateria.dims, cfg.bateria.nome, cfg.bateria.spec), ...cfg.bateria.pos), balanco, 2, { explode: [0, -25, 0] });
  if (cfg.tela) {
    const ro = new Rosto(cfg.estilo, 448, Math.round(448 * cfg.tela.a / cfg.tela.l)); ro.mascaraRaio = cfg.tela.raio || 0; R.rostos.push(ro);
    const tex = new THREE.CanvasTexture(ro.canvas); tex.colorSpace = THREE.SRGBColorSpace;
    const tl = new THREE.Mesh(new THREE.PlaneGeometry(cfg.tela.l, cfg.tela.a), new THREE.MeshBasicMaterial({ map: tex, toneMapped: false, transparent: true }));
    tl.position.set(...cfg.tela.pos); tl.userData.textura = tex; R.telas.push({ grupo: tl, malha: tl, textura: tex });
    add(R, tl, cab, 5, { nome: 'Tela do rosto', categoria: 'tela', spec: cfg.tela.spec, explode: [0, 0, 20] });
  }
  R.capacidades = cfg.capacidades; R.passos = cfg.passos; R.stlFicha = 'SAIDA\\STL_impressao\\' + id;
  return R;
}
const olhoBrilho = (cor) => mat(cor, { emissivo: cor, brilho: 1.4, rugosidade: 0.1 });
function moflin() {
  return petPelucia('moflin', { nome: 'Casio Moflin', fabricante: 'Casio', pers: 'timido', voz: 'eilik',
    medidas: { l: 130, p: 180, a: 90, peso: 260, fonte: 'site oficial da Casio (casio.com/moflin): 130 × 90 × 180 mm, ~260 g' },
    resumo: 'Bichinho de pelo sem tela e sem aplicativo: aprende a personalidade pelo jeito que você segura; movimentos suaves, sons baixinhos e calor.',
    pecas: [{ n: 'corpo', nome: 'Corpo de pelo (casca + pelúcia)', cor: 0xc4c1bb, pelo: 5.5, sensor: 'cabeca', imprime: true, material: 'casca PLA oca + pelúcia sintética' },
      { avanca: 5.0, n: 'aro_e', nome: 'Pálpebra cinza do olho E', mat: mat(0x8d8d94, { rugosidade: 0.25 }) }, { avanca: 5.0, n: 'aro_d', nome: 'Pálpebra cinza do olho D', mat: mat(0x8d8d94, { rugosidade: 0.25 }) },
      { avanca: 5.0, n: 'olho_e', nome: 'Olho esquerdo', mat: mat(0x0b0b0d, { rugosidade: 0.05 }) }, { avanca: 5.0, n: 'olho_d', nome: 'Olho direito', mat: mat(0x0b0b0d, { rugosidade: 0.05 }) }],
    eletronica: [['Placa com sensores de toque e de movimento', 40, 30, 'proposta: ESP32-C3 + IMU + 4 pads de toque', [0, 40, 0]]],
    bateria: { dims: [40, 10, 30], nome: 'Bateria LiPo', spec: '3,7 V ~1.000 mAh (proposta)', pos: [0, 24, -10] },
    capacidades: [['carinho', 'Fica mais calmo e carinhoso quando é pego com jeito', 'v10 0:38'], ['tedio', 'Reage diferente depois de ficar sozinho', 'v10 0:50'],
      ['ronronar', 'Movimentos suaves, sons baixinhos e calor', 'v10 0:55'], ['personalidade', 'A personalidade cresce com o tempo', 'v10 1:05'], ['dormir', 'Dormir', 'v10']],
    passos: [['Casca', 'Imprima a casca oca e cubra com pelúcia sintética.'], ['Eletrônica', 'Placa com IMU e pads de toque por dentro; bateria embaixo; motor de vibração para "respirar".']] });
}
function ortomiUmi() {
  return petPelucia('ortomi_umi', { nome: 'Ortomi Umi', fabricante: 'Ortomi', pers: 'marrento', estilo: 'umi', voz: 'loona',
    medidas: { l: 80, p: 52, a: 58, peso: 150, fonte: 'estimado pela foto do v10 (aparelho baixo com duas abas atrás)' },
    resumo: 'Caixinha azul com tela, "o robô mais dramático do mundo": reações exageradas e opinião própria.',
    pecas: [{ n: 'corpo', nome: 'Corpo (caixinha azul)', cor: 0x4cb6d8, imprime: true, material: 'PLA azul oca', sensor: 'cabeca' },
      { n: 'tela_vidro', nome: 'Vidro da tela', mat: mat(0x06080b, { rugosidade: 0.06, metal: 0.3 }) },
      { n: 'aleta_e', nome: 'Aba de trás esquerda', cor: 0x4cb6d8, imprime: true }, { n: 'aleta_d', nome: 'Aba de trás direita', cor: 0x4cb6d8, imprime: true },
      { n: 'base', nome: 'Base', cor: 0x3a8fb0, imprime: true }],
    tela: { l: 60, a: 28, pos: [0, 26, 25.9], raio: 40, spec: 'LCD ~2,4"' },
    eletronica: [['Placa principal', 50, 34, 'proposta: ESP32-S3 + alto-falante', [0, 30, -10]]],
    capacidades: [['drama', 'Reação exagerada e dramática', 'v10 3:47'], ['bravo_umi', 'Diz quando não gostou, com drama', 'v10 3:55'], ['carinho', 'Fica radiante com atenção', 'v10 4:00'], ['piada', 'Piada', 'melhoria']],
    passos: [['Corpo', 'Imprima o corpo oco; tela atrás do vidro; (sem antena: na foto do vídeo 10 não há antena).'], ['Eletrônica', 'Placa e alto-falante dentro; base com bateria.']] });
}
function linkiki() {
  const R = petPelucia('linkiki', { nome: 'Linkiki', fabricante: 'Linke.ai', pers: 'carinhoso', voz: 'aibi',
    medidas: { l: 114, p: 99, a: 82, peso: 200, fonte: 'estimado pela foto do v10 (mais larga que alta)' },
    resumo: 'Bolinha de pelo verde-água com orelhinhas e olhos que brilham; lembra das conversas e continua de onde parou.',
    pecas: [{ n: 'corpo', nome: 'Corpo de pelo com orelhas', cor: 0x86e6d6, pelo: 4.2, sensor: 'cabeca', imprime: true, material: 'casca oca + pelúcia' },
      { avanca: 4.2, n: 'olho_e', nome: 'Olho luminoso E', mat: olhoBrilho(0xf4efff) }, { avanca: 4.2, n: 'olho_d', nome: 'Olho luminoso D', mat: olhoBrilho(0xf4efff) }],
    eletronica: [['Placa com microfone e memória', 40, 30, 'proposta: ESP32-S3 + 8 MB PSRAM + microfone', [0, 44, -6]]],
    capacidades: [['lembrar', 'Lembra o que você contou e continua a conversa', 'v10 5:08'], ['conversa', 'Conversa', 'v10 5:15'], ['carinho', 'Carinho', 'v10']],
    passos: [['Casca', 'Casca oca coberta de pelúcia verde-água; olhos de acrílico com LED atrás.']] });
  return R;
}
function kata() {
  // refeito 17/11 pelos quadros q_0176–0194 do v10: ovo alto de pelo branco com orelhinhas, máscara cinza, olhos de tela azuis,
  // narizinho preto (câmera) e base com 2 rodas + rodinha boba. Não é um gatinho sentado (a versão anterior estava errada).
  const R = petPelucia('kata', { nome: 'SwitchBot KATA Friends', fabricante: 'SwitchBot', pers: 'timido', voz: 'eilik', cabecaPivo: [0, 30, 0],
    medidas: { l: 172, p: 150, a: 222, peso: 900, fonte: 'estimado pelos quadros do v10 (altura do joelho da moça sentada no chão)' },
    resumo: 'Bichinho de pelo branco em forma de ovo, sobre rodas: máscara cinza com olhos de tela azuis e câmera no nariz. Muda com o tempo: no começo é curioso e tímido, depois aprende a rotina e fica mais próximo.',
    pecas: [{ n: 'corpo', nome: 'Corpo de pelo (ovo com orelhinhas)', cor: 0xf6f5f2, pelo: 4.0, sensor: 'cabeca', imprime: true, material: 'casca PLA oca + pelúcia branca', naCabeca: true },
      { avanca: 2.0, n: 'mascara', nome: 'Máscara cinza do rosto (pelo curto)', cor: 0x66686e, naCabeca: true, material: 'pelúcia cinza de pelo curto' },
      { avanca: 2.6, n: 'olho_e', nome: 'Olho de tela E (azul)', mat: olhoBrilho(0x2f86ff), naCabeca: true, cat: 'tela', spec: 'tela redonda GC9A01 (proposta)' },
      { avanca: 2.6, n: 'olho_d', nome: 'Olho de tela D (azul)', mat: olhoBrilho(0x2f86ff), naCabeca: true, cat: 'tela', spec: 'tela redonda GC9A01 (proposta)' },
      { avanca: 2.8, n: 'pupila_e', nome: 'Pupila E', mat: mat(0x0d1a2e, { rugosidade: 0.05 }), naCabeca: true }, { avanca: 2.8, n: 'pupila_d', nome: 'Pupila D', mat: mat(0x0d1a2e, { rugosidade: 0.05 }), naCabeca: true },
      { avanca: 2.6, n: 'nariz', nome: 'Narizinho (lente da câmera)', mat: mat(0x141418, { rugosidade: 0.05, metal: 0.3 }), naCabeca: true, cat: 'sensor', spec: 'câmera OV2640 atrás do nariz' },
      { n: 'base_rodas', nome: 'Base com rodas', cor: 0x8a8d93, imprime: true, material: 'PLA cinza oca' },
      { n: 'roda_e', nome: 'Roda esquerda', cor: 0x6f7277, imprime: true, material: 'TPU' }, { n: 'roda_d', nome: 'Roda direita', cor: 0x6f7277, imprime: true, material: 'TPU' },
      { n: 'roda_boba', nome: 'Rodinha boba (atrás)', cor: 0x6f7277, cat: 'mecanica', spec: 'esfera de 16 mm' }],
    eletronica: [['Placa principal', 44, 34, 'proposta: ESP32-S3 + câmera + IMU', [0, 110, -10]], ['Ponte H dos motores das rodas', 24, 20, 'DRV8833 + 2 motores N20', [0, 40, 0]]],
    bateria: { dims: [50, 12, 34], nome: 'Bateria LiPo', spec: '3,7 V ~2.000 mAh (proposta)', pos: [0, 54, -10] },
    capacidades: [['evoluir', 'Muda com o passar das semanas (tímido → próximo)', 'v10 5:50'], ['rotina', 'Aprende sua rotina', 'v10 6:00'], ['carinho', 'Carinho na cabeça', 'v10 q_0184'], ['andar', 'Anda pela casa sobre rodas', 'v10 q_0182']],
    passos: [['Base', 'Imprima a base, coloque os 2 motores N20 com as rodas de TPU e a rodinha boba atrás.'], ['Casca', 'Casca oca do ovo coberta de pelúcia branca; máscara de pelúcia cinza curta no rosto.'], ['Olhos e nariz', '2 telas redondas atrás de lentes; câmera atrás do nariz preto.']] });
  R.locomocao = 'rodas';   // anda pela casa (quadro q_0182)
  return R;
}
function pophie() {
  return petPelucia('pophie', { nome: 'Pophie', fabricante: 'Pophie', pers: 'brincalhao', voz: 'xodo', cabecaPivo: [0, 90, 0],
    medidas: { l: 130, p: 145, a: 155, peso: 865, fonte: 'Keyi (keyirobot.com): 130 × 145 × 155 mm, 865 g' },
    resumo: '"Forma de vida de IA": cabeça de pelo com olhos de tela grandes estilo anime e corpo de joão-bobo rosa; responde ao toque e no tempo certo da conversa.',
    pecas: [{ n: 'corpo_rosa', nome: 'Corpo de joão-bobo (rosa)', cor: 0xf4a7bd, imprime: true, material: 'PLA rosa oca com peso embaixo' },
      { n: 'coracao', nome: 'Coração branco da barriga (tela)', mat: mat(0xffffff, { rugosidade: 0.4 }) },
      { n: 'cabeca', nome: 'Cabeça de pelo com orelhas', cor: 0xf6f4f2, pelo: 3.2, naCabeca: true, sensor: 'cabeca', imprime: true, material: 'casca oca + pelúcia' },
      { avanca: 3.2, n: 'mascara', nome: 'Máscara cinza-clara do rosto', mat: mat(0xe6e9ee, { rugosidade: 0.45 }), naCabeca: true }, { avanca: 3.2, n: 'olho_tela_e', nome: 'Olho fechado E', mat: mat(0x59647a, { rugosidade: 0.5 }), naCabeca: true }, { avanca: 3.2, n: 'olho_tela_d', nome: 'Olho fechado D', mat: mat(0x59647a, { rugosidade: 0.5 }), naCabeca: true },
      { avanca: 3.2, n: 'nariz', nome: 'Narizinho', cor: 0x6a5a60, naCabeca: true }],
    eletronica: [['Placa com 2 telas redondas', 50, 30, 'proposta: ESP32-S3 + 2 × GC9A01 1,28"', [0, 78, 10]]],
    capacidades: [['carinho', 'Responde ao toque', 'v10 7:15'], ['conversa', 'Conversa no tempo certo', 'v10 7:20'], ['evoluir', 'Vai ficando "mais ela mesma" com o tempo', 'v10 7:25'], ['balancar', 'Balança como joão-bobo', 'quadros v10']],
    passos: [['Corpo', 'Corpo rosa oco com chumbinho embaixo (joão-bobo).'], ['Cabeça', 'Casca de pelúcia; 2 telas redondas nos olhos; servo de giro no pescoço.']] });
}
function bmoBrux() {
  const R = bmo('brux'); R.id = 'bmo_brux'; R.nome = 'BMO portátil (Brux, mini PC i7)'; R.fabricante = 'Brux (vídeo 9)';
  R.resumo = 'Mesma ideia do BMO, mas com mini PC (Intel i7-1280P, Iris Xe, 32 GB, tela 1200×980 90 Hz, bateria 5,4 Ah) para jogar; controle no lugar dos botões.';
  R.medidas = { l: 150, p: 128, a: 180, peso: 1400, fonte: 'quadros do v09 + ficha do vídeo (i7-1280P, 32 GB, 1200×980)' };
  R.capacidades = [['jogar', 'Joga videogame de verdade (PC i7)', 'v09 1:40'], ['botoes', 'Botões e direcional como controle', 'v09 1:10'], ['acordar_bmo', 'Rosto do BMO na tela', 'v09 1:20']];
  R.stlFicha = 'SAIDA\\STL_impressao\\bmo_brux';
  R.passos = [
    ['Peças', 'Placa de mini PC i7-1280P (32 GB, SSD NVMe), tela 1200×980 90 Hz, bateria 5,4 Ah com proteção, conversor de tensão, alto-falante, placa de botões.'],
    ['Desenho', 'Caixa funda (150 × 180 × 128 mm) para caber a placa com o cooler; janela de tela quase quadrada na tampa da frente.'],
    ['Imprimir', 'Caixa, tampa da frente, botões, braços e pernas (SAIDA\\STL_impressao\\bmo_brux); lixe, primer e tinta verde-água.'],
    ['Ligar', 'Tela no conector eDP da placa; botões viram controle USB (Pro Micro); bateria → carregador USB-C PD → entrada DC da placa; conversor para 5 V.'],
    ['Fechar', 'Tampa da frente presa por 16 ímãs; ventilação na lateral alinhada com o cooler.'],
  ];
  return R;
}

// máscara de cantos arredondados (branco = aparece) para a tela do EMO ficar do formato do vidro
function cantosRedondos(w, h, r) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d');
  g.fillStyle = '#000'; g.fillRect(0, 0, w, h); g.fillStyle = '#fff'; g.beginPath(); g.roundRect(0, 0, w, h, r); g.fill();
  const t = new THREE.CanvasTexture(c); return t;
}
export const CATALOGO = [
  { id: 'emo', nome: 'EMO Go Home', criar: () => emo('gohome') },
  { id: 'emo_original', nome: 'EMO original', criar: () => { const r = emo('original'); r.id = 'emo_original'; return r; } },
  { id: 'eilik', nome: 'Eilik', criar: () => eilik('branco') },
  { id: 'eilik_dq', nome: 'Eilik DQ (laranja)', criar: () => eilik('dq') },
  { id: 'aibi', nome: 'AIBI Pocket', criar: aibi },
  { id: 'loona', nome: 'Loona', criar: loona },
  { id: 'looi', nome: 'LOOI', criar: looi },
  { id: 'bmo', nome: 'BMO (Bren Poly, modelo aberto)', criar: bmoOficial },
  { id: 'walle', nome: 'Mini WALL-E', criar: walle },
  { id: 'bmo_brux', nome: 'BMO portátil (Brux)', criar: bmoBrux },
  { id: 'moflin', nome: 'Casio Moflin', criar: moflin },
  { id: 'ortomi_umi', nome: 'Ortomi Umi', criar: ortomiUmi },
  { id: 'linkiki', nome: 'Linkiki', criar: linkiki },
  { id: 'kata', nome: 'KATA Friends', criar: kata },
  { id: 'pophie', nome: 'Pophie', criar: pophie },
];
export function criarRobo(id) { const c = CATALOGO.find(x => x.id === id) || CATALOGO[0]; return c.criar(); }
export { novoRobo, junta, add, sensorToque, rostoEm };
