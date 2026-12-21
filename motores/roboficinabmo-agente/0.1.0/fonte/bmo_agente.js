// bmo_agente.js — porte, em JavaScript, da LÓGICA do agente do BMO do Bren Poly (agent.py, 1081 linhas, MIT, https://github.com/brenpoly/be-more-agent).
// Claude, 01/12/2026, a pedido do doug ("o vídeo do cara explicando a lógica, jogar pro Robô Oficina"). Autoria: o código original é do Bren Poly (MIT,
// copyright 2026 brenpoly); este porte é infraestrutura minha, NÃO é aprendizado do Nerael. Aqui NÃO entra Ollama, Whisper, Piper nem OpenWakeWord:
// o "cérebro" (LLM), a fala e as ferramentas entram como funções, e o programa liga o cérebro dele (regras + grafo) nelas.
//
// O que o vídeo (l5ggH-YhuAw, 5:12–13:00) e o código dizem, e o que está portado:
//  1. Laço central: espera (idle) -> palavra de despertar "Hey BMO" OU botão Enter (PTT) -> escuta (listening) -> transcreve -> pensa (thinking) -> fala (speaking) -> idle.
//  2. Agente com ferramentas: o LLM responde ou com texto normal ou SÓ com JSON {"action": ..., "value": ...}; o código executa a ferramenta e devolve o resultado
//     ao laço (get_time, search_web [DuckDuckGo], capture_image [câmera + modelo de visão Moondream]); sem ferramenta, só conversa (Gemma 3).
//  3. Fala por sentenças: assim que chega uma sentença (termina em . ! ? ou quebra de linha) ela entra na fila de fala (TTS Piper) enquanto o LLM ainda escreve.
//  4. Memória: o prompt de sistema + as últimas 10 mensagens salvas; "forget everything"/"reset memory" apaga.
//  5. Estados e rostos: idle, listening, thinking, speaking, error, capturing, warmup (um PNG por estado).
//  6. Parâmetros: limiar da palavra de despertar 0,5; gravação adaptativa (silêncio 0,006 por 1,5 s, máx. 30 s, blocos de 50 ms, ignora os 5 primeiros);
//     PTT com trava de 0,5 s; ressíntese por vizinho mais próximo; temperatura 0,7, top_k 40, top_p 0,9, 4 threads.
// Diferença deliberada de nome: usamos nomes em português nas funções; os nomes das FERRAMENTAS e dos estados continuam os do original (get_time, search_web...).
// Peculiaridade do original mantida (opção memoriaGravaUsuario=false): a mensagem do usuário NÃO é guardada na memória, só as respostas do robô.

export const CONFIG = Object.freeze({
  fonte: 'github.com/brenpoly/be-more-agent (MIT)',
  limiarPalavra: 0.5,
  bloquePalavra: 1280, taxaPalavra: 16000,
  silencio: Object.freeze({ limiar: 0.006, duracao: 1.5, maxSegundos: 30, bloque: 0.05, ignorarBlocos: 5 }),
  debouncePTT: 0.5,
  memoriaMax: 10,
  ollama: Object.freeze({ keep_alive: '-1', num_thread: 4, temperature: 0.7, top_k: 40, top_p: 0.9 }),
  modeloTexto: 'gemma3:1b', modeloVisao: 'moondream',
  piperTaxa: 22050,
});

export const Estados = Object.freeze({ IDLE: 'idle', LISTENING: 'listening', THINKING: 'thinking', SPEAKING: 'speaking', ERROR: 'error', CAPTURING: 'capturing', WARMUP: 'warmup' });
// rosto do programa para cada estado do agente (o BMO oficial usa os PNG do criador; ver rosto.js _faceImagem)
export const EXPRESSAO_DO_ESTADO = Object.freeze({ idle: 'neutro', listening: 'ouvindo', thinking: 'pensando', speaking: 'falando', error: 'tonto', capturing: 'foto', warmup: 'carregando' });

export const FERRAMENTAS_VALIDAS = Object.freeze(['get_time', 'search_web', 'capture_image']);
export const ALIASES = Object.freeze({ google: 'search_web', browser: 'search_web', news: 'search_web', search_news: 'search_web', look: 'capture_image', see: 'capture_image', check_time: 'get_time' });

export const PROMPT_BASE = `You are a helpful robot assistant running on a Raspberry Pi.
Personality: Cute, helpful, robot.
Style: Short sentences. Enthusiastic.

INSTRUCTIONS:
- If the user asks for a physical action (time, search, photo), output JSON.
- If the user just wants to chat, reply with NORMAL TEXT.

### EXAMPLES ###

User: What time is it?
You: {"action": "get_time", "value": "now"}

User: Hello!
You: Hi! I am ready to help!

User: Search for news about robots.
You: {"action": "search_web", "value": "robots news"}

User: What do you see right now?
You: {"action": "capture_image", "value": "environment"}

### END EXAMPLES ###
`;

