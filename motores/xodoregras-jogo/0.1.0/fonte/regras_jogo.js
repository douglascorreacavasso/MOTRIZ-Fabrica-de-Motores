// regras_jogo.js — regras novas do XODÓ pedidas pelo doug em 07/12/2026. Lógica pura (Node e navegador), sem tela.
// Slots da bolsa, carrinho, portal sorteado (dado de 100 lados) com preço, morte-reinício, desfazer aprendizado,
// reset total com dupla confirmação, roupas que rasgam ao crescer, trava de corpos por nível e desgaste das peças.
// Todos os números são PROPOSTAS de equilíbrio (o doug ajusta). Nada aqui chama professor externo.
import { aplicarTrecho, estadoDaVida, eficiencia, custoConserto, intensidade } from './desgaste.js';

const num = (v, d = 0) => (Number.isFinite(+v) ? +v : d);
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
export const SALDO_INICIAL = 150;                    // doug: "saldo inicial pode ser de 150"

// ------------------------------------------------------------ slots da bolsa e carrinho
// Começa com 2, cresce com a evolução até 6 e chega a 12 na evolução mais humanoide. O resto ele leva na mão.
export const SLOTS_POR_ESTAGIO = { ovo: 1, bebe: 2, crianca: 2, jovem: 4, adulto: 6, mestre: 9, lenda: 12 };
export const EMPILHA = 20;                           // unidades do mesmo item por slot
export const slotsDe = (estagio) => SLOTS_POR_ESTAGIO[estagio] ?? 0;
export function slotsUsados(inv) { let s = 0; for (const n of Object.values(inv || {})) { const q = Math.max(0, Math.floor(num(n))); if (q) s += Math.ceil(q / EMPILHA); } return s; }
export function cabeNaBolsa(inv, estagio, id, qtd = 1) {
  const copia = { ...(inv || {}) }; copia[id] = Math.max(0, Math.floor(num(copia[id]))) + Math.max(0, Math.floor(num(qtd)));
  return slotsUsados(copia) <= slotsDe(estagio);
}
// guarda o que couber; o que não couber volta em `sobrou` (ele carrega na mão ou joga no carrinho)
export function guardarNaBolsa(inv, estagio, id, qtd = 1) {
  const r = { ...(inv || {}) }; let guardou = 0;
  for (let i = 0; i < Math.max(0, Math.floor(num(qtd))); i++) { if (!cabeNaBolsa(r, estagio, id, 1)) break; r[id] = (r[id] || 0) + 1; guardou++; }
  return { inv: r, guardou, sobrou: Math.max(0, Math.floor(num(qtd))) - guardou };
}
// O carrinho NÃO é a bolsa: é um objeto do mundo, fica onde foi deixado e segue as regras daquele mundo.
export const CARRINHO = { custoMoedas: 40, nivelMin: 6, slots: 24 };
export function novoCarrinho(onde = 'casa') { return { construido: false, onde, itens: {} }; }
export function construirCarrinho(X) {
  X.carrinho = X.carrinho || novoCarrinho();
  if (X.carrinho.construido) return { ok: false, texto: 'Ele já tem um carrinho.' };
  if ((X.economia?.moedas || 0) < CARRINHO.custoMoedas) return { ok: false, texto: `Faltam ${CARRINHO.custoMoedas - (X.economia?.moedas || 0)} moedas para o carrinho.` };
  X.economia.moedas -= CARRINHO.custoMoedas; X.carrinho.construido = true; X.carrinho.onde = 'casa'; return { ok: true, texto: 'Carrinho montado! Ele fica no mundo, não na bolsa.' };
}
export function carrinhoAlcancavel(X, ondeEstou) { return !!(X.carrinho?.construido && X.carrinho.onde === ondeEstou); }
export function jogarNoCarrinho(X, ondeEstou, id, qtd = 1) {
  if (!carrinhoAlcancavel(X, ondeEstou)) return { ok: false, texto: 'O carrinho está em outro lugar.' };
  const inv = X.inventarioComida || {}, q = Math.min(Math.max(0, Math.floor(num(qtd))), inv[id] || 0); if (!q) return { ok: false, texto: 'Não tenho isso na bolsa.' };
  const novo = { ...X.carrinho.itens }; novo[id] = (novo[id] || 0) + q; if (slotsUsados(novo) > CARRINHO.slots) return { ok: false, texto: 'O carrinho está cheio.' };
  inv[id] -= q; if (!inv[id]) delete inv[id]; X.carrinho.itens = novo; return { ok: true, qtd: q };
}
export function pegarDoCarrinho(X, ondeEstou, id, qtd = 1) {
  if (!carrinhoAlcancavel(X, ondeEstou)) return { ok: false, texto: 'O carrinho está em outro lugar.' };
  const q = Math.min(Math.max(0, Math.floor(num(qtd))), X.carrinho.itens[id] || 0); if (!q) return { ok: false, texto: 'Não tem isso no carrinho.' };
  const r = guardarNaBolsa(X.inventarioComida || {}, X.estagio, id, q); if (!r.guardou) return { ok: false, texto: 'A bolsa está cheia.' };
  X.inventarioComida = r.inv; X.carrinho.itens[id] -= r.guardou; if (!X.carrinho.itens[id]) delete X.carrinho.itens[id]; return { ok: true, qtd: r.guardou };
}
// ao sair de um mundo o carrinho fica nele (regra do mundo); ao voltar ao mesmo mundo ele reencontra
export function deixarCarrinhoNoMundo(X, mundoId) { if (X.carrinho?.construido) X.carrinho.onde = mundoId; }

