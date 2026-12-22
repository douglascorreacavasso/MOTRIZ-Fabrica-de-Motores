// Roda um motor JavaScript em processo separado. Uso: node --permission --allow-fs-read=<pasta> executor.mjs <pasta_do_motor>  (JSON no stdin)
// Mesma conversa do executor.py: {"lote":[{"entrada","parametros"}]} -> {"resultados":[{"ok","saida","erro","ms"}],"memoria_kb"}
// A guarda do Node (--permission) impede gravar arquivo e abrir processo; a rede é desligada aqui, antes de carregar o motor.
import { registerHooks, syncBuiltinESMExports, createRequire, builtinModules } from 'node:module';
import { pathToFileURL } from 'node:url';
import { join } from 'node:path';
const REDE = new Set(['net', 'http', 'https', 'http2', 'tls', 'dgram', 'dns', 'dns/promises', 'inspector', 'inspector/promises', 'worker_threads', 'child_process', 'cluster']);
const nega = m => { throw new Error('bloqueado pelo MOTRIZ: ' + m); };
const sai = o => process.stdout.write('\n' + JSON.stringify(o) + '\n');
const barrar = n => { const b = String(n).replace(/^node:/, ''); if (REDE.has(b)) nega('módulo ' + b); };
if (!process.permission) { sai({ erro_carga: 'a guarda do Node não está ligada (--permission)' }); process.exit(0); }
let texto = ''; process.stdin.setEncoding('utf8'); for await (const p of process.stdin) texto += p;
const { lote = [] } = JSON.parse(texto || '{}');
for (const g of ['fetch', 'WebSocket', 'EventSource', 'XMLHttpRequest']) globalThis[g] = () => nega(g);
if (!registerHooks) { sai({ erro_carga: 'este Node não deixa barrar a rede; use a versão 22.15 ou mais nova' }); process.exit(0); }
registerHooks({ resolve(n, c, prox) { barrar(n); return prox(n, c); } });
const pega = process.getBuiltinModule; process.getBuiltinModule = n => { barrar(n); return pega(n); };
process.binding = () => nega('process.binding');
for (const k of ['log', 'info', 'warn', 'error', 'debug']) console[k] = () => {};
let mod;
try { mod = await import(pathToFileURL(join(process.argv[2], 'motor.mjs')).href); if (typeof mod.executar !== 'function') throw new Error('motor.mjs precisa exportar a função executar'); }
catch (x) { sai({ erro_carga: `${x.name}: ${x.message}` }); process.exit(0); }
const resultados = []; let pico = 0;
for (const i of lote) {
  const t = performance.now();
  try { const saida = await mod.executar(i.entrada ?? {}, i.parametros ?? {}); resultados.push({ ok: true, saida, ms: performance.now() - t }); }
  catch (x) { resultados.push({ ok: false, erro: `${x.name}: ${x.message}`, ms: performance.now() - t }); }
  pico = Math.max(pico, process.memoryUsage().heapUsed);
}
sai({ resultados, memoria_kb: Math.round(pico / 1024) });
