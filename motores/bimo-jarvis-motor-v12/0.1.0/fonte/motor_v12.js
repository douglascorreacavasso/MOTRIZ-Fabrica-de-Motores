// motor_lab2_CIENTIFICO.js
// Motor isolado em Node.js puro para o cerebro_lab_cognitivo.json
// Versão com EMISSÃO CIENTÍFICA COMPLETA em JSON por turno.
//
// O que muda em relação ao motor_lab2.js original:
//   — cada turno gera um relatório científico detalhado (ver seção RELATÓRIO)
//   — o relatório é gravado em  ./relatorios/turno_<N>_<timestamp>.json
//   — o terminal continua imprimindo um resumo legível (não some nada)
//   — ZERO alteração na lógica de propagação, Hebb ou decay — só observação
//
// Uso:
//   node motor_lab2_CIENTIFICO.js
//   (coloque na mesma pasta do cerebro_lab_cognitivo.json)

const fs   = require('fs');
const path = require('path');
const http = require('http');
const { exec } = require('child_process');
// (sem layer externo — toda a lógica nova é nativa no motor, no bloco de FÍSICAS NATIVAS abaixo)

// ===================== SENSOR VISUAL: imagem -> dados puros =====================
// O motor NAO interpreta a imagem. Ele so a converte nos dados crus que o
// computador ja usa (matriz de pixels RGB) e etiqueta como 'visual'. Quem
// "enxerga" (processa esses numeros) e o cerebro, por calculo.
let _jpegDecoder = null;
try { _jpegDecoder = require('jpeg-js'); } catch(e) {
  try { _jpegDecoder = require(path.join(__dirname,'node_modules','jpeg-js')); } catch(e2) {}
}

// Converte um buffer de imagem em matriz de amostras RGB (grade NxN).
// Retorna { largura, altura, amostras:[[r,g,b],...], tokens:[...] }
function imagemParaDadosPuros(buf, grade) {
  grade = grade || 8;
  if (!_jpegDecoder) return null; // sem decoder, cerebro recebe so a etiqueta
  let img;
  try { img = _jpegDecoder.decode(buf, { useTArray: true }); } catch(e) { return null; }
  const w = img.width, h = img.height;
  const amostras = [];
  const passoX = Math.max(1, Math.floor(w / grade));
  const passoY = Math.max(1, Math.floor(h / grade));
  for (let gy = 0; gy < grade; gy++) {
    for (let gx = 0; gx < grade; gx++) {
      const px = Math.min(w-1, gx * passoX), py = Math.min(h-1, gy * passoY);
      const idx = (py * w + px) * 4;
      amostras.push([img.data[idx], img.data[idx+1], img.data[idx+2]]);
    }
  }
  // gera tokens de dados crus que o cerebro recebe (numeros + etiqueta visual)
  // cada amostra vira um token "visual_rgb_R_G_B" - dado puro, sem nome de cor
  const tokens = [];
  for (const [r,g,b] of amostras) {
    tokens.push(`visual_rgb_${r}_${g}_${b}`);
  }
  return { largura: w, altura: h, amostras, tokens };
}

// ===================== CONFIGURAÇÃO =====================
const CAMINHO_JSON              = path.join(__dirname, 'cerebro_v12.json');  // cérebro FINAL (cópia isolada do BIM)
const DIR_RELATORIOS            = path.join(__dirname, 'relatorios');
const PORTA                     = 8479;                                       // porta do motor v12 dentro do BIM
const BIM_SEM_RELATORIO         = true;                                       // desliga o dump de 77MB/turno (performance)
const TAXA_HEBB                 = 0.05;
const TAXA_DECAY                = 0.01;
const CICLOS_PROPAGACAO         = 6;
const ENERGIA_INICIAL           = 100;
const PESO_REFERENCIA           = 200;
const PESO_MINIMO               = 1;
const SALVAR_A_CADA_N           = 100;   // BIM: salvar bem menos (era 5) — 507MB/save bloqueava o motor
const EMPURRAO_CAMADA_VENCEDORA = 8;
const MAX_ARESTAS_NOVAS_POR_TURNO = 40;
const PESO_INICIAL_ARESTA_NOVA  = 20;
const FATOR_SATURACAO           = 30;
const PESO_MAX                  = 5000;   // [FIX] teto do peso da aresta. Perto dos pesos emergentes legitimos (~1800);
                                          // impede explosao p/ bilhoes E a inundacao de energia (peso/200 alto demais floda o grafo -> OOM).
const LIMITE_TELEMETRIA         = 3000;   // [FIX OOM] max de transmissoes gravadas no relatorio por turno. So telemetria: a propagacao real roda sempre.


// ===================== 1. CARGA DO GRAFO =====================
// lê a tabela BONUS_TIPO do próprio cérebro (nó de config) - dado, não código
function lerBonusTipo(grafo) {
  if (grafo._bonusTipoCache) return grafo._bonusTipoCache;
  const cfg = grafo.mapaNodes.get('[CONFIG_PROPAGACAO]');
  const tab = (cfg && cfg._bonus_tipo) ? cfg._bonus_tipo : { normal: 1.0 };
  grafo._bonusTipoCache = tab;
  return tab;
}

function carregarGrafo(caminho) {
  console.log(`Lendo ${caminho} ...`);
  const raw  = fs.readFileSync(caminho, 'utf-8');
  const dados = JSON.parse(raw);

  const nodes = dados.nodes;
  const edges = dados.edges;

  const mapaNodes   = new Map();
  const saidasPorNo = new Map();

  for (const n of nodes) mapaNodes.set(n.id, n);

  // [FIX CRASH acumulador/threshold] higieniza TODO no na carga:
  // nos antigos/corrompidos podem nao ter 'acumulador' ou 'threshold' (ou ter NaN),
  // o que quebrava v112_rotear no '.toFixed(4)' e propagava NaN. Defaults seguros.
  let _saneados = 0;
  for (const n of nodes) {
    if (typeof n.acumulador !== 'number' || !Number.isFinite(n.acumulador)) { n.acumulador = 0; _saneados++; }
    if (typeof n.threshold  !== 'number' || !Number.isFinite(n.threshold)  || n.threshold <= 0) { n.threshold = 5; }
  }
  if (_saneados) console.log(`[higiene] ${_saneados} no(s) sem 'acumulador' valido -> corrigido para 0.`);

  // [FIX EXPLOSAO] higieniza pesos das arestas: clampa NaN/Infinito/negativo e teto PESO_MAX.
  // Brains antigos podem ter pesos que explodiram p/ bilhoes -> estouravam a serializacao do relatorio/save.
  let _arestasClamp = 0;
  for (const e of edges) {
    if (typeof e.peso !== 'number' || !Number.isFinite(e.peso)) { e.peso = PESO_INICIAL_ARESTA_NOVA; _arestasClamp++; }
    else if (e.peso > PESO_MAX) { e.peso = PESO_MAX; _arestasClamp++; }
    else if (e.peso < 0) { e.peso = PESO_MINIMO; _arestasClamp++; }
    if (!saidasPorNo.has(e.from)) saidasPorNo.set(e.from, []);
    saidasPorNo.get(e.from).push(e);
  }
  if (_arestasClamp) console.log(`[higiene] ${_arestasClamp} aresta(s) com peso invalido/explodido -> normalizado (teto ${PESO_MAX}).`);

  console.log(`Grafo carregado: ${nodes.length} nós, ${edges.length} arestas.\n`);
  const _grafoFinal = { dados, nodes, edges, mapaNodes, saidasPorNo };
  try { quarentenaInterna(_grafoFinal); } catch(e){}
  return _grafoFinal;
}

// ===================== AUXILIARES DE TEXTO =====================
function tokenizar(texto) {
  // O motor NAO mutila o dado: preserva acentos, simbolos (#, -, etc) e maiusculas.
  // Ele so quebra em tokens por espaco/pontuacao-separadora, mantendo o conteudo cru.
  // O cerebro (nao o motor) decide o que cada token significa.
  return texto
    .split(/\s+/)                       // quebra so por espaco em branco
    .map(t => t.trim())
    .filter(t => t.length > 0);          // mantem TUDO, inclusive tokens de 1 char e simbolos
}

// versao normalizada usada apenas para CASAR com nos existentes (busca tolerante),
// sem alterar o dado cru que entra no cerebro
function normalizarParaBusca(tok) {
  return String(tok).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
}

// ===================== I/O ORGANICO: STREAM DE CARACTERE CRU =====================
// O motor NAO quebra o dado em conceitos nem escolhe quem recebe energia. Ele so'
// garante a SUPERFICIE SENSORIAL (um receptor por caractere, alfabeto aberto, igual
// fotorreceptor da retina) e injeta 1 pulso por caractere cru — espaco, virgula, '?',
// acento, TUDO entra. Quem segmenta (char->bigrama->palavra->conceito) e' o CEREBRO.
function streamarCaracteres(texto, grafo) {
  // MOTOR PURO: nao cria estrutura. So' OLHA o receptor sensorial que o CEREBRO ja' tem
  // pra cada caractere e devolve o id pra injecao de energia. Caractere sem receptor cai
  // no receptor generico 'char_desconhecido' (o cerebro decide o que e') — nada se perde
  // e o motor nao inventa no'. O sensorio (a "retina") e' DADO DO CEREBRO, nao do motor.
  const { mapaNodes } = grafo;
  const ids = [];
  for (const ch of [...String(texto)]) {
    let key = ch.toLowerCase();
    if (ch === ' ' || ch === '\t' || ch === '\n' || ch === '\r') key = '__sp';
    let id = 'char_' + key;
    let no = mapaNodes.get(id);
    if (!no) { id = 'char_desconhecido'; no = mapaNodes.get(id); } // fallback no proprio cerebro
    if (!no) continue;                                            // sem receptor: motor NAO cria nada
    if (!ids.includes(id)) ids.push(id);                          // ordem de chegada, sem repetir
  }
  return ids;
}

function localizarNosPorTexto(tokens, nodes) {
  const encontrados = new Set();
  // normaliza tokens SO para casar (o dado cru ja entrou no cerebro a parte)
  const tokNorm = tokens.map(normalizarParaBusca).filter(t => t.length >= 2);
  for (const n of nodes) {
    const idNorm = normalizarParaBusca(n.id);
    for (const tok of tokNorm) {
      if (idNorm === tok) { encontrados.add(n.id); break; }
    }
    for (const tok of tokNorm) {
      if (tok.startsWith('camada:') && n.camada &&
          normalizarParaBusca(n.camada) === tok.split(':')[1]) {
        encontrados.add(n.id);
      }
    }
    if (!n.text) continue;
    const textoNo = normalizarParaBusca(n.text);
    for (const tok of tokNorm) {
      const regex = new RegExp('\\b' + tok.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '\\b');
      if (textoNo === tok || regex.test(textoNo)) {
        encontrados.add(n.id); break;
      }
    }
  }
  return [...encontrados];
}

// ===================== CRIAÇÃO POR NECESSIDADE (sinaptogênese) =====================
// O cérebro registra o que percebe: tokens sem nó viram nós novos. Não é o motor
// "decidindo" - é o grafo crescendo conforme recebe dados, como o cérebro real
// cria neurônios para padrões novos (ex: um padrão de pixel nunca visto).
function criarNosPorNecessidade(tokens, grafo) {
  const { mapaNodes, nodes, saidasPorNo } = grafo;
  const criados = [];
  let proxId = grafo.dados._next_node_id || (nodes.length + 7000000);
  // normaliza para nao duplicar
  const existentesNorm = new Set();
  for (const n of nodes) {
    if (n.text) existentesNorm.add(normalizarParaBusca(n.text));
    existentesNorm.add(normalizarParaBusca(n.id));
  }
  for (const tok of tokens) {
    const tn = normalizarParaBusca(tok);
    if (tn.length < 2) continue;
    if (existentesNorm.has(tn)) continue;
    // cria o nó (o cérebro registra o que percebeu)
    const ehVisual = tok.startsWith('visual_rgb_') || tok === 'dado_visual';
    const novoId = `n_${proxId++}`;
    const novo = {
      id: novoId,
      text: tok,                              // guarda o dado CRU (acentos/simbolos preservados)
      camada: ehVisual ? 'percepcao_visual' : 'aprendido',
      acumulador: 0,
      threshold: 5,
      mass: 5,
      _disparos: 0,
      _valencia_pos: 0, _valencia_neg: 0,
      _homeostase: 0.05,
      _grau_entrada: 1, _contraste: 2,
      _texto_base: normalizarParaBusca(tok),
      _saturacao: 150,
      _profundidade: 'superficial',
      _criado_turno: grafo.turno || 0,
      _criado_por: 'necessidade',
      // nó novo nasce no regime LEVE: alta plasticidade, aprende rápido.
      // Conforme for reforçado, migra pra ponte e depois denso (consolidação natural).
      _regime: 'leve', _freq_banda: 3.0, _plasticidade: 0.35, _decay_regime: 0.92
    };
    nodes.push(novo);
    mapaNodes.set(novoId, novo);
    if (!saidasPorNo.has(novoId)) saidasPorNo.set(novoId, []);
    existentesNorm.add(tn);
    criados.push(novoId);
  }
  grafo.dados._next_node_id = proxId;
  return criados;
}