// ------------------------------------------------------------ portal: dado de 100 lados, nome e preço
// Todo mundo sorteado é pago, tem valor e é aleatório. Ida paga; volta grátis. O mundo-base é sempre grátis.
// Preço = 45% do ganho bruto esperado do mundo (a faixa de baús/criaturas/desafios dos livros), sem desconto por ele ser pobre.
export const GANHO_ESPERADO = { 1: 30, 2: 60, 3: 110, 4: 180, 5: 280, 6: 420 };   // moedas por visita completa, por dificuldade
export const FRACAO_PRECO = 0.45;
export function precoMundo(dificuldade, pecas = 0) {
  const d = clamp(Math.round(num(dificuldade, 1)), 1, 6), p = clamp(num(pecas), 0, 5000);
  const tam = 0.9 + 0.4 * Math.min(1, p / 600);                     // mundo maior = mais coisa escondida = mais caro (±)
  return Math.max(5, Math.round(GANHO_ESPERADO[d] * FRACAO_PRECO * tam));
}
export const FATIAS_D100 = [5, 15, 25, 25, 18, 12];                 // quantos números do dado caem em cada dificuldade 1..6 (soma 100)
export function dificuldadeDoNumero(n, semente = 1) {
  const x = clamp(Math.floor(num(n, 1)), 1, 100); const pos = (((x - 1) * 37 + (Math.floor(num(semente)) % 100)) % 100 + 100) % 100;  // 37 é coprimo com 100: embaralha sem repetir
  let acc = 0; for (let d = 0; d < 6; d++) { acc += FATIAS_D100[d]; if (pos < acc) return d + 1; } return 6;
}
export function rolarD100(aleatorio = Math.random) { return 1 + Math.floor(aleatorio() * 100); }
// mundos = lista [{id,nome,dificuldade,pecas}] (Studio ou os 25 da porta). Mundo-base nunca sai no sorteio.
export function mundoDoNumero(n, mundos, semente = 1) {
  const lista = (mundos || []).filter(m => m && m.id); if (!lista.length) return null;
  let d = dificuldadeDoNumero(n, semente), cand = lista.filter(m => clamp(Math.round(num(m.dificuldade, 1)), 1, 6) === d);
  for (let k = 1; !cand.length && k < 6; k++) cand = lista.filter(m => Math.abs(num(m.dificuldade, 1) - d) <= k);
  const idx = (Math.floor(num(n, 1)) * 7919 + Math.floor(num(semente))) % cand.length, m = cand[(idx + cand.length) % cand.length];
  return { numero: clamp(Math.floor(num(n, 1)), 1, 100), mundo: m, dificuldade: clamp(Math.round(num(m.dificuldade, d)), 1, 6), preco: precoMundo(m.dificuldade ?? d, m.pecas) };
}
export const PORTAL_ESPERA_MIN = 3;                                   // girar de novo exige esperar (não vira máquina de caça-níquel)
export function podeGirar(X, agora = Date.now()) { const t = num(X.portal?.ultimoGiro, 0); return agora - t >= PORTAL_ESPERA_MIN * 60000 ? { ok: true } : { ok: false, faltaMin: Math.ceil((PORTAL_ESPERA_MIN * 60000 - (agora - t)) / 60000) }; }
export function registrarGiro(X, resultado, agora = Date.now()) { X.portal = X.portal || {}; X.portal.ultimoGiro = agora; X.portal.ultimo = resultado ? { numero: resultado.numero, id: resultado.mundo.id, preco: resultado.preco } : null; }
export function pagarEntrada(X, resultado) {
  X.economia = X.economia || { moedas: 0, trabalhos: 0, qualidade: 0 };
  if (!resultado) return { ok: false, texto: 'Nenhum mundo sorteado.' };
  const preco = Math.floor(num(resultado.preco, NaN)); if (!Number.isFinite(preco) || preco < 1 || preco > 100000) return { ok: false, texto: 'Preço inválido.' };
  resultado = { ...resultado, preco };
  if (X.economia.moedas < resultado.preco) return { ok: false, texto: `Faltam ${resultado.preco - X.economia.moedas} moedas.` };
  X.economia.moedas -= resultado.preco; X.portal = X.portal || {}; X.portal.pagos = (X.portal.pagos || 0) + 1; return { ok: true, texto: `Pagou ${resultado.preco} moedas pela ida.` };
}
// o mundo se adapta ao nível: nível alto libera o mundo inteiro; nível baixo ele só vê a parte fácil e pode voltar de graça
export const nivelRecomendado = (dif) => ({ 1: 0, 2: 4, 3: 9, 4: 16, 5: 31, 6: 47 })[clamp(Math.round(num(dif, 1)), 1, 6)];

