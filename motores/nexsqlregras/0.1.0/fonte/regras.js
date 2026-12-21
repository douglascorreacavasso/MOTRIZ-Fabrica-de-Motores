// SQL · Regras de erro, atenção e melhoria (Claude, 02/12/2026).
// MODULAR: cada regra é um objeto na lista REGRAS. Para criar outra, acrescente {id, nivel, titulo, verificar(ctx)}.
// nivel: 'erro' (não roda ou dá resultado errado), 'atencao' (pode dar resultado errado), 'melhoria' (roda, mas dá para ficar melhor).
// Cada achado: {regra, nivel, linha, msg, porque, sugestao, troca?: [{ini, fim, texto}]}  (troca = correção automática segura)
'use strict';
(function (G) {
  const L = G.SQLLex, E = G.SQLEstrutura;

  // ---------- dialeto ----------
  const SINAIS = {
    sqlserver: [/\bTOP\s*\(?\s*\d/i, /\[[^\]\n]+\]/, /\bGETDATE\s*\(/i, /\bISNULL\s*\([^()]*,/i, /\bNOLOCK\b/i, /\bNVARCHAR\b/i, /\bIDENTITY\s*\(/i, /\bLEN\s*\(/i, /\bDATEADD\s*\(/i, /\bDATEDIFF\s*\(\s*(day|month|year|dd|mm|yy|hour|minute)/i, /^\s*GO\s*$/im, /\bSET\s+NOCOUNT\b/i, /\bDECLARE\s+@/i, /\bOUTER\s+APPLY\b|\bCROSS\s+APPLY\b/i, /\bSTRING_AGG\s*\(/i, /\bIIF\s*\(/i, /\bOFFSET\s+\d+\s+ROWS\b/i, /\bdbo\./i, /\bCHARINDEX\s*\(/i],
    mysql: [/\bLIMIT\s+\d/i, /`[^`\n]+`/, /\bNOW\s*\(\s*\)/i, /\bIFNULL\s*\(/i, /\bAUTO_INCREMENT\b/i, /\bENGINE\s*=/i, /\bDATE_ADD\s*\(|\bDATE_SUB\s*\(/i, /\bGROUP_CONCAT\s*\(/i, /\bCONCAT_WS\s*\(/i, /^\s*DELIMITER\b/im, /\bCURDATE\s*\(/i, /\bDATE_FORMAT\s*\(/i, /\bUNSIGNED\b/i, /\bSTRAIGHT_JOIN\b/i, /\bON\s+DUPLICATE\s+KEY\b/i, /\bLOCATE\s*\(/i],
  };
  function detectarDialeto(sql) {
    const c = { sqlserver: 0, mysql: 0 };
    for (const d of Object.keys(SINAIS)) for (const r of SINAIS[d]) if (r.test(sql)) c[d]++;
    if (c.sqlserver === c.mysql) return { dialeto: null, pontos: c };
    return { dialeto: c.sqlserver > c.mysql ? 'sqlserver' : 'mysql', pontos: c };
  }
  const NOME_DIALETO = { sqlserver: 'SQL Server', mysql: 'MySQL' };

  // ---------- utilidades ----------
  function lev(a, b) {
    if (Math.abs(a.length - b.length) > 2) return 9;
    const d = Array.from({ length: a.length + 1 }, (_, i) => [i]);
    for (let j = 1; j <= b.length; j++) d[0][j] = j;
    for (let i = 1; i <= a.length; i++) for (let j = 1; j <= b.length; j++) {
      d[i][j] = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) d[i][j] = Math.min(d[i][j], d[i - 2][j - 2] + 1);
    }
    return d[a.length][b.length];
  }
  function achado(regra, tk, msg, porque, sugestao, troca) {
    return { regra: regra.id, nivel: regra.nivel, titulo: regra.titulo, linha: tk ? tk.linha : 1, msg, porque, sugestao, troca: troca || null };
  }
  // Percorre consultas com os apelidos dos pais (subconsulta correlacionada enxerga a de fora)
  function percorrer(est, fn) {
    const visitar = (q, pais, ctx) => {
      if (!q || q.invalida) return;
      const meus = E.apelidos(q);
      const todos = new Map([...pais, ...meus]);
      fn(q, todos, ctx, meus);
      for (const c of q.ctes || []) visitar(c.q, todos, { ...ctx, cte: c.nome });
      for (const u of q.uniao || []) visitar(u.q, pais, { ...ctx, uniao: u.tipo });
      for (const s of q.subconsultas || []) visitar(s, todos, { ...ctx, sub: true, onde: s.onde });
    };
    const porCmd = (c, ctx) => {
      if (c.consulta) visitar(c.consulta, new Map(), { ...ctx, cmd: c });
      for (const cte of c.ctes || []) if (!c.consulta || !(c.consulta.ctes || []).includes(cte)) visitar(cte.q, new Map(), { ...ctx, cmd: c, cte: cte.nome });
      for (const i of c.internos || []) porCmd(i, { ...ctx, dentro: c });
    };
    for (const c of est.comandos) porCmd(c, {});
  }
  function todosComandos(est) {
    const r = [];
    const ir = (c, dentro) => { r.push({ c, dentro }); for (const i of c.internos || []) ir(i, c); };
    for (const c of est.comandos) ir(c, null);
    return r;
  }
  function nomesCtes(est) {
    const s = new Set();
    const ir = q => { if (!q) return; for (const c of q.ctes || []) { s.add(c.nome.toLowerCase()); ir(c.q); } };
    for (const { c } of todosComandos(est)) { ir(c.consulta); for (const x of c.ctes || []) s.add(x.nome.toLowerCase()); }
    return s;
  }
  const sigEntre = (sig, a, b) => sig.slice(a, b);

  // ---------- as regras ----------
  const REGRAS = [];
  const R = (r) => REGRAS.push(r);

  R({
    id: 'parenteses', nivel: 'erro', titulo: 'Parênteses sem par', verificar({ sig }) {
      const out = []; const pilha = [];
      for (const t of sig) { if (t.v === '(') pilha.push(t); else if (t.v === ')') { if (!pilha.length) out.push(achado(this, t, `Há um ")" na linha ${t.linha} que não fecha nada.`, 'Todo parêntese aberto precisa ser fechado, e vice-versa.', 'Apague esse ")" ou abra o "(" que faltou.')); else pilha.pop(); } }
      for (const t of pilha) out.push(achado(this, t, `O "(" da linha ${t.linha} nunca é fechado.`, 'O banco lê até o fim e não acha o ")" que fecha este pedaço.', 'Feche com ")" no lugar certo (veja o fim da função ou da subconsulta).'));
      return out;
    }
  });
  R({
    id: 'aberto', nivel: 'erro', titulo: 'Texto ou comentário sem fechar', verificar({ tokens }) {
      const out = [];
      for (const t of tokens) if (t.aberto) {
        if (t.tipo === 'texto') out.push(achado(this, t, `O texto que começa na linha ${t.linha} com ${t.v.slice(0, 12)}… não tem a aspa simples de fechar.`, 'Tudo depois da aspa vira parte do texto, então o resto do SQL "some".', "Feche com ' no fim do texto. Se o texto tiver aspas dentro (como D'Ávila), escreva duas: D''Ávila."));
        else if (t.tipo === 'comentario') out.push(achado(this, t, `O comentário /* da linha ${t.linha} não tem */ de fechar.`, 'O resto do SQL fica comentado e não roda.', 'Feche com */.'));
        else out.push(achado(this, t, `O nome ${t.v.slice(0, 15)}… na linha ${t.linha} não tem o ${t.delim === '[' ? ']' : t.delim} de fechar.`, 'O banco não sabe onde o nome termina.', 'Feche o nome.'));
      }
      return out;
    }
  });
  const CHAVES_FREQ = ['SELECT', 'FROM', 'WHERE', 'GROUP', 'ORDER', 'HAVING', 'JOIN', 'INNER', 'LEFT', 'RIGHT', 'INSERT', 'UPDATE', 'DELETE', 'VALUES', 'BETWEEN', 'DISTINCT', 'CREATE', 'TABLE', 'PROCEDURE', 'UNION', 'LIMIT'];
  R({
    id: 'digitacao', nivel: 'erro', titulo: 'Palavra do SQL escrita errada', verificar({ sig, est }) {
      const out = [];
      for (const { c } of todosComandos(est)) {
        const pedaco = sig.slice(c.ini, c.fim);
        const presentes = new Set(pedaco.filter(t => t.tipo === 'chave').map(t => t.up));
        pedaco.forEach((t, i) => {
          if (t.tipo !== 'nome' || t.v.length < 4) return;
          const prox = pedaco[i + 1], ant = pedaco[i - 1];
          if (prox && (prox.v === '.' || prox.v === '(')) return;
          if (ant && ant.v === '.') return;
          for (const K of CHAVES_FREQ) {
            if (t.up === K) continue;
            const d = lev(t.up, K);
            const lim = K.length >= 6 ? 2 : 1;
            if (d > lim) continue;
            const primeiro = i === 0;
            const comBy = (K === 'GROUP' || K === 'ORDER') && prox && prox.up === 'BY';
            const falta = !presentes.has(K) && ((K === 'FROM' && i > 1 && prox && L.ehNome(prox)) || (K === 'WHERE' && prox && L.ehNome(prox) && pedaco[i + 2] && pedaco[i + 2].tipo === 'op') || (K === 'JOIN' && prox && L.ehNome(prox)));
            if (primeiro || comBy || (falta && d <= 1)) {
              out.push(achado(this, t, `"${t.v}" na linha ${t.linha} parece ser ${K} escrito errado.`, 'O banco não conhece essa palavra nesse lugar e para com erro de sintaxe.', `Troque por ${K}.`, [{ ini: t.ini, fim: t.fim, texto: K }]));
              break;
            }
          }
        });
      }
      return out;
    }
  });
  R({
    id: 'virgula_sobrando', nivel: 'erro', titulo: 'Vírgula sobrando', verificar({ sig }) {
      const out = [];
      for (let k = 0; k < sig.length; k++) {
        const t = sig[k], p = sig[k + 1];
        if (t.v !== ',') continue;
        if (p && (/^(FROM|WHERE|GROUP|ORDER|HAVING|LIMIT|UNION|INTO)$/.test(p.up) || p.v === ')' || p.v === ',' || p.v === ';')) {
          out.push(achado(this, t, `Vírgula sobrando na linha ${t.linha}, logo antes de ${p.v === ',' ? 'outra vírgula' : p.v}.`, 'Depois da vírgula o banco espera mais uma coluna ou valor.', 'Apague essa vírgula.', [{ ini: t.ini, fim: t.fim, texto: '' }]));
        }
        const a = sig[k - 1];
        if (a && (/^(SELECT|BY|SET|VALUES)$/.test(a.up) || a.v === '(')) out.push(achado(this, t, `Vírgula logo depois de ${a.v} na linha ${t.linha}.`, 'Falta a coluna ou o valor antes da vírgula.', 'Apague a vírgula ou escreva o que faltou.', [{ ini: t.ini, fim: t.fim, texto: '' }]));
      }
      return out;
    }
  });
  R({
    id: 'virgula_faltando', nivel: 'erro', titulo: 'Vírgula faltando entre colunas', verificar({ sig, est }) {
      const out = [];
      percorrer(est, (q) => {
        for (const it of q.itens) {
          const toks = sig.slice(it.ini, it.fimExpr);
          let p = 0, caso = 0, fimOp = false, ultimoNome = false;
          for (let j = 0; j < toks.length; j++) {
            const t = toks[j];
            if (t.v === '(') { p++; fimOp = false; continue; }
            if (t.v === ')') { p--; if (p === 0) fimOp = true; continue; }
            if (p > 0) continue;
            if (t.up === 'CASE') { caso++; fimOp = false; continue; }
            if (t.up === 'END' && caso) { caso--; fimOp = true; continue; }
            if (caso) { fimOp = false; continue; }
            const operando = L.ehNome(t) || t.tipo === 'numero' || t.tipo === 'texto' || t.tipo === 'variavel' || t.v === '*';
            if (t.v === '.') { fimOp = false; continue; }
            if (operando && fimOp && !(t.v === '*' && toks[j - 1] && toks[j - 1].v === '.')) {
              const ant = toks[j - 1];
              if (t.v === '*' ) { fimOp = false; continue; }
              out.push(achado(this, t, `Na linha ${t.linha}, "${ant.v}" e "${t.v}" estão colados sem vírgula nem operador.`, 'Duas colunas seguidas sem vírgula: o banco pensa que a segunda é o apelido da primeira, ou dá erro.', `Ponha uma vírgula antes de "${t.v}".`, [{ ini: ant.fim, fim: ant.fim, texto: ',' }]));
              break;
            }
            fimOp = operando || (t.tipo === 'chave' && t.up === 'NULL');
          }
        }
      });
      return out;
    }
  });
  R({
    id: 'join_sem_on', nivel: 'erro', titulo: 'JOIN sem a condição ON', verificar({ est, sig, dialeto }) {
      const out = [];
      percorrer(est, q => {
        for (const f of q.fontes) if (/^(INNER|LEFT|RIGHT|FULL)$/.test(f.tipoJuncao) && !f.on && !f.using) {
          const tk = sig[f.posJuncao];
          out.push(Object.assign(achado(this, tk, `O ${f.tipoJuncao} JOIN com "${f.tabela}" (linha ${tk.linha}) não diz como as tabelas se ligam (falta o ON).`,
            dialeto === 'mysql' ? 'No MySQL isso roda, mas junta cada linha com todas as outras (produto cartesiano): o resultado explode de tamanho.' : 'O SQL Server dá erro de sintaxe; e mesmo onde roda, juntaria tudo com tudo.',
            `Escreva: ON ${f.alias || f.tabela}.<coluna> = <outra tabela>.<coluna>`)));
        }
      });
      return out;
    }
  });
  R({
    id: 'igual_null', nivel: 'erro', titulo: 'Comparação com NULL usando =', verificar({ sig }) {
      const out = [];
      for (let k = 1; k < sig.length; k++) {
        const t = sig[k], a = sig[k - 1];
        if (t.up === 'NULL' && a && /^(=|<>|!=)$/.test(a.v)) {
          const nega = a.v !== '=';
          out.push(achado(this, a, `Na linha ${a.linha}: "${a.v} NULL" nunca é verdadeiro.`, 'NULL quer dizer "sem valor"; comparar com = dá sempre "desconhecido", então nenhuma linha passa.', `Use ${nega ? 'IS NOT NULL' : 'IS NULL'}.`, [{ ini: a.ini, fim: t.fim, texto: nega ? 'IS NOT NULL' : 'IS NULL' }]));
        }
        if (t.v === '=' && sig[k + 1] && sig[k + 1].v === '=') out.push(achado(this, t, `"==" na linha ${t.linha}.`, 'SQL compara com um "=" só.', 'Troque "==" por "=".', [{ ini: t.ini, fim: sig[k + 1].fim, texto: '=' }]));
      }
      return out;
    }
  });
  R({
    id: 'agregada_no_where', nivel: 'erro', titulo: 'Soma ou contagem dentro do WHERE', verificar({ est, sig }) {
      const out = [];
      percorrer(est, q => {
        const w = q.partes.where;
        if (w && w.agregado) out.push(achado(this, sig[w.pos], `O WHERE da linha ${sig[w.pos].linha} usa COUNT/SUM/AVG/MIN/MAX.`, 'O WHERE filtra linha por linha, antes de agrupar; a soma ainda não existe nesse momento.', 'Passe essa condição para o HAVING (depois do GROUP BY).'));
      });
      return out;
    }
  });
  R({
    id: 'group_by_faltando', nivel: 'erro', titulo: 'Coluna fora do GROUP BY', verificar({ est, sig, dialeto }) {
      const out = [];
      percorrer(est, q => {
        const temAgreg = q.itens.some(i => i.agregado);
        const gb = q.partes.groupBy;
        if (!temAgreg && !gb) return;
        const gTextos = new Set((gb ? gb.itens : []).map(x => x.texto.toLowerCase().replace(/\s+/g, '')));
        const gCols = new Set((gb ? gb.itens : []).flatMap(x => x.refs.map(r => ((r.qual || '') + '.' + r.col).toLowerCase())));
        const gColsSem = new Set((gb ? gb.itens : []).flatMap(x => x.refs.map(r => r.col.toLowerCase())));
        // apelidos usados no GROUP BY (MySQL aceita)
        const gNum = new Set((gb ? gb.itens : []).filter(x => x.numero).map(x => +x.texto));
        q.itens.forEach((it, idx) => {
          if (it.agregado || it.janela || it.estrela || it.sub) return;
          if (!it.refs.length) return; // constante
          if (gNum.has(idx + 1)) return;
          if (gTextos.has(it.texto.toLowerCase().replace(/\s+/g, ''))) return;
          if (it.alias && gTextos.has(it.alias.toLowerCase())) return;
          const cobre = it.refs.every(r => gCols.has(((r.qual || '') + '.' + r.col).toLowerCase()) || (!r.qual && gColsSem.has(r.col.toLowerCase())) || (r.qual && gColsSem.has(r.col.toLowerCase()) && [...gCols].some(g => g.endsWith('.' + r.col.toLowerCase()) && g.startsWith('.'))));
          if (cobre) return;
          const tk = sig[it.ini];
          out.push(achado(this, tk, `"${it.texto}" (linha ${tk.linha}) não está no GROUP BY nem dentro de COUNT/SUM/MAX…`,
            'Quando a consulta agrupa, cada coluna do SELECT precisa ser do grupo ou um resumo dele. ' + (dialeto === 'mysql' ? 'O MySQL recente dá erro (ONLY_FULL_GROUP_BY); os antigos escolhem um valor qualquer, sem avisar.' : 'O SQL Server dá erro.'),
            gb ? `Acrescente ${it.texto} ao GROUP BY, ou use MAX(${it.texto}) se for igual dentro do grupo.` : `Acrescente GROUP BY ${q.itens.filter(i => !i.agregado && i.refs.length).map(i => i.texto).join(', ')}.`));
        });
      });
      return out;
    }
  });
  R({
    id: 'apelido_desconhecido', nivel: 'erro', titulo: 'Apelido de tabela que não existe', verificar({ est, sig }) {
      const out = []; const ctes = nomesCtes(est);
      percorrer(est, (q, todos) => {
        if (!q.fontes.length) return;
        const vistos = new Set();
        const conferir = (refs) => {
          for (const r of refs || []) {
            if (!r.qual) continue;
            const ql = r.qual.toLowerCase();
            if (todos.has(ql) || ctes.has(ql) || /^(dbo|sys|information_schema|inserted|deleted|new|old|excluded)$/.test(ql)) continue;
            if (vistos.has(ql)) continue; vistos.add(ql);
            const tk = sig[r.k];
            const opcoes = [...todos.keys()];
            const perto = ql.length >= 3 ? opcoes.find(o => o.length >= 3 && lev(o, ql) <= 1) : null;
            out.push(achado(this, tk, `"${r.qual}.${r.col}" (linha ${tk.linha}) usa o apelido "${r.qual}", que não aparece no FROM nem nos JOINs.`,
              'O banco não sabe de qual tabela é a coluna.', perto ? `Talvez seja "${perto}". Apelidos que existem: ${opcoes.join(', ')}.` : `Apelidos que existem: ${opcoes.join(', ') || '(nenhum)'}.`,
              perto ? [{ ini: tk.ini, fim: tk.fim, texto: perto }] : null));
          }
        };
        for (const it of q.itens) conferir(it.refs);
        for (const f of q.fontes) conferir(f.onRefs);
        for (const n of ['where', 'having']) if (q.partes[n]) conferir(q.partes[n].refs);
        for (const n of ['groupBy', 'orderBy']) if (q.partes[n]) for (const x of q.partes[n].itens) conferir(x.refs);
      });
      return out;
    }
  });
  R({
    id: 'apelido_repetido', nivel: 'erro', titulo: 'Dois apelidos iguais', verificar({ est, sig }) {
      const out = [];
      percorrer(est, q => {
        const vistos = new Map();
        for (const f of q.fontes) {
          const nome = (f.alias || f.tabela || '').toLowerCase(); if (!nome) continue;
          if (vistos.has(nome)) { const tk = sig[f.ini] || sig[f.posJuncao]; out.push(achado(this, tk, `O nome/apelido "${nome}" foi usado para duas tabelas (linha ${tk.linha}).`, 'O banco não sabe a qual delas cada coluna pertence.', 'Dê um apelido diferente para cada uma (ex.: c1 e c2).')); }
          vistos.set(nome, f);
        }
      });
      return out;
    }
  });
  R({
    id: 'alias_no_where', nivel: 'atencao', titulo: 'Nome de coluna calculada usado no WHERE', verificar({ est, sig }) {
      const out = [];
      percorrer(est, q => {
        const w = q.partes.where; if (!w) return;
        const calcs = new Map(q.itens.filter(i => i.alias && !i.simples).map(i => [i.alias.toLowerCase(), i]));
        const fontes = new Set(q.itens.filter(i => i.simples).map(i => i.refs[0].col.toLowerCase()));
        for (const r of w.refs) if (!r.qual && calcs.has(r.col.toLowerCase()) && !fontes.has(r.col.toLowerCase())) {
          const it = calcs.get(r.col.toLowerCase()), tk = sig[r.k];
          out.push(achado(this, tk, `O WHERE (linha ${tk.linha}) usa "${r.col}", que é o nome dado no SELECT a "${it.texto}".`, 'O WHERE roda antes do SELECT, então esse nome ainda não existe (dá erro de coluna inválida).', `Repita a fórmula no WHERE (${it.texto}) ou use uma subconsulta/CTE.`));
        }
      });
      return out;
    }
  });
  R({
    id: 'sem_where_perigo', nivel: 'erro', titulo: 'UPDATE ou DELETE sem WHERE', verificar({ est, sig }) {
      const out = [];
      for (const { c } of todosComandos(est)) if ((c.tipo === 'UPDATE' || c.tipo === 'DELETE') && !c.where) {
        const tk = sig[c.ini];
        out.push(achado(this, tk, `${c.tipo} na linha ${tk.linha} sem WHERE: ${c.tipo === 'UPDATE' ? 'muda' : 'apaga'} TODAS as linhas de "${c.tabela}".`, 'Sem WHERE não há filtro. Não tem desfazer depois do COMMIT.', `Escreva o WHERE. Antes, rode SELECT COUNT(*) FROM ${c.tabela} WHERE … para ver quantas linhas serão afetadas, e faça dentro de uma transação.`));
      }
      return out;
    }
  });
  R({
    id: 'insert_contagem', nivel: 'erro', titulo: 'INSERT com número diferente de colunas e valores', verificar({ est, sig }) {
      const out = [];
      for (const { c } of todosComandos(est)) if (c.tipo === 'INSERT' && c.colunas && c.origem === 'VALUES') {
        // conta valores da primeira tupla
        let k = c.ini; while (k < c.fim && sig[k].up !== 'VALUES') k++;
        const a = k + 1; if (!sig[a] || sig[a].v !== '(') continue;
        const f = E.fechaParen(sig, a, c.fim); if (f < 0) continue;
        const n = E.porVirgula(sig, a + 1, f).length;
        if (n !== c.colunas.length) out.push(achado(this, sig[a], `O INSERT lista ${c.colunas.length} colunas mas manda ${n} valores (linha ${sig[a].linha}).`, 'Cada coluna precisa de um valor, na mesma ordem.', 'Confira a lista de colunas e a de valores.'));
      }
      return out;
    }
  });
  R({
    id: 'having_sem_group', nivel: 'atencao', titulo: 'HAVING sem GROUP BY', verificar({ est, sig }) {
      const out = [];
      percorrer(est, q => {
        const h = q.partes.having;
        if (h && !q.partes.groupBy && !h.agregado) out.push(achado(this, sig[h.pos], `HAVING sem GROUP BY e sem soma/contagem (linha ${sig[h.pos].linha}).`, 'HAVING filtra grupos. Para filtrar linhas comuns, o lugar é o WHERE.', 'Troque HAVING por WHERE.', [{ ini: sig[h.pos].ini, fim: sig[h.pos].fim, texto: 'WHERE' }]));
      });
      return out;
    }
  });
  R({
    id: 'falta_ponto_virgula', nivel: 'atencao', titulo: 'Dois comandos colados', verificar({ est, sig }) {
      const out = [];
      percorrer(est, q => {
        const fim = q.fim;
        let p = 0;
        for (let k = q.ini + 1; k < fim; k++) {
          const v = sig[k].v; if (v === '(') p++; else if (v === ')') p--;
          if (p === 0 && /^(SELECT|UPDATE|DELETE|INSERT)$/.test(sig[k].up) && sig[k - 1] && !/^(UNION|ALL|EXCEPT|INTERSECT|AS|\(|INSERT|INTO)$/.test(sig[k - 1].up) && sig[k - 1].v !== '(' && sig[k - 1].v !== ')') {
            out.push(achado(this, sig[k], `Um novo ${sig[k].up} começa na linha ${sig[k].linha} sem ";" separando do comando anterior.`, 'Os dois comandos podem ser lidos como um só, dando erro ou resultado estranho.', `Ponha ";" antes da linha ${sig[k].linha}.`, [{ ini: sig[k - 1].fim, fim: sig[k - 1].fim, texto: ';' }]));
            break;
          }
        }
      });
      return out;
    }
  });
  R({
    id: 'select_sem_from', nivel: 'erro', titulo: 'Coluna de tabela sem FROM', verificar({ est, sig }) {
      const out = [];
      percorrer(est, (q, todos) => {
        if (q.partes.from || todos.size) return;
        const r = q.itens.flatMap(i => i.refs).find(x => x.qual);
        if (r) out.push(achado(this, sig[r.k], `O SELECT da linha ${sig[q.ini].linha} usa ${r.qual}.${r.col} mas não tem FROM.`, 'Sem FROM o banco não sabe de que tabela ler.', `Acrescente FROM <tabela> ${r.qual}.`));
      });
      return out;
    }
  });
  R({
    id: 'concat_pipes', nivel: 'erro', titulo: 'Juntar textos com ||', verificar({ sig, dialeto }) {
      const out = [];
      for (const t of sig) if (t.v === '||' && dialeto) {
        out.push(achado(this, t, `"||" na linha ${t.linha}.`, dialeto === 'mysql' ? 'No MySQL, || é "OU" lógico (a não ser com PIPES_AS_CONCAT): o resultado vira 0 ou 1.' : 'O SQL Server não conhece || para juntar texto.', dialeto === 'mysql' ? 'Use CONCAT(a, b).' : 'Use a + b ou CONCAT(a, b).'));
        break;
      }
      return out;
    }
  });

  // ---------- diferenças de dialeto ----------
  function trocaNome(regraId, de, para, porqueTexto, so) {
    R({
      id: regraId, nivel: 'erro', titulo: 'Escrita de outro banco', verificar({ sig, dialeto }) {
        if (dialeto !== so) return [];
        const out = [];
        for (let k = 0; k < sig.length; k++) {
          const t = sig[k];
          if (t.up === de && sig[k + 1] && sig[k + 1].v === '(') {
            let troca = [{ ini: t.ini, fim: t.fim, texto: para }];
            if (de === 'ISNULL') { const f = E.fechaParen(sig, k + 1, sig.length); if (E.porVirgula(sig, k + 2, f).length !== 2) continue; }
            if (de === 'IFNULL' || de === 'NOW' || de === 'GETDATE' || de === 'LEN' || de === 'LENGTH') troca = [{ ini: t.ini, fim: t.fim, texto: para }];
            out.push(achado(this, t, `${t.v}() na linha ${t.linha} é do ${so === 'mysql' ? 'SQL Server' : 'MySQL'}.`, porqueTexto, `No ${NOME_DIALETO[so]}, use ${para}().`, troca));
          }
        }
        return out;
      }
    });
  }
  trocaNome('d_getdate', 'GETDATE', 'NOW', 'O MySQL não tem GETDATE().', 'mysql');
  trocaNome('d_isnull2', 'ISNULL', 'IFNULL', 'No MySQL, ISNULL(x) só diz se é nulo (1 ou 0); com dois valores dá erro.', 'mysql');
  trocaNome('d_len', 'LEN', 'CHAR_LENGTH', 'O MySQL não tem LEN().', 'mysql');
  trocaNome('d_ifnull', 'IFNULL', 'ISNULL', 'O SQL Server não tem IFNULL().', 'sqlserver');
  trocaNome('d_now', 'NOW', 'GETDATE', 'O SQL Server não tem NOW().', 'sqlserver');
  trocaNome('d_length', 'LENGTH', 'LEN', 'O SQL Server não tem LENGTH() (é LEN).', 'sqlserver');
  trocaNome('d_charlen', 'CHAR_LENGTH', 'LEN', 'O SQL Server não tem CHAR_LENGTH() (é LEN).', 'sqlserver');
  trocaNome('d_dateadd_my', 'DATEADD', 'DATE_ADD', 'O MySQL usa DATE_ADD(data, INTERVAL n DAY), com outra ordem dos valores.', 'mysql');
  trocaNome('d_groupconcat', 'GROUP_CONCAT', 'STRING_AGG', 'O SQL Server (2017+) usa STRING_AGG(coluna, \', \').', 'sqlserver');
  trocaNome('d_stringagg', 'STRING_AGG', 'GROUP_CONCAT', 'O MySQL usa GROUP_CONCAT(coluna SEPARATOR \', \').', 'mysql');
  trocaNome('d_iif', 'IIF', 'IF', 'O MySQL usa IF(condição, sim, não) ou CASE.', 'mysql');
  trocaNome('d_curdate', 'CURDATE', 'GETDATE', 'O SQL Server não tem CURDATE(); para só a data use CAST(GETDATE() AS DATE).', 'sqlserver');

  R({
    id: 'd_limit_top', nivel: 'erro', titulo: 'LIMIT ou TOP do banco errado', verificar({ est, sig, dialeto, sql }) {
      const out = [];
      percorrer(est, q => {
        if (dialeto === 'sqlserver' && q.partes.limit) {
          const pl = q.partes.limit, tk = sig[pl.pos];
          const n = sig.slice(pl.ini, pl.fim).map(t => t.v).join(' ');
          const troca = /^\d+$/.test(n) && !q.top ? [{ ini: sig[pl.pos - 1].fim, fim: sig[pl.fim - 1].fim, texto: '' }, { ini: (q.distinct ? sig[q.partes.select + 1] : sig[q.partes.select]).fim, fim: (q.distinct ? sig[q.partes.select + 1] : sig[q.partes.select]).fim, texto: ' TOP ' + n }] : null;
          out.push(achado(this, tk, `LIMIT na linha ${tk.linha}: o SQL Server não tem LIMIT.`, 'No SQL Server o limite vai no começo: SELECT TOP 10 …, ou no fim com OFFSET … FETCH.', `Use SELECT TOP ${n || 'n'} … (e mantenha o ORDER BY).`, troca));
        }
        if (dialeto === 'mysql' && q.top) {
          const tk = sig[q.top.pos];
          const v = q.top.valor || 'n';
          const ultimo = sig[q.fim - 1];
          const troca = /^\d+$/.test(v) && !q.top.percent && !q.partes.limit ? [{ ini: tk.ini, fim: sig[q.top.pos + 1].fim + (sig[q.top.pos + 1].v === '(' ? 0 : 0), texto: '' }, { ini: ultimo.fim, fim: ultimo.fim, texto: ' LIMIT ' + v }] : null;
          if (troca && sig[q.top.pos + 1].v === '(') troca[0].fim = sig[q.top.pos + 3].fim;
          out.push(achado(this, tk, `TOP na linha ${tk.linha}: o MySQL não tem TOP.`, 'No MySQL o limite vai no fim: … LIMIT 10.', `Tire o TOP e ponha LIMIT ${v} no fim.`, troca));
        }
      });
      return out;
    }
  });
  R({
    id: 'd_delimitadores', nivel: 'erro', titulo: 'Aspas de nome do banco errado', verificar({ tokens, dialeto }) {
      const out = [];
      const ruins = tokens.filter(t => t.tipo === 'nomeq' && ((dialeto === 'sqlserver' && t.delim === '`') || (dialeto === 'mysql' && t.delim === '[')));
      if (ruins.length) {
        const t = ruins[0];
        const troca = ruins.map(x => ({ ini: x.ini, fim: x.fim, texto: dialeto === 'sqlserver' ? '[' + x.nome + ']' : '`' + x.nome + '`' }));
        out.push(achado(this, t, `${t.v} (linha ${t.linha}) e mais ${ruins.length - 1} usam ${t.delim === '`' ? 'crase' : 'colchetes'}.`, dialeto === 'sqlserver' ? 'O SQL Server usa [colchetes] (ou "aspas duplas") para nomes.' : 'O MySQL usa `crase` para nomes.', dialeto === 'sqlserver' ? 'Troque `nome` por [nome].' : 'Troque [nome] por `nome`.', troca));
      }
      return out;
    }
  });
  R({
    id: 'd_aspas_duplas', nivel: 'atencao', titulo: 'Texto entre aspas duplas', verificar({ tokens, dialeto, sig }) {
      const out = [];
      for (let k = 0; k < sig.length; k++) {
        const t = sig[k]; if (t.tipo !== 'aspas') continue;
        const a = sig[k - 1];
        if (a && (/^(=|<>|!=|LIKE|IN|,|\()$/.test(a.v) || a.up === 'LIKE' || a.up === 'THEN' || a.up === 'ELSE')) {
          out.push(achado(this, t, `${t.v} na linha ${t.linha} está entre aspas duplas.`, dialeto === 'mysql' ? 'O MySQL aceita, mas no padrão SQL e no SQL Server aspas duplas são NOME de coluna, não texto.' : 'No SQL Server, aspas duplas indicam NOME de coluna: vai dar "nome de coluna inválido".', "Use aspas simples para texto: '" + t.nome + "'.", [{ ini: t.ini, fim: t.fim, texto: "'" + t.nome.replace(/'/g, "''") + "'" }]));
        }
      }
      return out.slice(0, 3);
    }
  });
  R({
    id: 'd_auto_increment', nivel: 'erro', titulo: 'Número automático do banco errado', verificar({ sig, dialeto }) {
      const out = [];
      for (const t of sig) {
        if (dialeto === 'sqlserver' && t.up === 'AUTO_INCREMENT') out.push(achado(this, t, `AUTO_INCREMENT (linha ${t.linha}) é do MySQL.`, 'No SQL Server o número automático é IDENTITY(1,1).', 'Troque por IDENTITY(1,1).', [{ ini: t.ini, fim: t.fim, texto: 'IDENTITY(1,1)' }]));
        if (dialeto === 'mysql' && t.up === 'IDENTITY') out.push(achado(this, t, `IDENTITY (linha ${t.linha}) é do SQL Server.`, 'No MySQL o número automático é AUTO_INCREMENT.', 'Troque IDENTITY(1,1) por AUTO_INCREMENT.'));
        if (dialeto === 'mysql' && t.up === 'NOLOCK') out.push(achado(this, t, `NOLOCK (linha ${t.linha}) é do SQL Server.`, 'O MySQL não tem dicas de tabela WITH (NOLOCK).', 'Apague o WITH (NOLOCK).'));
      }
      return out;
    }
  });
  R({
    id: 'proc_parametros', nivel: 'erro', titulo: 'Parâmetros da procedure', verificar({ est, sig, dialeto }) {
      const out = [];
      for (const { c } of todosComandos(est)) if (c.objeto === 'PROCEDURE' || c.objeto === 'FUNCTION') {
        const tk = sig[c.ini];
        const corpoIni = c.corpo ? c.corpo[0] : c.fim;
        const cab = sig.slice(c.ini, corpoIni);
        const temArroba = cab.some(t => t.tipo === 'variavel');
        const temParen = cab.some(t => t.v === '(');
        if (dialeto === 'mysql' && temArroba) out.push(achado(this, tk, `A ${c.objeto === 'PROCEDURE' ? 'procedure' : 'função'} "${c.nome}" usa @ nos parâmetros (linha ${tk.linha}).`, 'No MySQL, parâmetros não têm @ e vão entre parênteses: (IN p_id INT).', 'Escreva CREATE PROCEDURE nome(IN p_id INT) BEGIN … END.'));
        if (dialeto === 'mysql' && !c.temBegin) out.push(achado(this, tk, `A procedure "${c.nome}" não tem BEGIN … END.`, 'No MySQL, com mais de um comando, o corpo precisa de BEGIN … END.', 'Envolva o corpo com BEGIN e END.'));
        if (dialeto === 'mysql' && c.temBegin && !/DELIMITER/i.test(G.__sqlAtual || '')) out.push(Object.assign(achado(this, tk, `A procedure "${c.nome}" não troca o DELIMITER.`, 'No cliente do MySQL (Workbench/linha de comando), o ";" de dentro do corpo encerra o CREATE antes da hora.', 'Antes: DELIMITER $$ … END $$ e depois DELIMITER ; (o Workbench às vezes faz isso sozinho).'), { nivel: 'atencao' }));
        if (dialeto === 'sqlserver' && !temArroba && temParen && cab.some(t => /^(IN|OUT|INOUT)$/.test(t.up))) out.push(achado(this, tk, `A procedure "${c.nome}" usa IN/OUT no estilo do MySQL.`, 'No SQL Server os parâmetros começam com @ e a saída é marcada com OUTPUT.', 'Escreva CREATE PROCEDURE nome @id INT, @total INT OUTPUT AS BEGIN … END.'));
      }
      return out;
    }
  });
  R({
    id: 'order_em_view', nivel: 'erro', titulo: 'ORDER BY dentro de view ou subconsulta', verificar({ est, sig, dialeto }) {
      const out = [];
      if (dialeto !== 'sqlserver') return out;
      for (const { c } of todosComandos(est)) if (c.objeto === 'VIEW' && c.consulta && c.consulta.partes.orderBy && !c.consulta.top && !c.consulta.partes.offset) {
        const tk = sig[c.consulta.partes.orderBy.pos];
        out.push(achado(this, tk, `ORDER BY dentro da view "${c.nome}" (linha ${tk.linha}).`, 'O SQL Server não aceita ORDER BY em view sem TOP; e a ordem nem é garantida.', 'Tire o ORDER BY da view e ordene no SELECT que usa a view.'));
      }
      percorrer(est, q => { for (const s of q.subconsultas) if (s.partes && s.partes.orderBy && !s.top && !s.partes.offset && s.onde !== 'select') { const tk = sig[s.partes.orderBy.pos]; out.push(achado(this, tk, `ORDER BY dentro de subconsulta (linha ${tk.linha}).`, 'O SQL Server não aceita ORDER BY em subconsulta sem TOP/OFFSET.', 'Tire o ORDER BY de dentro e ordene na consulta de fora.')); } });
      return out;
    }
  });

  // ---------- atenção: resultado pode sair errado ----------
  R({
    id: 'and_or', nivel: 'atencao', titulo: 'AND e OR misturados sem parênteses', verificar({ est, sig }) {
      const out = [];
      const olhar = (a, b, onde) => {
        let p = 0, temAnd = false, temOr = false, entre = false, tkOr = null;
        for (let k = a; k < b; k++) {
          const t = sig[k]; if (t.v === '(') p++; else if (t.v === ')') p--;
          if (p) continue;
          if (t.up === 'BETWEEN') entre = true;
          else if (t.up === 'AND') { if (entre) entre = false; else temAnd = true; }
          else if (t.up === 'OR') { temOr = true; tkOr = tkOr || t; }
        }
        if (temAnd && temOr) out.push(achado(this, tkOr, `${onde} (linha ${tkOr.linha}) mistura AND e OR sem parênteses.`, 'O AND é resolvido antes do OR. "a AND b OR c" vira "(a AND b) OR c", que quase nunca é o que se quer.', 'Ponha parênteses para deixar claro: a AND (b OR c).'));
      };
      percorrer(est, q => { for (const n of ['where', 'having']) if (q.partes[n]) olhar(q.partes[n].ini, q.partes[n].fim, n.toUpperCase()); for (const f of q.fontes) if (f.on) olhar(f.on[0], f.on[1], 'O ON do JOIN'); });
      return out;
    }
  });
  R({
    id: 'not_in_null', nivel: 'atencao', titulo: 'NOT IN com subconsulta', verificar({ est, sig }) {
      const out = [];
      percorrer(est, q => { for (const s of q.subconsultas) if (s.antes === 'IN' && s.antes2 === 'NOT') { const tk = sig[s.ini]; out.push(achado(this, tk, `NOT IN (SELECT …) na linha ${tk.linha}.`, 'Se a subconsulta devolver um único NULL, o NOT IN não devolve nenhuma linha.', 'Use NOT EXISTS (SELECT 1 FROM … WHERE …), ou filtre o NULL dentro da subconsulta.')); } });
      return out;
    }
  });
  R({
    id: 'left_anulado', nivel: 'atencao', titulo: 'LEFT JOIN que vira INNER JOIN', verificar({ est, sig }) {
      const out = [];
      percorrer(est, q => {
        const w = q.partes.where; if (!w) return;
        for (const f of q.fontes) if (f.tipoJuncao === 'LEFT') {
          const nome = (f.alias || f.tabela || '').toLowerCase();
          const ref = w.refs.find(r => r.qual && r.qual.toLowerCase() === nome);
          if (!ref) continue;
          const depois = sig.slice(ref.k, Math.min(w.fim, ref.k + 6)).map(t => t.up).join(' ');
          if (/\bIS (NOT )?NULL\b/.test(depois)) continue;
          const tk = sig[ref.k];
          out.push(achado(this, tk, `O WHERE (linha ${tk.linha}) filtra "${ref.qual}.${ref.col}", que vem do LEFT JOIN com "${f.tabela}".`, 'As linhas sem par no LEFT JOIN têm NULL nessa coluna e são cortadas pelo WHERE: o LEFT vira INNER sem avisar.', `Mova essa condição para o ON do LEFT JOIN, ou troque LEFT por INNER se for isso mesmo.`));
        }
      });
      return out;
    }
  });
  R({
    id: 'virgula_join', nivel: 'melhoria', titulo: 'Tabelas ligadas por vírgula', verificar({ est, sig }) {
      const out = [];
      percorrer(est, q => {
        if (!q.virgulaJoin) return;
        const f = q.fontes.find(x => x.tipoJuncao === 'VÍRGULA'); const tk = sig[f.posJuncao];
        const w = q.partes.where;
        const ligado = w && w.refs.some(r => r.qual && [f.alias, f.tabela].filter(Boolean).map(x => x.toLowerCase()).includes(r.qual.toLowerCase()));
        if (!ligado) out.push(Object.assign(achado(this, tk, `"${f.tabela}" entra com vírgula (linha ${tk.linha}) e nada no WHERE liga ela às outras.`, 'Sem condição de ligação, cada linha se junta com todas as outras (produto cartesiano): o resultado explode.', `Use JOIN ${f.tabela} ${f.alias || ''} ON <ligação>.`), { nivel: 'erro' }));
        else out.push(achado(this, tk, `Tabelas separadas por vírgula (linha ${tk.linha}).`, 'Funciona, mas a ligação fica escondida no WHERE e é fácil esquecer uma, multiplicando linhas.', 'Escreva com JOIN … ON …: cada ligação fica junto da tabela.'));
      });
      return out;
    }
  });
  R({
    id: 'sem_nome_coluna', nivel: 'atencao', titulo: 'Coluna calculada sem nome', verificar({ est, sig }) {
      const out = [];
      percorrer(est, (q, t, ctx) => {
        if (ctx.sub && ctx.onde !== 'from' && !ctx.cte) return;
        q.itens.forEach((it, i) => {
          if (it.alias || it.simples || it.estrela) return;
          if (it.refs.length >= 2 && !/[()+\-*\/|]/.test(it.texto.replace(/\./g, ''))) return; // parece vírgula faltando
          const tk = sig[it.ini];
          const sug = sugerirNome(it, i);
          const ultimo = sig[it.fimExpr - 1];
          out.push(achado(this, tk, `"${it.texto}" (linha ${tk.linha}) não tem nome de coluna.`, 'O resultado mostra "(No column name)" ou a fórmula inteira como título; num relatório, view ou Excel fica impossível saber o que é. Em view e subconsulta dá erro.', `Dê um nome: ${it.texto} AS ${sug}.`, [{ ini: ultimo.fim, fim: ultimo.fim, texto: ' AS ' + sug }]));
        });
      });
      return out;
    }
  });
  function sugerirNome(it, i) {
    const t = it.texto.toLowerCase();
    const col = it.refs.length ? it.refs[it.refs.length - 1].col.toLowerCase().replace(/[^a-z0-9_]/g, '') : '';
    let m;
    if ((m = t.match(/^count\s*\(\s*distinct/))) return 'qtd_' + (col || 'distintos');
    if (/^count\s*\(/.test(t)) return col && col !== '*' ? 'qtd_' + col : 'quantidade';
    if (/^sum\s*\(/.test(t)) return 'total_' + (col || i + 1);
    if (/^avg\s*\(/.test(t)) return 'media_' + (col || i + 1);
    if (/^max\s*\(/.test(t)) return 'maior_' + (col || i + 1);
    if (/^min\s*\(/.test(t)) return 'menor_' + (col || i + 1);
    if (it.temCase) return 'faixa_' + (col || i + 1);
    if (/^(row_number|rank|dense_rank)/.test(t)) return 'posicao';
    if (/^(year|month|day)\s*\(/.test(t)) return t.slice(0, t.indexOf('(')).replace(/year/, 'ano').replace(/month/, 'mes').replace(/day/, 'dia') + (col ? '_' + col : '');
    if (/^(upper|lower|trim|ltrim|rtrim|isnull|ifnull|coalesce|round|cast|convert)\s*\(/.test(t)) return col || 'valor_' + (i + 1);
    if (/^(now|getdate|sysdatetime|current_timestamp|curdate)\s*\(/.test(t)) return 'data_hoje';
    if (/^(concat|concat_ws)\s*\(/.test(t) || / \+ '/.test(t)) return 'texto_junto';
    if (/[*\/+-]/.test(t) && it.refs.length) return 'calc_' + it.refs.map(r => r.col.toLowerCase()).slice(0, 2).join('_');
    return 'coluna_' + (i + 1);
  }
  R({
    id: 'top_sem_order', nivel: 'atencao', titulo: 'TOP/LIMIT sem ORDER BY', verificar({ est, sig }) {
      const out = [];
      percorrer(est, q => {
        if ((q.top || q.partes.limit) && !q.partes.orderBy) {
          const tk = sig[q.top ? q.top.pos : q.partes.limit.pos];
          const v = q.top ? q.top.valor : q.limite;
          if (v === '1' && (q.subconsultas.length || true) && q.itens.length === 1 && q.itens[0].texto === '1') return;
          out.push(achado(this, tk, `${q.top ? 'TOP' : 'LIMIT'} ${v} sem ORDER BY (linha ${tk.linha}).`, 'Sem ordem definida, o banco devolve "quaisquer" linhas, que podem mudar de uma vez para outra.', 'Acrescente ORDER BY com a coluna que decide quais vêm primeiro.'));
        }
      });
      return out;
    }
  });
  R({
    id: 'divisao_inteira', nivel: 'atencao', titulo: 'Divisão que corta os decimais', verificar({ sig, dialeto }) {
      const out = [];
      if (dialeto === 'mysql') return out;
      for (let k = 1; k < sig.length - 1; k++) {
        const t = sig[k]; if (t.v !== '/') continue;
        const a = sig[k - 1], b = sig[k + 1];
        const inteiro = x => x && x.tipo === 'numero' && !x.v.includes('.');
        const contagem = (j) => { // COUNT(...) antes
          if (!(sig[j] && sig[j].v === ')')) return false;
          let p = 0; for (let q = j; q >= 0; q--) { if (sig[q].v === ')') p++; else if (sig[q].v === '(') { p--; if (p === 0) return sig[q - 1] && /^(COUNT|COUNT_BIG|LEN|DATEDIFF)$/.test(sig[q - 1].up); } }
          return false;
        };
        if ((inteiro(a) && inteiro(b)) || contagem(k - 1) || (inteiro(b) && contagem(k - 1))) {
          out.push(achado(this, t, `Divisão na linha ${t.linha} entre números inteiros.`, 'No SQL Server, inteiro dividido por inteiro dá inteiro: 1/2 = 0, e uma porcentagem vira 0.', 'Multiplique um dos lados por 1.0 (ex.: COUNT(x) * 1.0 / COUNT(*)) ou use CAST(… AS DECIMAL(10,2)).'));
        }
      }
      return out;
    }
  });
  R({
    id: 'nolock', nivel: 'atencao', titulo: 'Leitura com NOLOCK', verificar({ est, sig, dialeto }) {
      const out = [];
      if (dialeto === 'mysql') return out;
      const t = sig.find(x => x.up === 'NOLOCK');
      if (t) out.push(achado(this, t, `NOLOCK na linha ${t.linha}.`, 'Lê dados que ainda não foram confirmados e pode contar a mesma linha duas vezes ou pular linhas. Bom só para olhar por cima.', 'Para números que valem (relatório, fechamento), tire o NOLOCK; se o problema for bloqueio, veja READ COMMITTED SNAPSHOT.'));
      return out;
    }
  });
  R({
    id: 'between_data', nivel: 'atencao', titulo: 'BETWEEN com data e hora', verificar({ sig }) {
      const out = [];
      for (let k = 0; k < sig.length; k++) {
        if (sig[k].up !== 'BETWEEN') continue;
        const a = sig[k + 1], e = sig[k + 2], b = sig[k + 3];
        if (a && b && e && e.up === 'AND' && a.tipo === 'texto' && b.tipo === 'texto' && /^N?'\d{4}-\d{2}-\d{2}'$/.test(b.v)) {
          const col = sig[k - 1];
          out.push(achado(this, sig[k], `BETWEEN ${a.v} AND ${b.v} (linha ${sig[k].linha}).`, `Se "${col ? col.v : 'a coluna'}" guarda hora, ${b.v} vale meia-noite e o último dia fica de fora (uma venda às 15h do dia ${b.v.replace(/'/g, '')} não entra).`, `Use ${col ? col.v : 'coluna'} >= ${a.v} AND ${col ? col.v : 'coluna'} < (dia seguinte a ${b.v}).`));
        }
      }
      return out;
    }
  });
  R({
    id: 'ambigua', nivel: 'atencao', titulo: 'Coluna sem dizer a tabela', verificar({ est, sig, esquema }) {
      const out = [];
      percorrer(est, (q, todos, ctx, meus) => {
        const fontes = q.fontes.filter(f => f.tabela);
        if (fontes.length < 2) return;
        const aliasesSelect = new Set(q.itens.map(i => (i.alias || '').toLowerCase()).filter(Boolean));
        const vistas = new Set();
        const refs = [...q.itens.flatMap(i => i.refs), ...q.fontes.flatMap(f => f.onRefs || []), ...(q.partes.where ? q.partes.where.refs : [])];
        for (const r of refs) {
          if (r.qual || r.col === '*' || aliasesSelect.has(r.col.toLowerCase()) || vistas.has(r.col.toLowerCase())) continue;
          const tk = sig[r.k];
          if (tk.tipo === 'chave') continue;
          vistas.add(r.col.toLowerCase());
          let donos = null;
          if (esquema && esquema.tabelas) donos = fontes.filter(f => { const tb = esquema.tabelas.get((f.tabela || '').toLowerCase()); return tb && tb.colunas.some(c => c.nome.toLowerCase() === r.col.toLowerCase()); });
          if (donos && donos.length === 1) continue;
          const nivel = donos && donos.length > 1 ? 'erro' : 'atencao';
          out.push(Object.assign(achado(this, tk, `"${r.col}" (linha ${tk.linha}) não diz de qual tabela vem${donos && donos.length > 1 ? ` e existe em ${donos.map(d => d.tabela).join(' e ')}` : ''}.`, donos && donos.length > 1 ? 'O banco dá erro de "coluna ambígua".' : 'Com várias tabelas, se outra também tiver essa coluna, o banco dá erro de "coluna ambígua"; e quem lê não sabe de onde ela vem.', `Escreva <apelido>.${r.col} (ex.: ${(fontes[0].alias || fontes[0].tabela)}.${r.col}).`), { nivel }));
          if (out.length >= 4) return;
        }
      });
      return out;
    }
  });
  R({
    id: 'coluna_esquema', nivel: 'erro', titulo: 'Coluna ou tabela que não existe no esquema', verificar({ est, sig, esquema }) {
      const out = [];
      if (!esquema || !esquema.tabelas || !esquema.tabelas.size) return out;
      const ctes = nomesCtes(est);
      percorrer(est, (q, todos) => {
        for (const f of q.fontes) if (f.tabela && f.tabela !== '(subconsulta)' && !ctes.has(f.tabela.toLowerCase()) && !esquema.tabelas.has(f.tabela.toLowerCase())) {
          const tk = sig[f.ini] || sig[f.posJuncao];
          const perto = [...esquema.tabelas.keys()].find(n => lev(n, f.tabela.toLowerCase()) <= 2);
          out.push(Object.assign(achado(this, tk, `A tabela "${f.tabela}" (linha ${tk.linha}) não está no esquema carregado.`, 'Ou o nome está errado, ou o esquema carregado não tem essa tabela.', perto ? `Você quis dizer "${esquema.tabelas.get(perto).nome}"?` : 'Confira o nome na aba Esquema.', perto ? [{ ini: tk.ini, fim: tk.fim, texto: esquema.tabelas.get(perto).nome }] : null), { nivel: 'atencao' }));
        }
        const refs = [...q.itens.flatMap(i => i.refs), ...q.fontes.flatMap(f => f.onRefs || []), ...(q.partes.where ? q.partes.where.refs : [])];
        for (const r of refs) {
          if (!r.qual || r.col === '*') continue;
          const f = todos.get(r.qual.toLowerCase()); if (!f || !f.tabela) continue;
          const tb = esquema.tabelas.get(f.tabela.toLowerCase()); if (!tb) continue;
          if (tb.colunas.some(c => c.nome.toLowerCase() === r.col.toLowerCase())) continue;
          const perto = tb.colunas.map(c => c.nome).find(c => lev(c.toLowerCase(), r.col.toLowerCase()) <= 2);
          const tk = sig[r.k + 2] || sig[r.k];
          out.push(achado(this, tk, `A tabela "${tb.nome}" não tem a coluna "${r.col}" (linha ${tk.linha}).`, 'Dá erro de "coluna inválida".', perto ? `Talvez seja "${perto}".` : `Colunas de ${tb.nome}: ${tb.colunas.map(c => c.nome).join(', ')}.`, perto && sig[r.k + 2] ? [{ ini: sig[r.k + 2].ini, fim: sig[r.k + 2].fim, texto: perto }] : null));
        }
      });
      return out;
    }
  });

  // ---------- melhorias ----------
  R({
    id: 'select_estrela', nivel: 'melhoria', titulo: 'SELECT *', verificar({ est, sig }) {
      const out = [];
      percorrer(est, (q, t, ctx) => {
        if (ctx.sub && ctx.onde === 'where') return; // EXISTS (SELECT * ...) é normal
        const it = q.itens.find(i => i.estrela); if (!it) return;
        const tk = sig[it.ini];
        const varias = q.fontes.length > 1;
        out.push(Object.assign(achado(this, tk, `SELECT * na linha ${tk.linha}${varias ? ' com mais de uma tabela' : ''}.`, varias ? 'Traz todas as colunas de todas as tabelas, inclusive colunas com o mesmo nome (id, nome...), o que confunde e pesa.' : 'Traz colunas que você não usa, fica mais lento e quebra relatórios se alguém acrescentar uma coluna na tabela.', 'Liste só as colunas que precisa.'), { nivel: varias ? 'atencao' : 'melhoria' }));
      });
      return out;
    }
  });
  R({
    id: 'funcao_na_coluna', nivel: 'melhoria', titulo: 'Função em volta da coluna no WHERE', verificar({ est, sig }) {
      const out = [];
      percorrer(est, q => {
        const w = q.partes.where; if (!w) return;
        for (let k = w.ini; k < w.fim; k++) {
          const t = sig[k];
          if (!/^(YEAR|MONTH|UPPER|LOWER|CONVERT|CAST|ISNULL|IFNULL|COALESCE|LTRIM|RTRIM|TRIM|DATE|SUBSTRING|LEFT|DATEPART|FORMAT|DATE_FORMAT)$/.test(t.up) || !sig[k + 1] || sig[k + 1].v !== '(') continue;
          const f = E.fechaParen(sig, k + 1, w.fim); if (f < 0) continue;
          const dentro = E.referencias(sig, k + 2, f); if (!dentro.length) continue;
          let troca = null, sug = 'Compare a coluna "pura" com um intervalo de valores, para o banco poder usar o índice.';
          if (t.up === 'YEAR' && sig[f + 1] && sig[f + 1].v === '=' && sig[f + 2] && sig[f + 2].tipo === 'numero' && f - k === 3) {
            const ano = +sig[f + 2].v, col = E.semEspacoAntesParen(sig, k + 2, f);
            const novo = `${col} >= '${ano}-01-01' AND ${col} < '${ano + 1}-01-01'`;
            sug = `Troque por: ${novo}`; troca = [{ ini: t.ini, fim: sig[f + 2].fim, texto: novo }];
          }
          out.push(achado(this, t, `${t.up}(${E.semEspacoAntesParen(sig, k + 2, f)}) no WHERE (linha ${t.linha}).`, 'Com uma função em volta da coluna, o banco precisa calcular linha por linha e não usa o índice: em tabela grande fica lento.', sug, troca));
          k = f;
        }
      });
      return out;
    }
  });
  R({
    id: 'like_inicio', nivel: 'melhoria', titulo: "LIKE começando com %", verificar({ sig }) {
      const out = [];
      for (let k = 0; k < sig.length; k++) if (sig[k].up === 'LIKE' && sig[k + 1] && /^N?'%/.test(sig[k + 1].v)) {
        out.push(achado(this, sig[k], `LIKE ${sig[k + 1].v} na linha ${sig[k].linha}.`, 'Começando com %, o banco não consegue usar índice e lê a tabela inteira.', 'Se der, procure pelo começo (\'texto%\'). Para busca de palavra no meio de textos grandes, veja índice de texto (FULLTEXT).'));
      }
      return out.slice(0, 2);
    }
  });
  R({
    id: 'order_numero', nivel: 'melhoria', titulo: 'ORDER BY ou GROUP BY por número', verificar({ est, sig }) {
      const out = [];
      percorrer(est, q => {
        for (const n of ['orderBy', 'groupBy']) if (q.partes[n]) for (const x of q.partes[n].itens) if (x.numero) {
          const it = q.itens[+x.texto - 1]; const tk = sig[x.ini];
          out.push(achado(this, tk, `${n === 'orderBy' ? 'ORDER' : 'GROUP'} BY ${x.texto} (linha ${tk.linha}) usa a posição da coluna.`, 'Se alguém mudar a ordem das colunas do SELECT, a ordenação muda junto sem ninguém perceber.', it ? `Escreva o nome: ${it.alias || it.texto}.` : 'Escreva o nome da coluna.', it ? [{ ini: tk.ini, fim: tk.fim, texto: it.alias || it.texto }] : null));
        }
      });
      return out;
    }
  });
  R({
    id: 'union_sem_all', nivel: 'melhoria', titulo: 'UNION sem ALL', verificar({ est, sig }) {
      const out = [];
      percorrer(est, q => { for (const u of q.uniao) if (u.tipo === 'UNION') { const tk = sig[u.pos]; out.push(achado(this, tk, `UNION na linha ${tk.linha}.`, 'UNION apaga as linhas repetidas, o que obriga o banco a ordenar tudo. Se não pode haver repetição (ou você quer as repetidas), UNION ALL é bem mais rápido.', 'Use UNION ALL quando não precisar tirar repetidos.')); } });
      return out;
    }
  });
  R({
    id: 'distinct_group', nivel: 'melhoria', titulo: 'DISTINCT junto com GROUP BY', verificar({ est, sig }) {
      const out = [];
      percorrer(est, q => { if (q.distinct && q.partes.groupBy) { const tk = sig[q.partes.select]; out.push(achado(this, tk, `DISTINCT e GROUP BY juntos (linha ${tk.linha}).`, 'O GROUP BY já devolve uma linha por grupo; o DISTINCT não muda nada e só custa.', 'Tire o DISTINCT.')); } });
      return out;
    }
  });
  R({
    id: 'distinct_esconde', nivel: 'atencao', titulo: 'DISTINCT escondendo repetição de JOIN', verificar({ est, sig }) {
      const out = [];
      percorrer(est, q => { if (q.distinct && !q.partes.groupBy && q.fontes.length > 1) { const tk = sig[q.partes.select]; out.push(achado(this, tk, `DISTINCT com JOIN (linha ${tk.linha}).`, 'Muitas vezes o DISTINCT está aí para esconder linhas repetidas que um JOIN 1-para-N criou. Funciona, mas esconde a causa e pode somar errado depois.', 'Veja qual JOIN multiplica as linhas (modo Investigar). Se só precisa saber se existe, use EXISTS em vez de JOIN.')); } });
      return out;
    }
  });
  R({
    id: 'sub_no_select', nivel: 'melhoria', titulo: 'Subconsulta dentro do SELECT', verificar({ est, sig }) {
      const out = [];
      percorrer(est, q => { for (const s of q.subconsultas) if (s.onde === 'select') { const tk = sig[s.ini]; out.push(achado(this, tk, `Subconsulta dentro da lista do SELECT (linha ${tk.linha}).`, 'Ela roda uma vez para cada linha do resultado. Com muitas linhas fica lento.', 'Normalmente dá para trocar por um LEFT JOIN com uma subconsulta agrupada (ou OUTER APPLY / LATERAL).')); } });
      return out;
    }
  });
  R({
    id: 'count_coluna', nivel: 'melhoria', titulo: 'COUNT(coluna) e COUNT(*)', verificar({ est, sig }) {
      const out = [];
      percorrer(est, q => {
        for (const it of q.itens) {
          const m = it.texto.match(/^COUNT\((?!\*|DISTINCT|1\))([^)]+)\)$/i);
          if (m) { const tk = sig[it.ini]; out.push(achado(this, tk, `COUNT(${m[1]}) na linha ${tk.linha}.`, `COUNT(${m[1]}) não conta as linhas em que ${m[1]} é NULL; COUNT(*) conta todas.`, 'Confira se é isso mesmo que você quer contar.')); }
        }
      });
      return out.slice(0, 2);
    }
  });
  R({
    id: 'view_estrela', nivel: 'atencao', titulo: 'View com SELECT *', verificar({ est, sig }) {
      const out = [];
      for (const { c } of todosComandos(est)) if (c.objeto === 'VIEW' && c.consulta && c.consulta.itens.some(i => i.estrela)) out.push(achado(this, sig[c.ini], `A view "${c.nome}" usa SELECT *.`, 'A lista de colunas da view fica "congelada" quando ela é criada; se a tabela mudar, a view pode mostrar colunas trocadas.', 'Liste as colunas na view.'));
      return out;
    }
  });

  // ---------- rodar ----------
  function verificar(sql, op) {
    op = op || {};
    G.__sqlAtual = sql;
    const est = E.analisar(sql);
    const det = detectarDialeto(sql);
    const dialeto = op.dialeto && op.dialeto !== 'auto' ? op.dialeto : (det.dialeto || 'sqlserver');
    const ctx = { sql, est, sig: est.sig, tokens: est.tokens, dialeto, esquema: op.esquema || null };
    const achados = [];
    for (const r of REGRAS) {
      if (op.desligadas && op.desligadas.includes(r.id)) continue;
      try { for (const a of r.verificar.call(r, ctx) || []) achados.push(a); }
      catch (e) { achados.push({ regra: r.id, nivel: 'interno', titulo: 'Falha numa regra', linha: 1, msg: `A regra "${r.titulo}" falhou ao ler este SQL (${e.message}).`, porque: 'É um defeito do programa, não do seu SQL.', sugestao: 'O resto da análise continua valendo.' }); }
    }
    // Sem repetição (mesma regra, mesma linha, mesma mensagem)
    const vistos = new Set();
    const unicos = achados.filter(a => { const k = a.regra + '|' + a.linha + '|' + a.msg; if (vistos.has(k)) return false; vistos.add(k); return true; });
    const ordem = { erro: 0, atencao: 1, melhoria: 2, interno: 3 };
    unicos.sort((a, b) => ordem[a.nivel] - ordem[b.nivel] || a.linha - b.linha);
    return { est, dialeto, detectado: det, achados: unicos };
  }

  // Aplica as trocas automáticas (só as que não se sobrepõem), da última para a primeira.
  function aplicarTrocas(sql, achados, filtro) {
    // Cada achado entra inteiro (todas as suas trocas) ou não entra, para não deixar meia correção.
    const aceitas = [], faixas = [], aplicadas = new Set();
    const sobrepoe = (t) => faixas.some(f => (t.ini < f.fim && t.fim > f.ini) || (t.ini === t.fim && t.ini > f.ini && t.ini < f.fim) || (f.ini === f.fim && f.ini > t.ini && f.ini < t.fim));
    for (const a of achados) {
      if (!a.troca || (filtro && !filtro(a))) continue;
      if (a.troca.some(sobrepoe)) continue;
      for (const t of a.troca) { aceitas.push(t); faixas.push(t); }
      aplicadas.add(a.regra);
    }
    aceitas.sort((x, y) => y.ini - x.ini || y.fim - x.fim);
    let s = sql;
    for (const t of aceitas) s = s.slice(0, t.ini) + t.texto + s.slice(t.fim);
    return { sql: s, aplicadas: [...aplicadas] };
  }

  G.SQLRegras = { REGRAS, verificar, aplicarTrocas, detectarDialeto, NOME_DIALETO, percorrer, lev, sugerirNome };
})(typeof window !== 'undefined' ? window : globalThis);