// ===================== 2. PROPAGAÇÃO COM RASTREAMENTO CIENTÍFICO =====================
function v112_rotear(entradaTexto, grafo) {
  const { mapaNodes, saidasPorNo, nodes } = grafo;
  // [I/O ORGANICO] O motor NAO tokeniza em conceito nem escolhe destino. Ele streama o
  // CARACTERE CRU pros receptores sensoriais (percepcao_char) e roda os ciclos. Quem
  // quebra/roteia o dado e' o CEREBRO (char -> bigrama -> palavra -> conceito), organico.
  const tokens = tokenizar(entradaTexto);
  grafo._entradaRecente = new Set(tokens.map(t => String(t).toLowerCase()));
  // [I/O BLOCO] O motor ENTREGA o bloco. O CEREBRO quebra: reconhece as palavras que ja' conhece
  // (localizarNosPorTexto) e APRENDE as novas (criarNosPorNecessidade). Sem picar em caractere —
  // isso fazia 1 letra comum saturar e tudo virava saudacao. Quem segmenta o bloco e' o cerebro.
  let idsIniciais = localizarNosPorTexto(tokens, nodes);
  const _aprendidosNovos = criarNosPorNecessidade(tokens, grafo);
  for (const _id of _aprendidosNovos) if (!idsIniciais.includes(_id)) idsIniciais.push(_id);
  grafo._seedsTurno = idsIniciais.slice(); // contabilidade: o que a ENTRADA semeou (p/ reflexão da fala)
  // [FIX FALA] _ultimoInput alimenta TODO o sistema de resposta estruturada
  // (montarRespostaGramatical, operarQuantitativo, maisParecidoCom, responderPorConvergencia).
  // Ele era LIDO em lerFalaDaBoca mas NUNCA era setado -> as templates recebiam ''
  // e nunca disparavam, jogando toda entrada no fallback "cola palavras quentes" (gibberish).
  // Sem podar nada: só religa a entrada ao órgão de montar frase que o cérebro já tinha.
  grafo._ultimoInput = entradaTexto;
  const _bonusTab = lerBonusTipo(grafo); // tabela semântica lida do cérebro

  const log = [];

  // ── ESTRUTURA DO RELATÓRIO CIENTÍFICO ──────────────────────────────────
  // Cada campo documenta um aspecto diferente da física do grafo:
  //   entrada_*      → o que chegou e como foi tokenizado
  //   nos_ativados   → snapshot de cada nó antes/durante/depois do disparo
  //   arestas_usadas → cada transmissão de energia com todos os fatores
  //   ciclos         → a evolução temporal da propagação
  //   camadas        → disputa de setores e tally energético
  const relatorio = {
    entrada_texto:    entradaTexto,
    entrada_tokens:   tokens,
    nos_semente:      [],   // nós tocados diretamente pela entrada
    ciclos:           [],   // um objeto por ciclo de propagação
    camadas_tally:    {},   // energia acumulada por camada após todos os ciclos
    camada_vencedora: null,
    empurrao_aplicado_em: [],
    nos_ativados:     {},   // mapa id → {antes, depois, delta, disparos_neste_turno}
    arestas_usadas:   [],   // cada transmissão de energia individualmente
    disparados:       []    // ids que cruzaram o threshold
  };

  if (idsIniciais.length === 0) {
    log.push(`Nenhum nó correspondeu aos tokens: [${tokens.join(', ')}]`);
    relatorio.sem_correspondencia = true;
    return { disparados: [], log, relatorio };
  }

  // ── SNAPSHOT PRÉ-INJEÇÃO ───────────────────────────────────────────────
  // Grava o estado de cada nó ANTES de qualquer energia entrar.
  // Isso permite calcular o delta exato causado por este turno.
  for (const id of idsIniciais) {
    const no = mapaNodes.get(id);
    relatorio.nos_semente.push({
      id,
      texto:          no.text      || '(sem texto)',
      camada:         no.camada    || '(sem camada)',
      acumulador_pre: no.acumulador,
      threshold:      no.threshold,
      _valencia_pos:  no._valencia_pos || 0,
      _valencia_neg:  no._valencia_neg || 0,
      _homeostase:    no._homeostase   || 0,
      _dormindo:      no._dormindo     || false
    });
    // inicializa rastreamento deste nó
    relatorio.nos_ativados[id] = {
      texto:              no.text || '(sem texto)',
      camada:             no.camada || '(sem camada)',
      acumulador_pre:     no.acumulador,
      acumulador_pos:     null,   // preenchido após todos os ciclos
      delta_acumulador:   null,
      threshold:          no.threshold,
      disparou:           false,
      disparos_neste_turno: 0,
      ciclo_primeiro_disparo: null
    };
  }

  // injeta pulso inicial
  for (const id of idsIniciais) {
    const no = mapaNodes.get(id);
    const pre = no.acumulador;
    no.acumulador = Math.min(pre + ENERGIA_INICIAL, no.threshold * FATOR_SATURACAO);
    relatorio.nos_ativados[id].acumulador_pos_injecao = no.acumulador;
    relatorio.nos_ativados[id].energia_injetada       = no.acumulador - pre;
  }
  log.push(`Pulso inicial (${ENERGIA_INICIAL}) injetado em: ${idsIniciais.join(', ')}`);

  const disparadosNoTurno = new Set();
  let ativos = new Set(idsIniciais);

  // ── LOOP DE CICLOS ─────────────────────────────────────────────────────
  for (let ciclo = 0; ciclo < CICLOS_PROPAGACAO && ativos.size > 0; ciclo++) {
    const dadosCiclo = {
      ciclo,
      nos_ativos_inicio: [...ativos],
      disparos:          [],   // nós que cruzaram threshold neste ciclo
      transmissoes:      [],   // cada aresta que carregou energia
      nos_ativos_fim:    []    // calculado ao final do ciclo
    };

    const proximosAtivos = new Set();

    for (const id of ativos) {
      const no = mapaNodes.get(id);
      if (!no || no._dormindo) continue;
      if (no.acumulador < no.threshold) continue;

      // ── EVENTO DE DISPARO ──────────────────────────────────────────────
      disparadosNoTurno.add(id);
      no._disparos = (no._disparos || 0) + 1;

      // garante snapshot do nó disparador
      if (!relatorio.nos_ativados[id]) {
        relatorio.nos_ativados[id] = {
          texto:               no.text || '(sem texto)',
          camada:              no.camada || '(sem camada)',
          acumulador_pre:      no.acumulador,  // já modificado, melhor que nada
          threshold:           no.threshold,
          disparou:            false,
          disparos_neste_turno: 0,
          ciclo_primeiro_disparo: null
        };
      }
      const snap = relatorio.nos_ativados[id];
      snap.disparou = true;
      snap.disparos_neste_turno++;
      if (snap.ciclo_primeiro_disparo === null) snap.ciclo_primeiro_disparo = ciclo;

      const eventDisparo = {
        id,
        texto:       no.text || '(sem texto)',
        camada:      no.camada,
        acumulador:  no.acumulador,
        threshold:   no.threshold,
        excesso:     no.acumulador - no.threshold   // energia além do threshold = o que vai propagar
      };
      dadosCiclo.disparos.push(eventDisparo);
      log.push(
        `[ciclo ${ciclo}] ${id} (${no.camada}) disparou — ` +
        `acum=${no.acumulador.toFixed(2)} / thresh=${no.threshold} / excesso=${eventDisparo.excesso.toFixed(2)}`
      );

      // ── TRANSMISSÃO PELAS ARESTAS (aritmetica cognitiva cabeada) ───────
      const saidas = saidasPorNo.get(id) || [];
      // INIBICAO LATERAL + ESPECIFICIDADE: pre-calcula o peso efetivo de cada
      // saida = peso^contraste / grau_entrada_destino. A cola (grau alto) se
      // dilui sozinha; o forte domina. Normaliza pela soma (winner-takes-most).
      let somaEfetiva = 0;
      const efetivos = [];
      for (const aresta of saidas) {
        if (aresta._dormindo) { efetivos.push(0); continue; }
        const dst = mapaNodes.get(aresta.to);
        if (!dst) { efetivos.push(0); continue; }
        const contraste = dst._contraste || 2;
        const grauEnt   = dst._grau_entrada || 1;
        // BÔNUS SEMÂNTICO: lê do cérebro o multiplicador do tipo da aresta
        // (causal x1.4, contradicao x0.5...). É dado no grafo, o motor só multiplica.
        const bonus = _bonusTab[aresta.tipo] != null ? _bonusTab[aresta.tipo] : 1.0;
        // VALOR INFORMACIONAL: energia flui mais pra conceitos que INFORMAM (azul=1.8)
        // e menos pros conectores genéricos (eu=0.2, de=0.3). Significado > frequência.
        const valorInfo = dst._valor_info != null ? dst._valor_info : 1.0;
        const pe = (Math.pow(aresta.peso || 1, contraste) / grauEnt) * bonus * valorInfo;
        efetivos.push(pe);
        somaEfetiva += pe;
      }
      if (somaEfetiva <= 0) somaEfetiva = 1;

      for (let si = 0; si < saidas.length; si++) {
        const aresta = saidas[si];
        if (aresta._dormindo) continue;
        const destino = mapaNodes.get(aresta.to);
        if (!destino) continue;

        // fracao da energia que segue por esta aresta (normalizada = nao satura)
        const fracao          = efetivos[si] / somaEfetiva;
        const energiaBruta    = no.acumulador * fracao;
        const homeostase      = destino._homeostase ?? 0;
        const energiaHomeo    = energiaBruta * (1 - homeostase);
        const valenciaPos     = destino._valencia_pos || 0;
        const valenciaNeg     = destino._valencia_neg || 0;
        const deltaValencia   = valenciaPos - valenciaNeg;
        const energiaFinal    = energiaHomeo + deltaValencia;

        // CO-DISPARO (sacada): se o destino acende a 2+ ciclos da origem,
        // registra o rastro. A ponte indireta vira cabo sozinha (efeito cascata).
        if (ciclo >= 1) {
          aresta._co_disparo = (aresta._co_disparo || 0) + energiaFinal;
        }

        if (energiaFinal <= 0) {
          if (relatorio.arestas_usadas.length < LIMITE_TELEMETRIA)  // [FIX OOM] limita telemetria de bloqueio
          dadosCiclo.transmissoes.push({
            aresta_id:      aresta.id || `${aresta.from}->${aresta.to}`,
            de:             id,
            para:           aresta.to,
            peso_aresta:    aresta.peso,
            energia_bruta:  +energiaBruta.toFixed(4),
            homeostase_destino: homeostase,
            energia_apos_homeostase: +energiaHomeo.toFixed(4),
            valencia_pos:   valenciaPos,
            valencia_neg:   valenciaNeg,
            delta_valencia: deltaValencia,
            energia_final:  +energiaFinal.toFixed(4),
            transmitida:    false,
            motivo_bloqueio: 'energia_final <= 0'
          });
          continue;
        }

        // [FIX CRASH] guarda em runtime: no sem acumulador/threshold valido nao derruba o motor
        if (!Number.isFinite(destino.acumulador)) destino.acumulador = 0;
        if (!Number.isFinite(destino.threshold) || destino.threshold <= 0) destino.threshold = 5;
        const acumAntes = destino.acumulador;
        destino.acumulador = Math.min(acumAntes + energiaFinal, destino.threshold * FATOR_SATURACAO);
        const acumDepois   = destino.acumulador;
        const saturou      = acumDepois === destino.threshold * FATOR_SATURACAO;

        // registra snapshot do destino se ainda não existe
        if (!relatorio.nos_ativados[aresta.to]) {
          relatorio.nos_ativados[aresta.to] = {
            texto:               destino.text || '(sem texto)',
            camada:              destino.camada || '(sem camada)',
            acumulador_pre:      acumAntes,
            threshold:           destino.threshold,
            disparou:            false,
            disparos_neste_turno: 0,
            ciclo_primeiro_disparo: null
          };
        }

        // [FIX OOM] grava a transmissão (telemetria) SO ate o limite. A propagacao real
        // (destino.acumulador acima + proximosAtivos.add abaixo) acontece SEMPRE.
        if (relatorio.arestas_usadas.length < LIMITE_TELEMETRIA) {
        const transmissao = {
          aresta_id:               aresta.id || `${aresta.from}->${aresta.to}`,
          de:                      id,
          de_texto:                no.text || '(sem texto)',
          para:                    aresta.to,
          para_texto:              destino.text || '(sem texto)',
          ciclo,
          peso_aresta:             aresta.peso,
          // física passo a passo
          acumulador_origem:       +no.acumulador.toFixed(4),
          fator_normalizacao:      PESO_REFERENCIA,
          energia_bruta:           +energiaBruta.toFixed(4),     // acum_origem × (peso / ref)
          homeostase_destino:      homeostase,
          energia_apos_homeostase: +energiaHomeo.toFixed(4),     // bruta × (1 - homeo)
          valencia_pos_destino:    valenciaPos,
          valencia_neg_destino:    valenciaNeg,
          delta_valencia:          deltaValencia,
          energia_final:           +energiaFinal.toFixed(4),     // homeo + delta_valencia
          acumulador_destino_antes: +acumAntes.toFixed(4),
          acumulador_destino_depois: +acumDepois.toFixed(4),
          delta_acumulador_destino: +(acumDepois - acumAntes).toFixed(4),
          saturou,
          transmitida:             true
        };
        dadosCiclo.transmissoes.push(transmissao);
        relatorio.arestas_usadas.push(transmissao);
        }

        proximosAtivos.add(destino.id);
      }

      // o nó gasta o threshold e mantém o excesso
      no.acumulador -= no.threshold;
      if (no.acumulador > 0) proximosAtivos.add(id);
    }

    dadosCiclo.nos_ativos_fim = [...proximosAtivos].slice(0, LIMITE_TELEMETRIA); // [FIX OOM] so telemetria; 'ativos' abaixo usa o conjunto completo
    relatorio.ciclos.push(dadosCiclo);
    ativos = proximosAtivos;
  }

  // ── TALLY POR CAMADA + EMPURRÃO ────────────────────────────────────────
  const LIMIAR_TALLY = 0.5;
  const porCamada    = {};
  for (const n of nodes) {
    if ((n.acumulador || 0) > LIMIAR_TALLY) {
      porCamada[n.camada] = (porCamada[n.camada] || 0) + n.acumulador;
    }
  }
  relatorio.camadas_tally = Object.fromEntries(
    Object.entries(porCamada).sort((a, b) => b[1] - a[1])  // ordena do mais ativo ao menos
  );

  let camadaVencedora = null, energiaMax = 0;
  for (const c in porCamada) {
    if (porCamada[c] > energiaMax) { energiaMax = porCamada[c]; camadaVencedora = c; }
  }

  if (camadaVencedora) {
    for (const n of nodes) {
      if (n.camada === camadaVencedora && (n.acumulador || 0) > LIMIAR_TALLY) {
        n.acumulador += EMPURRAO_CAMADA_VENCEDORA;
        relatorio.empurrao_aplicado_em.push({
          id:             n.id,
          texto:          n.text || '(sem texto)',
          acumulador_pos_empurrao: n.acumulador
        });
      }
    }
    log.push(`Camada vencedora: ${camadaVencedora} (energia total=${energiaMax.toFixed(1)})`);
  }
  relatorio.camada_vencedora = camadaVencedora;
  relatorio.energia_camada_vencedora = energiaMax;

  // ── SNAPSHOT PÓS-PROPAGAÇÃO de todos os nós tocados ───────────────────
  for (const id of Object.keys(relatorio.nos_ativados)) {
    const no   = mapaNodes.get(id);
    const snap = relatorio.nos_ativados[id];
    if (no) {
      snap.acumulador_pos      = +no.acumulador.toFixed(4);
      snap.delta_acumulador    = +(no.acumulador - snap.acumulador_pre).toFixed(4);
    }
  }

  relatorio.disparados = [...disparadosNoTurno];
  return { disparados: [...disparadosNoTurno], log, relatorio, camadaVencedora };
}

// ===================== HOMEOSTASE =====================
// ===================== MANUTENÇÃO: reescala nós saturados (lê limiar do cérebro) =====================
// Quando a soma das saídas de um nó satura (energia não consegue escolher destino),
// reescala mantendo a proporção. É a glia/sono fazendo poda reversível. Limiar no cérebro.
// ===================== ARENA DE COMPETIÇÃO COGNITIVA =====================
// Hipóteses que competem pelo MESMO alvo se inibem (seleção natural):
// a mais ativa absorve energia das rivais, até sobrar um vencedor.
// É inibição lateral — cálculo de energia puro, cabeado por co-alvo.
// ===================== MODULAÇÃO COGNITIVA (Sistema 1 vs Sistema 2) =====================
// As camadas de PROCESSO (dúvida, metacognição) são amortecidas por padrão: elas
// rodam em segundo plano, sem soterrar a resposta direta. É a inibição do "Sistema 2"
// que só deve dominar sob incerteza. Os fatores são DADO no cérebro.
const _CAMADAS_PROCESSO = new Set(['planejamento','curiosidade','inferencia','exec',
  'digestao','auto_teste','criacao','contrapeso','dialogo_interno','abstracao',
  'tec_padrao','meta','simulacao','fluxo']);

// ===================== CONVERGÊNCIA HIERÁRQUICA (emergência de conceito-pai) =====================
// Quando MÚLTIPLOS conceitos ativos apontam para o mesmo alvo, esse alvo recebe
// energia somada — é como a abstração emerge: café+chá+chocolate -> "quente".
// A energia SOBE o nível hierárquico em vez de só se espalhar lateralmente.
function convergenciaHierarquica(grafo, disparados) {
  if (!disparados || disparados.length < 2) return;
  const cfgM = grafo.mapaNodes.get('[CONFIG_MANUTENCAO]');
  const forcaConv = (cfgM && cfgM._forca_convergencia != null) ? cfgM._forca_convergencia : 0.4;
  const ativosSet = new Set(disparados);

  // conta quantos nós ATIVOS apontam para cada alvo, e soma a energia que mandam
  const convergencia = new Map(); // alvoId -> {fontes, energiaTotal}
  for (const id of disparados) {
    const noFonte = grafo.mapaNodes.get(id);
    if (!noFonte) continue;
    const saidas = grafo.saidasPorNo.get(id);
    if (!saidas) continue;
    for (const e of saidas) {
      if (e._dormindo) continue;
      if (!convergencia.has(e.to)) convergencia.set(e.to, { fontes: 0, energia: 0 });
      const conv = convergencia.get(e.to);
      conv.fontes++;
      conv.energia += (noFonte.acumulador || 0) * (e.peso || 1);
    }
  }

  // alvos com 2+ fontes convergentes recebem bônus: a abstração emerge.
  // quanto mais conceitos convergem, mais forte o conceito-pai acende.
  for (const [alvoId, conv] of convergencia) {
    if (conv.fontes < 2) continue;
    const alvo = grafo.mapaNodes.get(alvoId);
    if (!alvo) continue;
    // o bônus escala com o NÚMERO de fontes convergentes (não só a energia)
    // 2 fontes = pouco, 3+ = emergência clara do conceito-pai
    const bonusConvergencia = conv.energia * forcaConv * Math.log2(conv.fontes);
    alvo.acumulador = (alvo.acumulador || 0) + bonusConvergencia / 100;
  }
}

// ===================== REFORÇO DO CAMINHO NEURAL COMPLETO (no acerto) =====================
// Quando a resposta está certa, reforça TODA a trajetória que levou a ela:
// as arestas entre os nós que dispararam juntos no caminho da pergunta à resposta.
// Ensina o cérebro o caminho inteiro do raciocínio certo, não só o destino.
function reforcarCaminhoCompleto(grafo, disparados, idsEntrada, idResposta, intensidade) {
  intensidade = intensidade || 0.5;
  const ativos = new Set(disparados);
  if (!ativos.has(idResposta)) return { reforcadas: 0 };
  // BFS reverso da resposta até a entrada, seguindo só nós que dispararam.
  // reforça cada aresta no caminho (a trilha que a energia percorreu).
  const visitado = new Set([idResposta]);
  let fronteira = [idResposta];
  let reforcadas = 0;
  const entradaSet = new Set(idsEntrada);
  let profundidade = 0;
  while (fronteira.length > 0 && profundidade < 6) {
    const proxima = [];
    for (const id of fronteira) {
      // quem aponta para este nó E também disparou? (alimentou o caminho)
      for (const e of grafo.edges) {
        if (e._dormindo || e.to !== id) continue;
        if (!ativos.has(e.from)) continue;
        // reforça esta aresta do caminho (Hebbian dirigido pelo acerto)
        const noOrig = grafo.mapaNodes.get(e.from);
        const plast = (noOrig && noOrig._plasticidade) || 0.15;
        e.peso = (e.peso || 1) * (1 + intensidade * plast);
        if (e.peso > PESO_MAX) e.peso = PESO_MAX;   // [FIX] teto: impede explosao p/ bilhoes
        e.hebb_count = (e.hebb_count || 0) + 1;
        e._reforco_acerto = (e._reforco_acerto || 0) + 1; // marca que veio de acerto
        reforcadas++;
        if (!visitado.has(e.from)) {
          visitado.add(e.from);
          if (!entradaSet.has(e.from)) proxima.push(e.from);
        }
      }
    }
    fronteira = proxima;
    profundidade++;
  }
  return { reforcadas, profundidade };
}