// ------------------------------------------------------------ morte = reinício no quarto (o grafo continua)
export const DESCANSO_PADRAO_MIN = 15, DESCANSO_MAX_MIN = 45;
export function morrerEReiniciar(X, motivo = 'dano físico', agora = Date.now(), { minutos } = {}) {
  const itens = X.sessaoMundo?.itens || {}, perdidos = {};
  for (const [id, n] of Object.entries(itens)) { const tem = (X.inventarioComida || {})[id] || 0, tira = Math.min(tem, Math.floor(num(n))); if (tira > 0) { X.inventarioComida[id] -= tira; if (!X.inventarioComida[id]) delete X.inventarioComida[id]; perdidos[id] = tira; } }
  X.sessaoMundo = { itens: {} };
  const dur = clamp(num(minutos, DESCANSO_PADRAO_MIN), 5, DESCANSO_MAX_MIN);
  X.descanso = { ate: agora + dur * 60000, minutos: dur, motivo: String(motivo).slice(0, 100) };
  X.competencias = X.competencias || {}; X.competencias.integridade = 35;
  X.n = X.n || {}; X.n.energia = Math.min(num(X.n.energia, 50), 30); X.n.alegria = Math.min(num(X.n.alegria, 50), 35);
  X.mortes = (X.mortes || 0) + 1;
  if (X.carrinho?.construido && X.carrinho.onde !== 'casa') X.carrinho.onde = 'casa';
  return { perdidos, minutos: dur };
}
export function descansando(X, agora = Date.now()) { return !!(X.descanso && agora < num(X.descanso.ate)); }
export function minutosDeDescanso(X, agora = Date.now()) { return X.descanso ? Math.max(0, Math.ceil((num(X.descanso.ate) - agora) / 60000)) : 0; }
export function encerrarDescanso(X, agora = Date.now()) { if (X.descanso && agora >= num(X.descanso.ate)) { X.descanso = null; X.competencias.integridade = Math.max(num(X.competencias?.integridade), 70); return true; } return false; }
export function itemColetadoNoMundo(X, id, n = 1) { X.sessaoMundo = X.sessaoMundo || { itens: {} }; X.sessaoMundo.itens[id] = (X.sessaoMundo.itens[id] || 0) + n; }
export const duracaoDescanso = (alturaQueda = 0, porAtaque = false) => clamp(DESCANSO_PADRAO_MIN + Math.floor(num(alturaQueda) / 20) * 3 + (porAtaque ? 10 : 0), 5, DESCANSO_MAX_MIN);