// textos de reserva (original em inglês entre aspas no comentário; aqui em português do programa)
export const TEXTOS = Object.freeze({
  acao_invalida: 'Não sei como fazer isso.',                    // "I am not sure how to do that."
  busca_vazia: 'Pesquisei, mas não achei notícias sobre isso.', // "I searched, but I couldn't find any news about that."
  busca_erro: 'Não consigo acessar a internet agora.',          // "I cannot reach the internet right now."
  memoria_apagada: 'Tá. Memória apagada.',                      // "Okay. Memory wiped."
  resumir: 'Summarize this result in one short sentence.',      // prompt de resumo do original (mantido em inglês: é instrução ao LLM)
});

// ------------------------------------------------------------------ funções puras (testadas em testes/bmo_agente_teste.mjs)

// extract_json_from_text: primeiro {...} do texto (guloso, atravessa linhas) lido como JSON; qualquer erro -> null
export function extrairJson(texto) {
  try {
    const m = /\{[\s\S]*\}/.exec(String(texto));
    return m ? JSON.parse(m[0]) : null;
  } catch { return null; }
}

// execute_action_and_get_result (a parte de roteamento): apelidos -> ferramenta; ferramenta desconhecida com valor de várias palavras vira conversa
export function normalizarAcao(dados) {
  const bruta = String(dados?.action ?? '').toLowerCase().trim();
  const valor = dados?.value || dados?.query;
  const acao = Object.hasOwn(ALIASES, bruta) ? ALIASES[bruta] : bruta;
  if (!FERRAMENTAS_VALIDAS.includes(acao)) {
    if (valor && typeof valor === 'string' && valor.split(/\s+/).filter(Boolean).length > 1) return { acao, valor, resultado: `CHAT_FALLBACK::${valor}` };
    return { acao, valor, resultado: 'INVALID_ACTION' };
  }
  return { acao, valor, resultado: null };
}

// o que o original manda para o TTS: tira tudo que não é letra/número/_/espaço/,.!?:-  (Python re "[^\w\s,.!?:-]")
export function limparParaFala(texto) { return String(texto).replace(/[^\p{L}\p{N}_\s,.!?:-]/gu, ''); }

// Divisor de sentenças em fluxo: cada pedaço que traz . ! ? ou \n fecha a sentença acumulada; só entra na fila se tiver letra ou número (re [a-zA-Z0-9])
export class DivisorSentencas {
  constructor() { this.buf = ''; }
  empurrar(pedaco) {
    this.buf += String(pedaco);
    const prontas = [];
    let m;
    while ((m = /[.!?…\n]+/.exec(this.buf))) {
      const fim = m.index + m[0].length;
      const s = this.buf.slice(0, fim).trim();
      this.buf = this.buf.slice(fim);
      if (/[\p{L}\p{N}]/u.test(s)) prontas.push(s);
    }
    return prontas;
  }
  finalizar() {
    const s = this.buf.trim(); this.buf = '';
    return /[\p{L}\p{N}]/u.test(s) ? [s] : [];
  }
}

// record_voice_adaptive: recebe o volume (norma/√n) de cada bloco de 50 ms e diz em que bloco a gravação para
export function detectarSilencio(volumes, cfg = CONFIG.silencio) {
  const blocosSilencio = Math.floor(cfg.duracao / cfg.bloque + 1e-9), maxBlocos = Math.floor(cfg.maxSegundos / cfg.bloque + 1e-9);
  let seguidos = 0, gravados = 0;
  for (const v of volumes) {
    gravados++;
    if (gravados >= maxBlocos) return { parouEm: gravados, motivo: 'tempo_maximo' };
    if (gravados < cfg.ignorarBlocos) continue;           // ignora os primeiros blocos (clique do botão, ruído de abertura)
    if (v < cfg.limiar) { seguidos++; if (seguidos >= blocosSilencio) return { parouEm: gravados, motivo: 'silencio' }; } else seguidos = 0;
  }
  return { parouEm: null, motivo: 'continua' };
}

// reamostragem rápida por vizinho mais próximo usada no laço da palavra de despertar (evita estourar a CPU do Pi)
export function indicesVizinhoMaisProximo(tamanhoEntrada, tamanhoAlvo) {
  if (!Number.isSafeInteger(tamanhoEntrada) || !Number.isSafeInteger(tamanhoAlvo) || tamanhoEntrada <= 0 || tamanhoAlvo <= 0 || tamanhoAlvo > 1000000) return [];
  return Array.from({length: tamanhoAlvo}, (_, i) => Math.min(tamanhoEntrada - 1, Math.floor(i * (tamanhoEntrada / tamanhoAlvo))));
}