// ===================== SETOR EXECUTIVO (decisão por gravidade cognitiva) =====================
// Ataca a CAUSA: nós de alta gravidade (EU, de, se) sugam energia sem informar.
// O executivo amortece a energia neles proporcional à gravidade — a energia
// se redistribui pros conceitos específicos. Não remove nada; reequilibra o fluxo.
function setorExecutivo(grafo, disparados) {
  if (!disparados || disparados.length === 0) return;
  const cfgM = grafo.mapaNodes.get('[CONFIG_MANUTENCAO]');
  const limiarGravidade = (cfgM && cfgM._limiar_gravidade != null) ? cfgM._limiar_gravidade : 500;

  // acha o maior índice-parasita entre os ativos pra normalizar a punição
  let idxMax = 1;
  for (const id of disparados) {
    const n = grafo.mapaNodes.get(id);
    if (n && n._indice_parasita > idxMax) idxMax = n._indice_parasita;
  }

  for (const id of disparados) {
    const n = grafo.mapaNodes.get(id);
    if (!n) continue;
    const txt = String(n.text || '');
    const palavras = txt.trim() ? txt.trim().split(/\s+/).length : 0;

    let amortecimento = 0;
    // CAUSA 1: parasita topológico (buraco negro tipo EU, de) — amortece forte
    if (n._eh_parasita) {
      amortecimento = Math.max(amortecimento, Math.min(0.92, (n._indice_parasita / idxMax) * 0.92 + 0.4));
    }
    // CAUSA 2: frase longa = pensamento interno, não resposta.
    // Conceito-resposta é curto (1-3 palavras). Quanto mais longa, mais amortece.
    // É estrutural e universal: respostas não são parágrafos.
    if (palavras >= 4) {
      const amortFrase = Math.min(0.9, (palavras - 3) * 0.18);
      amortecimento = Math.max(amortecimento, amortFrase);
    }
    if (amortecimento > 0) {
      n.acumulador = (n.acumulador || 0) * (1 - amortecimento);
    }
  }
}

function modularProcesso(grafo, disparados) {
  const cfgM = grafo.mapaNodes.get('[CONFIG_MANUTENCAO]');
  const amortecimento = (cfgM && cfgM._amortece_processo != null) ? cfgM._amortece_processo : 0.3;
  for (const id of disparados) {
    const n = grafo.mapaNodes.get(id);
    if (!n) continue;
    if (_CAMADAS_PROCESSO.has(n.camada)) {
      // processo roda atenuado (não soterra a resposta)
      n.acumulador = (n.acumulador || 0) * amortecimento;
    }
  }
}

function arenaCompeticao(grafo, disparados) {
  if (!disparados || disparados.length < 2) return;
  const cfgM = grafo.mapaNodes.get('[CONFIG_MANUTENCAO]');
  const forcaArena = (cfgM && cfgM._forca_arena != null) ? cfgM._forca_arena : 0.5;

  // agrupa as hipóteses ativas por ALVO COMUM: nós que apontam para o mesmo destino
  // são hipóteses concorrentes (ex: azul, vermelho, amarelo -> todos ligam a "cor").
  const porAlvo = new Map(); // alvoId -> [{noId, energia}]
  const ativosSet = new Set(disparados);
  for (const id of disparados) {
    const saidas = grafo.saidasPorNo.get(id);
    if (!saidas) continue;
    for (const e of saidas) {
      if (e._dormindo) continue;
      // o alvo precisa estar ativo também (é o foco da disputa)
      if (!ativosSet.has(e.to)) continue;
      if (!porAlvo.has(e.to)) porAlvo.set(e.to, []);
      const noFonte = grafo.mapaNodes.get(id);
      porAlvo.get(e.to).push({ noId: id, energia: (noFonte && noFonte.acumulador) || 0 });
    }
  }

  // em cada grupo de concorrentes, o mais forte absorve dos mais fracos
  for (const [alvo, competidores] of porAlvo) {
    if (competidores.length < 2) continue;
    competidores.sort((a,b) => b.energia - a.energia);
    const vencedor = competidores[0];
    const noVenc = grafo.mapaNodes.get(vencedor.noId);
    if (!noVenc) continue;
    // os perdedores cedem parte da energia ao vencedor (inibição lateral)
    for (let i = 1; i < competidores.length; i++) {
      const perdedor = grafo.mapaNodes.get(competidores[i].noId);
      if (!perdedor) continue;
      const transferencia = (perdedor.acumulador || 0) * forcaArena;
      perdedor.acumulador = (perdedor.acumulador || 0) - transferencia;
      noVenc.acumulador = (noVenc.acumulador || 0) + transferencia * 0.5; // vencedor ganha (parte se dissipa)
    }
  }
}

function manutencaoSaturacao(grafo, disparados) {
  const cfgM = grafo.mapaNodes.get('[CONFIG_MANUTENCAO]');
  const limiarSat = (cfgM && cfgM._limiar_saturacao_saida != null) ? cfgM._limiar_saturacao_saida : 10000;
  // só checa os nós que dispararam neste turno (onde a energia passou)
  for (const id of disparados) {
    const saidas = grafo.saidasPorNo.get(id);
    if (!saidas || saidas.length < 2) continue;
    let soma = 0;
    for (const e of saidas) { if (!e._dormindo) soma += (e.peso || 0); }
    if (soma > limiarSat) {
      // reescala logarítmica: preserva ordem, traz pra escala sã, guarda original
      for (const e of saidas) {
        if (e._dormindo) continue;
        if (e._consolidada) continue; // descoberta protegida: não reescala
        if (e._peso_pre_rescale == null) e._peso_pre_rescale = e.peso;
        e.peso = 1 + Math.log10(1 + (e.peso || 0));
      }
    }
  }
}

function respiracaoHomeostatica(grafo, disparados) {
  const disparadosSet = new Set(disparados);
  // taxa de drenagem base lida do cérebro (nó de manutenção), não fixa no motor
  const cfgM = grafo.mapaNodes.get('[CONFIG_MANUTENCAO]');
  const drenagemBase = (cfgM && cfgM._taxa_drenagem_base != null) ? cfgM._taxa_drenagem_base : 0.05;
  for (const n of grafo.nodes) {
    if (disparadosSet.has(n.id)) continue;
    if (n.acumulador > 0) {
      // decay por regime: denso retém (memória estável), leve esfria rápido (volátil)
      const decReg = n._decay_regime;
      let homeostase = n._homeostase ?? drenagemBase;
      if (decReg != null) homeostase = 1 - decReg; // denso 0.99->0.01, leve 0.92->0.08
      n.acumulador *= (1 - homeostase);
      if (n.acumulador < 0.01) n.acumulador = 0;
    }
  }
}

// ===================== 3. HEBBIANO + DECAY COM RASTREAMENTO =====================
function reforcarEDecair(disparadosNoTurno, grafo) {
  const disparados = new Set(disparadosNoTurno);
  const arestasQueTrabalharam = new Set();

  // estrutura de saída científica detalhada
  const relHebb = {
    arestas_reforçadas:  [],  // hebbiano puro: ambos os nós dispararam
    arestas_ativas:      [],  // usadas na propagação mas destino não disparou
    arestas_em_decay:    [],  // não trabalharam — perdem peso
    arestas_novas:       [],  // plasticidade estrutural emergente
    totais: { reforçadas: 0, ativas: 0, em_decay: 0, novas: 0 }
  };

  // fortalecimento hebbiano
  for (const aresta of grafo.edges) {
    const origemAtiva  = disparados.has(aresta.from);
    const destinoAtivo = disparados.has(aresta.to);

    if (origemAtiva && destinoAtivo) {
      const pesoPre  = aresta.peso;
      // PLASTICIDADE POR REGIME: o nó denso (consolidado) muda pouco;
      // o leve (novo) aprende rápido. Lê o regime do cérebro, não taxa fixa.
      const nodeDst = grafo.mapaNodes.get(aresta.to);
      const nodeOrg = grafo.mapaNodes.get(aresta.from);
      // a ponte entre regimes usa a MAIOR plasticidade (o lado que aprende manda)
      const plastDst = (nodeDst && nodeDst._plasticidade != null) ? nodeDst._plasticidade : TAXA_HEBB;
      const plastOrg = (nodeOrg && nodeOrg._plasticidade != null) ? nodeOrg._plasticidade : TAXA_HEBB;
      const plast = Math.max(plastDst, plastOrg);
      aresta.peso   += plast * aresta.peso;
      if (aresta.peso > PESO_MAX) aresta.peso = PESO_MAX;   // [FIX] teto: impede explosao p/ bilhoes
      aresta.hebb_count = (aresta.hebb_count || 0) + 1;
      arestasQueTrabalharam.add(aresta.id);

      relHebb.arestas_reforçadas.push({
        id:          aresta.id || `${aresta.from}->${aresta.to}`,
        de:          aresta.from,
        para:        aresta.to,
        peso_pre:    +pesoPre.toFixed(4),
        taxa_hebb:   TAXA_HEBB,
        delta_peso:  +(aresta.peso - pesoPre).toFixed(4),   // TAXA_HEBB × peso_pre
        peso_pos:    +aresta.peso.toFixed(4),
        hebb_count:  aresta.hebb_count,
        formula:     `peso_pos = peso_pre × (1 + ${TAXA_HEBB}) = ${pesoPre.toFixed(4)} × ${1 + TAXA_HEBB} = ${aresta.peso.toFixed(4)}`
      });
      relHebb.totais.reforçadas++;

    } else if (origemAtiva) {
      arestasQueTrabalharam.add(aresta.id);
      relHebb.arestas_ativas.push({
        id:   aresta.id || `${aresta.from}->${aresta.to}`,
        de:   aresta.from,
        para: aresta.to,
        peso: aresta.peso,
        nota: 'origem disparou mas destino nao — sem reforço, sem decay'
      });
      relHebb.totais.ativas++;
    }
  }

  // decay
  for (const aresta of grafo.edges) {
    if (!arestasQueTrabalharam.has(aresta.id)) {
      const pesoPre  = aresta.peso;
      const novoPeso = aresta.peso * (1 - TAXA_DECAY);
      aresta.peso    = Math.max(PESO_MINIMO, novoPeso);

      relHebb.arestas_em_decay.push({
        id:         aresta.id || `${aresta.from}->${aresta.to}`,
        de:         aresta.from,
        para:       aresta.to,
        peso_pre:   +pesoPre.toFixed(4),
        taxa_decay: TAXA_DECAY,
        peso_pos:   +aresta.peso.toFixed(4),
        delta_peso: +(aresta.peso - pesoPre).toFixed(4),
        atingiu_minimo: aresta.peso === PESO_MINIMO,
        formula:    `peso_pos = max(${PESO_MINIMO}, peso_pre × (1 - ${TAXA_DECAY})) = max(${PESO_MINIMO}, ${pesoPre.toFixed(4)} × ${(1 - TAXA_DECAY)} = ${aresta.peso.toFixed(4)})`
      });
      relHebb.totais.em_decay++;
    }
  }

  // plasticidade estrutural
  const disparadosArr = [...disparados];
  const existentes    = new Set(grafo.edges.map(a => a.from + '|' + a.to));
  let criadas = 0;

  for (let i = 0; i < disparadosArr.length && criadas < MAX_ARESTAS_NOVAS_POR_TURNO; i++) {
    for (let j = i + 1; j < disparadosArr.length && criadas < MAX_ARESTAS_NOVAS_POR_TURNO; j++) {
      const a = disparadosArr[i], b = disparadosArr[j];
      const chave = a + '|' + b;
      if (existentes.has(chave)) continue;

      const novaAresta = {
        id:        'hebb_' + Date.now() + '_' + criadas,
        from:      a,
        to:        b,
        peso:      PESO_INICIAL_ARESTA_NOVA,
        hebb_count: 1,
        tipo:      'hebbiano_emergente',
        _dormindo: false
      };
      grafo.edges.push(novaAresta);
      if (!grafo.saidasPorNo.has(a)) grafo.saidasPorNo.set(a, []);
      grafo.saidasPorNo.get(a).push(novaAresta);
      existentes.add(chave);

      relHebb.arestas_novas.push({
        id:             novaAresta.id,
        de:             a,
        para:           b,
        peso_inicial:   PESO_INICIAL_ARESTA_NOVA,
        tipo:           'hebbiano_emergente',
        interpretacao:  `nós "${a}" e "${b}" dispararam juntos pela 1ª vez — sinapse criada (plasticidade estrutural)`
      });
      relHebb.totais.novas++;
      criadas++;
    }
  }

  return relHebb;
}

// ===================== 4. PERSISTÊNCIA =====================
function salvarGrafo(grafo) {
  // SAVE EM STREAMING: escreve item a item (chunks de ~4MB), nunca monta a string
  // gigante que estoura o limite do Node (ERR_STRING_TOO_LONG) num cérebro de 2M arestas.
  try {
    const d = grafo.dados;
    const tmp = CAMINHO_JSON + '.tmp';
    const fd = fs.openSync(tmp, 'w');
    fs.writeSync(fd, '{');
    let primeiro = true;
    for (const k of Object.keys(d)) {
      if (!primeiro) fs.writeSync(fd, ',');
      primeiro = false;
      fs.writeSync(fd, JSON.stringify(k) + ':');
      const v = d[k];
      if (Array.isArray(v) && v.length > 5000) {         // nodes/edges: streaming
        fs.writeSync(fd, '[');
        let buf = '';
        for (let i = 0; i < v.length; i++) {
          buf += (i ? ',' : '') + JSON.stringify(v[i]);
          if (buf.length > 4194304) { fs.writeSync(fd, buf); buf = ''; }  // descarrega a cada ~4MB
        }
        if (buf) fs.writeSync(fd, buf);
        fs.writeSync(fd, ']');
      } else {
        fs.writeSync(fd, JSON.stringify(v));             // resto (pequeno): direto
      }
    }
    fs.writeSync(fd, '}');
    fs.closeSync(fd);
    fs.renameSync(tmp, CAMINHO_JSON);
    console.log('[salvo no JSON - streaming]');
  } catch (e) {
    console.log('[salvar] FALHOU: ' + e.message);
  }
}