// ------------------------------------------------------------ desfazer o último aprendizado e reset total
// Anel de pontos de restauração do cérebro (máx. 5). O snapshot é opaco: quem chama entrega o que cerebro/atencao/emocao exportam.
export const CHECKPOINTS_MAX = 5, CHECKPOINT_INTERVALO_MIN = 10;
export function tirarCheckpoint(anel, snapshot, agora = Date.now(), rotulo = '') {
  const a = Array.isArray(anel) ? anel.slice() : [];
  if (a.length && agora - num(a[a.length - 1].t) < CHECKPOINT_INTERVALO_MIN * 60000) return a;
  a.push({ t: agora, rotulo: String(rotulo).slice(0, 60), snap: snapshot }); while (a.length > CHECKPOINTS_MAX) a.shift(); return a;
}
export function desfazerUltimo(anel) {            // devolve o ponto mais recente e o anel sem ele (cada toque volta mais um passo)
  const a = Array.isArray(anel) ? anel.slice() : []; if (!a.length) return { ok: false, texto: 'Não há aprendizado salvo para desfazer.', anel: a };
  const p = a.pop(); return { ok: true, ponto: p, anel: a, texto: 'Voltou ao ponto anterior do aprendizado.' };
}
export const PERGUNTA_RESET = 'Tem certeza? Isso vai apagar até o conhecimento dele geral. Ele ficará totalmente apagado.';
// Reset total só acontece depois de duas confirmações seguidas (a 2ª precisa da palavra APAGAR).
export function resetTotal(X, fabrica, { confirmou1 = false, palavra = '' } = {}, agora = Date.now()) {
  if (!confirmou1) return { ok: false, texto: PERGUNTA_RESET };
  if (String(palavra).trim().toUpperCase() !== 'APAGAR') return { ok: false, texto: 'Para confirmar, escreva APAGAR.' };
  const novo = fabrica(String(X?.nome || 'Xodó').slice(0, 24), agora); novo.geracao = Math.max(1, num(X?.geracao, 1)) + 1; novo.economia.moedas = SALDO_INICIAL; return { ok: true, X: novo, apagarCerebro: true };
}

// ------------------------------------------------------------ roupas rasgam quando o corpo cresce
export const SLOTS_QUE_RASGAM = ['pescoco', 'costas', 'peito'];     // chapéu (cabeça) e rosto não dependem do tamanho do corpo
export const ORDEM_ESTAGIOS = ['ovo', 'bebe', 'crianca', 'jovem', 'adulto', 'mestre', 'lenda'];
export function rasgarAoCrescer(X, estagioAntes, estagioDepois) {
  const a = ORDEM_ESTAGIOS.indexOf(estagioAntes), d = ORDEM_ESTAGIOS.indexOf(estagioDepois); if (!(d > a)) return [];
  const perdidas = []; X.vestido = X.vestido || {};
  for (const s of SLOTS_QUE_RASGAM) { const id = X.vestido[s]; if (id) { perdidas.push(id); delete X.vestido[s]; if (Array.isArray(X.guardaRoupa)) X.guardaRoupa = X.guardaRoupa.filter(r => r !== id); } }
  return perdidas;
}

// ------------------------------------------------------------ trava de corpos por nível
export const NIVEL_FASE = [0, 0, 4, 9, 16, 31, 47, 63, 79, 95];
export const nivelMinimoDoCorpo = (fase) => NIVEL_FASE[clamp(Math.floor(num(fase)), 0, 9)];
export const corpoLiberado = (corpo, nivel) => num(nivel) >= nivelMinimoDoCorpo(corpo?.fase);