// handle_ptt_toggle: ignora toques em menos de 0,5 s; liga só quando está parado (idle)
export class BotaoPTT {
  constructor(debounce = CONFIG.debouncePTT) { this.debounce = debounce; this.ultimo = -1e9; this.gravando = false; }
  alternar(agora, estado) {
    if (agora - this.ultimo < this.debounce) return 'ignorado';
    this.ultimo = agora;
    if (this.gravando) { this.gravando = false; return 'desligou'; }
    if (estado === Estados.IDLE) { this.gravando = true; return 'ligou'; }
    return 'ignorado';
  }
}

// Memória (load/save_chat_history): [sistema] + últimas 10 mensagens; apagar volta só ao prompt de sistema
// A classificação continua sendo feita apenas após receber a resposta inteira.
// Segmentador linguístico preserva decimais; fallback evita cortar no meio de um número.
const segmentador = typeof Intl.Segmenter==='function'?new Intl.Segmenter('pt-BR',{granularity:'sentence'}):null;
export function frasesCompletas(texto){
  const t=String(texto);
  const partes=segmentador?[...segmentador.segment(t)].map(x=>x.segment):t.split(/(?<=[!?…])\s+|(?<=\.)\s+|\n+/);
  return partes.map(s=>s.trim()).filter(s=>/[\p{L}\p{N}]/u.test(s));
}

export class Memoria {
  constructor(prompt = PROMPT_BASE, extras = '') { this.sistema = { role: 'system', content: prompt + '\n\n' + extras }; this.permanente = [this.sistema]; this.sessao = []; }
  todas() { return [...this.permanente, ...this.sessao]; }
  adicionar(role, content) { this.sessao.push({ role, content }); if (this.sessao.length > CONFIG.memoriaMax) this.sessao.splice(0, this.sessao.length - CONFIG.memoriaMax); }
  carregar(historico) { this.sessao = []; for (const m of (Array.isArray(historico)?historico:[]).slice(-CONFIG.memoriaMax)) if (m && ['user','assistant'].includes(m.role) && typeof m.content==='string' && m.content.length<=65536) this.adicionar(m.role,m.content); }
  apagar() { this.sessao = []; this.permanente = [this.sistema]; }
  salvar() { const todas = this.todas(), conv = todas.slice(1).slice(-CONFIG.memoriaMax); return [todas[0], ...conv]; }
}

// ------------------------------------------------------------------ o agente (chat_and_respond)
// cerebro: async function* (mensagens, {modelo, imagens, opcoes}) -> pedaços de texto
// ferramentas: { get_time(), search_web(consulta) -> {titulo, trecho}|null (lança erro = sem internet), capture_image() -> caminho|null }
// falar: async (sentenca)    aoEstado(estado, msg)    aoTexto(pedaco)
export class AgenteBMO {
  constructor({ cerebro, ferramentas = {}, falar = async () => {}, aoEstado = () => {}, aoTexto = () => {}, textos = TEXTOS, memoria = new Memoria(), memoriaGravaUsuario = false, interrompido = () => false }) {
    Object.assign(this, { cerebro, ferramentas, falar, aoEstado, aoTexto, textos, memoria, memoriaGravaUsuario, interrompido });
    this.estado = Estados.WARMUP; this.fila = []; this.eventos = [];
  }
  _estado(e, msg = '') { this.estado = e; this.eventos.push(['estado', e, msg]); this.aoEstado(e, msg); }
  _fala(s) { this.fila.push(s); this.eventos.push(['fala', s]); }
  async _esvaziarFila() { while (this.fila.length) { if (this.interrompido()) { this.fila.length = 0; break; } await this.falar(this.fila.shift()); } }
  async _dizer(texto, imagem) { this._estado(Estados.SPEAKING, 'Speaking...'); this.aoTexto(texto); this._fala(texto); }

  async aquecer() { this._estado(Estados.WARMUP, 'Warming up brains...'); }