// ===================== 5. EMISSÃO DO RELATÓRIO CIENTÍFICO =====================
// Monta e grava o documento JSON completo do turno.
// Estrutura de alto nível:
//   meta          → cabeçalho do turno (entrada, timestamp, configurações)
//   propagacao    → tudo que aconteceu dentro do v112_rotear
//   plasticidade  → tudo que aconteceu dentro do reforcarEDecair
//   resumo        → métricas agregadas para comparação entre turnos
function emitirRelatorio(turno, entrada, relProp, relHebb, grafo) {
  if (!fs.existsSync(DIR_RELATORIOS)) fs.mkdirSync(DIR_RELATORIOS);

  const ts        = new Date().toISOString().replace(/[:.]/g, '-');
  const nomeArq   = `turno_${String(turno).padStart(4,'0')}_${ts}.json`;
  const caminhoArq = path.join(DIR_RELATORIOS, nomeArq);

  // métricas agregadas para facilitar análise entre turnos
  const totalTransmissoes = relProp.arestas_usadas.length;
  const transmissoesBloqueadas = relProp.ciclos
    .flatMap(c => c.transmissoes)
    .filter(t => !t.transmitida).length;
  const energiaTotalTransmitida = relProp.arestas_usadas
    .reduce((acc, t) => acc + (t.energia_final || 0), 0);
  const nosAtivadosCount   = Object.keys(relProp.nos_ativados).length;
  const nosDisparadosCount = relProp.disparados.length;

  const documento = {

    // ── META ──────────────────────────────────────────────────────────────
    meta: {
      turno,
      timestamp:    new Date().toISOString(),
      entrada_raw:  entrada,
      tokens:       relProp.entrada_tokens,
      nos_semente:  relProp.nos_semente.length,
      configuracao: {
        TAXA_HEBB,
        TAXA_DECAY,
        CICLOS_PROPAGACAO,
        ENERGIA_INICIAL,
        PESO_REFERENCIA,
        PESO_MINIMO,
        EMPURRAO_CAMADA_VENCEDORA,
        MAX_ARESTAS_NOVAS_POR_TURNO,
        PESO_INICIAL_ARESTA_NOVA,
        FATOR_SATURACAO
      },
      grafo_estado: {
        total_nos:    grafo.nodes.length,
        total_arestas: grafo.edges.length
      }
    },

    // ── FASE 1: INJEÇÃO DE PULSO ─────────────────────────────────────────
    // Documenta o estado de cada nó semente antes e depois do pulso inicial.
    // É o "momento zero" da cognição: o estímulo chegando à porta de entrada.
    fase_1_injecao: {
      descricao: 'Pulso inicial injetado nos nos que casaram com os tokens de entrada',
      energia_injetada_por_no: ENERGIA_INICIAL,
      nos_semente: relProp.nos_semente.map(n => ({
        id:             n.id,
        texto:          n.texto,
        camada:         n.camada,
        acumulador_pre: n.acumulador_pre,
        threshold:      n.threshold,
        gap_para_disparo: n.threshold - n.acumulador_pre,  // quanto faltava antes do pulso
        valencia_liquida: n._valencia_pos - n._valencia_neg,
        homeostase:     n._homeostase,
        dormindo:       n._dormindo
      }))
    },

    // ── FASE 2: PROPAGAÇÃO CICLO A CICLO ─────────────────────────────────
    // Cada ciclo é um "tick" de tempo neural. Documenta exatamente quem
    // disparou, quem recebeu energia e quanto, com toda a física visível.
    fase_2_propagacao: {
      descricao: 'Propagacao de energia pelos ciclos — cada tick e um passo no tempo neural',
      total_ciclos_executados: relProp.ciclos.length,
      ciclos: relProp.ciclos.map(c => ({
        ciclo:               c.ciclo,
        nos_ativos_inicio:   c.nos_ativos_inicio,
        nos_ativos_fim:      c.nos_ativos_fim,
        total_disparos:      c.disparos.length,
        total_transmissoes:  c.transmissoes.length,
        disparos: c.disparos.map(d => ({
          id:         d.id,
          texto:      d.texto,
          camada:     d.camada,
          acumulador: +d.acumulador.toFixed(4),
          threshold:  d.threshold,
          excesso:    +d.excesso.toFixed(4),
          interpretacao: `nó disparou com ${d.excesso.toFixed(2)} de energia além do threshold`
        })),
        // cada transmissão documenta a física completa da sinapse
        transmissoes: c.transmissoes.map(t => ({
          de:                      t.de,
          de_texto:                t.de_texto,
          para:                    t.para,
          para_texto:              t.para_texto,
          transmitida:             t.transmitida,
          motivo_bloqueio:         t.motivo_bloqueio || null,
          // física da sinapse passo a passo
          fisica: t.transmitida ? {
            '1_peso_aresta':            t.peso_aresta,
            '2_energia_bruta':          t.energia_bruta,
            '2_formula':                `acum_origem(${t.acumulador_origem}) × peso(${t.peso_aresta}) / ref(${PESO_REFERENCIA}) = ${t.energia_bruta}`,
            '3_homeostase_destino':     t.homeostase_destino,
            '3_energia_apos_homeostase':t.energia_apos_homeostase,
            '3_formula':                `bruta(${t.energia_bruta}) × (1 - homeo(${t.homeostase_destino})) = ${t.energia_apos_homeostase}`,
            '4_valencia_pos':           t.valencia_pos_destino,
            '4_valencia_neg':           t.valencia_neg_destino,
            '4_delta_valencia':         t.delta_valencia,
            '4_energia_final':          t.energia_final,
            '4_formula':                `homeo(${t.energia_apos_homeostase}) + valencia(${t.delta_valencia}) = ${t.energia_final}`,
            '5_acumulador_destino_antes':  t.acumulador_destino_antes,
            '5_acumulador_destino_depois': t.acumulador_destino_depois,
            '5_delta':                  t.delta_acumulador_destino,
            '5_saturou':                t.saturou
          } : null
        }))
      }))
    },

    // ── FASE 3: DISPUTA DE CAMADAS ────────────────────────────────────────
    // Qual setor do cérebro "venceu" este estímulo? Documenta o tally
    // completo de energia por camada e o empurrão aplicado.
    fase_3_camadas: {
      descricao: 'Tally energetico por camada — o setor que mais acendeu vence sem lista fixa de palavras',
      tally_por_camada: relProp.camadas_tally,
      camada_vencedora: relProp.camada_vencedora,
      energia_camada_vencedora: relProp.energia_camada_vencedora,
      empurrao_valor: EMPURRAO_CAMADA_VENCEDORA,
      empurrao_aplicado_em: relProp.empurrao_aplicado_em
    },

    // ── FASE 4: SNAPSHOTS DOS NÓS ─────────────────────────────────────────
    // Estado completo de cada nó que foi tocado: antes, depois, delta.
    // Este é o "caderno de laboratório" do turno — permite rastrear
    // exatamente o quanto cada conceito foi ativado.
    fase_4_nos: {
      descricao: 'Snapshot de cada no tocado — acumulador antes, depois e delta causado por este turno',
      total_nos_tocados:    nosAtivadosCount,
      total_nos_disparados: nosDisparadosCount,
      nos: Object.entries(relProp.nos_ativados).map(([id, snap]) => ({
        id,
        texto:                snap.texto,
        camada:               snap.camada,
        threshold:            snap.threshold,
        acumulador_pre:       snap.acumulador_pre,
        acumulador_pos:       snap.acumulador_pos,
        delta_acumulador:     snap.delta_acumulador,
        disparou:             snap.disparou,
        disparos_neste_turno: snap.disparos_neste_turno,
        ciclo_primeiro_disparo: snap.ciclo_primeiro_disparo,
        // normalização: onde o nó ficou em relação ao seu threshold
        percentual_threshold: snap.acumulador_pos !== null
          ? +((snap.acumulador_pos / snap.threshold) * 100).toFixed(2)
          : null
      })).sort((a, b) => (b.acumulador_pos || 0) - (a.acumulador_pos || 0))  // mais ativados primeiro
    },

    // ── FASE 5: PLASTICIDADE — HEBB + DECAY ──────────────────────────────
    // Documenta cada mudança de peso nas arestas causada por este turno.
    // Aqui fica o registro de "o que o cérebro aprendeu" — as sinapses
    // que se fortaleceram, as que esqueceram e as que nasceram.
    fase_5_plasticidade: {
      descricao: 'Mudancas de peso nas arestas — Hebb (reforco), decay (esquecimento) e plasticidade estrutural (novas sinapses)',
      totais: relHebb.totais,

      // arestas hebbianamente reforçadas: ambos os nós dispararam juntos
      reforçadas: relHebb.arestas_reforçadas.map(a => ({
        id:          a.id,
        de:          a.de,
        para:        a.para,
        peso_pre:    a.peso_pre,
        peso_pos:    a.peso_pos,
        delta_peso:  a.delta_peso,
        hebb_count:  a.hebb_count,
        formula:     a.formula,
        interpretacao: `sinapse reforçada (hebb_count=${a.hebb_count}) — quanto mais vezes, mais forte`
      })),

      // arestas ativas mas sem reforço hebbiano
      ativas_sem_reforco: relHebb.arestas_ativas,

      // arestas em decay — esquecimento saudável
      em_decay: relHebb.arestas_em_decay.map(a => ({
        id:          a.id,
        de:          a.de,
        para:        a.para,
        peso_pre:    a.peso_pre,
        peso_pos:    a.peso_pos,
        delta_peso:  a.delta_peso,
        atingiu_minimo: a.atingiu_minimo,
        formula:     a.formula,
        interpretacao: a.atingiu_minimo
          ? `atingiu peso mínimo (${PESO_MINIMO}) — sinapse em estado vestigial`
          : `esquecimento gradual — não foi usada neste turno`
      })),

      // novas sinapses emergentes — plasticidade estrutural pura
      novas_sinapses: relHebb.arestas_novas.map(a => ({
        id:           a.id,
        de:           a.de,
        para:         a.para,
        peso_inicial: a.peso_inicial,
        tipo:         a.tipo,
        interpretacao: a.interpretacao
      }))
    },

    // ── RESUMO EXECUTIVO ──────────────────────────────────────────────────
    // Métricas de alto nível para comparação entre turnos e análise de
    // evolução cognitiva ao longo do tempo.
    resumo: {
      nos_semente:                relProp.nos_semente.length,
      nos_ativados:               nosAtivadosCount,
      nos_disparados:             nosDisparadosCount,
      taxa_disparo:               nosAtivadosCount > 0
                                    ? +((nosDisparadosCount / nosAtivadosCount) * 100).toFixed(2)
                                    : 0,
      ciclos_executados:          relProp.ciclos.length,
      transmissoes_totais:        totalTransmissoes,
      transmissoes_bloqueadas:    transmissoesBloqueadas,
      taxa_bloqueio_transmissao:  totalTransmissoes > 0
                                    ? +((transmissoesBloqueadas / (totalTransmissoes + transmissoesBloqueadas)) * 100).toFixed(2)
                                    : 0,
      energia_total_transmitida:  +energiaTotalTransmitida.toFixed(4),
      camada_vencedora:           relProp.camada_vencedora,
      arestas_reforçadas:         relHebb.totais.reforçadas,
      arestas_em_decay:           relHebb.totais.em_decay,
      novas_sinapses_criadas:     relHebb.totais.novas,
      total_arestas_pos_turno:    grafo.edges.length
    }
  };

  try {
    fs.writeFileSync(caminhoArq, JSON.stringify(documento), 'utf-8'); // [FIX] sem indentacao + try/catch: relatorio gigante nao derruba o motor
  } catch (e) {
    console.log('[relatorio] pulado neste turno (grande demais p/ serializar): ' + e.message);
    return null;
  }
  return nomeArq;
}