// ------------------------------------------------------------ desgaste das peças do corpo
const PECAS_POR_LOCO = { rodas: ['roda', 'motor'], esteira: ['esteira', 'motor'], pernas: ['perna', 'motor'], voo: ['motor'], flutuar: ['motor'], salto: ['perna'], rolar: ['motor'], trilho: ['roda', 'motor'], fixo: [], nenhuma: [], 'balanço': ['braco', 'motor'], serpentear: ['motor'], 'água': ['motor'] };
export function pecasDoCorpo(loco, temBraco = false) { const l = PECAS_POR_LOCO[String(loco || '').toLowerCase()] || ['perna']; return temBraco ? [...l, 'braco'] : l; }
export function garantirPecas(X, loco, temBraco = false) {
  X.desgaste = X.desgaste || { pecas: {} }; X.desgaste.pecas = X.desgaste.pecas || {};
  for (const p of pecasDoCorpo(loco, temBraco)) if (!(p in X.desgaste.pecas)) X.desgaste.pecas[p] = 100;
  return X.desgaste.pecas;
}
export function desgastarTrecho(X, { terreno = 'liso', minutos = 0, v = 1, carga = 0, incl = 0, choque = 0, bateria = 100, manut = 0, nivel = 0 } = {}) {
  const pecas = X.desgaste?.pecas || {}; for (const p of Object.keys(pecas)) pecas[p] = aplicarTrecho(pecas[p], p, terreno, minutos, { v, carga, incl, choque, bateria, manut, nivel }); return pecas;
}
// quanto a locomoção rende: a pior peça manda; peça quebrada = não anda (0)
export function eficienciaDaLocomocao(X, loco) {
  const pecas = X.desgaste?.pecas || {}, mov = pecasDoCorpo(loco).filter(p => p in pecas); if (!mov.length) return 1; return Math.min(...mov.map(p => eficiencia(pecas[p])));
}
export function consertarPeca(X, tipo, precoPeca = 60) {
  precoPeca = clamp(num(precoPeca, 60), 0, 100000);
  const v = X.desgaste?.pecas?.[tipo]; if (v === undefined) return { ok: false, texto: 'Essa peça não existe neste corpo.' };
  const c = custoConserto(precoPeca, v); if (!c) return { ok: false, texto: 'Essa peça está inteira.' };
  if ((X.economia?.moedas || 0) < c) return { ok: false, texto: `Faltam ${c - (X.economia?.moedas || 0)} moedas (conserto custa ${c}).` };
  X.economia.moedas -= c; X.desgaste.pecas[tipo] = 100; return { ok: true, custo: c, texto: `Peça consertada por ${c} moedas.` };
}
export const resumoDesgaste = (X) => Object.entries(X.desgaste?.pecas || {}).map(([p, v]) => ({ peca: p, vida: Math.round(v), estado: estadoDaVida(v) }));
export { intensidade, estadoDaVida };

// ------------------------------------------------------------ carregador e comida
// Base de carregamento: fixa e grátis, mas rende pouco. Comida só dá energia quando ele ENCOSTA nela.
export const CARREGADOR_ENERGIA_POR_USO = 8;                         // antes 30
export function comerSeEncostou(X, id, energia, encostou) { if (!encostou) return { ok: false, texto: 'Ele só come se encostar na comida.' }; X.n.energia = clamp(num(X.n.energia) + num(energia), 0, 100); return { ok: true }; }