  // Uma sessão por agente, classificação após receber o texto completo.
  // Não tenta abortar ferramentas externas já iniciadas; bloqueia etapas posteriores.
  async conversar(texto, imagem = null) {
    if (this._emSessao) return { tipo: 'ocupado' };
    this._emSessao = true;
    this.fila.length = 0;
    const CANCELADO = Symbol('cancelado');
    const checar = () => { if (this.interrompido()) throw CANCELADO; };
    const coletar = async (mensagens, op) => {
      checar();
      let resposta = '';
      for await (const pedaco of this.cerebro(mensagens, op)) {
        checar();
        resposta += String(pedaco);
        if (resposta.length > 65536) throw Error('Resposta excessiva');
      }
      checar();
      return resposta;
    };
    const dizer = async (t, dividir = false) => {
      checar();
      if (dividir) {
        this._estado(Estados.SPEAKING, 'Speaking...');
        this.aoTexto(t);
        for (const frase of frasesCompletas(t)) this._fala(frase);
      } else await this._dizer(t);
      await this._esvaziarFila();
      checar();
    };
    const processar = async foto => {
      const modelo = foto ? CONFIG.modeloVisao : CONFIG.modeloTexto;
      this._estado(Estados.THINKING, 'Thinking...');
      const mensagens = foto ? [{role:'user',content:texto,images:[foto]}] : [...this.memoria.todas(),{role:'user',content:texto}];
      const completo = await coletar(mensagens,{modelo,imagens:foto?[foto]:[],opcoes:CONFIG.ollama});
      const candidato = completo.trim();
      // O contrato exige objeto JSON isolado. Não executa JSON citado em prosa.
      if (!candidato.startsWith('{')) {
        await dizer(completo,true);
        return {tipo:'conversa',texto:completo,memoria:completo};
      }
      let dados;
      try { dados=JSON.parse(candidato); } catch {}
      if (!dados || typeof dados.action !== 'string') {
        await dizer(this.textos.acao_invalida);
        return {tipo:'acao',texto:completo};
      }
      const r=normalizarAcao(dados);
      if (foto && r.acao==='capture_image') {
        await dizer(this.textos.acao_invalida);
        return {tipo:'acao',texto:completo};
      }
      checar();
      const resultado=r.resultado ?? await this._executar(r.acao,r.valor);
      checar();
      if (resultado.startsWith('CHAT_FALLBACK::')) {
        const t=resultado.slice('CHAT_FALLBACK::'.length);
        await dizer(t);
        return {tipo:'conversa_por_acao',texto:t,memoria:t};
      }
      if (resultado==='IMAGE_CAPTURE_TRIGGERED') {
        this._estado(Estados.CAPTURING,'Watching...');
        checar();
        const caminho=await this.ferramentas.capture_image?.();
        checar();
        if (caminho) return processar(caminho);
      } else if (resultado==='INVALID_ACTION') await dizer(this.textos.acao_invalida);
      else if (resultado==='SEARCH_EMPTY') await dizer(this.textos.busca_vazia);
      else if (resultado==='SEARCH_ERROR') await dizer(this.textos.busca_erro);
      else if (resultado) {
        this._estado(Estados.THINKING,'Reading...');
        const resumo=await coletar([{role:'system',content:this.textos.resumir},{role:'user',content:'RESULT: '+resultado+'\nUser Question: '+texto}],{modelo,imagens:[],opcoes:CONFIG.ollama});
        await dizer(resumo);
        return {tipo:'acao',texto:completo,memoria:resumo};
      }
      return {tipo:'acao',texto:completo};
    };
    try {
      checar();
      if (/forget everything|reset memory/i.test(texto)) {
        this.memoria.apagar();
        this._fala(this.textos.memoria_apagada);
        await this._esvaziarFila();
        checar();
        this._estado(Estados.IDLE,'Memory Wiped');
        return {tipo:'memoria_apagada'};
      }
      const r=await processar(imagem);
      checar();
      if (this.memoriaGravaUsuario && !imagem) this.memoria.adicionar('user',texto);
      if (typeof r.memoria==='string') this.memoria.adicionar('assistant',r.memoria);
      this._estado(Estados.IDLE,'Ready');
      return {tipo:r.tipo,texto:r.texto};
    } catch (e) {
      if (e===CANCELADO || this.interrompido()) {
        this._estado(Estados.IDLE,'Cancelled');
        return {tipo:'cancelado'};
      }
      this._estado(Estados.ERROR,'Brain Freeze!');
      return {tipo:'erro',erro:String(e?.message||e)};
    } finally {
      this.fila.length=0;
      this._emSessao=false;
    }
  }

  // execute_action_and_get_result: devolve o texto de resultado (ou um dos códigos IMAGE_CAPTURE_TRIGGERED / SEARCH_EMPTY / SEARCH_ERROR)
  async _executar(acao, valor) {
    if (acao === 'get_time') { const d = this.ferramentas.get_time ? await this.ferramentas.get_time() : new Date().toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' }); return `The current time is ${d}.`; }
    if (acao === 'search_web') {
      try {
        const r = await this.ferramentas.search_web?.(valor);
        if (!r) return 'SEARCH_EMPTY';
        return `SEARCH RESULTS for '${valor}':\nTitle: ${r.titulo || 'No Title'}\nSnippet: ${String(r.trecho || 'No Body').slice(0, 300)}`;
      } catch { return 'SEARCH_ERROR'; }
    }
    if (acao === 'capture_image') return 'IMAGE_CAPTURE_TRIGGERED';
    return 'INVALID_ACTION';
  }
}