// ===================== TELA DE CHAT (HTML embutido) =====================
function escHtml(s) {
  return String(s).replace(/[&<>]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
}

function paginaHTML() {
  return `<!doctype html>
<html lang="pt-br">
<head>
<meta charset="utf-8">
<title>Nerael — Painel do Cérebro</title>
<style>
  :root { color-scheme: dark; }
  body { margin:0; font-family:'Segoe UI',system-ui,sans-serif; background:#0f1115; color:#e7e9ee; height:100vh; display:flex; flex-direction:column; }
  header { padding:14px 20px; border-bottom:1px solid #232733; background:#141821; }
  header h1 { margin:0; font-size:16px; font-weight:600; color:#8ad6ff; }
  header span { font-size:12px; color:#6b7280; }
  #log { flex:1; overflow-y:auto; padding:18px 20px; display:flex; flex-direction:column; gap:14px; }
  .msg { max-width:90%; padding:10px 14px; border-radius:10px; line-height:1.5; font-size:14px; white-space:pre-wrap; }
  .usuario { align-self:flex-end; background:#1d4f73; color:#eaf6ff; }
  .cerebro { align-self:flex-start; background:#1a1d27; border:1px solid #262a36; }
  .fala { align-self:flex-start; background:#16301f; border:1px solid #2f6b45; color:#d6ffe5; font-size:15px; }
  .fala .titulo { color:#7fd1a3; font-weight:600; font-size:11px; text-transform:uppercase; margin-bottom:4px; }
  .cerebro .titulo { color:#7fd1a3; font-weight:600; font-size:12px; text-transform:uppercase; letter-spacing:.04em; margin-bottom:6px; }
  .cerebro table { border-collapse:collapse; width:100%; margin:6px 0; font-size:12.5px; }
  .cerebro td, .cerebro th { padding:3px 8px; border-bottom:1px solid #262a36; text-align:left; }
  .alerta { color:#ffd56b; font-weight:600; }
  .vazio { color:#6b7280; font-style:italic; }
  footer { border-top:1px solid #232733; padding:12px 16px; display:flex; flex-direction:column; gap:8px; background:#141821; }
  #anexos { display:flex; flex-wrap:wrap; gap:8px; }
  .chip { background:#222838; border:1px solid #313a4f; border-radius:8px; padding:6px 10px; font-size:12px; display:flex; align-items:center; gap:6px; }
  .chip img { width:36px; height:36px; object-fit:cover; border-radius:5px; }
  .chip .x { cursor:pointer; color:#ff7676; font-weight:700; }
  .linha { display:flex; gap:10px; }
  textarea { flex:1; resize:vertical; min-height:54px; max-height:160px; background:#0f1115; color:#e7e9ee; border:1px solid #2a2f3d; border-radius:8px; padding:10px 12px; font-family:inherit; font-size:14px; }
  textarea:focus { outline:1px solid #3a8fd6; }
  button { background:#3a8fd6; color:#fff; border:none; border-radius:8px; padding:0 20px; font-size:14px; cursor:pointer; }
  button:hover { background:#2f78b8; }
  button:disabled { background:#2a2f3d; cursor:default; }
  .btn-anexo { background:#222838; padding:0 14px; }
  .btn-anexo:hover { background:#313a4f; }
  .dica { font-size:11px; color:#5b6170; padding:0 4px; }
</style>
</head>
<body>
<header>
  <h1>🧠 Nerael — Painel do Cérebro</h1>
  <span id="status">conectando...</span>
</header>
<div id="log"></div>
<footer>
  <div id="anexos"></div>
  <div class="linha">
    <button class="btn-anexo" id="btnAnexo" title="Anexar foto ou documento">📎</button>
    <input type="file" id="fileInput" multiple accept="image/*,.txt,.json,.pdf,.md,.csv,.js,.html,.css" style="display:none">
    <textarea id="entrada" placeholder="Digite aqui (arraste arquivos ou clique no 📎)..."></textarea>
    <button id="enviar">Enviar</button>
  </div>
  <div class="dica">Ctrl+Enter envia · 📎 anexa foto/documento · arraste arquivos para a área</div>
</footer>
<script>
const log = document.getElementById('log');
const entrada = document.getElementById('entrada');
const btn = document.getElementById('enviar');
const status = document.getElementById('status');
const btnAnexo = document.getElementById('btnAnexo');
const fileInput = document.getElementById('fileInput');
const anexosDiv = document.getElementById('anexos');

let arquivosPendentes = [];

fetch('/status').then(r=>r.json()).then(d=>{
  status.textContent = d.nos + ' nós · ' + d.arestas + ' arestas carregadas';
}).catch(()=> status.textContent = 'erro ao conectar com o motor');

function addMsg(htmlConteudo, classe) {
  const div = document.createElement('div');
  div.className = 'msg ' + classe;
  div.innerHTML = htmlConteudo;
  log.appendChild(div);
  log.scrollTop = log.scrollHeight;
  return div;
}
function escapeHtml(s){ return s.replace(/[&<>]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;'}[c])); }

function renderAnexos() {
  anexosDiv.innerHTML = '';
  arquivosPendentes.forEach((f, i) => {
    const chip = document.createElement('div');
    chip.className = 'chip';
    if (f.type.startsWith('image/')) {
      const url = URL.createObjectURL(f);
      chip.innerHTML = '<img src="'+url+'"><span>'+f.name+'</span><span class="x" data-i="'+i+'">✕</span>';
    } else {
      chip.innerHTML = '<span>📄 '+f.name+'</span><span class="x" data-i="'+i+'">✕</span>';
    }
    anexosDiv.appendChild(chip);
  });
  anexosDiv.querySelectorAll('.x').forEach(x => {
    x.onclick = () => { arquivosPendentes.splice(+x.dataset.i,1); renderAnexos(); };
  });
}

btnAnexo.onclick = () => fileInput.click();
fileInput.onchange = () => {
  for (const f of fileInput.files) arquivosPendentes.push(f);
  fileInput.value = '';
  renderAnexos();
};

// drag and drop
document.body.addEventListener('dragover', e => { e.preventDefault(); });
document.body.addEventListener('drop', e => {
  e.preventDefault();
  for (const f of e.dataTransfer.files) arquivosPendentes.push(f);
  renderAnexos();
});

async function enviar() {
  const texto = entrada.value.trim();
  if (!texto && arquivosPendentes.length === 0) return;

  let resumoUsuario = escapeHtml(texto);
  if (arquivosPendentes.length) resumoUsuario += '<br><small>📎 ' + arquivosPendentes.map(f=>f.name).join(', ') + '</small>';
  addMsg(resumoUsuario, 'usuario');

  // monta FormData (envio unificado: texto + arquivos num pacote só)
  const fd = new FormData();
  fd.append('texto', texto);
  // o navegador so empacota os arquivos crus; quem processa a imagem e o cerebro
  arquivosPendentes.forEach((f,i) => fd.append('arquivo'+i, f, f.name));

  entrada.value = '';
  arquivosPendentes = [];
  renderAnexos();
  btn.disabled = true;
  const placeholder = addMsg('<span class="vazio">processando...</span>', 'cerebro');
  try {
    const resp = await fetch('/enviar', { method:'POST', body: fd });
    const dados = await resp.json();
    placeholder.innerHTML = dados.html;
    // ETAPA 3: a fala da boca aparece como resposta da Nerael
    if (dados.fala) {
      addMsg('<div class="titulo">🗣️ Nerael fala</div>' + escapeHtml(dados.fala), 'fala');
    }
    if (dados.aprendeuErro) {
      const ae = dados.aprendeuErro;
      addMsg('<span class="alerta">⚡ Aprendizado por erro: puniu '+ae.puniu+' caminhos, criou '+ae.criou+' sinapses novas, reforçou '+ae.reforcou+'</span>', 'cerebro');
    }
  } catch (e) {
    placeholder.innerHTML = '<span class="alerta">Erro ao falar com o motor: ' + e.message + '</span>';
  }
  log.scrollTop = log.scrollHeight;
  btn.disabled = false;
  entrada.focus();
}
btn.addEventListener('click', enviar);
entrada.addEventListener('keydown', (e) => {
  if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); enviar(); }
});
entrada.focus();
</script>
</body>
</html>`;
}

function montarHtmlResposta(turno, relProp, relHebb, arquivoRel, arquivoMd) {
  let h = `<div class="titulo">Turno ${turno}</div>`;

  if (relProp.sem_correspondencia) {
    h += `<div class="vazio">Nenhum nó correspondeu aos tokens [${escHtml(relProp.entrada_tokens.join(', '))}]. Tente outras palavras, um ID exato ou "camada:nome".</div>`;
    return h;
  }

  const ativados = Object.entries(relProp.nos_ativados)
    .filter(([, s]) => (s.acumulador_pos || 0) > 0.5)
    .sort(([, a], [, b]) => (b.acumulador_pos || 0) - (a.acumulador_pos || 0))
    .slice(0, 12);

  if (ativados.length) {
    h += '<table><tr><th>nó</th><th>texto</th><th>camada</th><th>% threshold</th><th></th></tr>';
    for (const [id, s] of ativados) {
      const pct = ((s.acumulador_pos / s.threshold) * 100).toFixed(1);
      h += `<tr><td>${escHtml(id)}</td><td>${escHtml(s.texto)}</td><td>${escHtml(s.camada)}</td><td>${pct}%</td><td>${s.disparou ? '✅ disparou' : 'carregando'}</td></tr>`;
    }
    h += '</table>';
  } else {
    h += '<div class="vazio">Nenhum nó cruzou 0.5 de ativação neste turno.</div>';
  }

  if (relProp.camada_vencedora) {
    h += `<div>🏆 Camada vencedora: <b>${escHtml(relProp.camada_vencedora)}</b> (energia=${(relProp.energia_camada_vencedora||0).toFixed(1)})</div>`;
  }

  if (relHebb.arestas_novas.length) {
    h += '<div class="alerta">🌱 Novas sinapses (plasticidade estrutural):</div><table><tr><th>de</th><th>para</th><th>peso inicial</th></tr>';
    for (const a of relHebb.arestas_novas.slice(0, 8)) {
      h += `<tr><td>${escHtml(a.de)}</td><td>${escHtml(a.para)}</td><td>${a.peso_inicial}</td></tr>`;
    }
    h += '</table>';
  }
  if (relHebb.arestas_reforçadas.length) {
    h += '<div>💪 Sinapses reforçadas (Hebb):</div><table><tr><th>de</th><th>para</th><th>peso pré</th><th>peso pós</th></tr>';
    for (const a of relHebb.arestas_reforçadas.slice(0, 8)) {
      h += `<tr><td>${escHtml(a.de)}</td><td>${escHtml(a.para)}</td><td>${a.peso_pre.toFixed(2)}</td><td>${a.peso_pos.toFixed(2)}</td></tr>`;
    }
    h += '</table>';
  }

  h += `<div style="margin-top:8px;font-size:11.5px;color:#5b6170">📄 relatorios/${escHtml(arquivoRel)} · 📝 relatorios/${escHtml(arquivoMd)}</div>`;
  return h;
}

// ===================== SERVIDOR + ABERTURA AUTOMÁTICA DO NAVEGADOR =====================

// ===================== ETAPA 3: LER A FALA DA BOCA =====================
// Lê os hubs da área de fala e monta a frase que a Nerael emite.
// A boca (EMISSOR_fala) quando ativa, dispara os templates de gramática
// na ordem temporal_seq, preenchendo com os conceitos mais ativos.
// ===== ESTEIRA DE MORFOSSINTAXE acoplada ao nó 188 =====
function _normG(s){return String(s||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().trim();}
const _IRR3pl={'e':'são','tem':'têm','vai':'vão','faz':'fazem','ve':'veem','poe':'põem','da':'dão','esta':'estão','vem':'vêm'};
function _conj3pl(v){
  if(_IRR3pl[v])return _IRR3pl[v];
  if(/ar$/.test(v))return v.slice(0,-2)+'am';
  if(/(er|ir)$/.test(v))return v.slice(0,-2)+'em';
  if(/a$/.test(v))return v.slice(0,-1)+'am';
  if(/e$/.test(v))return v.slice(0,-1)+'em';
  return v;
}
const _PLEXC={metal:'metais','mao':'mãos','pao':'pães'};
function _pluralG(w){ if(_PLEXC[w])return _PLEXC[w];
  if(/ão$/.test(w))return w.slice(0,-2)+'ões';
  if(/al$/.test(w))return w.slice(0,-2)+'ais';
  if(/el$/.test(w))return w.slice(0,-2)+'éis';
  if(/ol$/.test(w))return w.slice(0,-2)+'óis';
  if(/m$/.test(w))return w.slice(0,-1)+'ns';
  if(/[rz]$/.test(w))return w+'es';
  if(/[aeiou]$/.test(w))return w+'s';
  return w+'s';
}
function montarRespostaGramatical(grafo, disparados){
  const input = grafo._ultimoInput || '';
  const re=/o que (?:o |a |os |as )?([\p{L}]+) e (?:o |a |os |as )?([\p{L}]+) t[êe]m em comum/giu;
  const ms=[...input.matchAll(re)];
  if(!ms.length) return null;
  const nmap=grafo.mapaNodes;
  const idx=new Map();
  for(const n of grafo.nodes){ if(n.text){const t=_normG(n.text); if(!idx.has(t))idx.set(t,n);} }
  const artigo=n=> (n&&n._genero==='F') ? 'a ' : 'o ';
  // MEIO = vizinho compartilhado MAIS ATIVO (a convergência real do cérebro)
  const RELOK=new Set(['e_um','faz','leva_a','abstrai','definido_por','e','ensina','relacao','tem']);
  const conv=(a,b)=>{ if(!a||!b)return null;
    const bOK=new Map();
    for(const e of (grafo.saidasPorNo.get(b.id)||[])){ if(e._dormindo||!RELOK.has(e.tipo))continue; bOK.set(e.to,(bOK.get(e.to)||0)+(e.peso||0)); }
    let best=null,bs=-1;
    for(const e of (grafo.saidasPorNo.get(a.id)||[])){ if(e._dormindo||!RELOK.has(e.tipo)||e.to==='SELF_CORE')continue;
      if(bOK.has(e.to)){ const nn=nmap.get(e.to); if(!nn)continue; const sc=(nn.acumulador||0)+(e.peso||0)+bOK.get(e.to); if(sc>bs){bs=sc;best=nn;} } }
    return best;
  };
  const rotulo=(i)=> ms.length===1 ? '' : (i===ms.length-1 ? 'por fim' : ['em primeiro lugar','em segundo lugar','em terceiro lugar'][i]||'além disso');
  const partes = ms.map((m,i)=>{
    const A=idx.get(_normG(m[1])), B=idx.get(_normG(m[2]));
    const aA=artigo(A), aB=artigo(B);
    const meio=conv(A,B);
    let nucleo;
    if(!meio){ nucleo=`o que ${aA}${m[1]} e ${aB}${m[2]} têm em comum? na verdade não há nada em comum entre os dois`; }
    else {
      const txt=_normG(meio.text);
      const pos = meio._pos || (/(ar|er|ir)$/.test(txt)?'acao':'subst');
      const pred = pos==='subst' ? ('são '+_pluralG(txt)) : _conj3pl(txt);
      nucleo = `o que ${aA}${m[1]} e ${aB}${m[2]} têm em comum é que os dois ${pred}`;
    }
    const r=rotulo(i);
    let frase = r ? r+', '+nucleo : nucleo;
    return frase.charAt(0).toUpperCase()+frase.slice(1);
  });
  return partes.join('. ')+'.';
}

// ===== REFLEXÃO CAUSAL: o cérebro SIMULA (2 saltos a partir do que a entrada semeou,
// sobre os pesos que ELE aprendeu) e decide o que a resposta deve conter. A boca só emite.
function refletirCausal(grafo) {
  const seeds = grafo._seedsTurno || [];
  // NORMALIZACAO DIVISIVA (regra geral de calculo, sem conhecimento):
  // a energia que chega num no e dividida pela raiz da popularidade dele (grau de entrada).
  // No popular precisa de MUITOS caminhos fortes; ser popular deixa de ser vantagem automatica.
  if (!grafo._grauIn || grafo._grauInStamp !== grafo.edges.length) {
    grafo._grauIn = new Map();
    for (const e of grafo.edges) grafo._grauIn.set(e.to, (grafo._grauIn.get(e.to) || 0) + 1);
    grafo._grauInStamp = grafo.edges.length;
  }
  const gin = grafo._grauIn;
  const causal = new Map();
  for (const s of seeds) { const n = grafo.mapaNodes.get(s); causal.set(s, Math.max(20, (n && n.acumulador) || 100)); }
  let frente = new Map(causal);
  for (let hop = 0; hop < 2; hop++) {
    const prox = new Map();
    for (const [id, en] of frente) {
      for (const e of (grafo.saidasPorNo.get(id) || [])) {
        if (e._dormindo) continue;
        const ganho = (en * (e.peso / 200)) / Math.sqrt(1 + (gin.get(e.to) || 0));
        if (ganho > 0.5) prox.set(e.to, (prox.get(e.to) || 0) + ganho);
      }
    }
    for (const [id, en] of prox) causal.set(id, (causal.get(id) || 0) + en);
    frente = prox;
  }
  return causal;
}

function lerFalaDaBoca(grafo, disparados) {
  const dados = grafo.dados;
  const hubs = dados._area_fala_hubs;
  if (!hubs) return null;

  const nmap = grafo.mapaNodes;
  const emissor = nmap.get(hubs.emissor);
  if (!emissor) return null;

  // A boca falou se o emissor está acima do threshold OU disparou neste turno
  const setDisparados = new Set(disparados);
  const bocaAtiva = setDisparados.has(hubs.emissor) ||
                    (emissor.acumulador || 0) >= (emissor.threshold || 1);

  // NÓ 188 COMO MAESTRO: se a entrada é pergunta de comparação, a boca
  // monta a frase pela esteira (convergência + classe na tag do nó), em vez de despejar.
  // FÍSICAS NATIVAS: micro-rede de similaridade semântica + operação quantitativa + convergência
  try { similaridadeSemantica(grafo, disparados); } catch(e){}
  let respGram = null;
  try {
    respGram = operarQuantitativo(grafo, grafo._ultimoInput)
            || maisParecidoCom(grafo, grafo._ultimoInput)
            || responderPorConvergencia(grafo, grafo._ultimoInput)
            || montarRespostaGramatical(grafo, disparados);
  } catch(e){ try { respGram = montarRespostaGramatical(grafo, disparados); } catch(e2){ respGram = null; } }
  if (respGram) {
    return { bocaAtiva, energiaEmissor: +(emissor.acumulador || 0).toFixed(2),
             conceitosAtivos: [], fala: respGram, viaEsteira: true };
  }

  // Conceitos ativos = nós com texto que dispararam, ordenados por acumulador
  // A FALA é a RESPOSTA selecionada, não despejo de pensamento.
  // Filtra nós-frase internos (raciocínio interno do cérebro) e mantém
  // só conceitos-resposta: palavras/símbolos curtos que dispararam forte.
  // CAMADAS DE PENSAMENTO INTERNO: processam, mas NÃO falam (mudas pro chat).
  // Só camadas de resposta (lexico, conceitos, pessoa, gramatica) chegam à boca.
  const camadasMudas = new Set(['planejamento','curiosidade','inferencia','midia',
    'exec','nucleos_acao','subrede','subrede_sat','tec_padrao','amigdala','hipocampo',
    'talamo','gaba','config','operacao_logica','controle','meta','debug','motora',
    'percepcao_movimento','estrategia','nucleo_logico','sensor','motor','controlador']);

  const ehPensamentoInterno = (n) => {
    // usa o rótulo cognitivo gravado no nó (dado no cérebro): só 'resposta' fala
    if (n._tipo_cognitivo) return n._tipo_cognitivo !== 'resposta';
    // fallback se não classificado
    const txt = String(n.text);
    if (camadasMudas.has(n.camada)) return true;
    if (txt.split(' ').length > 3) return true;
    return false;
  };

  // ANTI-ECO: o que veio na pergunta não se repete na resposta (supressão do recente).
  const entradaRecente = grafo._entradaRecente || new Set();
  // maquinaria interna que NAO e vocabulario (regras de regex de gramatica, nos com prefixo _, tokens de regex)
  const ehMaquinaInterna = (txt) => {
    if (txt.startsWith('_') || txt.startsWith('[')) return true;      // _regra_, [EMISSOR], etc.
    if (/\\s|\(\?:|\[\^|\.\*|\\\+/.test(txt)) return true;             // parece regex
    if (txt.startsWith('padrao:') && /[\\(){}|]/.test(txt)) return true;
    return false;
  };
  const candidatos = disparados
    .map(id => nmap.get(id))
    .filter(n => n && n.text && String(n.text).trim() &&
                 !ehMaquinaInterna(String(n.text)) &&
                 n.camada !== 'amigdala' && n.camada !== 'hipocampo' &&
                 n.camada !== 'config' && n.camada !== 'operacao_logica' &&
                 !ehPensamentoInterno(n) &&
                 !entradaRecente.has(String(n.text).toLowerCase()));  // não ecoa a pergunta

  // HÍBRIDO: a REFLEXÃO do cérebro (simulação causal sobre seus pesos) decide a ordem da fala.
  // Fala o que a ENTRADA causou; o fundo (acumulador residual) só desempata / é fallback.
  let _causal = null; try { _causal = refletirCausal(grafo); } catch(e) { _causal = null; }
  const temCausal = _causal && candidatos.some(n => (_causal.get(n.id) || 0) > 2);
  if (temCausal) {
    candidatos.sort((a,b) => ((_causal.get(b.id)||0) - (_causal.get(a.id)||0)) || ((b.acumulador||0) - (a.acumulador||0)));
  } else {
    candidatos.sort((a,b) => (b.acumulador||0) - (a.acumulador||0));
  }

  // resposta: os conceitos-resposta mais fortes (até 4)
  const conceitosAtivos = candidatos.slice(0, 4)
    .map(n => String(n.text).replace(/^padrao:\s*/,'').trim());

  let fala = '';
  if (conceitosAtivos.length > 0) {
    fala = conceitosAtivos.join(' ');
  }

  return {
    bocaAtiva,
    energiaEmissor: +(emissor.acumulador || 0).toFixed(2),
    conceitosAtivos,
    fala: fala || '(sem palavras suficientes ainda - preciso aprender mais)'
  };
}

// ===================== APRENDIZADO POR ERRO (Homeostase) =====================
// Quando o usuário envia uma correção, o cérebro:
// 1. aplica valência NEGATIVA nos nós do caminho errado (peso cai)
// 2. cria/fortalece o caminho certo com a energia da correção (transbordo)
// Isso é o "choque" que faz a energia preferir a estrada nova na próxima vez.
function aprenderPorErro(grafo, disparadosErro, disparadosCorrecao) {
  const dados = grafo.dados;
  const nmap = grafo.mapaNodes;
  const relatorio = { puniu: [], reforcou: [], criou: [] };

  const setErro = new Set(disparadosErro);
  const setCorrecao = new Set(disparadosCorrecao);

  // 1. PUNIÇÃO: nós que estavam no caminho errado mas NÃO na correção
  //    levam valência negativa e suas arestas enfraquecem
  for (const id of disparadosErro) {
    if (setCorrecao.has(id)) continue; // estava certo, não pune
    const no = nmap.get(id);
    if (!no) continue;
    no._valencia_neg = (no._valencia_neg || 0) + 5;
    // enfraquece as arestas que saem desse nó (a estrada errada)
    const saidas = grafo.saidasPorNo.get(id) || [];
    for (const e of saidas) {
      if (e.tipo === 'anatomica' || e.tipo === 'porta_de_entrada') continue; // não mexe na estrutura
      const pesoAntes = e.peso;
      e.peso = Math.max(1, e.peso * 0.7); // peso cai 30%
      if (pesoAntes !== e.peso) {
        relatorio.puniu.push({ no: id, aresta: e.id, de: pesoAntes.toFixed(1), para: e.peso.toFixed(1) });
      }
    }
  }

  // 2. REFORÇO: nós da correção ganham valência positiva e suas conexões engordam
  for (const id of disparadosCorrecao) {
    const no = nmap.get(id);
    if (!no) continue;
    no._valencia_pos = (no._valencia_pos || 0) + 5;
  }

  // 3. SINAPTOGÊNESE: cria arestas novas entre nós da correção que co-ativaram
  //    (o caminho certo nascendo - transbordo da energia da correção)
  const correcaoLista = disparadosCorrecao
    .map(id => nmap.get(id))
    .filter(n => n && n.text && String(n.text).trim() && !String(n.text).startsWith('['))
    .slice(0, 10);
  let proxId = dados._next_edge_id || (dados.edges.length + 5000000);
  for (let i = 0; i < correcaoLista.length - 1; i++) {
    const a = correcaoLista[i].id, b = correcaoLista[i+1].id;
    // já existe aresta a->b?
    const saidasA = grafo.saidasPorNo.get(a) || [];
    let existe = saidasA.find(e => e.to === b);
    if (existe) {
      existe.peso += 15; // fortalece o caminho certo
      existe.hebb_count = (existe.hebb_count || 0) + 1;
      relatorio.reforcou.push({ de: a, para: b, peso: existe.peso.toFixed(1) });
    } else {
      // cria a estrada nova
      const nova = { id: `e_${proxId++}`, from: a, to: b, peso: 35, hebb_count: 1,
                     tipo: 'hebbiano_emergente', ordem: null, _valencia: 'calma', _dormindo: false };
      dados.edges.push(nova);
      if (!grafo.saidasPorNo.has(a)) grafo.saidasPorNo.set(a, []);
      grafo.saidasPorNo.get(a).push(nova);
      relatorio.criou.push({ de: a, para: b, peso: 35 });
    }
  }
  dados._next_edge_id = proxId;

  return relatorio;
}



// ===================== PARSER MULTIPART (sem dependência externa) =====================
// Lê o FormData (texto + arquivos) vindo da página web em Node puro.
function parseMultipart(buf, contentType) {
  const m = contentType.match(/boundary=(.+)$/);
  if (!m) return { texto: '', anexos: [] };
  const boundary = '--' + m[1];
  const result = { texto: '', anexos: [], cores: {} };

  // separa as partes pelo boundary
  const boundaryBuf = Buffer.from(boundary);
  let start = buf.indexOf(boundaryBuf);
  while (start !== -1) {
    let next = buf.indexOf(boundaryBuf, start + boundaryBuf.length);
    if (next === -1) break;
    const part = buf.slice(start + boundaryBuf.length, next);
    // separa header do corpo (linha em branco \r\n\r\n)
    const sep = part.indexOf(Buffer.from('\r\n\r\n'));
    if (sep !== -1) {
      const header = part.slice(0, sep).toString('utf-8');
      let corpo = part.slice(sep + 4);
      // remove \r\n final
      if (corpo.length >= 2 && corpo[corpo.length-2] === 13 && corpo[corpo.length-1] === 10) {
        corpo = corpo.slice(0, corpo.length - 2);
      }
      const nameMatch = header.match(/name="([^"]+)"/);
      const fileMatch = header.match(/filename="([^"]*)"/);
      const name = nameMatch ? nameMatch[1] : '';

      if (fileMatch && fileMatch[1]) {
        const nome = fileMatch[1];
        const ext = (nome.split('.').pop() || '').toLowerCase();
        if (['jpg','jpeg','png','gif','webp','bmp'].includes(ext)) {
          // guarda o BUFFER cru - o cerebro vai processar os pixels
          result.anexos.push({ tipo: 'imagem', nome, tamanho: corpo.length, buffer: Buffer.from(corpo) });
        } else {
          // documento: lê como texto
          result.anexos.push({ tipo: 'documento', nome, conteudo: corpo.toString('utf-8') });
        }
      } else if (name === 'texto') {
        result.texto = corpo.toString('utf-8');
      }
    }
    start = next;
  }
  return result;
}


// ===================== PULSO AUTÔNOMO + AMÍGDALA DE DESCARGA =====================
// O cérebro pulsa sozinho na velocidade de digitar uma letra. A cada pulso:
// drena energia parada, deixa ideias decantarem, e se estiver EUFÓRICO (muita
// energia acumulada) descarrega testando hipóteses (correlação indireta).
let _ocupado = false;  // trava: pulso não roda enquanto processa entrada do usuário

function pulsoAutonomo(grafo) {
  if (_ocupado) return; // usuário está digitando/processando — pula este pulso
  _ocupado = true;
  try {
    // 1. quanta energia total está no cérebro agora? (nível de "euforia")
    let energiaTotal = 0, ativos = 0;
    for (const n of grafo.nodes) { if (n.acumulador > 0) { energiaTotal += n.acumulador; ativos++; } }

    const cfgM = grafo.mapaNodes.get('[CONFIG_MANUTENCAO]');
    const limiarEuforia = (cfgM && cfgM._limiar_euforia != null) ? cfgM._limiar_euforia : 2000;

    if (energiaTotal > limiarEuforia) {
      // EUFÓRICO: descarrega testando uma hipótese. Pega os 2 nós mais ativos
      // (ideias quentes) e deixa a energia correr entre eles -> pode formar sacada.
      const quentes = grafo.nodes.filter(n => n.acumulador > 0)
        .sort((a,b) => b.acumulador - a.acumulador).slice(0, 3);
      if (quentes.length >= 2) {
        // a energia das ideias quentes colide -> propaga uma vez (gasta excesso)
        const sementeTexto = quentes.map(n => n.text).filter(Boolean).join(' ');
        const { disparados } = v112_rotear(sementeTexto, grafo);
        if (disparados.length > 0) reforcarEDecair(disparados, grafo);
        // a cada descarga, o cérebro aguenta um pouco mais (sobe o teto) — habituação
        if (cfgM) cfgM._limiar_euforia = Math.min(limiarEuforia * 1.02, 50000);
      }
    } else {
      // calmo: só metabolismo basal — drena energia parada (decantação)
      respiracaoHomeostatica(grafo, []);
      manutencaoSaturacao(grafo, []);
    }
  } catch(e) { /* pulso nunca derruba o motor */ }
  _ocupado = false;
}

function main() {
  if (!fs.existsSync(CAMINHO_JSON)) {
    console.error(`Não encontrei ${CAMINHO_JSON}. Coloque este script na mesma pasta do cérebro (cerebro_lab.json).`);
    process.exit(1);
  }

  const grafo = carregarGrafo(CAMINHO_JSON);
  let turno = 0;

  const server = http.createServer((req, res) => {
    if (req.method === 'GET' && req.url === '/') {
      res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
      res.end(paginaHTML());
      return;
    }
    if (req.method === 'GET' && req.url === '/status') {
      res.writeHead(200, { 'Content-Type': 'application/json' });
      res.end(JSON.stringify({ nos: grafo.nodes.length, arestas: grafo.edges.length }));
      return;
    }
    if (req.method === 'POST' && req.url === '/enviar') {
      const chunks = [];
      req.on('data', c => chunks.push(c));
      req.on('end', () => {
        const buf = Buffer.concat(chunks);
        const ctype = req.headers['content-type'] || '';
        let texto = '';
        let anexos = [];

        if (ctype.includes('multipart/form-data')) {
          // parse multipart manual (sem dependência externa)
          const parsed = parseMultipart(buf, ctype);
          texto = parsed.texto || '';
          anexos = parsed.anexos || [];
        } else {
          try { texto = (JSON.parse(buf.toString('utf-8')).texto || ''); } catch (e) {}
        }

        turno++;

        // ETAPA 1: processa anexos (foto -> sensorial, doc -> linhas)
        let textoEnriquecido = texto;
        const infoAnexos = [];
        for (const ax of anexos) {
          if (ax.tipo === 'imagem') {
            // SENSOR VISUAL: motor converte a imagem em DADOS PUROS (matriz de
            // pixels RGB) e etiqueta como visual. O CEREBRO processa os numeros.
            const dadosVisuais = ax.buffer ? imagemParaDadosPuros(ax.buffer, 8) : null;
            if (dadosVisuais && dadosVisuais.tokens.length) {
              // injeta os tokens de pixel cru + etiqueta visual (sem nomear cor)
              textoEnriquecido += ' dado_visual imagem ' + dadosVisuais.tokens.join(' ');
              infoAnexos.push(`[imagem ${ax.nome}: ${dadosVisuais.largura}x${dadosVisuais.altura}px -> ${dadosVisuais.tokens.length} amostras RGB cruas pro cerebro]`);
            } else {
              // sem decoder: injeta so a etiqueta visual + tamanho cru
              textoEnriquecido += ' dado_visual imagem bytes_' + ax.tamanho;
              infoAnexos.push(`[imagem ${ax.nome}: ${ax.tamanho} bytes crus -> setor visual (decoder ausente)]`);
            }
          } else if (ax.tipo === 'documento') {
            // fragmenta o documento em linhas e injeta
            const linhas = ax.conteudo.split(/\r?\n/).filter(l => l.trim());
            textoEnriquecido += ' ' + linhas.join(' ');
            infoAnexos.push(`[doc ${ax.nome}: ${linhas.length} linhas injetadas]`);
          }
        }

        // detecta se é CORREÇÃO (aprendizado por erro)
        const ehCorrecao = /\b(errado|nao e assim|corrige|corrija|na verdade|deveria|esta errado|ajust)\b/i.test(texto);

        _ocupado = true; // segura o pulso autônomo enquanto processa a entrada do usuário
        const { disparados, relatorio: relProp } = v112_rotear(textoEnriquecido, grafo);
        let relHebb = { totais: { reforçadas: 0, em_decay: 0, novas: 0, ativas: 0 },
                        arestas_reforçadas: [], arestas_ativas: [], arestas_em_decay: [], arestas_novas: [] };
        if (disparados.length > 0) relHebb = reforcarEDecair(disparados, grafo);
        convergenciaHierarquica(grafo, disparados); // energia sobe ao conceito-pai (abstração)
        setorExecutivo(grafo, disparados); // amortece parasitas de alta gravidade
        modularProcesso(grafo, disparados); // Sistema 2 (dúvida) atenuado por padrão
        arenaCompeticao(grafo, disparados); // hipóteses competem (seleção natural)
        respiracaoHomeostatica(grafo, disparados);
        manutencaoSaturacao(grafo, disparados); // metabolismo: reescala saturação

        // APRENDIZADO POR ERRO: se for correção, pune o caminho errado anterior
        let relErro = null;
        if (ehCorrecao && grafo._ultimosDisparados) {
          relErro = aprenderPorErro(grafo, grafo._ultimosDisparados, disparados);
        }
        grafo._ultimosDisparados = disparados; // guarda para o próximo turno
        _ocupado = false; // libera o pulso autônomo

        // ETAPA 3: lê a fala da boca
        const falaInfo = lerFalaDaBoca(grafo, disparados);

        let arquivoRel = null, arquivoMd = null, html = '';
        try {
          if (!BIM_SEM_RELATORIO) {
            exibirFisicaNoTerminal(turno, textoEnriquecido, relProp, relHebb, grafo);
            arquivoRel = emitirRelatorio(turno, textoEnriquecido, relProp, relHebb, grafo);
            arquivoMd  = salvarRelatorioMarkdown(turno, textoEnriquecido, relProp, relHebb, grafo, arquivoRel);
          }
          if (turno % SALVAR_A_CADA_N === 0) salvarGrafo(grafo);
          html = montarHtmlResposta(turno, relProp, relHebb, arquivoRel, arquivoMd);
        } catch (errRel) {
          console.log(`[relatorio] erro tratado, motor segue vivo: ${errRel.message}`);
          try { if (turno % SALVAR_A_CADA_N === 0) salvarGrafo(grafo); } catch(_) {}
          html = `<div>Estímulo processado no turno ${turno}. (Relatório indisponível neste turno: ${escHtml(String(errRel.message))})</div>`;
        }
        res.writeHead(200, { 'Content-Type': 'application/json; charset=utf-8' });
        res.end(JSON.stringify({
          html,
          fala: falaInfo ? falaInfo.fala : null,
          bocaAtiva: falaInfo ? falaInfo.bocaAtiva : false,
          anexos: infoAnexos,
          aprendeuErro: relErro ? { puniu: relErro.puniu.length, criou: relErro.criou.length, reforcou: relErro.reforcou.length } : null
        }));
      });
      return;
    }
    if (req.method === 'POST' && req.url === '/salvar') {
      salvarGrafo(grafo);
      res.writeHead(200, { 'Content-Type': 'application/json' });
      res.end(JSON.stringify({ ok: true }));
      return;
    }
    res.writeHead(404);
    res.end('not found');
  });

  server.listen(PORTA, () => {
    // PULSO AUTÔNOMO: o cérebro pensa sozinho na velocidade de digitar uma letra.
    // A trava _ocupado garante que a entrada do usuário tem prioridade (entra no próximo pulso).
    const cfgM = grafo.mapaNodes.get('[CONFIG_MANUTENCAO]');
    const intervaloMs = (cfgM && cfgM._intervalo_pulso_ms != null) ? cfgM._intervalo_pulso_ms : 150;
    setInterval(() => pulsoAutonomo(grafo), intervaloMs);
    console.log(`Pulso autônomo ativo (cada ${intervaloMs}ms) — o cérebro pensa sozinho.`);
    console.log(`\nServidor do cérebro rodando em http://localhost:${PORTA}`);
    console.log('Abrindo o navegador... (se não abrir, copie o link acima)');
    const cmd = process.platform === 'win32' ? `start "" http://localhost:${PORTA}`
              : process.platform === 'darwin' ? `open http://localhost:${PORTA}`
              : `xdg-open http://localhost:${PORTA}`;
    exec(cmd, () => {});
  });

  process.on('SIGINT', () => {
    console.log('\nSalvando o cérebro antes de encerrar...');
    salvarGrafo(grafo);
    process.exit(0);
  });
}

main(); // [religado] inicia o servidor do cerebro

// ===================== DISPLAY CIENTÍFICO NO TERMINAL =====================
function exibirFisicaNoTerminal(turno, entrada, relProp, relHebb, grafo) {
  const C = {
    reset:'\x1b[0m',bold:'\x1b[1m',dim:'\x1b[2m',cyan:'\x1b[36m',
    green:'\x1b[32m',yellow:'\x1b[33m',red:'\x1b[31m',magenta:'\x1b[35m',blue:'\x1b[34m'
  };
  const sep = C.dim + '─'.repeat(65) + C.reset;
  console.log('\n' + sep);
  console.log(`${C.bold}${C.cyan}[ESTÍMULO RECEBIDO T${turno}]: "${entrada}"${C.reset}`);
  console.log(`${C.dim}  tokens: [${relProp.entrada_tokens.join(', ')}]${C.reset}`);
  console.log(sep);

  // Nós Semente
  if (relProp.nos_semente.length === 0) {
    console.log(`${C.yellow}  ⚠ Nenhum nó correspondeu. Verifique o vocabulário.${C.reset}`);
  } else {
    console.log(`${C.bold}── Nós Semente (Porta de Entrada):${C.reset}`);
    for (const ns of relProp.nos_semente) {
      const pct = ((ENERGIA_INICIAL / ns.threshold) * 100).toFixed(1);
      console.log(`   • ${C.cyan}${ns.id}${C.reset} [${ns.camada}] "${(ns.texto||'').slice(0,38)}"` +
        ` | acum_pre=${ns.acumulador_pre.toFixed(2)} thresh=${ns.threshold} pulso=${ENERGIA_INICIAL} (${pct}% thresh)`);
    }
  }

  // Nós Ativados (top 12)
  console.log(`\n${C.bold}── Nós Ativados (Acumulador > 0.5):${C.reset}`);
  const nosOrdenados = Object.entries(relProp.nos_ativados)
    .filter(([,s]) => (s.acumulador_pos||0) > 0.5)
    .sort(([,a],[,b]) => (b.acumulador_pos||0) - (a.acumulador_pos||0))
    .slice(0,12);
  for (const [id,snap] of nosOrdenados) {
    const pct = ((snap.acumulador_pos / snap.threshold)*100).toFixed(1);
    const bar = '█'.repeat(Math.min(16, Math.round((snap.acumulador_pos/snap.threshold)*16)));
    const tag = snap.disparou ? `${C.green}[DISPAROU]${C.reset}` : `${C.dim}[carregando]${C.reset}`;
    console.log(`   • ${C.cyan}${id}${C.reset} [${snap.camada}] "${(snap.texto||'').slice(0,28)}"` +
      ` ──> ${C.bold}${pct}%${C.reset} ${bar} ${tag}`);
  }
  const totalAtivados = Object.keys(relProp.nos_ativados).filter(id => (relProp.nos_ativados[id].acumulador_pos||0)>0.5).length;
  if (totalAtivados > 12) console.log(`   ${C.dim}... + ${totalAtivados-12} outros com ativação menor${C.reset}`);

  // Top transmissões
  const topT = relProp.arestas_usadas.filter(t=>t.transmitida).sort((a,b)=>b.energia_final-a.energia_final).slice(0,5);
  if (topT.length > 0) {
    console.log(`\n${C.bold}── Vazamento pelas Arestas (top 5 por energia):${C.reset}`);
    for (const t of topT) {
      const pct_peso = (t.peso_aresta/PESO_REFERENCIA*100).toFixed(1);
      console.log(`   ${C.blue}[${t.de}]${C.reset} ──(peso=${t.peso_aresta.toFixed(1)}, ${pct_peso}%)──> ${C.blue}[${t.para}]${C.reset}  final=${C.bold}${t.energia_final.toFixed(4)}${C.reset}`);
      console.log(`   ${C.dim}   ${t.acumulador_origem.toFixed(2)}×(${t.peso_aresta.toFixed(1)}/${PESO_REFERENCIA})×(1-${t.homeostase_destino})+Δval(${t.delta_valencia.toFixed(1)})=${t.energia_final.toFixed(4)}${C.reset}`);
    }
  }

  // Plasticidade
  console.log(`\n${C.bold}── Consolidação Hebbiana:${C.reset}`);
  if (relHebb.arestas_novas.length > 0) {
    console.log(`\n   ${C.green}[PLASTICIDADE ESTRUTURAL]:${C.reset}`);
    for (const a of relHebb.arestas_novas.slice(0,6)) {
      console.log(`   • Aresta [${a.de} -> ${a.para}] NÃO EXISTIA.`);
      console.log(`     ${C.green}[CRIANDO nova sinapse]${C.reset} Peso Inicial Injetado: ${C.bold}${a.peso_inicial}${C.reset}`);
    }
    if (relHebb.arestas_novas.length > 6) console.log(`   ${C.dim}... + ${relHebb.arestas_novas.length-6} novas sinapses${C.reset}`);
  }
  if (relHebb.arestas_reforçadas.length > 0) {
    console.log(`\n   ${C.green}[REFORÇO HEBBIANO] — Sinapses fortalecidas:${C.reset}`);
    for (const a of relHebb.arestas_reforçadas.sort((a,b)=>b.delta_peso-a.delta_peso).slice(0,5)) {
      console.log(`   • [${a.de} -> ${a.para}]: ${a.peso_pre.toFixed(2)} ${C.green}↑${C.reset} ${a.peso_pos.toFixed(2)} (Δ=${C.bold}+${a.delta_peso.toFixed(4)}${C.reset}) hebb_count=${a.hebb_count}`);
    }
  }
  if (relHebb.arestas_em_decay.length > 0) {
    console.log(`\n   ${C.dim}[DECAY — Enfraquecimento por desuso]:${C.reset}`);
    for (const a of relHebb.arestas_em_decay.sort((a,b)=>a.delta_peso-b.delta_peso).slice(0,3)) {
      console.log(`   ${C.dim}• [${a.de} -> ${a.para}]: ${a.peso_pre.toFixed(2)} → ${a.peso_pos.toFixed(2)} (Δ=${a.delta_peso.toFixed(4)})${C.reset}`);
    }
    if (relHebb.arestas_em_decay.length > 3) console.log(`   ${C.dim}... + ${relHebb.arestas_em_decay.length-3} em decay${C.reset}`);
  }
  if (relProp.camada_vencedora) {
    console.log(`\n${C.bold}── Setor Dominante:${C.reset} ${C.magenta}${relProp.camada_vencedora}${C.reset} (energia=${(relProp.energia_camada_vencedora||0).toFixed(1)})`);
  }

  verificarEvolucaoCognitiva(relHebb, grafo);
  console.log(sep + '\n');
}

// ===================== TRACKER DE EVOLUÇÃO COGNITIVA =====================
const _historicoArestas = new Map();

function verificarEvolucaoCognitiva(relHebb, grafo) {
  const C = {reset:'\x1b[0m',bold:'\x1b[1m',yellow:'\x1b[33m',green:'\x1b[32m',cyan:'\x1b[36m'};

  for (const a of relHebb.arestas_novas) {
    if (!_historicoArestas.has(a.id)) {
      _historicoArestas.set(a.id, { de: a.de, para: a.para, peso_original: a.peso_inicial });
    }
  }

  const alertas = [];
  for (const aresta of grafo.edges) {
    if (aresta.tipo !== 'hebbiano_emergente') continue;
    const hist = _historicoArestas.get(aresta.id);
    if (!hist) continue;
    const crescimento = ((aresta.peso - hist.peso_original) / hist.peso_original) * 100;
    if (aresta.peso > PESO_REFERENCIA / 2) {
      alertas.push({ ...hist, peso_atual: aresta.peso, crescimento, id: aresta.id });
    }
  }

  if (alertas.length > 0) {
    console.log(`\n${C.bold}${C.yellow}╔══ ALERTA COGNITIVO ══════════════════════════════════════╗${C.reset}`);
    for (const al of alertas) {
      console.log(`${C.yellow}║  Aresta [${al.de} -> ${al.para}] (Peso: ${al.peso_atual.toFixed(2)})${C.reset}`);
      console.log(`${C.green}${C.bold}║  Superou o limiar de desvio histórico!${C.reset}`);
      console.log(`${C.green}║  '${al.de}' ativa predominantemente '${al.para}'. Crescimento: ${al.crescimento.toFixed(1)}%${C.reset}`);
      console.log(`${C.yellow}║  TOPOLOGIA MUDOU DE FORMA AUTÔNOMA. EVOLUÇÃO CONFIRMADA.${C.reset}`);
    }
    console.log(`${C.yellow}╚══════════════════════════════════════════════════════════╝${C.reset}`);
  }

  const emergentes = grafo.edges.filter(e => e.tipo === 'hebbiano_emergente');
  if (emergentes.length > 0) {
    console.log(`\n${C.cyan}── Progresso Sinapses Emergentes (${emergentes.length} total):${C.reset}`);
    for (const e of emergentes.sort((a,b)=>b.peso-a.peso).slice(0,5)) {
      const pct = (e.peso/(PESO_REFERENCIA/2)*100).toFixed(1);
      const barFull = 20, barDone = Math.min(barFull, Math.round(e.peso/(PESO_REFERENCIA/2)*barFull));
      const bar = '░'.repeat(barFull-barDone) + '█'.repeat(barDone);
      const tag = e.peso > PESO_REFERENCIA/2 ? ` ${C.green}[DOMINANTE]${C.reset}` : '';
      console.log(`   [${e.from}->${e.to}] peso=${C.bold}${e.peso.toFixed(2)}${C.reset} hebb=${e.hebb_count} |${bar}| ${pct}%${tag}`);
    }
  }
}

// ===================== RELATÓRIO MARKDOWN CIENTÍFICO =====================
function salvarRelatorioMarkdown(turno, entrada, relProp, relHebb, grafo, nomeJsonBase) {
  const dir = path.join(__dirname, 'relatorios');
  if (!fs.existsSync(dir)) fs.mkdirSync(dir);
  const nomeArq    = nomeJsonBase.replace('.json', '.md');
  const caminhoArq = path.join(dir, nomeArq);

  const nosDisparados = relProp.disparados.length;
  const nosAtivados   = Object.keys(relProp.nos_ativados).length;
  const totalTrans    = relProp.arestas_usadas.length;
  const energiaTotal  = relProp.arestas_usadas.reduce((s,t) => s+(t.energia_final||0), 0);

  let md = `# 🧠 Relatório Científico — Turno ${turno}\n\n`;
  md += `**Timestamp:** ${new Date().toISOString()}  \n`;
  md += `**Estímulo:** \`${entrada}\`  \n`;
  md += `**Tokens:** \`[${relProp.entrada_tokens.join(', ')}]\`\n\n---\n\n`;

  md += `## 📊 Métricas do Turno\n\n| Métrica | Valor |\n|---|---|\n`;
  md += `| Nós semente | ${relProp.nos_semente.length} |\n`;
  md += `| Nós ativados | ${nosAtivados} |\n`;
  md += `| Nós disparados | ${nosDisparados} |\n`;
  md += `| Taxa de disparo | ${nosAtivados>0?((nosDisparados/nosAtivados)*100).toFixed(1):0}% |\n`;
  md += `| Transmissões sinápticas | ${totalTrans} |\n`;
  md += `| Energia total transmitida | ${energiaTotal.toFixed(4)} |\n`;
  md += `| Ciclos de propagação | ${relProp.ciclos.length} |\n`;
  md += `| Camada vencedora | ${relProp.camada_vencedora||'—'} |\n`;
  md += `| Hebb reforçadas | ${relHebb.totais.reforçadas} |\n`;
  md += `| Novas sinapses | ${relHebb.totais.novas} |\n`;
  md += `| Em decay | ${relHebb.totais.em_decay} |\n`;
  md += `| Total arestas no grafo | ${grafo.edges.length} |\n\n---\n\n`;

  md += `## 🌱 Fase 1 — Nós Semente\n\n`;
  for (const ns of relProp.nos_semente) {
    md += `### \`${ns.id}\` [${ns.camada}] — "${ns.texto}"\n`;
    md += `| Campo | Valor |\n|---|---|\n`;
    md += `| Acumulador pré-pulso | ${ns.acumulador_pre.toFixed(4)} |\n`;
    md += `| Threshold | ${ns.threshold} |\n`;
    md += `| Gap para disparo | ${(ns.threshold - ns.acumulador_pre).toFixed(4)} |\n`;
    md += `| Energia injetada | ${ENERGIA_INICIAL} |\n`;
    md += `| Valência líquida | ${(ns._valencia_pos - ns._valencia_neg).toFixed(2)} |\n`;
    md += `| Homeostase | ${ns._homeostase} |\n\n`;
  }

  md += `---\n\n## ⚡ Fase 2 — Propagação por Ciclos\n\n`;
  for (const c of relProp.ciclos) {
    md += `### Ciclo ${c.ciclo} — ${c.disparos.length} disparos, ${c.transmissoes.length} transmissões\n\n`;
    if (c.disparos.length > 0) {
      md += `**Disparos:**\n\n| ID | Camada | Texto | Acum | Threshold | Excesso |\n|---|---|---|---|---|---|\n`;
      for (const d of c.disparos.slice(0,8)) {
        md += `| \`${d.id}\` | ${d.camada} | ${(d.texto||'').slice(0,25)} | ${d.acumulador.toFixed(2)} | ${d.threshold} | **${d.excesso.toFixed(2)}** |\n`;
      }
      md += `\n`;
    }
    const transOk = c.transmissoes.filter(t=>t.transmitida).sort((a,b)=>b.energia_final-a.energia_final).slice(0,5);
    if (transOk.length > 0) {
      md += `**Física das transmissões:**\n\n| De | Para | Peso | Bruta | Após Homeo | Final | Δ Acum |\n|---|---|---|---|---|---|---|\n`;
      for (const t of transOk) {
        md += `| \`${t.de}\` | \`${t.para}\` | ${(t.peso_aresta||0).toFixed(1)} | ${(t.energia_bruta||0).toFixed(4)} | ${(t.energia_apos_homeostase||0).toFixed(4)} | **${(t.energia_final||0).toFixed(4)}** | +${(t.delta_acumulador_destino||0).toFixed(4)} |\n`;
      }
      md += `\n> \`bruta = acum × (peso/${PESO_REFERENCIA})\` → \`após_homeo = bruta × (1-homeo)\` → \`final = após_homeo + Δvalência\`\n\n`;
    }
  }

  md += `---\n\n## 🏆 Fase 3 — Setor Dominante\n\n`;
  md += `**Vencedor: \`${relProp.camada_vencedora||'—'}\`** (energia = ${(relProp.energia_camada_vencedora||0).toFixed(2)})\n\n`;
  md += `| Camada | Energia |\n|---|---|\n`;
  for (const [cam,eng] of Object.entries(relProp.camadas_tally).slice(0,10))
    md += `| ${cam} | ${eng.toFixed(2)} |\n`;
  md += `\n---\n\n`;

  md += `## 🔬 Fase 4 — Snapshot dos Nós\n\n`;
  md += `| ID | Camada | Texto | Acum Pré | Acum Pós | Δ | Disparou | % Thresh |\n|---|---|---|---|---|---|---|---|\n`;
  const snap20 = Object.entries(relProp.nos_ativados)
    .map(([id,s])=>({id,...s}))
    .sort((a,b)=>(b.acumulador_pos||0)-(a.acumulador_pos||0))
    .slice(0,20);
  for (const s of snap20) {
    const pct = s.threshold ? ((s.acumulador_pos||0)/s.threshold*100).toFixed(1) : '—';
    md += `| \`${s.id}\` | ${s.camada} | ${(s.texto||'').slice(0,22)} | ${(s.acumulador_pre||0).toFixed(2)} | **${(s.acumulador_pos||0).toFixed(2)}** | +${(s.delta_acumulador||0).toFixed(2)} | ${s.disparou?'✅':'○'} | ${pct}% |\n`;
  }
  md += `\n---\n\n`;

  md += `## 🧬 Fase 5 — Plasticidade\n\n`;
  if (relHebb.arestas_novas.length > 0) {
    md += `### 🌱 Novas Sinapses (Plasticidade Estrutural)\n\n`;
    md += `| Aresta ID | De | Para | Peso Inicial |\n|---|---|---|---|\n`;
    for (const a of relHebb.arestas_novas)
      md += `| \`${a.id}\` | \`${a.de}\` | \`${a.para}\` | **${a.peso_inicial}** |\n`;
    md += `\n`;
  }
  if (relHebb.arestas_reforçadas.length > 0) {
    md += `### 💪 Hebb — Sinapses Reforçadas\n\n`;
    md += `| De | Para | Peso Pré | Δ | Peso Pós | hebb_count |\n|---|---|---|---|---|---|\n`;
    for (const a of relHebb.arestas_reforçadas.slice(0,12))
      md += `| \`${a.de}\` | \`${a.para}\` | ${a.peso_pre.toFixed(2)} | **+${a.delta_peso.toFixed(4)}** | ${a.peso_pos.toFixed(2)} | ${a.hebb_count} |\n`;
    md += `\n`;
  }
  if (relHebb.arestas_em_decay.length > 0) {
    md += `### 📉 Decay — Esquecimento\n\n`;
    md += `> \`peso × (1 - ${TAXA_DECAY})\` a cada turno não utilizado\n\n`;
    md += `| De | Para | Peso Pré | Peso Pós | Δ |\n|---|---|---|---|---|\n`;
    for (const a of relHebb.arestas_em_decay.slice(0,8))
      md += `| \`${a.de}\` | \`${a.para}\` | ${a.peso_pre.toFixed(2)} | ${a.peso_pos.toFixed(2)} | ${a.delta_peso.toFixed(4)} |\n`;
    if (relHebb.arestas_em_decay.length > 8) md += `\n*(+ ${relHebb.arestas_em_decay.length-8} em decay)*\n`;
    md += `\n`;
  }

  const emergentes = grafo.edges.filter(e => e.tipo === 'hebbiano_emergente');
  if (emergentes.length > 0) {
    md += `---\n\n## 🚀 Evolução Cognitiva — Sinapses Emergentes\n\n`;
    md += `| De | Para | Peso | hebb_count | % do Limiar | Status |\n|---|---|---|---|---|---|\n`;
    for (const e of emergentes.sort((a,b)=>b.peso-a.peso).slice(0,10)) {
      const pct = (e.peso/(PESO_REFERENCIA/2)*100).toFixed(1);
      const status = e.peso > PESO_REFERENCIA/2 ? '🔥 **DOMINANTE**' : '🌱 crescendo';
      md += `| \`${e.from}\` | \`${e.to}\` | **${e.peso.toFixed(2)}** | ${e.hebb_count} | ${pct}% | ${status} |\n`;
    }
    md += `\n`;
  }

  md += `---\n\n*Gerado por motor_lab2_CIENTIFICO.js — Nerael Lab ARch Neural 2 v1*\n`;
  fs.writeFileSync(caminhoArq, md, 'utf-8');
  return nomeArq;
}

// ===== EXPORTS p/ harness de experimento (não altera comportamento do motor) =====
// =====================================================================
// FÍSICAS NATIVAS DO MOTOR-DO-CÉREBRO (nada externo; tudo lê o grafo)
// =====================================================================
const _norm = s => String(s||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().trim();
const _RELOK = new Set(['e_um','tem','faz','leva_a','abstrai','definido_por','conhecido_como','possui','instancia_de','similar_a']);
const _STOP = new Set(('o a os as um uma de da do das dos e em no na nos nas que qual quais quem onde quando como porque por para com sem sobre entre tem é sao ser esta estao me te se meu minha seu sua eu voce ele ela nos isso isto ja nao sim mais menos muito pouco tambem explica relacao ligacao significa pode coisa entao aqui sera comum mesmo cada todo planeta a').split(/\s+/).map(_norm));

function quarentenaInterna(grafo){
  let q=0; for(const n of grafo.nodes){ const t=String(n.text||'');
    if((t.startsWith('padrao:')||t.startsWith('[M_')||t.startsWith('visual_rgb')||t==='dado_visual'||n._tipo_cognitivo==='interno') && !n._dormindo){ n._dormindo=true; q++; } }
  return q;
}
function _conceitos(grafo, input){
  const ni=_norm(input).replace(/[?.,!]/g,''); const ws=ni.split(/\s+/); const out=[]; const vis=new Set();
  for(const n of grafo.nodes){ if(n._dormindo||!n.text)continue; const t=_norm(n.text);
    if(t.length<3||vis.has(t)||_STOP.has(t))continue;
    const casa = t.includes(' ') ? ni.includes(t) : ws.includes(t);
    if(casa){ out.push(n); vis.add(t); } }
  return out;
}
function _viz(grafo, id){ return (grafo.saidasPorNo.get(id)||[]).filter(e=>!e._dormindo && _RELOK.has(e.tipo) && !(grafo.mapaNodes.get(e.to)||{})._dormindo); }

// --- SIMILARIDADE SEMÂNTICA LEVE: micro-rede de pesos por sobreposição de vizinhos (co-ativação) ---
function similaridadeSemantica(grafo, disparados){
  if(!disparados||disparados.length<2) return 0;
  const ativos=disparados.filter(n=>n&&!n._dormindo).slice(0,40); let criadas=0;
  for(let i=0;i<ativos.length;i++)for(let j=i+1;j<ativos.length;j++){
    const A=ativos[i], B=ativos[j];
    const va=new Set(_viz(grafo,A.id).map(e=>e.to)), vb=new Set(_viz(grafo,B.id).map(e=>e.to));
    if(!va.size||!vb.size) continue;
    let inter=0; for(const x of va) if(vb.has(x)) inter++;
    if(inter>=1){ // compartilham contexto -> semanticamente próximos
      let e=(grafo.saidasPorNo.get(A.id)||[]).find(x=>x.to===B.id&&x.tipo==='similar_a');
      if(e){ e.peso=Math.min(100,(e.peso||0)+inter); }
      else { const w=10*inter;
        e={id:'sim_'+(grafo._seqSim=(grafo._seqSim||0)+1),from:A.id,to:B.id,peso:w,tipo:'similar_a',_dormindo:false,_consolidada:true};
        grafo.edges.push(e); (grafo.saidasPorNo.get(A.id)||grafo.saidasPorNo.set(A.id,[]).get(A.id)).push(e);
        const e2={id:e.id+'b',from:B.id,to:A.id,peso:w,tipo:'similar_a',_dormindo:false,_consolidada:true};
        grafo.edges.push(e2); (grafo.saidasPorNo.get(B.id)||grafo.saidasPorNo.set(B.id,[]).get(B.id)).push(e2);
        criadas++; }
    }
  }
  return criadas;
}
// dois nós "batem" se iguais, sinônimos/similares/co-ativos, ou compartilham contexto
const _SIM_TIPOS = new Set(['similar_a','sinonimo_de','equivalente_de','coativa_com']);
function _equivale(grafo, idA, idB){
  if(idA===idB) return true;
  if((grafo.saidasPorNo.get(idA)||[]).some(e=>_SIM_TIPOS.has(e.tipo)&&e.to===idB&&!e._dormindo)) return true;
  if((grafo.saidasPorNo.get(idB)||[]).some(e=>_SIM_TIPOS.has(e.tipo)&&e.to===idA&&!e._dormindo)) return true;
  const va=new Set(_viz(grafo,idA).map(e=>e.to));
  return (grafo.saidasPorNo.get(idB)||[]).some(e=>_RELOK.has(e.tipo)&&!e._dormindo&&va.has(e.to));
}
// --- CONVERGÊNCIA (usa similar_a pra bridging de analogia) ---
function responderPorConvergencia(grafo, input){
  if(!input || _norm(input).length<2) return null;
  const cs=_conceitos(grafo,input).filter(c=>!c._intent_quant);
  if(cs.length<2){ if(cs.length===1){ const r=_viz(grafo,cs[0].id).sort((a,b)=>b.peso-a.peso)[0]; if(r) return cs[0].text+' → '+grafo.mapaNodes.get(r.to).text; } return null; }
  const vizs=cs.map(c=>_viz(grafo,c.id).map(e=>e.to));
  const comuns=[];
  for(const t of vizs[0]){ if(cs.every((_,k)=> k===0 || vizs[k].some(u=>_equivale(grafo,t,u)) )) comuns.push(t); }
  if(comuns.length){ const txt=grafo.mapaNodes.get(comuns[0]).text;
    const ehSub=!/(ar|er|ir)$/.test(_norm(txt).split(' ').pop());
    const lig=cs.length>2?('os '+(cs.length===3?'três':cs.length)):'os dois';
    return 'o que '+cs.map(c=>c.text).join(' e ')+' têm em comum é que '+lig+' '+(ehSub?'são '+txt:txt); }
  return 'o que '+cs.map(c=>c.text).join(' e ')+' têm em comum? na verdade não há nada em comum claro entre eles';
}
// --- OPERAÇÃO QUANTITATIVA NATIVA: lê atributo numérico + tag de intenção do grafo, aplica aritmética ---
function operarQuantitativo(grafo, input){
  if(!input) return null;
  const cs=_conceitos(grafo,input); const intent=cs.find(c=>c._intent_quant);
  if(!intent) return null;
  const op=intent._intent_quant, campo=intent._campo_quant, uni=intent._unidade||'';
  const ents=cs.filter(c=>c!==intent&&c[campo]!=null);
  if(op==='diferenca'){ if(ents.length<2)return null; const v=Math.abs(ents[0][campo]-ents[1][campo]); return 'a distância entre '+ents[0].text+' e '+ents[1].text+' é '+(+v.toFixed(2))+' '+uni; }
  if(op==='soma'){ if(ents.length<2)return null; const v=ents[0][campo]+ents[1][campo]; return 'a soma de '+ents[0].text+' e '+ents[1].text+' é '+(+v.toFixed(2))+' '+uni; }
  if(op==='proximo'||op==='distante'){ if(ents.length<1)return null; const ref=ents[0];
    const cand=grafo.nodes.filter(n=>!n._dormindo&&n[campo]!=null&&n!==ref); let best=null;
    for(const c of cand){ const d=Math.abs(c[campo]-ref[campo]); if(!best||(op==='proximo'?d<best.d:d>best.d)) best={n:c,d}; }
    return best?('o '+(op==='proximo'?'mais próximo':'mais distante')+' de '+ref.text+' é '+best.n.text+' (a '+(+best.d.toFixed(2))+' '+uni+')'):null; }
  return null;
}

// --- ANALOGIA SEMÂNTICA: "X é mais parecido com qual Y?" via atributos equivalentes (sinônimo/contexto) ---
function maisParecidoCom(grafo, input){
  if(!/parecid|semelhan|similar|combina/.test(_norm(input))) return null;
  const cs=_conceitos(grafo, input);
  // tipo = conceito que tem "filhos" via e_um (fonte dos candidatos: ex "astro" -> Plutão, Sol)
  let tipoNode=null, candidatos=[];
  for(const c of cs){ const filhos=grafo.edges.filter(e=>e.to===c.id&&e.tipo==='e_um'&&!e._dormindo).map(e=>grafo.mapaNodes.get(e.from)).filter(Boolean);
    if(filhos.length>=2){ tipoNode=c; candidatos=filhos; break; } }
  // X = conceito (≠ tipo) com MAIS atributos
  let X=null,maxA=0; for(const c of cs){ if(c===tipoNode)continue; const na=_viz(grafo,c.id).length; if(na>maxA){maxA=na;X=c;} }
  if(!X) return null;
  if(!candidatos.length) candidatos=grafo.nodes.filter(nn=>!nn._dormindo&&nn!==X&&_viz(grafo,nn.id).length>=2).slice(0,300);
  const attrsX=_viz(grafo,X.id).map(e=>e.to);
  let best=null;
  for(const cand of candidatos){ if(cand===X) continue;
    const attrsC=_viz(grafo,cand.id).map(e=>e.to); let score=0;
    for(const a of attrsX){ if(attrsC.some(b=>_equivale(grafo,a,b))) score++; }
    if(!best||score>best.score) best={cand,score}; }
  return (best&&best.score>0)? (X.text+' é mais parecido com '+best.cand.text) : null;
}

// --- EXTRATOR v2 ROBUSTO (composta + coref + lista; corta subordinada/justificativa) ---
function _getNo(grafo, txt){ const t=_norm(txt); for(const n of grafo.nodes){ if(n.text&&_norm(n.text)===t&&!n._dormindo) return n; }
  const n={id:'ext_'+(grafo._seqExt=(grafo._seqExt||0)+1),text:txt,camada:'aprendido',threshold:5,acumulador:0}; grafo.nodes.push(n); grafo.mapaNodes.set(n.id,n); return n; }
function _arE(grafo, de, para, tipo){ const e={id:'ext_e'+(grafo._seqExt=(grafo._seqExt||0)+1),from:de,to:para,peso:60,tipo,_dormindo:false,_consolidada:true};
  grafo.edges.push(e); if(!grafo.saidasPorNo.has(de))grafo.saidasPorNo.set(de,[]); grafo.saidasPorNo.get(de).push(e); return e; }
function extratorV2(grafo, texto){
  const _la = s => s.replace(/^(os|as|o|a|um|uma)\s+/i,'').trim(); // tira artigo do começo
  let n=0, ultSuj=null;
  for(let s of texto.split(/[.!?]/).map(x=>x.trim()).filter(Boolean)){ let m;
    s=s.replace(/,?\s*(porque|pois|embora|devido|já que|uma vez que|onde|que cresce|que torna)\b.*$/i,'').trim();
    if((m=s.match(/^(ele|ela|eles|elas)\s+(possui|tem|cont[ée]m|leva)\s+(.+)/i))&&ultSuj){ for(const it of m[3].split(/,|\se\s/).map(x=>_la(x.trim())).filter(Boolean)){ _arE(grafo,ultSuj.id,_getNo(grafo,it).id,'possui'); n++; } continue; }
    if((m=s.match(/^(.+?)\s+é\s+(?:o\s+|a\s+|um\s+|uma\s+)?(.+?)\s+e\s+(?:é\s+)?(?:conhecido|chamado)\s+(?:como\s+)?(?:o\s+|a\s+)?(.+)$/i))){ const X=_getNo(grafo,_la(m[1].trim())); _arE(grafo,X.id,_getNo(grafo,_la(m[2].trim())).id,'e_um'); _arE(grafo,X.id,_getNo(grafo,_la(m[3].trim())).id,'conhecido_como'); ultSuj=X; n+=2; continue; }
    if((m=s.match(/^(?:os|as)\s+(.+?)\s+são\s+(.+)$/i))){ const P=_getNo(grafo,_la(m[1].trim()).replace(/s$/,'')); for(const it of m[2].split(/,|\se\s/).map(x=>_la(x.trim())).filter(Boolean)){ _arE(grafo,_getNo(grafo,it).id,P.id,'e_um'); n++; } ultSuj=P; continue; }
    if((m=s.match(/^(.+?)\s+(possui|tem|cont[ée]m)\s+(.+)$/i))){ const X=_getNo(grafo,_la(m[1].trim())); for(const it of m[3].split(/,|\se\s/).map(x=>_la(x.trim())).filter(Boolean)){ _arE(grafo,X.id,_getNo(grafo,it).id,'possui'); n++; } ultSuj=X; continue; }
    if((m=s.match(/^(.+?)\s+é\s+(?:o\s+|a\s+|um\s+|uma\s+)?(.+)$/i))){ const X=_getNo(grafo,_la(m[1].trim())); _arE(grafo,X.id,_getNo(grafo,_la(m[2].trim())).id,'e_um'); ultSuj=X; n++; continue; }
  }
  return n;
}

// --- TECELÃO afinado (daydream): forma categorias ABST_ por atributos compartilhados; limiar configurável ---
function tecelao(grafo, opts){
  opts=opts||{}; const minAtr=opts.minAtributos||2, minEnt=opts.minEntidades||3;
  let escopo=opts.entidades;
  if(!escopo){ escopo=[...new Set(grafo.edges.filter(e=>!e._dormindo&&_RELOK.has(e.tipo)).map(e=>e.from))].slice(0,400); }
  const usados=new Set(); let criadas=0; const cats=[];
  for(const ent of escopo){ if(usados.has(ent))continue;
    const attrs=new Set(_viz(grafo,ent).map(e=>e.to)); if(attrs.size<minAtr)continue;
    const grupo=[ent];
    for(const outra of escopo){ if(outra===ent||usados.has(outra))continue;
      const ao=new Set(_viz(grafo,outra).map(e=>e.to)); let comum=0; for(const a of attrs) if(ao.has(a)) comum++;
      if(comum>=minAtr) grupo.push(outra); }
    if(grupo.length>=minEnt){ const nome='ABST_'+(grafo._seqAbst=(grafo._seqAbst||0)+1);
      const abstNo={id:nome,text:nome,camada:'abstracao',threshold:5,acumulador:0,_abstrato:true}; grafo.nodes.push(abstNo); grafo.mapaNodes.set(nome,abstNo);
      for(const e2 of grupo){ const ed={id:'abs_'+nome+'_'+e2,from:abstNo.id,to:e2,peso:70,tipo:'abstrai',_dormindo:false,_consolidada:true}; grafo.edges.push(ed); if(!grafo.saidasPorNo.has(abstNo.id))grafo.saidasPorNo.set(abstNo.id,[]); grafo.saidasPorNo.get(abstNo.id).push(ed); usados.add(e2); }
      cats.push({nome,membros:grupo.map(id=>(grafo.mapaNodes.get(id)||{}).text)}); criadas++; }
  }
  return {criadas, cats};
}

// --- VISÃO: reconhece cor por âncora RGB (correlação com os nós-cor do grafo) ---
function reconhecerCor(grafo, rgb){
  let best=null;
  for(const n of grafo.nodes){ if(n._dormindo||!n._rgb)continue;
    const d=Math.sqrt(Math.pow(n._rgb[0]-rgb[0],2)+Math.pow(n._rgb[1]-rgb[1],2)+Math.pow(n._rgb[2]-rgb[2],2));
    if(!best||d<best.d) best={n,d}; }
  return best? {cor:best.n.text, distancia:Math.round(best.d), reconhecido:best.d<120} : null;
}

// --- INDUÇÃO DE REGRA (mínima): de poucos exemplos numéricos, induz a operação constante ---
function induzirRegra(grafo, paresExemplo){
  if(!paresExemplo||paresExemplo.length<2) return null;
  const difs=paresExemplo.map(p=>p.b-p.a);
  const razoes=paresExemplo.map(p=>p.a!==0? p.b/p.a : null);
  const iguais=arr=>arr.every(x=>x!=null&&Math.abs(x-arr[0])<1e-9);
  if(iguais(difs)) return {tipo:'diferenca_constante', valor:difs[0], aplica:(x)=>x+difs[0]};
  if(iguais(razoes)) return {tipo:'razao_constante', valor:razoes[0], aplica:(x)=>x*razoes[0]};
  return null;
}

// --- EXCEÇÃO NÃO-MONOTÔNICA: um 'nao_faz' específico revoga o 'faz' herdado ---
function respondeFaz(grafo, sujId, alvoId){
  const saidas=grafo.saidasPorNo.get(sujId)||[];
  if(saidas.some(e=>e.tipo==='nao_faz'&&e.to===alvoId&&!e._dormindo)) return false; // exceção local vence
  if(saidas.some(e=>e.tipo==='faz'&&e.to===alvoId&&!e._dormindo)) return true;       // fato direto
  for(const e of saidas){ if(e.tipo==='e_um'&&!e._dormindo){                          // herança da regra geral
    if((grafo.saidasPorNo.get(e.to)||[]).some(x=>x.tipo==='faz'&&x.to===alvoId&&!x._dormindo)) return true; } }
  return null;
}

module.exports = {
  carregarGrafo, v112_rotear, reforcarEDecair, convergenciaHierarquica,
  setorExecutivo, modularProcesso, arenaCompeticao, respiracaoHomeostatica,
  manutencaoSaturacao, aprenderPorErro, lerFalaDaBoca, pulsoAutonomo,
  lerBonusTipo, tokenizar, localizarNosPorTexto, criarNosPorNecessidade,
  quarentenaInterna, similaridadeSemantica, responderPorConvergencia, operarQuantitativo,
  maisParecidoCom, extratorV2, tecelao,
  reconhecerCor, induzirRegra, respondeFaz
};