// ---------------------------------------------------------------- 07/12 (2ª leva, conferência com o Livro Mestre)
// 18.2: a primeira viagem pela porta é grátis (depois cada ida é paga; a volta é sempre grátis).
export function primeiraViagemGratis(X) { return !(X && X.portal && (X.portal.usouPrimeira || (X.portal.pagos || 0) > 0)); }
export function usarPrimeiraViagem(X) { if (!primeiraViagemGratis(X)) return false; X.portal = X.portal || {}; X.portal.usouPrimeira = true; return true; }
// 18.3: o mundo é lembrado entre visitas (quantas vezes foi, quando, o que trouxe de lá).
export function lembrarMundo(X, id, nome, agora = Date.now()) {
  if (!X || !id) return null; X.mundosLembrados = X.mundosLembrados && typeof X.mundosLembrados === 'object' ? X.mundosLembrados : {};
  const k = String(id).slice(0, 40), m = X.mundosLembrados[k] || { nome: String(nome || k).slice(0, 60), visitas: 0, primeira: agora, ultima: 0, trouxe: 0 };
  m.visitas++; m.ultima = agora; X.mundosLembrados[k] = m;
  const ks = Object.keys(X.mundosLembrados); if (ks.length > 200) { ks.sort((a, b) => X.mundosLembrados[a].ultima - X.mundosLembrados[b].ultima); delete X.mundosLembrados[ks[0]]; }
  return m;
}
// 5.2: um toque chama a atenção; dois toques = "vá até ali". Ele pode aceitar, hesitar, recusar ou não entender.
// A decisão vem do estado dele (estágio, sono, descanso, energia, vínculo) e do quanto já aprendeu o gesto — não é obediência automática.
export function decidirApontar(X, r = Math.random()) {
  if (!X) return { acao: 'ignora', motivo: 'sem xodó' };
  if (X.estagio === 'ovo') return { acao: 'nao_consegue', motivo: 'ainda é ovo: percebe, mas não anda' };
  if (X.dormindo || X.hibernando) return { acao: 'ignora', motivo: 'está dormindo' };
  if (descansando(X)) return { acao: 'recusa', motivo: 'está zonzo, descansando' };
  const n = X.n || {}, energia = num(n.energia, 50), alegria = num(n.alegria, 50);
  if (energia < 12) return { acao: 'recusa', motivo: 'sem energia' };
  const ap = X.apontar && typeof X.apontar === 'object' ? X.apontar : {}, aprendido = Math.min(1, (num(ap.foi, 0)) / 12);
  if (aprendido < 0.25 && r < 0.35 * (1 - aprendido * 4)) return { acao: 'nao_entende', motivo: 'ainda não entende bem o gesto' };
  const vontade = Math.max(0.15, Math.min(0.9, 0.45 + aprendido * 0.35 + (alegria - 50) / 250 + (energia - 50) / 300));
  if (r > vontade + 0.07 + (1 - aprendido) * 0.15) return { acao: 'recusa', motivo: 'não quis agora' };
  if (r > vontade) return { acao: 'hesita', motivo: 'pensou um pouco antes de ir' };
  return { acao: 'vai', motivo: 'entendeu e foi' };
}
export function registrarApontar(X, acao) {
  if (!X) return; const ap = X.apontar && typeof X.apontar === 'object' ? X.apontar : { pedidos: 0, foi: 0, recusou: 0 };
  ap.pedidos = (ap.pedidos || 0) + 1; if (acao === 'vai' || acao === 'hesita') ap.foi = (ap.foi || 0) + 1; else if (acao === 'recusa') ap.recusou = (ap.recusou || 0) + 1; X.apontar = ap;
}
// 14.3: pagamento do trabalho = arredondar(N × Q × V × U × (0,5 + E/2)), tudo de 0 a 1 menos N (resultados válidos).
// Repetir um resultado já pago não paga de novo; trabalho gasta energia; sem energia não trabalha.
export const TRABALHO_ENERGIA = 4;
export function pagamentoTrabalho({ N = 0, Q = 0, V = 1, U = 1, E = 1 } = {}) {
  const c = (v) => Math.max(0, Math.min(1, num(v, 0)));
  return Math.max(0, Math.round(Math.max(0, Math.min(1000, Math.floor(num(N, 0)))) * c(Q) * c(V) * c(U) * (0.5 + c(E) / 2)));
}
export function concluirTrabalho(X, { chave, N, total }) {
  if (!X) return { ok: false, texto: 'sem xodó' }; X.economia = X.economia || { moedas: 0, trabalhos: 0, qualidade: 0 }; X.n = X.n || {};
  if (num(X.n.energia, 0) < 15) return { ok: false, texto: 'Ele está cansado demais para trabalhar.' };
  const t = Math.max(1, Math.floor(num(total, 1))), n = Math.max(0, Math.min(t, Math.floor(num(N, 0))));
  const pagos = Array.isArray(X.economia.pagos) ? X.economia.pagos : []; const k = String(chave || '').slice(0, 60), repetido = !!k && pagos.includes(k);
  const ganho = repetido ? 0 : pagamentoTrabalho({ N: n, Q: n / t, V: 1, U: 1, E: num(X.n.energia, 0) / 100 });
  X.n.energia = Math.max(0, num(X.n.energia, 0) - TRABALHO_ENERGIA); X.economia.moedas += ganho; X.economia.trabalhos = (X.economia.trabalhos || 0) + 1;
  X.economia.qualidade = Math.round(((X.economia.qualidade || 0) * (X.economia.trabalhos - 1) + (n / t) * 100) / X.economia.trabalhos);
  if (k && !repetido && ganho > 0) { pagos.push(k); X.economia.pagos = pagos.slice(-300); }
  return { ok: true, ganho, repetido, acertos: n, total: t };
}
