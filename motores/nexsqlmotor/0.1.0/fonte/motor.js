// SQL · Motor de treino (Claude, 02/12/2026). Roda SELECT de verdade sobre tabelas pequenas em memória,
// para o modo Aula conferir a resposta do aluno pelo RESULTADO (não pelo texto). Aceita os dois jeitos:
// TOP e LIMIT, ISNULL e IFNULL, GETDATE e NOW, [colchetes] e `crase`.
// Cobre: SELECT, DISTINCT, TOP/LIMIT/OFFSET, FROM, JOIN (INNER/LEFT/RIGHT/CROSS), WHERE, GROUP BY, HAVING, ORDER BY,
// CASE, funções comuns, agregações, subconsulta (IN, EXISTS, escalar, no FROM), WITH (CTE), UNION e funções de janela.
'use strict';
(function (G) {
  const L = G.SQLLex;
  const HOJE = '2026-12-02';
  class ErroSQL extends Error { }
  const erro = (m) => { throw new ErroSQL(m); };

  // ---------------- parser ----------------
  function Parser(sig) { this.s = sig.filter(t => t.v !== ';'); this.i = 0; }
  const P = Parser.prototype;
  P.ver = function (o = 0) { return this.s[this.i + o]; };
  P.up = function (o = 0) { const t = this.s[this.i + o]; return t ? t.up : ''; };
  P.anda = function () { return this.s[this.i++]; };
  P.aceita = function (u) { if (this.up() === u || (this.ver() && this.ver().v === u)) { return this.anda(); } return null; };
  P.espera = function (u, oque) { const t = this.aceita(u); if (!t) erro(`Esperava ${oque || u}${this.ver() ? ` perto de "${this.ver().v}" (linha ${this.ver().linha})` : ' no fim'}.`); return t; };
  P.fim = function () { return this.i >= this.s.length; };

  P.comando = function () {
    const q = this.uniao();
    if (!this.fim()) erro(`Sobrou "${this.ver().v}" na linha ${this.ver().linha} depois do fim da consulta.`);
    return q;
  };
  P.uniao = function () {
    let ctes = [];
    if (this.aceita('WITH')) {
      do {
        const nome = L.nomeDe(this.anda()); this.espera('AS'); this.espera('(');
        const q = this.uniao(); this.espera(')', '")" fechando o WITH');
        ctes.push({ nome, q });
      } while (this.aceita(','));
    }
    let q = this.select();
    while (/^(UNION|EXCEPT|INTERSECT)$/.test(this.up())) {
      const op = this.anda().up; const all = !!this.aceita('ALL');
      if (all && op !== 'UNION') erro(op + ' ALL não é suportado no treino.');
      const d = this.select();
      q = { tipo: 'uniao', op, all, a: q, b: d };
    }
    // ORDER BY / LIMIT depois de UNION valem para o todo
    if (q.tipo === 'uniao') { this.ordemLimite(q); }
    q.ctes = ctes;
    return q;
  };
  P.ordemLimite = function (q) {
    if (this.up() === 'ORDER') { this.anda(); this.espera('BY'); q.ordem = this.listaOrdem(); }
    if (this.aceita('LIMIT')) { const a = +this.anda().v; if (this.aceita(',')) { q.offset = a; q.limite = +this.anda().v; } else q.limite = a; if (this.aceita('OFFSET')) q.offset = +this.anda().v; }
    if (this.aceita('OFFSET')) { q.offset = +this.anda().v; this.aceita('ROWS') || this.aceita('ROW'); if (this.aceita('FETCH')) { this.anda(); q.limite = +this.anda().v; this.anda(); this.aceita('ONLY'); } }
  };
  P.select = function () {
    if (this.ver() && this.ver().v === '(') { this.anda(); const q = this.uniao(); this.espera(')'); return q; }
    this.espera('SELECT', 'SELECT');
    const q = { tipo: 'select', itens: [], fontes: [] };
    if (this.aceita('DISTINCT')) q.distinct = true; else this.aceita('ALL');
    if (this.aceita('TOP')) { const par = this.aceita('('); q.limite = +this.anda().v; if (par) this.espera(')'); if (this.aceita('PERCENT')) erro('TOP … PERCENT não é aceito no treino.'); }
    do {
      if (this.ver() && this.ver().v === '*') { this.anda(); q.itens.push({ estrela: true }); continue; }
      if (L.ehNome(this.ver()) && this.ver(1) && this.ver(1).v === '.' && this.ver(2) && this.ver(2).v === '*') { const qual = L.nomeDe(this.anda()); this.anda(); this.anda(); q.itens.push({ estrela: true, qual }); continue; }
      // SQL Server: nome = expressão
      if ((L.ehNome(this.ver()) || (this.ver() && this.ver().tipo === 'texto')) && this.ver(1) && this.ver(1).v === '=' && !(this.ver(2) && this.ver(2).v === '=')) {
        const alias = this.ver().tipo === 'texto' ? this.ver().v.slice(1, -1) : L.nomeDe(this.ver()); this.i += 2;
        q.itens.push({ expr: this.expr(), alias }); continue;
      }
      const ini = this.i;
      const expr = this.expr();
      let alias = null;
      if (this.aceita('AS')) { const t = this.anda(); alias = t.tipo === 'texto' ? t.v.replace(/^N?'|'$/g, '') : L.nomeDe(t); }
      else if (this.ver() && (L.ehNome(this.ver()) || this.ver().tipo === 'texto') && !/^(FROM|WHERE|GROUP|ORDER|HAVING|LIMIT|UNION)$/.test(this.up())) { const t = this.anda(); alias = t.tipo === 'texto' ? t.v.replace(/^N?'|'$/g, '') : L.nomeDe(t); }
      q.itens.push({ expr, alias, texto: G.SQLEstrutura.semEspacoAntesParen(this.s, ini, this.i - (alias ? (this.s[this.i - 2] && this.s[this.i - 2].up === 'AS' ? 2 : 1) : 0)) });
    } while (this.aceita(','));
    if (this.aceita('FROM')) {
      q.fontes.push({ tipo: 'FROM', ...this.fonte() });
      for (;;) {
        if (this.aceita(',')) { q.fontes.push({ tipo: 'CROSS', ...this.fonte() }); continue; }
        let tipo = null;
        if (this.up() === 'JOIN') { this.anda(); tipo = 'INNER'; }
        else if (/^(INNER|LEFT|RIGHT|CROSS|FULL)$/.test(this.up())) { tipo = this.anda().up; this.aceita('OUTER'); this.espera('JOIN'); }
        if (!tipo) break;
        if (tipo === 'FULL') erro('FULL JOIN não é aceito no treino (use LEFT JOIN … UNION … RIGHT JOIN).');
        const f = { tipo, ...this.fonte() };
        if (tipo !== 'CROSS') { if (this.aceita('ON')) f.on = this.expr(); else erro(`Faltou o ON do ${tipo} JOIN com ${f.nome}.`); }
        q.fontes.push(f);
      }
    }
    if (this.aceita('WHERE')) q.where = this.expr();
    if (this.up() === 'GROUP') { this.anda(); this.espera('BY'); q.grupo = []; do q.grupo.push(this.expr()); while (this.aceita(',')); }
    if (this.aceita('HAVING')) q.having = this.expr();
    this.ordemLimite(q);
    return q;
  };
  P.fonte = function () {
    let f;
    if (this.ver() && this.ver().v === '(') { this.anda(); const sub = this.uniao(); this.espera(')'); f = { sub, nome: '(subconsulta)' }; }
    else {
      let n = L.nomeDe(this.anda());
      while (this.ver() && this.ver().v === '.') { this.anda(); n = L.nomeDe(this.anda()); }
      f = { nome: n };
    }
    this.aceita('AS');
    if (this.ver() && L.ehNome(this.ver()) && !/^(ON|WHERE|JOIN|INNER|LEFT|RIGHT|CROSS|GROUP|ORDER|LIMIT|HAVING|UNION|FULL)$/.test(this.up())) f.alias = L.nomeDe(this.anda());
    if (this.up() === 'WITH' && this.ver(1) && this.ver(1).v === '(') { this.anda(); this.anda(); while (!this.fim() && this.ver().v !== ')') this.anda(); this.anda(); }
    if (f.sub && !f.alias) erro('A subconsulta no FROM precisa de um apelido: ( … ) AS t.');
    return f;
  };
  P.listaOrdem = function () {
    const l = [];
    do { const e = this.expr(); let desc = false; if (this.aceita('DESC')) desc = true; else this.aceita('ASC'); l.push({ e, desc }); } while (this.aceita(','));
    return l;
  };
  // Expressões (precedência)
  P.expr = function () { return this.ou(); };
  P.ou = function () { let a = this.e(); while (this.up() === 'OR' || (this.ver() && this.ver().v === '||' && false)) { this.anda(); a = { op: 'OR', a, b: this.e() }; } return a; };
  P.e = function () { let a = this.nao(); while (this.up() === 'AND') { this.anda(); a = { op: 'AND', a, b: this.nao() }; } return a; };
  P.nao = function () { if (this.up() === 'NOT' && this.up(1) !== 'EXISTS') { this.anda(); return { op: 'NOT', a: this.nao() }; } return this.comp(); };
  P.comp = function () {
    const a = this.soma();
    const u = this.up(), v = this.ver() ? this.ver().v : '';
    if (['=', '<>', '!=', '<', '>', '<=', '>='].includes(v)) { this.anda(); if (this.ver() && this.ver().v === '=' && v === '=') erro('Use um "=" só para comparar.'); return { op: v === '!=' ? '<>' : v, a, b: this.soma() }; }
    if (u === 'IS') { this.anda(); const nao = !!this.aceita('NOT'); this.espera('NULL'); return { op: nao ? 'NOTNULL' : 'ISNULL', a }; }
    let neg = false;
    if (u === 'NOT' && /^(IN|LIKE|BETWEEN)$/.test(this.up(1))) { this.anda(); neg = true; }
    if (this.aceita('IN')) {
      this.espera('(');
      let r;
      if (this.up() === 'SELECT' || this.up() === 'WITH') r = { op: 'INSUB', a, sub: this.uniao() };
      else { const l = []; do l.push(this.expr()); while (this.aceita(',')); r = { op: 'IN', a, l }; }
      this.espera(')');
      return neg ? { op: 'NOT', a: r } : r;
    }
    if (this.aceita('LIKE')) { const r = { op: 'LIKE', a, b: this.soma() }; return neg ? { op: 'NOT', a: r } : r; }
    if (this.aceita('BETWEEN')) { const lo = this.soma(); this.espera('AND'); const hi = this.soma(); const r = { op: 'BETWEEN', a, lo, hi }; return neg ? { op: 'NOT', a: r } : r; }
    return a;
  };
  P.soma = function () { let a = this.mult(); for (;;) { const v = this.ver() ? this.ver().v : ''; if (v === '+' || v === '-' || v === '||') { this.anda(); a = { op: v, a, b: this.mult() }; } else return a; } };
  P.mult = function () { let a = this.unario(); for (;;) { const v = this.ver() ? this.ver().v : ''; if (v === '*' || v === '/' || v === '%' || this.up() === 'DIV' || this.up() === 'MOD') { this.anda(); a = { op: v === '%' || this.s[this.i - 1].up === 'MOD' ? '%' : (this.s[this.i - 1].up === 'DIV' ? 'DIV' : v), a, b: this.unario() }; } else return a; } };
  P.unario = function () { if (this.ver() && this.ver().v === '-') { this.anda(); return { op: 'NEG', a: this.unario() }; } if (this.ver() && this.ver().v === '+') { this.anda(); } return this.prim(); };
  P.prim = function () {
    const t = this.ver(); if (!t) erro('A consulta terminou no meio de uma expressão.');
    if (t.tipo === 'odbc') { this.anda(); return { val: t.literal.slice(1,-1).replace(/''/g, "'") }; }
    if (t.tipo === 'numero') { this.anda(); return { val: +t.v }; }
    if (t.tipo === 'texto') { this.anda(); return { val: t.v.replace(/^N?'/, '').replace(/'$/, '').replace(/''/g, "'") }; }
    if (t.tipo === 'aspas') { this.anda(); return { val: t.nome }; } // MySQL: "texto"
    if (t.up === 'NULL') { this.anda(); return { val: null }; }
    if (t.up === 'TRUE' || t.up === 'FALSE') { this.anda(); return { val: t.up === 'TRUE' ? 1 : 0 }; }
    if (t.up === 'CASE') {
      this.anda(); const n = { op: 'CASE', whens: [] };
      if (this.up() !== 'WHEN') n.base = this.expr();
      while (this.aceita('WHEN')) { const c = this.expr(); this.espera('THEN'); n.whens.push([c, this.expr()]); }
      if (this.aceita('ELSE')) n.senao = this.expr();
      this.espera('END', 'END fechando o CASE');
      return n;
    }
    if (t.up === 'EXISTS' || (t.up === 'NOT' && this.up(1) === 'EXISTS')) {
      const neg = t.up === 'NOT'; if (neg) this.anda(); this.anda(); this.espera('('); const sub = this.uniao(); this.espera(')');
      return neg ? { op: 'NOT', a: { op: 'EXISTS', sub } } : { op: 'EXISTS', sub };
    }
    if (t.v === '(') {
      this.anda();
      if (this.up() === 'SELECT' || this.up() === 'WITH') { const sub = this.uniao(); this.espera(')'); return { op: 'ESCALAR', sub }; }
      const e = this.expr(); this.espera(')'); return e;
    }
    if (t.up === 'CAST' || t.up === 'CONVERT') {
      this.anda(); this.espera('(');
      let e, tipo;
      if (t.up === 'CAST') { e = this.expr(); this.espera('AS'); tipo = this.tipo(); }
      else {
        // CONVERT(tipo, expr) no SQL Server  |  CONVERT(expr, tipo) no MySQL
        const ini = this.i; const t1 = this.ver();
        if (t1 && (t1.tipo === 'tipo' || /^(SIGNED|UNSIGNED|CHAR)$/.test(t1.up)) && this.ver(1) && (this.ver(1).v === ',' || this.ver(1).v === '(')) { tipo = this.tipo(); this.espera(','); e = this.expr(); if (this.aceita(',')) this.anda(); }
        else { this.i = ini; e = this.expr(); this.espera(','); tipo = this.tipo(); }
      }
      this.espera(')'); return { op: 'CAST', a: e, tipo };
    }
    if ((L.ehNome(t) || t.tipo === 'chave' || t.tipo === 'variavel') && this.ver(1) && this.ver(1).v === '(') {
      const nome = t.up; this.anda(); this.anda();
      const n = { fn: nome, args: [] };
      if (this.aceita('DISTINCT')) n.distinct = true;
      if (this.ver() && this.ver().v === '*') { this.anda(); n.estrela = true; }
      else if (!(this.ver() && this.ver().v === ')')) { do n.args.push(this.expr()); while (this.aceita(',')); }
      this.espera(')', `")" fechando ${nome}(`);
      if (this.aceita('OVER')) {
        this.espera('('); n.janela = { part: [], ordem: [] };
        if (this.up() === 'PARTITION') { this.anda(); this.espera('BY'); do n.janela.part.push(this.expr()); while (this.aceita(',')); }
        if (this.up() === 'ORDER') { this.anda(); this.espera('BY'); n.janela.ordem = this.listaOrdem(); }
        this.espera(')');
        n.idJanela = 'w' + (++P._nj);
      }
      return n;
    }
    if (L.ehNome(t) || t.tipo === 'chave') {
      this.anda();
      if (this.ver() && this.ver().v === '.') { this.anda(); const c = this.anda(); return { col: L.nomeDe(c), qual: L.nomeDe(t) }; }
      if (/^(CURRENT_DATE|CURRENT_TIMESTAMP)$/.test(t.up)) return { fn: 'GETDATE', args: [] };
      if (t.tipo === 'chave' && !/^(KEY|VALUE|DATA|NOME|STATUS|TIPO|ROWS)$/.test(t.up) && !G.SQLLex.TIPOS.has(t.up)) erro(`"${t.v}" (linha ${t.linha}) está num lugar onde eu esperava uma coluna ou um valor.`);
      return { col: L.nomeDe(t) };
    }
    erro(`Não entendi "${t.v}" na linha ${t.linha}.`);
  };
  P._nj = 0;
  P.tipo = function () { const t = this.anda(); let s = t.up; if (this.ver() && this.ver().v === '(') { while (!this.fim() && this.ver().v !== ')') this.anda(); this.anda(); } return s; };

  // ---------------- avaliação ----------------
  const AGREG = new Set(['COUNT', 'SUM', 'AVG', 'MIN', 'MAX', 'COUNT_BIG', 'GROUP_CONCAT', 'STRING_AGG']);
  function temAgreg(n) {
    if (!n || typeof n !== 'object') return false;
    if (n.fn && AGREG.has(n.fn) && !n.janela) return true;
    if (n.sub) return false;
    return ['a', 'b', 'lo', 'hi', 'base', 'senao'].some(k => temAgreg(n[k])) || (n.args || []).some(temAgreg) || (n.l || []).some(temAgreg) || (n.whens || []).some(w => temAgreg(w[0]) || temAgreg(w[1]));
  }
  function janelas(n, acc) {
    if (!n || typeof n !== 'object') return acc;
    if (n.janela) acc.push(n);
    for (const k of ['a', 'b', 'lo', 'hi', 'base', 'senao']) janelas(n[k], acc);
    for (const x of n.args || []) janelas(x, acc);
    for (const x of n.l || []) janelas(x, acc);
    for (const w of n.whens || []) { janelas(w[0], acc); janelas(w[1], acc); }
    return acc;
  }
  const ehNulo = v => v === null || v === undefined;
  function num(v) { if (ehNulo(v)) return null; if (typeof v === 'number') return v; const n = Number(v); return isNaN(n) ? v : n; }
  function comparar(a, b) {
    if (ehNulo(a) || ehNulo(b)) return null;
    if (typeof a === 'number' || typeof b === 'number') { const x = Number(a), y = Number(b); if (!isNaN(x) && !isNaN(y)) return x < y ? -1 : x > y ? 1 : 0; }
    const x = String(a).toLowerCase(), y = String(b).toLowerCase();
    return x < y ? -1 : x > y ? 1 : 0;
  }
  function like(v, p) {
    if (ehNulo(v) || ehNulo(p)) return null;
    const re = '^' + String(p).replace(/[.*+?^${}()|\\]/g, '\\$&').replace(/%/g, '.*').replace(/_/g, '.').replace(/\[([^\]]+)\]/g, '[$1]') + '$';
    return new RegExp(re, 'is').test(String(v));
  }
  function parteData(v, i) { if (ehNulo(v)) return null; const m = String(v).match(/^(\d{4})-(\d{2})-(\d{2})/); if (!m) erro(`"${v}" não parece uma data (use 'AAAA-MM-DD').`); return +m[i]; }

  function Ctx(banco, ctes) { this.banco = banco; this.ctes = ctes || new Map(); }
  Ctx.prototype.tabela = function (nome) {
    const k = nome.toLowerCase();
    if (this.ctes.has(k)) return this.ctes.get(k);
    const t = this.banco.tabelas[k];
    if (!t) erro(`A tabela "${nome}" não existe neste treino. Tabelas: ${Object.keys(this.banco.tabelas).join(', ')}.`);
    return t;
  };

  // linha = { fontes: {apelido: objeto}, ordemFontes:[apelidos], grupo?: [linhas], w?: {} , pai?: linha }
  function valorColuna(linha, n) {
    const col = n.col.toLowerCase();
    let l = linha;
    while (l) {
      if (l.saida && !n.qual && l.saida.has(col)) return l.saida.get(col);
      if (n.qual) {
        const f = l.fontes[n.qual.toLowerCase()];
        if (f !== undefined) {
          if (f === null) { if (!l.esquemas[n.qual.toLowerCase()]?.includes(col)) erro(`A tabela "${n.qual}" não tem a coluna "${n.col}".`); return null; }
          if (!(col in f)) erro(`A tabela "${n.qual}" não tem a coluna "${n.col}".`);
          return f[col];
        }
      } else {
        const donos = l.ordemFontes.filter(a => l.fontes[a] !== undefined && l.esquemas[a].includes(col));
        if (donos.length > 1) erro(`A coluna "${n.col}" existe em mais de uma tabela (${donos.join(', ')}): escreva qual, ex.: ${donos[0]}.${n.col}.`);
        if (donos.length === 1) { const f = l.fontes[donos[0]]; return f === null ? null : f[col]; }
      }
      l = l.pai;
    }
    erro(n.qual ? `Não achei "${n.qual}.${n.col}": confira o apelido da tabela e o nome da coluna.` : `A coluna "${n.col}" não existe nas tabelas desta consulta.`);
  }

  function aval(n, linha, ctx) {
    if ('val' in n) return n.val;
    if (n.col) return valorColuna(linha, n);
    if (n.fn) return funcao(n, linha, ctx);
    switch (n.op) {
      case 'AND': { const a = aval(n.a, linha, ctx); if (a === false) return false; const b = aval(n.b, linha, ctx); if (b === false) return false; if (ehNulo(a) || ehNulo(b)) return null; return !!a && !!b; }
      case 'OR': { const a = aval(n.a, linha, ctx); if (a === true || (a && a !== null && a !== false)) return true; const b = aval(n.b, linha, ctx); if (b === true || (b && b !== null && b !== false)) return true; if (ehNulo(a) || ehNulo(b)) return null; return false; }
      case 'NOT': { const a = aval(n.a, linha, ctx); return ehNulo(a) ? null : !a; }
      case '=': { const c = comparar(aval(n.a, linha, ctx), aval(n.b, linha, ctx)); return c === null ? null : c === 0; }
      case '<>': { const c = comparar(aval(n.a, linha, ctx), aval(n.b, linha, ctx)); return c === null ? null : c !== 0; }
      case '<': { const c = comparar(aval(n.a, linha, ctx), aval(n.b, linha, ctx)); return c === null ? null : c < 0; }
      case '>': { const c = comparar(aval(n.a, linha, ctx), aval(n.b, linha, ctx)); return c === null ? null : c > 0; }
      case '<=': { const c = comparar(aval(n.a, linha, ctx), aval(n.b, linha, ctx)); return c === null ? null : c <= 0; }
      case '>=': { const c = comparar(aval(n.a, linha, ctx), aval(n.b, linha, ctx)); return c === null ? null : c >= 0; }
      case 'ISNULL': return ehNulo(aval(n.a, linha, ctx));
      case 'NOTNULL': return !ehNulo(aval(n.a, linha, ctx));
      case 'IN': { const v = aval(n.a, linha, ctx); if (ehNulo(v)) return null; let nulo = false; for (const x of n.l) { const w = aval(x, linha, ctx); if (ehNulo(w)) nulo = true; else if (comparar(v, w) === 0) return true; } return nulo ? null : false; }
      case 'INSUB': { const v = aval(n.a, linha, ctx); const r = rodarQ(n.sub, ctx, linha); if (r.colunas.length !== 1) erro('IN exige uma única coluna.'); if (!r.linhas.length) return false; if (ehNulo(v)) return null; let nulo = false; for (const row of r.linhas) { if (ehNulo(row[0])) nulo = true; else if (comparar(v, row[0]) === 0) return true; } return nulo ? null : false; }
      case 'EXISTS': return rodarQ(n.sub, ctx, linha).linhas.length > 0;
      case 'ESCALAR': { const r = rodarQ(n.sub, ctx, linha); if (r.linhas.length > 1) erro('A subconsulta usada como valor devolveu mais de uma linha.'); return r.linhas.length ? r.linhas[0][0] : null; }
      case 'LIKE': return like(aval(n.a, linha, ctx), aval(n.b, linha, ctx));
      case 'BETWEEN': { const v = aval(n.a, linha, ctx), lo = aval(n.lo, linha, ctx), hi = aval(n.hi, linha, ctx); const a = comparar(v, lo), b = comparar(v, hi); if ((a !== null && a < 0) || (b !== null && b > 0)) return false; if (a === null || b === null) return null; return true; }
      case '+': { const a = aval(n.a, linha, ctx), b = aval(n.b, linha, ctx); if (ehNulo(a) || ehNulo(b)) return null; if (typeof num(a) === 'number' && typeof num(b) === 'number') return num(a) + num(b); return String(a) + String(b); }
      case '||': { const a = aval(n.a, linha, ctx), b = aval(n.b, linha, ctx); if (ehNulo(a) || ehNulo(b)) return null; return String(a) + String(b); }
      case '-': case '*': case '/': case '%': case 'DIV': {
        const a = num(aval(n.a, linha, ctx)), b = num(aval(n.b, linha, ctx));
        if (ehNulo(a) || ehNulo(b)) return null;
        if (typeof a !== 'number' || typeof b !== 'number') erro(`Conta com algo que não é número ("${a}" ${n.op} "${b}").`);
        if (n.op === '-') return a - b; if (n.op === '*') return arred(a * b);
        if ((n.op === '/' || n.op === '%' || n.op === 'DIV') && b === 0) return null;
        if (n.op === '%') return a % b; if (n.op === 'DIV') return Math.trunc(a / b);
        // SQL Server: inteiro / inteiro corta os decimais (só quando os dois lados são números inteiros escritos ou contagens)
        if (ctx.dialeto === 'sqlserver' && ehInteiroSQL(n.a) && ehInteiroSQL(n.b)) return Math.trunc(a / b);
        return arred(a / b);
      }
      case 'NEG': { const a = num(aval(n.a, linha, ctx)); return ehNulo(a) ? null : -a; }
      case 'CASE': {
        if (n.base) { const b = aval(n.base, linha, ctx); for (const [c, r] of n.whens) if (comparar(b, aval(c, linha, ctx)) === 0) return aval(r, linha, ctx); }
        else for (const [c, r] of n.whens) { const v = aval(c, linha, ctx); if (v === true || (v && v !== null)) return aval(r, linha, ctx); }
        return n.senao ? aval(n.senao, linha, ctx) : null;
      }
      case 'CAST': {
        const v = aval(n.a, linha, ctx); if (ehNulo(v)) return null;
        if (/INT|SIGNED|BIGINT|SMALLINT/.test(n.tipo)) { const x = Number(v); if (isNaN(x)) erro(`Não dá para converter "${v}" em número.`); return Math.trunc(x); }
        if (/DEC|NUM|FLOAT|REAL|MONEY|DOUBLE/.test(n.tipo)) { const x = Number(v); if (isNaN(x)) erro(`Não dá para converter "${v}" em número.`); return x; }
        if (/DATE/.test(n.tipo)) return String(v).slice(0, 10);
        return String(v);
      }
    }
    erro('Expressão que o treino ainda não sabe calcular.');
  }
  const ehInteiroSQL = n => (typeof n.val === 'number' && Number.isInteger(n.val)) || (n.fn === 'COUNT' && !n.janela) || n.fn === 'LEN' || (n.op === 'CAST' && /INT/.test(n.tipo));
  const arred = x => Math.round(x * 1e9) / 1e9;

  function funcao(n, linha, ctx) {
    if (n.janela) { if (!linha.w || !(n.idJanela in linha.w)) erro('Função de janela fora do lugar.'); return linha.w[n.idJanela]; }
    if (AGREG.has(n.fn)) {
      const grupo = linha.grupo || erro(`${n.fn}() só pode ser usado no SELECT ou no HAVING (no WHERE não: use HAVING).`);
      let vals = n.estrela ? grupo.map(() => 1) : grupo.map(l => aval(n.args[0], l, ctx));
      if (!n.estrela) vals = vals.filter(v => !ehNulo(v));
      if (n.distinct) { const vistos = new Set(); vals = vals.filter(v => { const k = typeof v === 'string' ? v.toLowerCase() : v; if (vistos.has(k)) return false; vistos.add(k); return true; }); }
      switch (n.fn) {
        case 'COUNT': case 'COUNT_BIG': return vals.length;
        case 'SUM': return vals.length ? arred(vals.reduce((s, v) => s + Number(v), 0)) : null;
        case 'AVG': { if (!vals.length) return null; const s = vals.reduce((s, v) => s + Number(v), 0); const r = s / vals.length; return arred(r); }
        case 'MIN': return vals.length ? vals.reduce((m, v) => comparar(v, m) < 0 ? v : m) : null;
        case 'MAX': return vals.length ? vals.reduce((m, v) => comparar(v, m) > 0 ? v : m) : null;
        case 'GROUP_CONCAT': case 'STRING_AGG': { const sep = n.fn === 'STRING_AGG' && n.args[1] ? aval(n.args[1], grupo[0] || linha, ctx) : ','; return vals.length ? vals.join(sep) : null; }
      }
    }
    const a = n.args.map(x => aval(x, linha, ctx));
    const s = (v) => ehNulo(v) ? null : String(v);
    switch (n.fn) {
      case 'UPPER': case 'UCASE': return ehNulo(a[0]) ? null : s(a[0]).toUpperCase();
      case 'LOWER': case 'LCASE': return ehNulo(a[0]) ? null : s(a[0]).toLowerCase();
      case 'LEN': return ehNulo(a[0]) ? null : s(a[0]).replace(/\s+$/, '').length;
      case 'LENGTH': case 'CHAR_LENGTH': return ehNulo(a[0]) ? null : s(a[0]).length;
      case 'TRIM': return ehNulo(a[0]) ? null : s(a[0]).trim();
      case 'LTRIM': return ehNulo(a[0]) ? null : s(a[0]).replace(/^\s+/, '');
      case 'RTRIM': return ehNulo(a[0]) ? null : s(a[0]).replace(/\s+$/, '');
      case 'ROUND': return ehNulo(a[0]) ? null : (() => { const f = Math.pow(10, a[1] || 0); return Math.round(Number(a[0]) * f) / f; })();
      case 'ABS': return ehNulo(a[0]) ? null : Math.abs(a[0]);
      case 'FLOOR': return ehNulo(a[0]) ? null : Math.floor(a[0]);
      case 'CEILING': case 'CEIL': return ehNulo(a[0]) ? null : Math.ceil(a[0]);
      case 'POWER': case 'POW': return Math.pow(a[0], a[1]);
      case 'SQRT': return Math.sqrt(a[0]);
      case 'COALESCE': return a.find(v => !ehNulo(v)) ?? null;
      case 'ISNULL': if (a.length === 1) return ehNulo(a[0]) ? 1 : 0; return ehNulo(a[0]) ? a[1] : a[0];
      case 'IFNULL': case 'NVL': return ehNulo(a[0]) ? a[1] : a[0];
      case 'NULLIF': return comparar(a[0], a[1]) === 0 ? null : a[0];
      case 'IIF': case 'IF': return (a[0] === true || (a[0] && a[0] !== null)) ? a[1] : a[2];
      case 'CONCAT': return ctx.dialeto === 'mysql' && a.some(ehNulo) ? null : a.filter(v => !ehNulo(v)).join('');
      case 'CONCAT_WS': return a.slice(1).filter(v => !ehNulo(v)).join(a[0]);
      case 'SUBSTRING': case 'SUBSTR': case 'MID': return ehNulo(a[0]) ? null : s(a[0]).substr(a[1] - 1, a[2] === undefined ? undefined : a[2]);
      case 'LEFT': return ehNulo(a[0]) ? null : s(a[0]).slice(0, a[1]);
      case 'RIGHT': return ehNulo(a[0]) ? null : s(a[0]).slice(-a[1]);
      case 'REPLACE': return ehNulo(a[0]) ? null : s(a[0]).split(a[1]).join(a[2]);
      case 'YEAR': return parteData(a[0], 1);
      case 'MONTH': return parteData(a[0], 2);
      case 'DAY': return parteData(a[0], 3);
      case 'GETDATE': case 'NOW': case 'SYSDATETIME': return HOJE;
      case 'CURDATE': return HOJE;
      case 'DATEDIFF': {
        const d = x => new Date(String(x).slice(0, 10) + 'T00:00:00Z');
        if (n.args[0].col && /^(DAY|DD|D|MONTH|MM|M|YEAR|YY|YYYY)$/i.test(n.args[0].col)) {
          const u = n.args[0].col.toUpperCase(); const x = a[1], y = a[2];
          if (ehNulo(x) || ehNulo(y)) return null;
          if (/^(DAY|DD|D)$/.test(u)) return Math.round((d(y) - d(x)) / 864e5);
          if (/^(MONTH|MM|M)$/.test(u)) return (parteData(y, 1) - parteData(x, 1)) * 12 + parteData(y, 2) - parteData(x, 2);
          return parteData(y, 1) - parteData(x, 1);
        }
        if (ehNulo(a[0]) || ehNulo(a[1])) return null;
        return Math.round((d(a[0]) - d(a[1])) / 864e5); // MySQL: DATEDIFF(fim, inicio)
      }
    }
    erro(`A função ${n.fn}() não existe no treino${/^(DATEADD|DATE_ADD|FORMAT|DATE_FORMAT)$/.test(n.fn) ? ' (ainda)' : ''}.`);
  }

  function linhasDaFonte(f, ctx, pai) {
    if (f.sub) { const r = rodarQ(f.sub, ctx, pai); return { cols: r.colunas.map(c => c.toLowerCase()), linhas: r.linhas.map(l => Object.fromEntries(r.colunas.map((c, i) => [c.toLowerCase(), l[i]]))) }; }
    const t = ctx.tabela(f.nome);
    return { cols: t.colunas.map(c => c.toLowerCase()), linhas: t.linhas.map(l => Object.fromEntries(t.colunas.map((c, i) => [c.toLowerCase(), l[i]]))) };
  }

  function rodarQ(q, ctx, pai) {
    if (q.ctes && q.ctes.length) {
      const novas = new Map(ctx.ctes);
      const c2 = new Ctx(ctx.banco, novas); c2.dialeto = ctx.dialeto; c2.divisaoInteira = ctx.divisaoInteira;
      for (const c of q.ctes) { const r = rodarQ(c.q, c2, pai); novas.set(c.nome.toLowerCase(), { colunas: r.colunas, linhas: r.linhas }); }
      ctx = c2;
    }
    if (q.tipo === 'uniao') {
      const a = rodarQ(q.a, ctx, pai), b = rodarQ(q.b, ctx, pai);
      if (a.colunas.length !== b.colunas.length) erro(`As duas partes do ${q.op} têm número diferente de colunas (${a.colunas.length} e ${b.colunas.length}).`);
      const chave = l => JSON.stringify(l.map(v => typeof v === 'string' ? v.toLowerCase() : v));
      let linhas;
      if (q.op === 'UNION') { linhas = a.linhas.concat(b.linhas); if (!q.all) { const s = new Set(); linhas = linhas.filter(l => { const k = chave(l); if (s.has(k)) return false; s.add(k); return true; }); } }
      else { const bs = new Set(b.linhas.map(chave)), seen = new Set(); linhas = a.linhas.filter(l => {const k = chave(l); if (seen.has(k)) return false; const keep = q.op === 'EXCEPT' ? !bs.has(k) : bs.has(k); if (keep) seen.add(k); return keep;}); }
      const r = { colunas: a.colunas, linhas, ordenado: !!q.ordem };
      if (q.ordem) { const idx = q.ordem.map(o => { const c = o.e.col ? a.colunas.findIndex(x => x.toLowerCase() === o.e.col.toLowerCase()) : (o.e.val - 1); if (c < 0) erro('No ORDER BY depois de UNION use o nome de uma coluna do resultado.'); return { c, desc: o.desc }; }); r.linhas.sort((x, y) => { for (const o of idx) { const c = comparar(x[o.c], y[o.c]); const v = c === null ? (ehNulo(x[o.c]) ? -1 : 1) * (ehNulo(x[o.c]) && ehNulo(y[o.c]) ? 0 : 1) : c; if (v) return o.desc ? -v : v; } return 0; }); }
      if (q.offset) r.linhas = r.linhas.slice(q.offset);
      if (q.limite !== undefined) r.linhas = r.linhas.slice(0, q.limite);
      return r;
    }
    // FROM + JOIN
    let linhas;
    const esquemas = {}; const ordem = [];
    if (!q.fontes.length) linhas = [{ fontes: {}, ordemFontes: [], esquemas, pai }];
    else {
      linhas = null;
      for (const f of q.fontes) {
        const ap = (f.alias || f.nome).toLowerCase();
        if (esquemas[ap]) erro(`O nome "${ap}" foi usado para duas tabelas: dê apelidos diferentes.`);
        const dados = linhasDaFonte(f, ctx, pai);
        esquemas[ap] = dados.cols; ordem.push(ap);
        if (!linhas) { linhas = dados.linhas.map(o => ({ fontes: { [ap]: o }, ordemFontes: ordem, esquemas, pai })); continue; }
        const nova = [];
        const casaOn = (l) => { if (!f.on) return true; const v = aval(f.on, l, ctx); return v === true || (v && v !== null); };
        if (f.tipo === 'RIGHT') {
          const usadas = new Set();
          for (const o of dados.linhas) { let achou = false; for (const l of linhas) { const c = { ...l, fontes: { ...l.fontes, [ap]: o } }; if (casaOn(c)) { nova.push(c); achou = true; } } if (!achou) { const vazio = Object.fromEntries(ordem.slice(0, -1).map(k => [k, null])); nova.push({ fontes: { ...vazio, [ap]: o }, ordemFontes: ordem, esquemas, pai }); } }
        } else {
          for (const l of linhas) {
            let achou = false;
            for (const o of dados.linhas) { const c = { ...l, fontes: { ...l.fontes, [ap]: o } }; if (casaOn(c)) { nova.push(c); achou = true; } }
            if (!achou && f.tipo === 'LEFT') nova.push({ ...l, fontes: { ...l.fontes, [ap]: null } });
          }
        }
        if (nova.length > 200000) erro('Essa junção passou de 200 mil linhas: falta uma condição de ligação (ON)?');
        linhas = nova;
      }
    }
    // WHERE
    if (q.where) {
      if (temAgreg(q.where)) erro('COUNT/SUM/AVG/MIN/MAX não podem ficar no WHERE: use o HAVING, depois do GROUP BY.');
      linhas = linhas.filter(l => { const v = aval(q.where, l, ctx); return v === true || (v !== null && v !== false && v !== 0 && v !== undefined); });
    }
    // Agrupar
    const agrega = q.grupo || q.itens.some(i => !i.estrela && temAgreg(i.expr)) || (q.having && temAgreg(q.having));
    let base;
    if (agrega) {
      const grupos = new Map();
      for (const l of linhas) {
        const k = q.grupo ? JSON.stringify(q.grupo.map(e => { const v = aval(e, l, ctx); return typeof v === 'string' ? v.toLowerCase() : v; })) : '*';
        if (!grupos.has(k)) grupos.set(k, []); grupos.get(k).push(l);
      }
      if (!q.grupo && !grupos.size) grupos.set('*', []);
      base = [...grupos.values()].map(g => ({ ...(g[0] || { fontes: Object.fromEntries(ordem.map(a => [a, null])), ordemFontes: ordem, esquemas, pai }), grupo: g }));
      // conferir colunas fora do GROUP BY
      const gTxt = new Set((q.grupo || []).map(e => JSON.stringify(e).toLowerCase()));
      for (const it of q.itens) {
        if (it.estrela) erro('SELECT * não combina com GROUP BY: liste as colunas.');
        const soltas = colunasSoltas(it.expr);
        for (const c of soltas) if (!gTxt.has(JSON.stringify(c).toLowerCase()) && !(q.grupo || []).some(g => g.col && c.col && g.col.toLowerCase() === c.col.toLowerCase() && (!g.qual || !c.qual || g.qual.toLowerCase() === c.qual.toLowerCase())) && !gTxt.has(JSON.stringify(it.expr).toLowerCase()))
          erro(`"${c.qual ? c.qual + '.' : ''}${c.col}" está no SELECT mas não está no GROUP BY nem dentro de COUNT/SUM/MAX…`);
      }
      if (q.having) base = base.filter(l => { const v = aval(q.having, l, ctx); return v === true || (v !== null && v !== false && v !== 0); });
    } else {
      if (q.having) erro('HAVING sem GROUP BY: para filtrar linhas use WHERE.');
      base = linhas;
    }
    // Janelas
    const ws = [];
    for (const it of q.itens) if (!it.estrela) janelas(it.expr, ws);
    for (const o of q.ordem || []) janelas(o.e, ws);
    for (const w of ws) calcularJanela(w, base, ctx);
    // Projeção
    const colunas = [];
    for (const it of q.itens) {
      if (it.estrela) { const fs = it.qual ? [it.qual.toLowerCase()] : ordem; for (const a of fs) { if (!esquemas[a]) erro(`"${it.qual}.*": não há tabela com o apelido "${it.qual}".`); colunas.push(...esquemas[a]); } }
      else colunas.push(it.alias || (it.expr.col ? it.expr.col : (it.texto || 'coluna')));
    }
    let saida = base.map(l => {
      const vals = [];
      for (const it of q.itens) {
        if (it.estrela) { const fs = it.qual ? [it.qual.toLowerCase()] : ordem; for (const a of fs) for (const c of esquemas[a]) vals.push(l.fontes[a] ? l.fontes[a][c] : null); }
        else vals.push(aval(it.expr, l, ctx));
      }
      return { vals, l };
    });
    if (q.distinct) { const s = new Set(); saida = saida.filter(x => { const k = JSON.stringify(x.vals.map(v => typeof v === 'string' ? v.toLowerCase() : v)); if (s.has(k)) return false; s.add(k); return true; }); }
    if (q.ordem) {
      const nomes = colunas.map(c => c.toLowerCase());
      const chaves = saida.map(x => q.ordem.map(o => {
        if ('val' in o.e && typeof o.e.val === 'number') return x.vals[o.e.val - 1];
        if (o.e.col && !o.e.qual) { const i = nomes.indexOf(o.e.col.toLowerCase()); if (i >= 0 && q.itens.some(it => (it.alias || '').toLowerCase() === o.e.col.toLowerCase())) return x.vals[i]; }
        const saidaMap = new Map(nomes.map((n, i) => [n, x.vals[i]]));
        return aval(o.e, { ...x.l, saida: saidaMap }, ctx);
      }));
      const idx = saida.map((_, i) => i);
      idx.sort((i, j) => { for (let k = 0; k < q.ordem.length; k++) { const a = chaves[i][k], b = chaves[j][k]; let c = comparar(a, b); if (c === null) c = ehNulo(a) && ehNulo(b) ? 0 : (ehNulo(a) ? -1 : 1); if (c) return q.ordem[k].desc ? -c : c; } return i - j; });
      saida = idx.map(i => saida[i]);
    }
    if (q.offset) saida = saida.slice(q.offset);
    if (q.limite !== undefined) saida = saida.slice(0, q.limite);
    return { colunas, linhas: saida.map(x => x.vals), ordenado: !!q.ordem };
  }
  function colunasSoltas(n, acc = []) {
    if (!n || typeof n !== 'object') return acc;
    if (n.col) { acc.push(n); return acc; }
    if (n.fn && AGREG.has(n.fn) && !n.janela) return acc;
    if (n.janela || n.sub) return acc;
    for (const k of ['a', 'b', 'lo', 'hi', 'base', 'senao']) colunasSoltas(n[k], acc);
    for (const x of n.args || []) colunasSoltas(x, acc);
    for (const x of n.l || []) colunasSoltas(x, acc);
    for (const w of n.whens || []) { colunasSoltas(w[0], acc); colunasSoltas(w[1], acc); }
    return acc;
  }
  function calcularJanela(w, base, ctx) {
    const parts = new Map();
    base.forEach(l => { const k = JSON.stringify(w.janela.part.map(e => aval(e, l, ctx))); if (!parts.has(k)) parts.set(k, []); parts.get(k).push(l); });
    for (const g of parts.values()) {
      const chaves = g.map(l => w.janela.ordem.map(o => aval(o.e, l, ctx)));
      const idx = g.map((_, i) => i);
      const cmp = (i, j) => { for (let k = 0; k < w.janela.ordem.length; k++) { let c = comparar(chaves[i][k], chaves[j][k]); if (c === null) c = ehNulo(chaves[i][k]) && ehNulo(chaves[j][k]) ? 0 : ehNulo(chaves[i][k]) ? -1 : 1; if (c) return w.janela.ordem[k].desc ? -c : c; } return 0; };
      idx.sort((i, j) => cmp(i, j) || i - j);
      let rank = 0, dense = 0;
      idx.forEach((i, pos) => {
        const l = g[i]; l.w = l.w || {};
        if (pos === 0 || cmp(idx[pos - 1], i) !== 0) { rank = pos + 1; dense++; }
        if (w.fn === 'ROW_NUMBER') l.w[w.idJanela] = pos + 1;
        else if (w.fn === 'RANK') l.w[w.idJanela] = rank;
        else if (w.fn === 'DENSE_RANK') l.w[w.idJanela] = dense;
        else if (w.fn === 'LAG' || w.fn === 'LEAD') { const off = w.args[1] ? aval(w.args[1], l, ctx) : 1; if (!Number.isSafeInteger(off) || off < 0) erro('LAG/LEAD requer deslocamento inteiro não negativo no treino.'); const o = idx[pos + (w.fn === 'LAG' ? -off : off)]; l.w[w.idJanela] = o === undefined ? (w.args[2] ? aval(w.args[2], l, ctx) : null) : aval(w.args[0], g[o], ctx); }
        else if (AGREG.has(w.fn)) {
          // Sem frame explícito: RANGE UNBOUNDED PRECEDING até o último par da linha atual.
          let end = pos + 1; while (end < idx.length && cmp(i, idx[end]) === 0) end++;
          const ate = w.janela.ordem.length ? idx.slice(0, end).map(j => g[j]) : g;
          const tmp = { ...w, janela: null };
          l.w[w.idJanela] = funcao(tmp, { ...l, grupo: ate }, ctx);
        } else erro(`${w.fn}() OVER(...) não existe no treino.`);
      });
    }
  }

  function rodar(sql, banco, op) {
    op = op || {};
    const est = L.significativos(L.tokenizar(sql));
    if (!est.length) erro('Escreva uma consulta.');
    if (!/^(SELECT|WITH|\()$/.test(est[0].up)) erro('No treino só dá para rodar consultas SELECT (as outras são explicadas, não executadas).');
    const p = new Parser(est);
    const q = p.comando();
    const ctx = new Ctx(banco); ctx.dialeto = op.dialeto || 'sqlserver'; ctx.divisaoInteira = op.dialeto === 'sqlserver';
    return rodarQ(q, ctx, null);
  }

  // Compara dois resultados. Sem ORDER BY no gabarito, a ordem das linhas não importa. Nomes de coluna não importam (só a ordem delas).
  function iguais(r1, r2, exigirOrdem) {
    if (r1.colunas.length !== r2.colunas.length) return { ok: false, motivo: `Seu resultado tem ${r1.colunas.length} coluna(s); o esperado tem ${r2.colunas.length}.` };
    if (r1.linhas.length !== r2.linhas.length) return { ok: false, motivo: `Seu resultado tem ${r1.linhas.length} linha(s); o esperado tem ${r2.linhas.length}.` };
    // Preserve cell boundaries, null, case, leading zeros and exact numeric types.
    const norm = v => ehNulo(v) ? ['null'] : [typeof v, v];
    const a = r1.linhas.map(l => JSON.stringify(l.map(norm))), b = r2.linhas.map(l => JSON.stringify(l.map(norm)));
    if (exigirOrdem) { for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return { ok: false, motivo: `A linha ${i + 1} está diferente (ou fora de ordem).` }; return { ok: true }; }
    const sa = [...a].sort(), sb = [...b].sort();
    for (let i = 0; i < sa.length; i++) if (sa[i] !== sb[i]) return { ok: false, motivo: 'Os valores não batem com o esperado.' };
    return { ok: true };
  }

  G.SQLMotor = { rodar, iguais, ErroSQL };
})(typeof window !== 'undefined' ? window : globalThis);
