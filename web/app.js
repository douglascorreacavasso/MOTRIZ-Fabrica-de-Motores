// MOTRIZ · Studio — telas da Fábrica de Motores (sem dependências externas)
const NAV = [["galpao", "⌂", "Galpão"], ["bancada", "🔧", "Bancada"], ["provas", "✓", "Banco de Provas"], ["treino", "◔", "Treino"],
  ["automatico", "✦", "Modo Automático"], ["prancheta", "✎", "Prancheta (do zero)"], ["extrator", "⇲", "Extrator"], ["clonar", "⧉", "Clonar"], ["fusao", "⊕", "Fusão"],
  ["versoes", "⇆", "Versões e Alternância"], ["melhoria", "↑", "Melhoria"], ["conexoes", "⌘", "Conexões"], ["grafo", "✺", "Grafo de conhecimento"], ["config", "⚙", "Configurações"]];
const AULA = {
  galpao: "O Galpão mostra todos os motores. Verde = provas aprovadas; amarelo = sem prova ou treinando; vermelho = falhando; cinza = só registro (o código está fora da fábrica). Clique num cartão para abrir na Bancada.",
  bancada: "A Bancada é a manutenção: o contrato diz o que o motor recebe e devolve. Mudar parâmetros ou código cria uma versão CANDIDATA — a versão em uso nunca muda sem passar nas provas.",
  provas: "O Banco de Provas roda: contrato, exemplos, repetição (mesma entrada = mesma saída), entradas inválidas, tempo/memória e estresse. Só com tudo verde dá para ativar a versão.",
  treino: "Treinar = procurar os melhores parâmetros usando exemplos com resposta certa. Separa treino, validação e teste. Se o treino sobe e a validação cai, ele avisa: está decorando.",
  automatico: "Descreva o motor em português ou desenhe o fluxo. A fábrica entende as etapas, escreve o código, o contrato, os exemplos, escolhe nome, ícone e paleta pelo grafo de design — e aprende com cada criação.",
  prancheta: "Construção guiada em 5 passos: propósito, molde do contrato, peças (etapas), provas iniciais e registro.",
  extrator: "O Extrator lê os programas da sua pasta GitHub (sem mudar nada neles), acha os módulos que já são motores e registra cada um. Módulos Python ganham adaptador para rodar nas provas.",
  clonar: "Clone é um motor novo que nasce de outro para seguir caminho próprio. Versão é o mesmo motor evoluindo.",
  fusao: "Fusão junta dois motores: o fundido roda os dois sobre a mesma entrada e precisa passar nas provas dos dois pais.",
  versoes: "Aqui você escolhe a versão ativa e qual versão cada programa usa. Toda troca guarda um ponto de retorno.",
  melhoria: "Melhoria testa 3 estratégias de ajuste e mostra só o ganho medido em dados que o motor nunca viu.",
  conexoes: "Quem usa cada motor. Antes de mudar um motor, veja quantos programas serão afetados.",
  grafo: "O grafo é a memória da fábrica: conceitos, motores, programas, cores, símbolos e palavras. Cada criação, prova e treino reforça ligações — é assim que a base cresce.",
  config: "Pasta onde ficam seus programas (para o Extrator)."
};
let tela = (location.hash || "#galpao").slice(1), atual = localStorage.getItem("motriz_atual") || "eco", motores = [], aula = false, trabalhos = [];
const $ = s => document.querySelector(s), esc = t => String(t ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
async function api(p, d) {
  const r = await fetch("/api/" + p, d === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(d) });
  const j = await r.json(); if (j && j.erro) { toast("⚠ " + j.erro); throw new Error(j.erro); } return j;
}
function toast(t) { const d = document.createElement("div"); d.className = "toast"; d.textContent = t; document.body.appendChild(d); setTimeout(() => d.remove(), 5200); }
const SAUDE = { "saudável": ["#6ee7b7", "saudável"], "falhando": ["#fb7185", "falhando"], "treinando": ["#fcd34d", "treinando"], "sem prova": ["#fcd34d", "sem prova"], "só registro": ["#8a7666", "só registro"] };
const pct = v => (v * 100).toFixed(1).replace(".", ",") + "%";
function nav() {
  $("#side").innerHTML = NAV.map(([k, s, t]) => `<div class="nav ${k == tela ? "on" : ""}" data-k="${k}"><i>${s}</i>${t}</div>` + (["treino", "fusao", "grafo"].includes(k) ? '<div class="sep"></div>' : "")).join("") +
    `<div class="aula" id="caixaaula">🎓 <b>Modo Aula</b><br>${aula ? esc(AULA[tela] || "") : "Explica cada tela em linguagem simples. Clique para ligar."}</div>`;
  document.querySelectorAll(".nav").forEach(n => n.onclick = () => ir(n.dataset.k));
  $("#caixaaula").onclick = () => { aula = !aula; nav(); };
}
function ir(k, slug) { if (slug) { atual = slug; localStorage.setItem("motriz_atual", slug); } tela = k; location.hash = k; nav(); render(); }
window.onhashchange = () => { const k = location.hash.slice(1); if (k && k != tela) { tela = k; nav(); render(); } };
$("#chipaula").onclick = () => { aula = !aula; nav(); };
$("#busca").oninput = () => { if (tela != "galpao") ir("galpao"); else render(); };
function seletor(id = "selmotor", soExe = false) {
  return `<select id="${id}">${motores.filter(m => !soExe || m.executavel).map(m => `<option value="${m.slug}" ${m.slug == atual ? "selected" : ""}>${esc(m.nome)} · v${m.versao_ativa || "?"}</option>`).join("")}</select>`;
}
function ligaSel(id = "selmotor", cb) { const s = $("#" + id); if (s) s.onchange = () => { if (id == "selmotor") { atual = s.value; localStorage.setItem("motriz_atual", atual); } (cb || render)(); }; }
async function carregar() { motores = await api("motores"); }
async function render() {
  await carregar(); const f = TELAS[tela] || TELAS.galpao;
  try { await f(); } catch (e) { $("#main").innerHTML = `<h1>Erro</h1><div class="vazio">${esc(e.message)}</div>`; }
}
function cabeca(t, sub) { return `<h1>${t}</h1><div class="sub">${sub}</div>`; }
function icone(m, cls = "ic") { return `<div class="${cls}">${m.icone || m.motor?.icone || ""}</div>`; }
async function esperar(id, cada) {
  while (true) { const t = await api("trabalho/" + id); if (cada) cada(t); if (t.estado != "rodando") return t; await new Promise(r => setTimeout(r, 700)); }
}
// ------------------------------------------------------------------ telas
const TELAS = {};
TELAS.galpao = async () => {
  const q = ($("#busca").value || "").toLowerCase();
  const lista = motores.filter(m => !q || (m.nome + m.categoria + (m.programa || "") + m.descricao).toLowerCase().includes(q));
  const cont = s => motores.filter(m => m.saude == s).length;
  $("#main").innerHTML = cabeca(`Galpão <small>${motores.length} motores no registro</small>`, "Cada cartão é um motor com contrato próprio. Clique para abrir na Bancada.") +
    `<div class="row" style="margin-bottom:12px"><span class="btn pri" data-go="automatico">✦ Novo motor (modo automático)</span><span class="btn" data-go="prancheta">＋ Do zero (Prancheta)</span><span class="btn" data-go="extrator">⇲ Extrair de um programa</span><span class="btn" data-go="clonar">⧉ Clonar</span><span class="btn" data-go="fusao">⊕ Fundir dois</span><span class="btn" id="docall">📄 Documentar todos (Word)</span><span class="btn" id="ativlote" title="Gera adaptador com guarda (sem gravar arquivo, sem processo, sem rede), cria exemplos de regressão, prova e ativa os motores extraídos que são Python">⚡ Ativar extraídos (lote)</span></div>
    <div class="grid cartoes">${lista.map(m => { const [c, t] = SAUDE[m.saude] || ["#888", m.saude]; return `
    <div class="card click" data-slug="${m.slug}" style="padding:10px"><div style="display:flex;gap:9px;align-items:center">${icone(m)}<div style="min-width:0"><b>${esc(m.nome)}</b>${m.local ? ' <span title="motor de pasta privada: fica só neste PC" class="tag">🔒 local</span>' : ""} <span class="mu">v${esc(m.versao_ativa || "—")}</span>
    <div class="mu" style="font-size:11.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${esc(m.categoria)} · ${esc(m.origem)}${m.programa ? " · " + esc(m.programa) : ""}</div></div></div>
    <div style="margin-top:8px;display:flex;justify-content:space-between;font-size:11.5px"><span><span class="dot" style="background:${c}"></span>${t}</span><span class="mu">${m.consumidores} programa(s)</span></div></div>`; }).join("") || '<div class="vazio">Nenhum motor com esse filtro.</div>'}</div>`;
  document.querySelectorAll("[data-slug]").forEach(e => e.onclick = () => ir("bancada", e.dataset.slug));
  document.querySelectorAll("[data-go]").forEach(e => e.onclick = () => ir(e.dataset.go));
  if ($("#ativlote")) $("#ativlote").onclick = async () => { $("#ativlote").setAttribute("disabled", ""); const j = await api("ativar_lote", { ativar: true }); toast("Ativando os motores extraídos que são Python…");
    const t = await esperar(j.trabalho, t => $("#ativlote").textContent = `⚡ ${Math.round(t.progresso * 100)}% · ${t.dados.ativados || 0} ativados`);
    if (!t.resultado) return toast("Erro: " + t.erro); const e = t.resultado.por_etapa;
    toast(`${e.ativado || 0} ativados · ${e.reprovado || 0} reprovados (ficaram candidatos) · ${e.impuro || 0} barrados pela segurança · ${e.sem_saida || 0} sem saída`); render(); };
  if ($("#docall")) $("#docall").onclick = async () => { $("#docall").setAttribute("disabled", ""); const j = await api("documentar_todos", {}); toast("Gerando um documento Word por motor…");
    const t = await esperar(j.trabalho, t => $("#docall").textContent = `📄 ${Math.round(t.progresso * 100)}% · ${t.dados.atual || ""}`);
    toast(t.resultado ? `${t.resultado.documentos} documentos em ${t.resultado.pasta}` + (t.resultado.erros.length ? ` · ${t.resultado.erros.length} com erro` : "") : "Erro: " + t.erro); render(); };
  const tr = trabalhos.filter(t => t.estado == "rodando");
  $("#insp").innerHTML = `<h3 style="margin-top:0">Saúde do galpão</h3><div class="kv"><div>Motores</div><div><b>${motores.length}</b></div><div>Saudáveis</div><div class="ok">${cont("saudável")}</div>
    <div>Sem prova</div><div class="al">${cont("sem prova")}</div><div>Falhando</div><div class="er">${cont("falhando")}</div><div>Só registro</div><div>${cont("só registro")}</div>
    <div>Extraídos</div><div>${motores.filter(m => m.origem == "extraido").length}</div><div>Criados aqui</div><div>${motores.filter(m => ["automatico", "clone", "fundido"].includes(m.origem)).length}</div></div>
    <h3>Fila de trabalhos</h3>${tr.map(t => `<div class="card" style="margin-bottom:8px"><b>${esc(t.tipo)} · ${esc(t.slug)}</b><div class="bar" style="margin-top:6px"><b style="width:${(t.progresso * 100) | 0}%"></b></div></div>`).join("") || '<div class="mu">nada rodando</div>'}
    <h3>Avisos</h3>${motores.filter(m => m.saude == "falhando").map(m => `<div class="card" style="border-color:#6b2a35;margin-bottom:6px"><span class="er">●</span> ${esc(m.nome)}: provas reprovadas.</div>`).join("") + motores.filter(m => m.falta).map(m => `<div class="card" style="border-color:#7a5a1e;margin-bottom:6px"><span class="al">●</span> ${esc(m.nome)}: ${esc(m.falta)}. A última prova continua valendo.</div>`).join("") || '<div class="mu">sem avisos</div>'}`;
};
TELAS.bancada = async () => {
  const d = await api("motor/" + atual), c = d.contrato, m = d.motor;
  $("#main").innerHTML = cabeca(`Bancada · ${esc(m.nome)} <small>v${esc(d.versao)} · ${esc(m.categoria)}</small>`, "Manutenção: editar parâmetros ou código gera uma versão candidata. A ativa só muda depois das provas.") +
    `<div class="row" style="margin-bottom:10px">${seletor()}</div><div class="grid" style="grid-template-columns:1.1fr 1fr">
    <div class="card"><h3 style="margin-top:0">Contrato (o que entra e o que sai)</h3><div class="code">entrada\n${(c.entradas || []).map(e => `  ${e.nome.padEnd(16)} ${e.tipo || ""}${e.obrigatorio ? "  (obrigatório)" : ""}`).join("\n") || "  —"}\nsaída\n${(c.saidas || []).map(e => `  ${e.nome.padEnd(16)} ${e.tipo || ""}`).join("\n") || "  —"}</div>
    ${d.problemas.length ? `<div class="er" style="margin-top:6px">⚠ ${esc(d.problemas.join("; "))}</div>` : '<div class="ok" style="margin-top:6px">● contrato válido</div>'}</div>
    <div class="card"><h3 style="margin-top:0">Parâmetros</h3>${(c.parametros || []).length ? `<table><tr><th>Nome</th><th>Valor</th><th>Faixa</th></tr>${c.parametros.map(p => `<tr><td title="${esc(p.efeito || "")}">${esc(p.nome)}</td><td><input data-par="${esc(p.nome)}" value="${esc(p.padrao)}" style="width:90px"></td><td class="mu">${p.faixa ? p.faixa.join("–") : (p.opcoes || []).join(", ")}</td></tr>`).join("")}</table><div style="margin-top:8px"><span class="btn" id="salvarpar">Salvar como versão candidata</span></div>` : '<div class="mu">Sem parâmetros declarados.</div>'}
    <h3>Dependências</h3>${(c.dependencias || []).map(x => `<span class="tag">${esc(x)}</span>`).join(" ") || '<span class="mu">—</span>'}</div>
    <div class="card" style="grid-column:1/3"><h3 style="margin-top:0">Peças do motor</h3>${(c.capacidades || []).length ? `<div class="row">${c.capacidades.map(x => `<span class="tag">${esc(x)}</span>`).join("")}</div>` : '<span class="mu">—</span>'}
    ${d.codigo ? `<h3>Código (motor.py)</h3><textarea id="codigo" rows="14" style="font-family:monospace;font-size:12px">${esc(d.codigo)}</textarea><div style="margin-top:6px"><span class="btn" id="salvarcod">Salvar código como candidata</span></div>`
      : `<div class="vazio" style="margin-top:8px">Este motor não tem código executável dentro da fábrica. ${esc(c.nota || "")}${d.pode_adaptar ? '<br><br><span class="btn pri" id="adaptar">Gerar adaptador executável (Python)</span>' : ""}</div>`}
    <h3>Arquivos</h3><div class="mu">${d.arquivos.map(esc).join(" · ")}</div></div>
    <div class="card" style="grid-column:1/3"><h3 style="margin-top:0">Código real do motor</h3>${(d.codigo_importado || []).length ? d.codigo_importado.map(k => `<div style="border-top:1px solid var(--linha,#2a3140);padding:8px 0">
      <b>v${esc(k.versao)}</b> <span class="tag">${esc(k.estado)}</span> <span class="mu">${esc(k.fonte || "")}</span><br>
      <span class="mu">${k.arquivos} arquivos · ${k.linhas} linhas · função principal: ${esc(k.funcao_principal || "—")} ${k.arquivo_original ? "(" + esc(k.arquivo_original) + ")" : ""}</span><br>
      ${k.suite ? `<span class="${k.suite.falhas ? "er" : "ok"}">● suíte do autor: ${esc(k.suite.resumo)}</span>` : ""}${k.observacao ? `<div class="mu">⚠ ${esc(k.observacao)}</div>` : ""}
      <div class="row" style="margin-top:4px">${(k.modulos || []).map(x => `<span class="tag" title="${esc((x.funcoes || []).join(", "))}">${esc(x.arquivo)}</span>`).join("")}</div>
      <div class="row" style="margin-top:6px">${k.funcao_principal ? `<span class="btn" data-adv="${esc(k.versao)}">Gerar adaptador desta versão</span>` : ""}<span class="btn" data-prv="${esc(k.versao)}">Provar esta versão</span></div></div>`).join("")
      : '<div class="mu">Nenhum código real importado ainda.</div>'}
      <h3>Importar código real</h3><div class="row"><input id="impp" placeholder="pasta com o código (ex.: C:\\Users\\...\\HEUREKA)" style="flex:2"><input id="impf" placeholder="origem (ex.: repo@branch)" style="flex:1"><span class="btn pri" id="impb">Importar como candidata</span></div>
      <div class="mu" style="margin-top:4px">Copia o código para a fábrica, roda a suíte de testes do autor numa cópia temporária e cria uma versão candidata. A versão em uso não muda.</div></div></div>
    <div class="row" style="margin-top:12px"><span class="btn pri" id="rprov">Rodar provas</span><span class="btn" id="rtreino">Treinar</span><span class="btn" id="rexp">Exportar .motor</span><span class="btn" id="rdoc">📄 Documento Word</span><span class="btn" data-go="versoes">Versões</span></div>`;
  ligaSel();
  if ($("#salvarpar")) $("#salvarpar").onclick = async () => { const v = {}; document.querySelectorAll("[data-par]").forEach(i => v[i.dataset.par] = isNaN(+i.value) ? i.value : +i.value); const r = await api("parametros", { slug: atual, valores: v }); toast("Candidata " + r.versao + " criada. Rode as provas."); render(); };
  if ($("#salvarcod")) $("#salvarcod").onclick = async () => { const r = await api("codigo", { slug: atual, codigo: $("#codigo").value }); toast("Candidata " + r.versao + " criada."); render(); };
  if ($("#adaptar")) $("#adaptar").onclick = async () => { const r = await api("adaptar", { slug: atual }); toast(r.mensagem); render(); };
  document.querySelectorAll("[data-adv]").forEach(e => e.onclick = async () => { const r = await api("adaptar", { slug: atual, versao: e.dataset.adv }); toast(r.mensagem); render(); });
  document.querySelectorAll("[data-prv]").forEach(e => e.onclick = async () => { await api("provar", { slug: atual, versao: e.dataset.prv }); toast("Provas da v" + e.dataset.prv + " rodando."); ir("provas"); });
  $("#impb").onclick = async () => { if (!$("#impp").value) return toast("Informe a pasta."); toast("Importando e rodando a suíte do autor…"); const r = await api("importar_codigo", { slug: atual, pasta: $("#impp").value, fonte: $("#impf").value }); toast(r.erro ? "Erro: " + r.erro : `Candidata v${r.versao}: ${r.arquivos} arquivos` + (r.suite ? " · " + r.suite.resumo : "")); render(); };
  $("#rprov").onclick = () => ir("provas"); $("#rtreino").onclick = () => ir("treino");
  $("#rexp").onclick = async () => { const r = await api("exportar", { slug: atual }); toast("Exportado: " + r.arquivo); };
  $("#rdoc").onclick = async () => { toast("Gerando o documento técnico…"); const r = await api("documentar", { slug: atual }); if (r.erro) return toast("Erro: " + r.erro); toast("Documento pronto: " + r.arquivo); location.href = "/api/baixar?arquivo=" + encodeURIComponent(r.relativo); };
  document.querySelectorAll("[data-go]").forEach(e => e.onclick = () => ir(e.dataset.go));
  $("#insp").innerHTML = `<div style="text-align:center">${icone(d, "icg")}<h2 style="margin-top:6px">${esc(m.nome)}</h2><div class="mu">${esc(m.descricao)}</div></div>
    <h3>Ficha</h3><div class="kv"><div>Versão ativa</div><div>${esc(m.versao_ativa || "—")}</div><div>Origem</div><div>${esc(m.origem)}${m.programa ? " · " + esc(m.programa) : ""}</div>
    <div>Última prova</div><div>${d.provas[0] ? (d.provas[0].aprovado ? '<span class="ok">aprovada</span>' : '<span class="er">reprovada</span>') : "—"}</div><div>Usado por</div><div>${d.consumidores.map(x => esc(x.programa)).join(", ") || "—"}</div>
    <div>Paleta</div><div>${["claro", "escuro", "destaque"].map(k => m.paleta[k] ? `<span class="sw" style="width:22px;height:16px;background:${m.paleta[k]}"></span>` : "").join(" ")}</div></div>
    <h3>Diário</h3><div class="mu" style="line-height:1.7">${d.diario.map(x => new Date(x.quando * 1000).toLocaleString("pt-BR") + " · " + esc(x.texto)).join("<br>") || "—"}</div>`;
};
TELAS.provas = async () => {
  const d = await api("motor/" + atual); const ult = d.provas[0];
  const vs = d.versoes.map(v => `<option ${v.versao == d.versao ? "selected" : ""}>${v.versao}</option>`).join("");
  const linhas = ult ? ult.resultado.provas.map(p => `<tr><td>${esc(p.prova)}</td><td>${esc(p.volume)}</td><td class="${p.ok === null ? "mu" : p.ok ? (p.alerta ? "al" : "ok") : "er"}">● ${p.ok === null ? "não se aplica" : p.ok ? "passou" : "falhou"}</td><td class="mu">${esc(p.detalhe)}</td></tr>`).join("") : "";
  $("#main").innerHTML = cabeca(`Banco de Provas · ${esc(d.motor.nome)}`, "Testar: provas no padrão PTSA. Nada vira “ativa” com prova vermelha.") +
    `<div class="row" style="margin-bottom:10px">${seletor()} versão <select id="selv">${vs}</select><span class="btn pri" id="rodar">Rodar provas</span></div>${d.falta ? `<div class="card" style="border-color:#7a5a1e;margin-bottom:10px"><span class="al">●</span> Não dá para rodar neste PC: ${esc(d.falta)}. A última prova continua valendo.</div>` : ""}
    <div class="card">${ult ? `<div class="mu" style="margin-bottom:6px">Última rodada: versão ${esc(ult.versao)} · ${new Date(ult.quando * 1000).toLocaleString("pt-BR")} · ${ult.resultado.segundos}s</div><table><tr><th>Prova</th><th>Volume</th><th>Resultado</th><th>Detalhe</th></tr>${linhas}</table>` : '<div class="vazio">Ainda não houve provas neste motor.</div>'}</div>
    <div class="card" style="margin-top:12px"><h3 style="margin-top:0">Histórico</h3>${d.provas.map(p => `<div>${p.aprovado ? '<span class="ok">● aprovada</span>' : '<span class="er">● reprovada</span>'} · v${esc(p.versao)} · ${new Date(p.quando * 1000).toLocaleString("pt-BR")}</div>`).join("") || '<span class="mu">—</span>'}</div>`;
  ligaSel();
  $("#rodar").onclick = async () => { $("#rodar").setAttribute("disabled", ""); const j = await api("provar", { slug: atual, versao: $("#selv").value }); toast("Provas rodando…"); const t = await esperar(j.trabalho); await render(); if (t.resultado && t.resultado.nao_rodou) toast("As provas não rodaram: " + t.resultado.nao_rodou); };
  const g = ult ? ult.resultado.portoes : {};
  $("#insp").innerHTML = `<h3 style="margin-top:0">Portões para ativar</h3><div style="line-height:2">${[["contrato", "contrato válido"], ["executavel", "executa os exemplos"], ["reprodutivel", "reprodutível"], ["sem_quebra", "não quebra com entrada ruim"]].map(([k, t]) => `<span class="${g[k] ? "ok" : "er"}">${g[k] ? "✔" : "✘"}</span> ${t}`).join("<br>")}</div>
    <h3>Decisão</h3><div class="card" style="border-color:${ult && ult.aprovado ? "#2f8f7c" : "#6b2a35"}">${ult ? (ult.aprovado ? `<b class="ok">Liberada</b><div class="mu">A versão ${esc(ult.versao)} pode ser ativada em Versões.</div>` : `<b class="er">Bloqueada</b><div class="mu">A versão ${esc(ult.versao)} fica como candidata.</div>`) : '<span class="mu">rode as provas</span>'}</div>`;
};
let graficoCurva = (curva) => {
  if (!curva || !curva.length) return '<div class="vazio">Sem curva ainda.</div>';
  const W = 520, H = 220, n = Math.max(1, curva.length - 1), y = v => 200 - v * 180, x = i => 30 + i * (480 / n);
  const pl = k => curva.map((c, i) => `${x(i).toFixed(1)},${y(c[k]).toFixed(1)}`).join(" ");
  return `<svg width="100%" height="${H}" viewBox="0 0 ${W} ${H}"><g stroke="#2b211a">${[0, .25, .5, .75, 1].map(v => `<line x1="30" x2="510" y1="${y(v)}" y2="${y(v)}"/><text x="2" y="${y(v) + 4}" fill="#8a7666" font-size="10" stroke="none">${v * 100 | 0}%</text>`).join("")}</g>
  <polyline fill="none" stroke="#ff8a3d" stroke-width="3" points="${pl("treino")}"/><polyline fill="none" stroke="#5eead4" stroke-width="2.5" stroke-dasharray="6 5" points="${pl("validacao")}"/>
  <text x="36" y="16" fill="#ff8a3d" font-size="12">treino</text><text x="90" y="16" fill="#5eead4" font-size="12">validação (dados nunca vistos)</text></svg>`;
};
TELAS.treino = async () => {
  const d = await api("motor/" + atual), c = d.contrato; const ult = d.treinos[0];
  $("#main").innerHTML = cabeca(`Treino · ${esc(d.motor.nome)}`, "Treinar um motor específico: busca os melhores parâmetros com exemplos de resposta certa, separando treino, validação e teste.") +
    `<div class="row" style="margin-bottom:10px">${seletor("selmotor", true)} épocas <input id="ep" value="30" style="width:60px"> semente <input id="sem" value="2026" style="width:70px"><span class="btn pri" id="treinar">Treinar</span><span class="btn" id="parar" disabled>⏹ Parar e guardar</span></div>
    <div class="grid" style="grid-template-columns:1.4fr 1fr"><div class="card"><h3 style="margin-top:0">Curva de aprendizado · acerto (maior = melhor)</h3><div id="curva">${graficoCurva(ult && ult.curva)}</div><div class="bar" style="margin-top:6px"><b id="barra" style="width:0%"></b></div></div>
    <div class="card"><h3 style="margin-top:0">Receita do treino</h3><div class="kv"><div>Parâmetros</div><div>${(c.parametros || []).filter(p => p.faixa || p.opcoes).map(p => esc(p.nome)).join(", ") || "nenhum treinável"}</div><div>Divisão</div><div>70 / 15 / 15</div><div>Método</div><div>evolução (1+λ), λ = 6</div><div>Memória</div><div>histórico no grafo</div></div>
    <h3>Último treino</h3>${ult ? `<div class="kv"><div>Teste antes</div><div>${pct(ult.resultado.teste_antes)}</div><div>Teste depois</div><div class="${ult.resultado.ganho > 0 ? "ok" : "mu"}">${pct(ult.resultado.teste_depois)}</div><div>Parâmetros</div><div>${esc(JSON.stringify(ult.resultado.parametros))}</div><div>Resultado</div><div>${ult.resultado.nova_versao ? "candidata " + esc(ult.resultado.nova_versao) : "sem ganho — nada criado"}</div></div>` : '<span class="mu">nenhum</span>'}</div></div>
    <div class="card" style="margin-top:12px" id="alerta"><h3 style="margin-top:0">Alerta de honestidade</h3><span class="al">●</span> Se a validação parar de subir enquanto o treino sobe, o MOTRIZ avisa “decorando, não aprendendo”. ${ult && ult.resultado.alerta ? `<div class="er" style="margin-top:6px">${esc(ult.resultado.alerta)}</div>` : ""}</div>`;
  ligaSel("selmotor");
  $("#treinar").onclick = async () => {
    $("#treinar").setAttribute("disabled", ""); $("#parar").removeAttribute("disabled");
    const j = await api("treinar", { slug: atual, epocas: +$("#ep").value, semente: +$("#sem").value }); $("#parar").onclick = () => api("parar", { id: j.trabalho });
    const t = await esperar(j.trabalho, t => { $("#barra").style.width = (t.progresso * 100) + "%"; if (t.dados && t.dados.curva) $("#curva").innerHTML = graficoCurva(t.dados.curva); });
    if (t.resultado && !t.resultado.ok) toast("Não dá para treinar: " + t.resultado.motivo); else if (t.resultado) toast(t.resultado.nova_versao ? `Ganho no teste: ${pct(t.resultado.teste_antes)} → ${pct(t.resultado.teste_depois)} · candidata ${t.resultado.nova_versao}` : "Treino sem ganho no teste — nada criado.");
    render();
  };
  $("#insp").innerHTML = `<h3 style="margin-top:0">Sessões anteriores</h3><div class="mu" style="line-height:1.8">${d.treinos.map(t => `${new Date(t.quando * 1000).toLocaleString("pt-BR")} · ${pct(t.resultado.teste_antes || 0)} → ${pct(t.resultado.teste_depois || 0)}${t.resultado.nova_versao ? " ✔ " + t.resultado.nova_versao : ""}`).join("<br>") || "—"}</div>
    <h3>Dica</h3><div class="mu">O motor LIMIAR vem com 60 exemplos rotulados: o limiar certo é 0,40 e começa em 0,50. Treine e veja a fábrica achar.</div>`;
};
// ------------------- fluxograma (editor simples em canvas)
let fluxo = { nos: [], arestas: [] }, arrasto = null, ligando = null;
function desenhaFluxo() {
  const cv = $("#fluxo"); if (!cv) return; const ctx = cv.getContext("2d"); cv.width = cv.clientWidth; cv.height = cv.clientHeight;
  ctx.clearRect(0, 0, cv.width, cv.height); ctx.strokeStyle = "#ff8a3d"; ctx.lineWidth = 2; ctx.fillStyle = "#ff8a3d";
  for (const [a, b] of fluxo.arestas) { const A = fluxo.nos.find(n => n.id == a), B = fluxo.nos.find(n => n.id == b); if (!A || !B) continue;
    ctx.beginPath(); ctx.moveTo(A.x + 60, A.y + 18); ctx.lineTo(B.x, B.y + 18); ctx.stroke(); const ang = Math.atan2(0, 1);
    ctx.beginPath(); ctx.moveTo(B.x, B.y + 18); ctx.lineTo(B.x - 9, B.y + 13); ctx.lineTo(B.x - 9, B.y + 23); ctx.fill(); }
  for (const n of fluxo.nos) { ctx.fillStyle = ligando == n.id ? "#3a2213" : "#1e1712"; ctx.strokeStyle = ligando == n.id ? "#ff8a3d" : "#5a3a26";
    ctx.beginPath(); ctx.roundRect(n.x, n.y, 120, 36, 9); ctx.fill(); ctx.stroke(); ctx.fillStyle = "#f3ece4"; ctx.font = "12px sans-serif"; ctx.fillText(n.rotulo.slice(0, 17), n.x + 8, n.y + 22); }
}
function addNo(rot) { const i = fluxo.nos.length; const id = "n" + Date.now() + i; const ant = fluxo.nos[fluxo.nos.length - 1];
  const cols = Math.max(1, Math.floor((($("#fluxo")||{}).clientWidth || 600) / 150)); fluxo.nos.push({ id, rotulo: rot, x: 14 + (i % cols) * 150, y: 20 + Math.floor(i / cols) * 70 }); if (ant) fluxo.arestas.push([ant.id, id]); desenhaFluxo(); }
function ligaFluxo() {
  const cv = $("#fluxo"); if (!cv) return; const hit = (x, y) => fluxo.nos.find(n => x >= n.x && x <= n.x + 120 && y >= n.y && y <= n.y + 36);
  cv.onmousedown = e => { const r = cv.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top, n = hit(x, y); if (!n) return;
    if (e.shiftKey) { if (ligando && ligando != n.id) { fluxo.arestas.push([ligando, n.id]); ligando = null; } else ligando = n.id; desenhaFluxo(); return; }
    if (e.altKey) { fluxo.nos = fluxo.nos.filter(k => k != n); fluxo.arestas = fluxo.arestas.filter(a => !a.includes(n.id)); desenhaFluxo(); return; }
    arrasto = { n, dx: x - n.x, dy: y - n.y }; };
  cv.onmousemove = e => { if (!arrasto) return; const r = cv.getBoundingClientRect(); arrasto.n.x = e.clientX - r.left - arrasto.dx; arrasto.n.y = e.clientY - r.top - arrasto.dy; desenhaFluxo(); };
  cv.onmouseup = () => arrasto = null; desenhaFluxo();
}
const BLOCOS = ["entrada", "filtrar ruído", "normalizar", "suavizar média móvel", "estatística", "tendência / prever", "comparar com o acaso", "contar frequência", "classificar pelo limiar", "agrupar", "ordenar ranking", "tokenizar texto", "sentimento", "paleta de cores", "otimizar melhor"];
TELAS.automatico = async () => {
  $("#main").innerHTML = cabeca("Modo Automático <small>do texto ou do fluxograma até o motor pronto</small>", "Descreva como quer o motor e/ou desenhe o fluxo. A fábrica monta código, contrato, exemplos, nome, descrição, ícone e paleta — e aprende com isso.") +
    `<div class="grid" style="grid-template-columns:1fr 1fr"><div class="card"><h3 style="margin-top:0">1 · Descrição</h3><textarea id="desc" rows="6" placeholder="Ex.: quero um motor que receba uma série de vendas, limpe o ruído, suavize com média móvel e preveja a tendência do próximo mês.">${esc(localStorage.getItem("motriz_desc") || "")}</textarea>
    <label>Nome (opcional — senão a fábrica sugere)</label><input id="nome" style="width:100%"></div>
    <div class="card"><h3 style="margin-top:0">2 · Fluxograma (opcional)</h3><canvas id="fluxo"></canvas><div class="mu" style="font-size:11.5px;margin-top:4px">Arraste para mover · Shift+clique em duas caixas para ligar · Alt+clique apaga</div>
    <div style="margin-top:6px">${BLOCOS.map(b => `<span class="chip2" data-b="${b}">＋ ${b}</span>`).join("")}</div><div class="row" style="margin-top:6px"><input id="novaetapa" placeholder="etapa livre…" style="flex:1"><span class="btn" id="addetapa">Adicionar</span><span class="btn" id="limpar">Limpar</span></div></div></div>
    <div class="row" style="margin-top:12px"><span class="btn" id="previa">Ver plano (prévia)</span><span class="btn pri" id="construir">Construir o motor</span></div><div id="plano" style="margin-top:12px"></div>`;
  ligaFluxo();
  document.querySelectorAll("[data-b]").forEach(b => b.onclick = () => addNo(b.dataset.b));
  $("#addetapa").onclick = () => { if ($("#novaetapa").value.trim()) { addNo($("#novaetapa").value.trim()); $("#novaetapa").value = ""; } };
  $("#limpar").onclick = () => { fluxo = { nos: [], arestas: [] }; desenhaFluxo(); };
  const corpo = () => { localStorage.setItem("motriz_desc", $("#desc").value); return { descricao: $("#desc").value, fluxograma: fluxo.nos.length ? { nos: fluxo.nos.map(n => ({ id: n.id, rotulo: n.rotulo })), arestas: fluxo.arestas } : null, nome: $("#nome").value || null }; };
  $("#previa").onclick = async () => {
    const p = await api("planejar", corpo()); const pl = p.paleta;
    $("#plano").innerHTML = `<div class="grid" style="grid-template-columns:200px 1fr 1fr"><div class="card" style="text-align:center"><div class="icg" style="width:150px;height:150px">${p.icone}</div><b style="font-size:18px">${esc(($("#nome").value || p.nome).toUpperCase())}</b><div class="mu">conceito: ${esc(p.conceito)}</div></div>
      <div class="card"><h3 style="margin-top:0">Etapas entendidas</h3>${p.etapas.map((e, i) => `<div>${i + 1}. ${esc(e.rotulo)} → ${e.bloco ? `<span class="ok">${esc(e.bloco)}</span>` : '<span class="al">etapa livre</span>'}</div>`).join("")}
      ${p.avisos.length ? `<div class="al" style="margin-top:6px">${p.avisos.map(esc).join("<br>")}</div>` : ""}<h3>Parâmetros</h3>${p.parametros.map(x => `<span class="tag">${esc(x.nome)} = ${esc(x.padrao)}</span>`).join(" ") || '<span class="mu">nenhum</span>'}
      <h3>Conceitos detectados</h3>${p.conceitos.map(x => `<span class="tag">${esc(x)}</span>`).join(" ")}</div>
      <div class="card"><h3 style="margin-top:0">Paleta (grafo de design)</h3>${["claro", "escuro", "fundo", "painel", "destaque"].map(k => `<div class="row" style="margin-bottom:4px"><span class="sw" style="background:${pl[k]}"></span>${k} ${pl[k]}</div>`).join("")}
      <div class="mu">família ${esc(pl.familia)} · matiz ${pl.matiz}° · contraste do traço ${pl.contraste_traco}:1 ${pl.contraste_traco >= 4.5 ? '<span class="ok">✔</span>' : '<span class="er">✘</span>'}</div></div></div>
      <div class="card" style="margin-top:10px"><h3 style="margin-top:0">Código que será gerado</h3><pre class="code">${esc(p.codigo)}</pre></div>`;
  };
  $("#construir").onclick = async () => { const r = await api("construir", corpo()); toast(`Motor ${r.contrato.nome} criado (v${r.versao}). Provas iniciais rodando.`); fluxo = { nos: [], arestas: [] }; ir("bancada", r.slug); };
  $("#insp").innerHTML = `<h3 style="margin-top:0">Como a fábrica decide</h3><div class="mu" style="line-height:1.7">1. Lê a descrição e/ou as caixas do fluxo.<br>2. Casa cada etapa com um bloco que sabe programar.<br>3. Acha o conceito pelas palavras — inclusive palavras que aprendeu de motores anteriores no grafo.<br>4. Escolhe símbolo e cor pelo significado e longe das cores dos motores existentes.<br>5. Gera código, contrato, exemplos de regressão e roda as provas.</div>
    <h3>Regras de design</h3><div class="mu" style="line-height:1.6">${(await api("design")).regras.map(esc).join("<br>")}</div>`;
};
TELAS.prancheta = async () => {
  const MOLDES = { "Analisador de séries": ["entrada", "filtrar ruído", "suavizar média móvel", "estatística", "comparar com o acaso"], "Previsão": ["entrada", "suavizar média móvel", "tendência / prever"],
    "Classificador": ["entrada", "normalizar", "estatística", "classificar pelo limiar"], "Agrupador": ["entrada", "normalizar", "agrupar"], "Texto e sentimento": ["entrada", "tokenizar texto", "contar frequência", "sentimento"],
    "Ranking e melhor escolha": ["entrada", "ordenar ranking", "otimizar melhor"], "Design · paleta": ["entrada", "paleta de cores"], "Vazio": ["entrada"] };
  let passo = +(sessionStorage.getItem("pr_passo") || 0), est = JSON.parse(sessionStorage.getItem("pr_est") || '{"nome":"","prop":"","molde":"Analisador de séries","pecas":[]}');
  const salva = () => { sessionStorage.setItem("pr_passo", passo); sessionStorage.setItem("pr_est", JSON.stringify(est)); };
  if (!est.pecas.length) est.pecas = MOLDES[est.molde].slice();
  const P = ["Propósito", "Contrato (molde)", "Peças", "Provas iniciais", "Registrar"];
  let corpo = "";
  if (passo == 0) corpo = `<label>Nome</label><input id="pn" value="${esc(est.nome)}" style="width:300px"><label>Propósito (o que o motor deve fazer)</label><textarea id="pp" rows="4">${esc(est.prop)}</textarea>`;
  if (passo == 1) corpo = `<div class="grid" style="grid-template-columns:repeat(4,1fr)">${Object.keys(MOLDES).map(k => `<div class="card click" data-m="${k}" style="background:#221a15${k == est.molde ? ";border-color:#ff8a3d" : ""}"><b>${k}</b><div class="mu">${MOLDES[k].slice(1).join(" → ") || "só o contrato"}</div></div>`).join("")}</div>`;
  if (passo == 2) corpo = `<div class="mu">Ordem das etapas (setas mudam a ordem, ✕ remove):</div>${est.pecas.map((p, i) => `<div class="row" style="margin:4px 0"><span class="tag">${i + 1}</span><b style="width:220px">${esc(p)}</b><span class="chip2" data-up="${i}">↑</span><span class="chip2" data-dn="${i}">↓</span><span class="chip2" data-rm="${i}">✕</span></div>`).join("")}<div style="margin-top:8px">${BLOCOS.map(b => `<span class="chip2" data-add="${b}">＋ ${b}</span>`).join("")}</div>`;
  if (passo == 3) corpo = `<div class="vazio">Ao construir, a fábrica gera exemplos de regressão e roda automaticamente: contrato, exemplos, reprodutibilidade, entradas inválidas, desempenho e estresse. Resultado aparece no Banco de Provas.</div>`;
  if (passo == 4) corpo = `<div class="kv"><div>Nome</div><div><b>${esc(est.nome || "(sugerido)")}</b></div><div>Propósito</div><div>${esc(est.prop)}</div><div>Molde</div><div>${esc(est.molde)}</div><div>Etapas</div><div>${est.pecas.map(esc).join(" → ")}</div></div><div style="margin-top:10px"><span class="btn pri" id="registrar">Construir e registrar</span></div>`;
  $("#main").innerHTML = cabeca(`Prancheta · novo motor do zero <small>passo ${passo + 1} de 5 · ${P[passo]}</small>`, "Construir do zero: propósito → contrato → peças → provas iniciais → registrar.") +
    `<div style="display:flex;gap:6px;margin-bottom:14px">${P.map((s, i) => `<div class="click" data-p="${i}" style="cursor:pointer;flex:1;padding:8px;border-radius:9px;text-align:center;${i == passo ? "background:#3a2213;border:1px solid #ff8a3d" : i < passo ? "background:#12362f;border:1px solid #2f8f7c" : "background:#1b1512;border:1px solid #33271f"}">${i + 1}. ${s}</div>`).join("")}</div>
    <div class="card">${corpo}</div><div class="row" style="margin-top:12px"><span class="btn" id="volta">← Voltar</span><span class="btn pri" id="prox">Próximo →</span></div>`;
  const pega = () => { if ($("#pn")) { est.nome = $("#pn").value; est.prop = $("#pp").value; } salva(); };
  document.querySelectorAll("[data-p]").forEach(e => e.onclick = () => { pega(); passo = +e.dataset.p; salva(); render(); });
  $("#volta").onclick = () => { pega(); passo = Math.max(0, passo - 1); salva(); render(); }; $("#prox").onclick = () => { pega(); passo = Math.min(4, passo + 1); salva(); render(); };
  document.querySelectorAll("[data-m]").forEach(e => e.onclick = () => { est.molde = e.dataset.m; est.pecas = MOLDES[est.molde].slice(); salva(); render(); });
  document.querySelectorAll("[data-add]").forEach(e => e.onclick = () => { est.pecas.push(e.dataset.add); salva(); render(); });
  document.querySelectorAll("[data-rm]").forEach(e => e.onclick = () => { est.pecas.splice(+e.dataset.rm, 1); salva(); render(); });
  document.querySelectorAll("[data-up]").forEach(e => e.onclick = () => { const i = +e.dataset.up; if (i > 0) [est.pecas[i - 1], est.pecas[i]] = [est.pecas[i], est.pecas[i - 1]]; salva(); render(); });
  document.querySelectorAll("[data-dn]").forEach(e => e.onclick = () => { const i = +e.dataset.dn; if (i < est.pecas.length - 1) [est.pecas[i + 1], est.pecas[i]] = [est.pecas[i], est.pecas[i + 1]]; salva(); render(); });
  if ($("#registrar")) $("#registrar").onclick = async () => {
    const nos = est.pecas.map((r, i) => ({ id: "p" + i, rotulo: r })), ar = nos.slice(1).map((n, i) => [nos[i].id, n.id]);
    const r = await api("construir", { descricao: est.prop, fluxograma: { nos, arestas: ar }, nome: est.nome || null });
    sessionStorage.removeItem("pr_passo"); sessionStorage.removeItem("pr_est"); toast(`Motor ${r.contrato.nome} registrado.`); ir("provas", r.slug);
  };
  $("#insp").innerHTML = `<h3 style="margin-top:0">Novo motor</h3><div class="kv"><div>Nome</div><div><b>${esc(est.nome || "—")}</b></div><div>Molde</div><div>${esc(est.molde)}</div><div>Etapas</div><div>${est.pecas.length}</div></div>
    <h3>Checagem automática</h3><div style="line-height:1.9"><span class="${motores.some(m => m.nome == (est.nome || "").toUpperCase()) ? "er" : "ok"}">${motores.some(m => m.nome == (est.nome || "").toUpperCase()) ? "✘ nome já existe" : "✔ nome livre"}</span><br><span class="ok">✔</span> contrato vem do molde<br><span class="al">!</span> parecido com um existente? Considere a Fusão.</div>`;
};
TELAS.extrator = async () => {
  const P = await api("programas"); const sel = sessionStorage.getItem("ex_prog") || (P.programas[0] || {}).nome; const pr = P.programas.find(p => p.nome == sel);
  const res = pr && pr.resumo;
  $("#main").innerHTML = cabeca("Extrator <small>tirar motores de dentro dos programas</small>", "Lê os programas da sua pasta (somente leitura), acha os módulos que já funcionam como motor e registra cada um. O original nunca é alterado.") +
    `<div class="row" style="margin-bottom:10px"><select id="selp">${P.programas.map(p => `<option ${p.nome == sel ? "selected" : ""}>${esc(p.nome)}</option>`).join("")}</select><span class="btn" id="varrer">Varrer este programa</span><span class="btn pri" id="todos">Varrer e extrair TODOS</span></div>
    <div class="grid" style="grid-template-columns:260px 1fr"><div class="card"><h3 style="margin-top:0">Programa</h3><b>${esc(sel || "—")}</b><div class="mu" style="word-break:break-all;font-size:11px">${esc((pr && pr.caminho) || P.raiz)}</div>
    <h3>Varredura</h3>${res ? `<div class="kv"><div>Módulos</div><div>${res.total}</div><div>Linhas</div><div>${res.linhas}</div><div>Candidatos</div><div>${res.candidatos.length}</div><div>Tempo</div><div>${res.segundos}s</div></div>` : '<span class="mu">ainda não varrido</span>'}
    ${res && res.cortado ? `<div class="al" style="margin-top:6px">⚠ varredura cortada: ${esc(res.cortado)}</div>` : ""}
    <h3>Todos os programas</h3><div class="mu">${P.programas.filter(p => p.escaneado && !p.fora).length} de ${P.programas.filter(p => !p.fora).length} já varridos em ${(P.raizes || []).length} pasta(s)</div><div class="mu" style="font-size:11px;word-break:break-all">${(P.raizes || []).map(esc).join("<br>")}</div></div>
    <div class="card"><h3 style="margin-top:0">Motores encontrados</h3>${res && res.candidatos.length ? `<table><tr><th></th><th>Módulo</th><th>Faz</th><th>Acoplamento</th><th>Pronto</th></tr>${res.candidatos.map((m, i) => `<tr><td><input type="checkbox" data-arq="${esc(m.arquivo)}" checked></td><td><b>${esc(m.arquivo)}</b><div class="mu">${m.lingua} · ${m.linhas} linhas</div></td><td class="mu">${esc((m.doc || m.funcoes.slice(0, 5).join(", ")).slice(0, 110))}</td><td class="${m.ui ? "al" : "ok"}">${m.ui ? "alto (tela)" : "baixo"}</td><td><div class="bar" style="width:100px"><b style="width:${Math.min(100, m.nota * 12)}%"></b></div></td></tr>`).join("")}</table>
    <div class="row" style="margin-top:10px"><span class="btn pri" id="extrair">Extrair os selecionados</span></div>` : '<div class="vazio">Varra o programa para ver os candidatos.</div>'}</div></div><div id="todosres"></div><div id="ultima"></div>`;
  const U = await api("ultima_extracao");
  if (U) $("#ultima").innerHTML = `<div class="card" style="margin-top:10px"><h3 style="margin-top:0">Última extração geral <small class="mu">${esc(U.quando || "")}</small></h3>
    <div class="kv"><div>Programas</div><div>${U.programas.length}</div><div>Motores novos</div><div>${U.motores_extraidos}</div><div>Cópias reconhecidas</div><div>${U.copias_reconhecidas || 0}</div><div>Cortados por limite</div><div>${(U.cortados || []).length}</div><div>Erros</div><div>${(U.erros || []).length}</div></div>
    <table style="margin-top:8px"><tr><th>Programa</th><th>Módulos</th><th>Novos</th><th>Tempo</th><th></th></tr>${U.programas.filter(t => (t.extraidos || []).length || t.cortado || t.erro).slice(0, 40).map(t => `<tr><td>${esc(t.programa)}</td><td>${t.modulos ?? ""}</td><td>${(t.extraidos || []).length}</td><td>${t.segundos ?? ""}s</td><td class="${t.erro ? "er" : "al"}">${esc(t.erro || (t.cortado ? "cortado: " + t.cortado : ""))}</td></tr>`).join("")}</table></div>`;
  $("#selp").onchange = () => { sessionStorage.setItem("ex_prog", $("#selp").value); render(); };
  $("#varrer").onclick = async () => { $("#varrer").setAttribute("disabled", ""); const j = await api("varrer", { programa: sel }); toast("Varrendo " + sel + "…"); await esperar(j.trabalho); render(); };
  if ($("#extrair")) $("#extrair").onclick = async () => { const arqs = [...document.querySelectorAll("[data-arq]:checked")].map(x => x.dataset.arq); const r = await api("extrair", { programa: sel, arquivos: arqs }); toast(`${r.extraidos.length} motor(es) extraído(s).`); render(); };
  const acompanhar = async (jid) => { const t = await esperar(jid, t => { if (!$("#todosres")) return; $("#todosres").innerHTML = `<div class="card" style="margin-top:10px">Varrendo: <b>${esc(t.dados.atual || "")}</b> · ${t.dados.feitos || 0} motores novos até agora <span class="btn" id="parar" style="float:right">Parar</span><div class="bar" style="margin-top:6px"><b style="width:${t.progresso * 100}%"></b></div></div>`; $("#parar").onclick = () => api("parar", { id: jid }); }); return t; };
  const rodando = (await api("trabalhos")).filter(t => t.tipo == "extrair_todos" && t.estado == "rodando").pop();
  if (rodando) { $("#todos").setAttribute("disabled", ""); acompanhar(rodando.id).then(t => { if (location.hash == "#extrator") render(); }); }
  $("#todos").onclick = async () => { $("#todos").setAttribute("disabled", ""); const j = await api("extrair_todos", {}); const t = await acompanhar(j.trabalho); toast(`${t.resultado ? t.resultado.motores_extraidos : 0} motores extraídos ao todo.`); render(); };
  $("#insp").innerHTML = `<h3 style="margin-top:0">Como a extração funciona</h3><div class="mu" style="line-height:1.75">1. Lê os arquivos .py e .js (pula node_modules, venv, dist, backups).<br>2. Mede funções, classes, importações e se o módulo depende de tela.<br>3. Dá nota: nome de motor, muitas funções, pouco acoplamento.<br>4. Copia o módulo para dentro da fábrica e escreve o contrato inferido.<br>5. Registra no Galpão como 0.1.0 e liga no grafo (programa → motor → conceito).</div>
    <h3>Limites honestos</h3><div class="mu">O contrato inferido sai da assinatura da função principal — revise na Bancada. Módulos JavaScript ficam como fonte registrada (sem execução automática).</div>`;
};
TELAS.clonar = async () => {
  $("#main").innerHTML = cabeca("Clonar", "Cópia independente de um motor para especializar sem mexer no original. A genealogia fica no grafo.") +
    `<div class="grid" style="grid-template-columns:1fr 1fr"><div class="card"><h3 style="margin-top:0">Origem</h3>${seletor()}<h3>O que levar</h3><label><input type="checkbox" checked disabled> código, contrato e parâmetros</label><label><input type="checkbox" checked disabled> provas e exemplos</label><label><input type="checkbox" id="ld"> dados de treino</label></div>
    <div class="card"><h3 style="margin-top:0">Clone</h3><label>Nome</label><input id="cn" style="width:100%"><label>Foco</label><input id="cf" style="width:100%" placeholder="ex.: séries curtas"><div style="margin-top:12px"><span class="btn pri" id="clonar">Criar clone</span></div></div></div>`;
  ligaSel();
  $("#clonar").onclick = async () => { if (!$("#cn").value) return toast("Dê um nome ao clone."); const r = await api("clonar", { slug: atual, nome: $("#cn").value, foco: $("#cf").value, levar_dados: $("#ld").checked }); toast("Clone criado."); ir("bancada", r.slug); };
  $("#insp").innerHTML = `<h3 style="margin-top:0">Clone × versão</h3><div class="mu" style="line-height:1.75"><b style="color:#f3ece4">Versão</b>: o mesmo motor evoluindo (0.5 → 0.6).<br><b style="color:#f3ece4">Clone</b>: motor novo que nasce de outro e segue caminho próprio, com ícone e cor próprios.</div>`;
};
TELAS.fusao = async () => {
  const b0 = sessionStorage.getItem("fus_b") || (motores.find(m => m.executavel && m.slug != atual) || {}).slug;
  $("#main").innerHTML = cabeca("Fusão · dois motores em um", "O fundido roda os dois pais sobre a mesma entrada e entrega as duas leituras. Só registra se passar nas provas dos dois.") +
    `<div class="grid" style="grid-template-columns:1fr 60px 1fr;align-items:center"><div class="card">${seletor("fa", true)}</div><div style="text-align:center;font-size:40px;color:#ff8a3d">⊕</div><div class="card"><select id="fb">${motores.filter(m => m.executavel).map(m => `<option value="${m.slug}" ${m.slug == b0 ? "selected" : ""}>${esc(m.nome)}</option>`).join("")}</select></div></div>
    <div class="card" style="margin-top:12px" id="casamento"><span class="mu">carregando…</span></div>
    <div class="row" style="margin-top:12px"><input id="fn" placeholder="nome do fundido" style="width:240px"><span class="btn pri" id="fundir">Gerar motor fundido</span></div>`;
  const casa = async () => { const a = $("#fa").value, b = $("#fb").value; atual = a; sessionStorage.setItem("fus_b", b); const r = await api("casar", { a, b });
    $("#casamento").innerHTML = `<h3 style="margin-top:0">Casamento dos contratos · ${esc(r.a)} ⊕ ${esc(r.b)}</h3><table><tr><th>Campo</th><th>Vem de</th><th>Situação</th></tr>${r.linhas.map(l => `<tr><td>${esc(l.campo)}</td><td>${esc(l.vem)}</td><td class="${l.ok ? "ok" : "al"}">${esc(l.situacao)}</td></tr>`).join("")}</table>
    <div style="margin-top:8px">Compatibilidade</div><div class="bar"><b style="width:${r.compatibilidade * 100}%"></b></div><div class="mu">${pct(r.compatibilidade)}</div>`;
    if (!$("#fn").value) $("#fn").value = (r.a + "-" + r.b).slice(0, 24); };
  $("#fa").onchange = casa; $("#fb").onchange = casa; await casa();
  $("#fundir").onclick = async () => { const r = await api("fundir", { a: $("#fa").value, b: $("#fb").value, nome: $("#fn").value }); toast("Fundido criado; provas rodando."); ir("provas", r.slug); };
  $("#insp").innerHTML = `<h3 style="margin-top:0">Regras da fusão</h3><div class="mu" style="line-height:1.75">• Os dois pais continuam existindo.<br>• Parâmetros com o mesmo nome viram a_ e b_.<br>• Os exemplos dos dois pais viram provas do fundido.<br>• Programas só passam a usar o fundido se você alternar.</div>`;
};
TELAS.versoes = async () => {
  const d = await api("motor/" + atual), con = await api("conexoes"), ret = await api("retornos");
  const progs = Object.entries(con.programas).filter(([p, ms]) => ms.some(m => m.slug == atual));
  $("#main").innerHTML = cabeca(`Versões e Alternância · ${esc(d.motor.nome)}`, "Escolha a versão ativa e qual versão cada programa usa. Toda troca guarda ponto de retorno.") +
    `<div class="row" style="margin-bottom:10px">${seletor()}</div><div class="card"><h3 style="margin-top:0">Linha do tempo</h3><table><tr><th>Versão</th><th>Estado</th><th>Nota</th><th>Data</th><th></th></tr>${d.versoes.map(v => `<tr><td><b>${esc(v.versao)}</b></td><td class="${v.estado == "ativa" ? "ok" : v.estado == "candidata" ? "al" : "mu"}">${esc(v.estado)}</td><td class="mu">${esc(v.nota || "")}</td><td class="mu">${new Date(v.criado * 1000).toLocaleString("pt-BR")}</td><td>${v.estado != "ativa" ? `<span class="btn" data-at="${esc(v.versao)}" style="padding:4px 10px">Promover a ativa</span> <span class="btn" data-pv="${esc(v.versao)}" style="padding:4px 10px">Provar</span>` : ""}</td></tr>`).join("")}</table></div>
    <div class="card" style="margin-top:12px"><h3 style="margin-top:0">Quem usa qual versão</h3>${progs.length ? `<table><tr><th>Programa</th><th>Versão em uso</th><th>Alternar para</th></tr>${progs.map(([p, ms]) => { const m = ms.find(x => x.slug == atual); return `<tr><td>${esc(p)}</td><td>${esc(m.versao)}</td><td><select data-alt="${esc(p)}">${d.versoes.map(v => `<option ${v.versao == m.versao ? "selected" : ""}>${esc(v.versao)}</option>`).join("")}</select></td></tr>`; }).join("")}</table>` : '<div class="mu">Nenhum programa registrado como consumidor.</div>'}</div>`;
  ligaSel();
  document.querySelectorAll("[data-at]").forEach(b => b.onclick = async () => { await api("ativar", { slug: atual, versao: b.dataset.at }); toast("Versão " + b.dataset.at + " ativada."); render(); });
  document.querySelectorAll("[data-pv]").forEach(b => b.onclick = async () => { const j = await api("provar", { slug: atual, versao: b.dataset.pv }); toast("Provando " + b.dataset.pv + "…"); const t = await esperar(j.trabalho); await render(); if (t.resultado && t.resultado.nao_rodou) toast("As provas não rodaram: " + t.resultado.nao_rodou); });
  document.querySelectorAll("[data-alt]").forEach(s => s.onchange = async () => { await api("alternar", { programa: s.dataset.alt, slug: atual, versao: s.value }); toast(`${s.dataset.alt} agora usa ${s.value}.`); render(); });
  $("#insp").innerHTML = `<h3 style="margin-top:0">Segurança</h3><div class="mu" style="line-height:1.75">Promover exige prova aprovada daquela versão. “Voltar” desfaz em um clique e não apaga dados.</div>
    <h3>Pontos de retorno</h3>${ret.filter(r => r.estado == "aberto").slice(0, 8).map(r => { const x = JSON.parse(r.descricao); return `<div class="card" style="margin-bottom:6px;padding:8px">${esc(x.tipo)} · ${esc(x.slug)} ${x.programa ? "· " + esc(x.programa) : ""}<div class="mu">${new Date(r.quando * 1000).toLocaleString("pt-BR")}</div><span class="btn" data-volta="${r.id}" style="padding:3px 9px;margin-top:4px">↺ Voltar</span></div>`; }).join("") || '<span class="mu">nenhum</span>'}`;
  document.querySelectorAll("[data-volta]").forEach(b => b.onclick = async () => { await api("voltar", { id: +b.dataset.volta }); toast("Volta aplicada."); render(); });
};
TELAS.melhoria = async () => {
  const d = await api("motor/" + atual); const ult = JSON.parse(sessionStorage.getItem("mel_" + atual) || "null");
  $("#main").innerHTML = cabeca(`Melhoria · ${esc(d.motor.nome)}`, "Testa 3 estratégias (ajuste fino ATLAS, busca larga GÊNESIS, outra semente) e mostra só o ganho medido em dados nunca vistos.") +
    `<div class="row" style="margin-bottom:10px">${seletor("selmotor", true)}<span class="btn pri" id="buscar">Buscar melhorias</span></div><div class="card" id="props">${ult ? "" : '<div class="vazio">Clique em “Buscar melhorias”.</div>'}</div>
    <div class="card" style="margin-top:12px"><h3 style="margin-top:0">Regra de ouro</h3>Melhoria só vale se ganha em dados que o motor <b>nunca viu</b>, passa nas provas e não piora outro programa que usa o motor.</div>`;
  ligaSel("selmotor");
  const mostra = r => { if (!r.ok) { $("#props").innerHTML = `<div class="vazio">Sem como melhorar: ${esc(r.motivo)}</div>`; return; }
    $("#props").innerHTML = `<table><tr><th>Proposta</th><th>Parâmetros</th><th>Teste antes → depois</th><th></th></tr>${r.propostas.map((p, i) => `<tr><td><b>${esc(p.proposta)}</b></td><td class="mu">${esc(JSON.stringify(p.parametros))}</td><td class="${p.ganho > 0 ? "ok" : "mu"}">${pct(p.antes)} → ${pct(p.depois)}</td><td>${p.ganho > 0 ? `<span class="btn ok" data-ap="${i}" style="padding:4px 10px">Aplicar</span>` : '<span class="mu">sem ganho</span>'}</td></tr>`).join("")}</table>`;
    document.querySelectorAll("[data-ap]").forEach(b => b.onclick = async () => { const p = r.propostas[+b.dataset.ap]; const x = await api("aplicar", { slug: atual, parametros: p.parametros, nota: "melhoria: " + p.proposta }); toast("Candidata " + x.versao + " criada. Rode as provas e promova."); ir("versoes"); }); };
  if (ult) mostra(ult);
  $("#buscar").onclick = async () => { $("#buscar").setAttribute("disabled", ""); $("#props").innerHTML = '<div class="mu">buscando…</div>'; const j = await api("melhorar", { slug: atual }); const t = await esperar(j.trabalho); if (t.resultado) { sessionStorage.setItem("mel_" + atual, JSON.stringify(t.resultado)); mostra(t.resultado); } else toast(t.erro || "erro"); $("#buscar").removeAttribute("disabled"); };
  $("#insp").innerHTML = `<h3 style="margin-top:0">Motores ajudantes</h3><div class="mu" style="line-height:1.8">ATLAS · ajuste fino de parâmetros<br>GÊNESIS · busca larga por variações<br>Banco de Provas · confirma<br>Grafo · lembra o que já foi tentado</div>`;
};
TELAS.conexoes = async () => {
  const c = await api("conexoes");
  $("#main").innerHTML = cabeca("Conexões · quem usa cada motor", "Mapa programa → motores. Antes de mudar um motor, veja quem é afetado.") +
    `<div class="grid" style="grid-template-columns:1.3fr 1fr"><div class="card"><h3 style="margin-top:0">Programas → motores</h3><table>${Object.entries(c.programas).map(([p, ms]) => `<tr><td><b>${esc(p)}</b></td><td>${ms.map(m => `<span class="tag" style="cursor:pointer" data-s="${m.slug}">${esc(m.nome)} ${esc(m.versao)}</span>`).join(" ")}</td></tr>`).join("") || '<tr><td class="mu">nenhuma conexão ainda</td></tr>'}</table></div>
    <div class="card"><h3 style="margin-top:0">Exportar motor</h3><div class="kv"><div>Formato</div><div>pacote .motor (zip: código + contrato + provas + ícone)</div><div>Também</div><div>biblioteca Python (motor.py) · serviço HTTP local</div></div>
    <h3>Contrato padrão (todos os motores)</h3><div class="code">motor.json\n  nome, versao, categoria, descricao\n  entradas[]  saidas[]  parametros[]\n  capacidades[]  dependencias[]\n  exemplos[]   (provas)\n  limites      (tempo, memória, rede)\n  origem       automatico | extraido | clone | fundido</div></div></div>`;
  document.querySelectorAll("[data-s]").forEach(e => e.onclick = () => ir("bancada", e.dataset.s));
  $("#insp").innerHTML = `<h3 style="margin-top:0">Motores mais usados</h3><div class="mu" style="line-height:1.8">${c.mais_usados.map(m => `${esc(m.nome)} · ${m.n}`).join("<br>") || "—"}</div>`;
};
TELAS.grafo = async () => {
  const g = await api("grafo");
  $("#main").innerHTML = cabeca(`Grafo de conhecimento <small>${g.total_nos} nós · ${g.total_arestas} ligações</small>`, "A base da fábrica: conceitos, motores, programas, cores, símbolos, regras e palavras aprendidas. Cresce a cada uso.") + `<canvas class="grafo" id="gcv"></canvas>`;
  const cv = $("#gcv"), ctx = cv.getContext("2d"); cv.width = cv.clientWidth; cv.height = cv.clientHeight;
  const COR = { motor: "#ff8a3d", conceito: "#a78bfa", programa: "#5eead4", "design:cor": "#fcd34d", "design:simbolo": "#f472b6", "design:regra": "#94a3b8", palavra: "#64748b", capacidade: "#60a5fa", evento: "#6ee7b7" };
  const N = g.nos.map((n, i) => ({ ...n, x: cv.width / 2 + Math.cos(i) * 200 * Math.random() + 1, y: cv.height / 2 + Math.sin(i) * 200 * Math.random() + 1, vx: 0, vy: 0 })), I = Object.fromEntries(N.map(n => [n.id, n]));
  const E = g.arestas.filter(a => I[a.origem] && I[a.destino]);
  const W = cv.width, H = cv.height; N.forEach(n => { n.x = W * .1 + Math.random() * W * .8; n.y = H * .1 + Math.random() * H * .8; });
  for (let it = 0; it < 300; it++) {
    const t = 1 - it / 300;
    for (const a of N) for (const b of N) { if (a === b) continue; const dx = a.x - b.x, dy = a.y - b.y, d = Math.sqrt(dx * dx + dy * dy) + .1; if (d > 160) continue; const f = Math.min(4, 260 / (d * d)); a.vx += dx / d * f; a.vy += dy / d * f; }
    for (const e of E) { const a = I[e.origem], b = I[e.destino], dx = b.x - a.x, dy = b.y - a.y, d = Math.sqrt(dx * dx + dy * dy) + .1, f = (d - 70) * .02; a.vx += dx / d * f; a.vy += dy / d * f; b.vx -= dx / d * f; b.vy -= dy / d * f; }
    for (const n of N) { n.vx += (W / 2 - n.x) * .0015; n.vy += (H / 2 - n.y) * .0015; n.x += n.vx * t; n.y += n.vy * t; n.vx *= .5; n.vy *= .5; n.x = Math.max(14, Math.min(W - 90, n.x)); n.y = Math.max(14, Math.min(H - 10, n.y)); }
  }
  ctx.strokeStyle = "rgba(255,160,100,.18)"; for (const e of E) { ctx.beginPath(); ctx.moveTo(I[e.origem].x, I[e.origem].y); ctx.lineTo(I[e.destino].x, I[e.destino].y); ctx.stroke(); }
  for (const n of N) { const r = 3 + Math.min(10, Math.sqrt(n.peso) * 2); ctx.fillStyle = COR[n.tipo] || "#888"; ctx.beginPath(); ctx.arc(n.x, n.y, r, 0, 7); ctx.fill();
    if (["motor", "conceito", "programa"].includes(n.tipo) || n.peso > 3) { ctx.fillStyle = "#e8d5c2"; ctx.font = "11px sans-serif"; ctx.fillText(n.nome.slice(0, 22), n.x + r + 2, n.y + 4); } }
  $("#insp").innerHTML = `<h3 style="margin-top:0">O que a base sabe</h3><table>${g.estatisticas.map(s => `<tr><td><span class="dot" style="background:${COR[s.tipo] || "#888"}"></span>${esc(s.tipo)}</td><td>${s.n}</td><td class="mu">peso ${s.peso}</td></tr>`).join("")}</table>
    <h3>Como cresce</h3><div class="mu" style="line-height:1.7">• cada motor criado liga palavras → conceito (o modo automático passa a reconhecer)<br>• cada ícone reforça cor ↔ conceito<br>• cada prova e treino registra evento no motor<br>• cada extração liga programa → motor → conceito</div>`;
};
TELAS.config = async () => {
  const c = await api("config");
  $("#main").innerHTML = cabeca("Configurações", "Onde a fábrica procura seus programas e quanto ela lê de cada um.") + `<div class="card"><label>Pastas dos programas (uma por linha). Cada subpasta de cada uma vira um programa.</label>
    <textarea id="rz" rows="6" style="width:100%;font-family:monospace">${esc((c.raizes || [c.raiz_programas]).join("\n"))}</textarea>
    <div class="grid" style="grid-template-columns:repeat(3,1fr);margin-top:10px">
      <div><label>Motores por programa (máx.)</label><input id="mpp" type="number" value="${c.max_por_programa || 8}" style="width:100%"></div>
      <div><label>Tempo por programa (s)</label><input id="lim" type="number" value="${c.limite_s || 90}" style="width:100%"></div>
      <div><label>Arquivos de código por programa (máx.)</label><input id="maq" type="number" value="${c.max_arquivos || 4000}" style="width:100%"></div></div>
    <label style="margin-top:12px;display:block">Pastas PÚBLICAS (uma por linha): só os motores tirados destas vão para o repositório/GitHub. O resto fica em <code>motores_locais</code>, só neste PC.</label>
    <textarea id="rpub" rows="3" style="width:100%;font-family:monospace">${esc((c.raizes_publicas || []).join("\n"))}</textarea>
    <div style="margin-top:10px"><span class="btn pri" id="salvar">Salvar</span></div><div id="cfgmsg" class="mu" style="margin-top:6px"></div></div>
    <div class="card" style="margin-top:12px"><h3 style="margin-top:0">Base aprendida (para subir no GitHub)</h3>
    <div class="mu">Grava <code>dados/base_aprendida.json</code> com motores, versões, programas e grafo. Motores e programas de pastas privadas ficam de fora. Hoje há ${c.privados || 0} motor(es) privados.</div>
    <div style="margin-top:8px"><span class="btn pri" id="expbase">Exportar base para o repositório</span></div><div id="expmsg" class="mu" style="margin-top:6px"></div></div>`;
  $("#expbase").onclick = async () => { $("#expmsg").textContent = "Exportando…"; const r = await api("exportar_base", { so_publico: true }); if (r.erro) return $("#expmsg").innerHTML = `<span class="er">${esc(r.erro)}</span>`;
    $("#expmsg").innerHTML = `<span class="ok">● ${r.motores} motores · ${r.nos} nós · ${r.arestas} ligações · ${r.programas} programas</span><br>De fora (privados): ${r.deixados_de_fora.motores || 0} motores, ${r.deixados_de_fora.programas || 0} programas, ${r.deixados_de_fora.nos || 0} nós.`; };
  $("#salvar").onclick = async () => { const r = await api("config", { raizes: $("#rz").value, raizes_publicas: $("#rpub").value, max_por_programa: $("#mpp").value, limite_s: $("#lim").value, max_arquivos: $("#maq").value });
    $("#cfgmsg").innerHTML = r.faltando && r.faltando.length ? `<span class="er">⚠ não encontrei: ${esc(r.faltando.join(", "))}</span>` : `<span class="ok">● ${r.raizes.length} pasta(s) salvas.</span>`; toast("Salvo."); };
  $("#insp").innerHTML = `<h3 style="margin-top:0">Sobre</h3><div class="mu">MOTRIZ 0.4.2 · Douglas Corrêa Cavasso · local, sem rede. O programa instalado já traz o Python e o numpy. Só os motores em JavaScript (hoje, o DOBRAS) precisam do Node.js 22.15 ou mais novo neste PC.</div>
    <h3>Dicas</h3><div class="mu" style="line-height:1.7">A própria pasta do MOTRIZ é sempre pulada. Pastas de mídia, cache, lixeira e ambientes virtuais também. Arquivo igual em dois programas vira um motor só (o segundo programa fica ligado a ele no grafo).</div>`;
};
let rodapeEmCurso = false;
async function rodape() {
  if (rodapeEmCurso) return; rodapeEmCurso = true;
  try {
    const [fila, resumo] = await Promise.all([api("trabalhos"), api("resumo-catalogo")]);
    trabalhos = fila;
    const r = resumo.rodando;
    $("#chipfila").textContent = r + " trabalho" + (r == 1 ? "" : "s") + " rodando";
    $("#foot").textContent = "Fila: " + r + " em execução · Registro: " + resumo.motores + " motores · " + resumo.executaveis + " executáveis · " + resumo.extraidos + " extraídos · local 127.0.0.1";
  } catch (e) {
    $("#chipfila").textContent = "Estado da fila indisponível";
    $("#foot").textContent = "Registro indisponível — aguarde reconexão local";
  } finally { rodapeEmCurso = false; }
}
/* CAIN Creative Workshop 0.4.2 — additive routes; no automatic activation. */
NAV.push(["cain_sugestao","◇","Sugestão de motor"],["cain_construcao","✦","Construção criativa"]);
AULA.cain_sugestao="Cruza metadados tipados de todos os motores, verifica pais auditados e seleciona propostas por objetivo, escopo e feedback. O CAIN sintetiza a decisão simbólica; a gramática de construção é limitada.";
AULA.cain_construcao="Cria candidato fora do catálogo ativo e executa fixtures e recusas no executor MOTRIZ. A aprovação de fixture não equivale à homologação da fábrica.";
let cainProposal=null,cainLast=null,cainResult=null,cainBusy=false;
async function cainApi(route,d,nonce){
  const r=await fetch("/api/cain/"+route,d===undefined?{}:{method:"POST",headers:{"Content-Type":"application/json","X-CAIN-CSRF":nonce},body:JSON.stringify(d)});
  const j=await r.json();if(!r.ok||j.erro)throw Error(j.erro||"Resposta inválida");
  return j;
}
function cainHeader(j){
 const i=j.inventory;
 return '<div class="card"><b>Catálogo consultado (somente leitura)</b><div class="kv"><div>Motores</div><div>'+esc(i.motor_count)+'</div><div>Versões</div><div>'+esc(i.version_count)+'</div><div>Versões com metadados tipados</div><div>'+esc(i.typed_versions)+'</div><div>Repertório histórico R20/R21</div><div>'+esc(i.candidate_pool_count)+'</div><div>CAIN Node</div><div>'+ (j.node_ready?'disponível':'indisponível, instalar Node 22.15+')+'</div><div>Memória própria CAIN</div><div>'+esc(j.memory.accepted)+' AST / '+esc(j.memory.metaPlans)+' planos</div></div><div class="mu">Snapshot SHA '+esc(i.catalog_sha256.slice(0,16))+'… · dados do grafo preservados · sem pesos neurais.</div></div>';
}
function cainHistory(j){
 return '<div class="card" style="margin-top:12px"><h3>Histórico de candidatos (separado)</h3>'+ (j.history.length?j.history.slice().reverse().map(x=>'<div class="row" style="margin-top:6px"><b>'+esc(x.name)+'</b><span class="tag">'+esc(x.status)+'</span><span>'+esc(x.passed_checks)+'/'+esc(x.checks)+' fixtures</span><span class="mu">'+esc(x.path)+'</span></div>').join(""):'<div class="mu">Nenhuma construção ainda</div>')+'</div>';
}
TELAS.cain_sugestao=async()=>{
 const j=await cainApi("status"),main=$("#main");
 main.innerHTML=cabeca("Sugestão de motor · CAIN","Escopo e objetivo → análise do catálogo → propostas por compatibilidade, utilidade e deduplicação. Nenhum motor é ativado.")+cainHeader(j)+
 '<div class="card" style="margin-top:12px"><label>Escopo <select id="cain-scope"><option value="all">Todos</option><option value="series">Séries / dados</option><option value="design">Design</option><option value="audio">Áudio analítico</option><option value="general">Geral</option></select></label><label style="display:block;margin-top:8px">Objetivo / palavras de interesse <input id="cain-goal" maxlength="160" style="width:100%" placeholder="Opcional: série, paleta, sample, validação..."></label><label>Quantidade <input id="cain-limit" type="number" min="1" max="12" value="8"></label><button class="btn pri" id="cain-suggest">Analisar e sugerir</button><div id="cain-status" class="mu" role="status"></div></div><div id="cain-list"></div>'+cainHistory(j);
 $("#insp").innerHTML='<h3>Como funciona</h3><div class="mu">A gramática de composição usa somente pais puros aprovados para inspeção. O repertório R20/R21 é reuso explícito. A novidade semântica universal não é certificada. Feedback humano afeta ordenação de propostas; memória técnica permanece CAIN, não grafo.</div>';
 function paint(out){
  cainLast=out;
  if(out.status==="abstain"){$("#cain-status").textContent="Abstenção: nenhuma proposta compatível e distinta com esta consulta.";$("#cain-list").innerHTML="";return;}
  $("#cain-status").textContent=out.proposals.length+" sugestões de "+out.eligible_count+" elegíveis, "+out.queried_count+" analisadas; colisões "+out.rejections.exact_collision+", já construídas "+out.rejections.already_built+", fora escopo/objetivo "+out.rejections.scope_or_goal+", pais indisponíveis "+out.rejections.unavailable_parent+".";
  $("#cain-list").innerHTML='<div class="mu" style="margin-top:8px">CAIN: '+esc(out.cain.strategy)+' · '+esc(out.cain.used)+' unidades internas · recibo '+esc(out.cain.receipt.slice(0,12))+'… · Feedback de ordenação '+esc(JSON.stringify(out.feedback_rank))+'</div>'+out.proposals.map((p,i)=>'<div class="card" style="margin-top:10px"><h3>'+esc(p.name)+' <span class="tag">'+esc(p.family)+'</span></h3><div><b>Por quê / para quê:</b> '+esc(p.why)+'</div><div><b>Como:</b> '+esc(p.how)+'</div><div><b>Pais:</b> '+esc(p.parents.map(a=>a.slug+' v'+a.version+' ('+a.source+')').join(', ')||'repertório próprio '+p.provenance)+'</div><div class="mu">'+esc(p.reason)+' · maior similaridade lexical '+esc(p.max_catalog_lexical_similarity)+' · '+esc(p.novelty)+'</div><button class="btn" data-cain-pick="'+i+'" '+(p.buildable===false?'disabled':'')+'>'+(p.buildable===false?'Requer revisão de fonte':'Selecionar para construção')+'</button></div>').join("");
  document.querySelectorAll("[data-cain-pick]").forEach(b=>b.onclick=()=>{cainProposal=out.proposals[Number(b.dataset.cainPick)];cainResult=null;ir("cain_construcao")});
 }
 if(cainLast)paint(cainLast);

 const gen=document.createElement('section');gen.className='card';gen.style.marginTop='12px';
 gen.innerHTML='<h3>Gerar novo motor — CAIN R24 (séries numéricas)</h3><p class="mu">Combina estágios puros de pais auditados, sem receitas fixas. Gera candidato separado e testa o contrato/executor real. Nenhuma inscrição automática.</p><label>Objetivo <select id="r24-mode"><option value="aleatorio">Aleatório</option><option value="ruido">Suavização de ruído</option><option value="robusto">Robustez a extremos</option></select></label><label>Semente opcional <input id="r24-seed" type="number" min="0" max="2147483647" placeholder="aleatória"></label><button class="btn pri" id="r24-generate">Gerar e testar candidato</button><label><input type="checkbox" id="r24-auto" checked> Se sugestão de séries não tiver solução, gerar candidato R24 testado automaticamente (sem ativar)</label><div class="mu" id="r24-status" role="status"></div><div id="r24-results"></div>';
 main.append(gen);
 $("#r24-generate").onclick=async()=>{
  if(cainBusy)return;cainBusy=true;const b=$("#r24-generate"),o=$("#r24-status"),v=$("#r24-seed").value;b.disabled=true;o.textContent="Consultando catálogo e buscando sequência R24...";
  try{const r=await cainApi("gerar-r24",{mode:$("#r24-mode").value,seed:v===""?null:Number(v),confirmed:true},j.token);o.textContent=r.results.length+" candidatos; semente "+r.seed+"; duplicatas ignoradas "+r.duplicates_skipped+". Nenhuma ativação.";$("#r24-results").innerHTML=r.results.map(x=>'<div class="card"><b>'+esc(x.path.join(" → "))+'</b><div>'+esc(JSON.stringify(x.params))+'</div><span>'+esc(x.status)+' '+esc(x.passed_checks)+'/'+esc(x.checks)+'</span>'+(x.status==="approved_fixture"?'<a class="btn" href="/api/cain/geracao-pacote?id='+encodeURIComponent(x.recipe_sha)+'" download>Baixar .motor</a> <button class="btn" data-r24-use="'+esc(x.recipe_sha)+'">Útil</button> <button class="btn" data-r24-not="'+esc(x.recipe_sha)+'">Não útil</button>':'')+'</div>').join("");
   for(const [selector,rating] of [["[data-r24-use]","useful"],["[data-r24-not]","not_useful"]])for(const button of gen.querySelectorAll(selector))button.onclick=async()=>{try{const id=button.getAttribute(rating==="useful"?"data-r24-use":"data-r24-not");await cainApi("feedback-r24",{recipe_sha:id,rating},j.token);button.disabled=true;o.textContent="Feedback de preferência CAIN separado gravado.";}catch(e){o.textContent=e.message;}};
  }catch(e){o.textContent=e.message;}finally{cainBusy=false;b.disabled=false;}
 };


 $("#cain-suggest").disabled=cainBusy;
 $("#cain-suggest").onclick=async()=>{
  if(cainBusy)return;cainBusy=true;let b=$("#cain-suggest"),o=$("#cain-status");b.disabled=true;o.textContent="Consultando catálogo e sintetizando decisão CAIN...";
  try{const scope=$("#cain-scope").value;const out=await cainApi("sugerir",{scope,goal:$("#cain-goal").value,limit:Number($("#cain-limit").value)},j.token);paint(out);if(out.status==="abstain"&&scope==="series"&&$("#r24-auto").checked)setTimeout(()=>$("#r24-generate")?.click(),0);}
  catch(e){o.textContent="Aguardando / recusado: "+e.message;}
  finally{cainBusy=false;b.disabled=false;}
 };
};
TELAS.cain_construcao=async()=>{
 const j=await cainApi("status"),main=$("#main");
 main.innerHTML=cabeca("Construção criativa · CAIN","Somente códigos gerados a partir de gramática auditada ou repertório comprovado. Teste real de fixture e casos negativos. Sem inscrição/ativação automática.")+cainHeader(j)+
 (cainProposal?'<div class="card" style="margin-top:12px"><h3 id="cain-selected">'+esc(cainProposal.name)+'</h3><p>'+esc(cainProposal.why)+'</p><p>'+esc(cainProposal.how)+'</p><label><input type="checkbox" id="cain-confirm"> Confirmo construir candidato isolado e executar fixtures sintéticas</label><div><button class="btn pri" id="cain-build" disabled>Construir candidato e provar</button> <button class="btn" id="cain-back">Voltar às sugestões</button></div><div id="cain-build-status" class="mu" role="status"></div></div>':'<div class="card" style="margin-top:12px">Selecione primeiro uma proposta. <button class="btn pri" id="cain-back">Ir para sugestões</button></div>')+
 '<div id="cain-build-result"></div>'+cainHistory(j);
 $("#insp").innerHTML='<h3>Segurança</h3><div class="mu">Nenhum código de origem não auditada, nenhum acesso à rede, sem clonagem de mídia, sem registrar automaticamente candidatos. Modo separado em dados/cain_criativo. Estado de fixture não substitui Banco de Provas.</div>';
 $("#cain-back").onclick=()=>ir("cain_sugestao");
 function paint(x){
  cainResult=x;let r=x.record,p=x.proof;
  $("#cain-build-result").innerHTML='<div class="card" style="margin-top:12px"><h3>Prova local: '+esc(r.status)+'</h3><div><b>'+esc(r.passed_checks)+'/'+esc(r.checks)+'</b> fixtures; não homologado, não ativado.</div><div class="mu">Recibo '+esc(r.receipt)+' · candidato '+esc(r.path)+'</div><pre class="code">'+esc(JSON.stringify(p.checks,null,2))+'</pre>'+
  (x.download_ready?'<a class="btn" id="cain-download" href="/api/cain/pacote?id='+encodeURIComponent(r.proposal_id)+'" download>Baixar candidato .motor</a> ':'')+
  '<button class="btn" id="cain-useful">Útil</button> <button class="btn" id="cain-not-useful">Não útil</button><div id="cain-feedback-status" class="mu" role="status"></div></div>';
  for(const [id,val] of [["cain-useful","useful"],["cain-not-useful","not_useful"]]){
   $("#"+id).onclick=async()=>{try{await cainApi("feedback",{proposal_id:r.proposal_id,rating:val},j.token);$("#cain-feedback-status").textContent="Feedback gravado apenas para ordenação posterior.";$("#cain-useful").disabled=true;$("#cain-not-useful").disabled=true;}catch(e){$("#cain-feedback-status").textContent=e.message;}};
  }
 }
 if(cainResult)paint(cainResult);
 if(!cainProposal)return;
 const b=$("#cain-build"),check=$("#cain-confirm");
 check.onchange=()=>b.disabled=!check.checked||cainBusy;
 b.onclick=async()=>{if(!check.checked||cainBusy)return;cainBusy=true;b.disabled=true;$("#cain-build-status").textContent="Construindo pacote isolado e testando com executor MOTRIZ...";
  try{paint(await cainApi("construir",{proposal_id:cainProposal.id,confirmed:true},j.token));$("#cain-build-status").textContent="Prova concluída.";}
  catch(e){$("#cain-build-status").textContent="Aguardando / recusado: "+e.message;}
  finally{cainBusy=false;b.disabled=!check.checked;}
 };
};



/* Supermotor serial tipado + fila de experiências, R1. */
NAV.push(["supermotor_serial","⛓","Supermotor / Mineração"]);
AULA.supermotor_serial="Três estágios especializados, ordem tipada, detecção e abstenção; fila persistente por SHA; candidato sem ativação.";
TELAS.supermotor_serial=async()=>{
 const main=$("#main"),state=await (await fetch("/api/supermotor/status")).json();
 const stages=state.stages.map(x=>x.slug);
 const options=stages.map(x=>'<option value="'+esc(x)+'">'+esc(x)+'</option>').join("");
 main.innerHTML=cabeca("Supermotor serial · proveniência","Selecione três motores especializados e valide as interfaces. Resultado não ativa nem escreve sobre os programas.")+
 '<div class="card"><h3>Estágios R1</h3>'+state.stages.map((x,i)=>'<div><b>'+esc(i+1)+' · '+esc(x.slug)+'</b> <span class="tag">'+(x.proved?'prova anterior':'pendente')+'</span><div class="mu">'+esc(x.input)+' → '+esc(x.output)+'</div><select class="serial-stage">'+stages.map((s,j)=>'<option '+(i===j?'selected':'')+' value="'+esc(s)+'">'+esc(s)+'</option>').join('')+'</select></div>').join("")+
 '<button id="serial-prepare" class="btn pri">Validar e salvar candidato</button> <button id="serial-inbox" class="btn">Importar fila local</button> <button id="serial-p0" class="btn">Selecionar P0</button> <button id="serial-graph" class="btn">Importar grafo consultivo</button><div id="serial-state" class="mu" role="status"></div></div>'+
 '<div class="card"><h3>Processar fila autonomamente</h3><label>Modo <select id="processor-mode"><option value="auditado">Pacotes auditados</option><option value="triagem">Triagem metadata</option><option value="series-r24">CAIN R24 · séries (fontes fixadas)</option></select></label> <label>Lote <input type="number" value="1" min="1" max="3" id="processor-batch"></label><label>Semente R24 <input type="number" id="processor-seed" min="0" max="2147483647" placeholder="aleatória"></label><button id="processor-start" class="btn pri">Processar fila</button><button id="processor-pause" class="btn">Pausar</button><button id="processor-resume" class="btn">Retomar</button><div id="processor-status" class="mu" role="status"></div><label><input type="checkbox" id="processor-bim" '+(state.bim_authorized?'checked':'')+'> Autorizar supervisão BIM (auditado, lote 1, sem publicar)</label><hr><h4>Campanha limitada BIM</h4><label>Modo <select id="campaign-mode"><option value="triagem">Triagem metadados</option><option value="series-r24">CAIN R24</option></select></label> <label>Lote <input type="number" id="campaign-batch" value="1" min="1" max="3"></label> <label>Máximo de lotes <input type="number" id="campaign-max" value="3" min="1" max="10"></label> <label>Minutos <input type="number" id="campaign-min" value="15" min="1" max="60"></label> <label>Sementes exclusivas R24 <input id="campaign-seeds" placeholder="inteiros separados por vírgula"></label><button id="campaign-authorize" class="btn">Autorizar campanha limitada</button><button id="campaign-disable" class="btn">Desautorizar</button><div id="campaign-status" role="status"></div></div>'+
 '<div class="card"><h3>Teste de contexto (JSON)</h3><textarea id="serial-input" rows="10" style="width:100%"></textarea><button class="btn pri" id="serial-run">Analisar sem efeitos</button><pre id="serial-result"></pre><div id="serial-download"></div></div>'+
 '<div class="card"><h3>Fila de experiências</h3><div>'+Object.entries(state.queue.counts).map(([k,v])=>'<span class="tag">'+esc(k)+': '+esc(v)+'</span>').join(' ')+'</div><div class="mu">Recibos SHA: '+esc(state.queue.event_count)+' eventos; conteúdo consultivo não é código homologado.</div><table><tr><th>Rótulo</th><th>Estado</th><th>Prioridade</th><th>SHA</th></tr>'+state.queue.sample.map(x=>'<tr><td>'+esc(x.label)+'</td><td>'+esc(x.state)+'</td><td>'+esc(x.priority)+'</td><td>'+esc(x.id.slice(0,12))+'</td></tr>').join('')+'</table></div>';
 $("#serial-input").value=JSON.stringify({contexto:{tipo:"inventario-motriz",origem:"proprio",autorizado:true,protegido:false},catalogo:[],pacotes:[],publicado:[],evidencias:{}},null,2);
 const call=async(route,d)=>{const r=await fetch("/api/supermotor/"+route,{method:"POST",headers:{"Content-Type":"application/json","X-CAIN-CSRF":state.token},body:JSON.stringify(d)});let j=await r.json();if(!r.ok)throw Error(j.erro||"Falha");return j;};
 const chosen=()=>Array.from(document.querySelectorAll(".serial-stage")).map(x=>x.value);
 $("#serial-prepare").onclick=async()=>{const b=$("#serial-prepare");b.disabled=true;$("#serial-state").textContent="Provas nativas e registro candidato…";try{let j=await call("preparar",{confirmed:true,stages:chosen()});$("#serial-state").textContent="Candidato salvo, sem ativação: "+JSON.stringify(j.proofs);$("#serial-download").innerHTML='<a class="btn" href="/api/baixar?arquivo='+encodeURIComponent(j.package)+'">Pacote .motor</a> <a class="btn" href="/api/baixar?arquivo='+encodeURIComponent(j.evidence)+'">Receita + grafo + provas</a>';}catch(e){$("#serial-state").textContent=e.message;}finally{b.disabled=false;}};
 $("#serial-run").onclick=async()=>{const b=$("#serial-run");b.disabled=true;try{let j=await call("analisar",{stages:chosen(),dados:JSON.parse($("#serial-input").value)});$("#serial-result").textContent=JSON.stringify(j,null,2);}catch(e){$("#serial-result").textContent=e.message;}finally{b.disabled=false;}};
 $("#serial-inbox").onclick=async()=>{try{const j=await call("importar-fila",{confirmed:true});toast("Fila: "+j.added+" entradas novas, "+j.duplicates+" duplicadas");ir("supermotor_serial");}catch(e){$("#serial-state").textContent=e.message;}};
 const paintProc=j=>{let x=j.processor;$("#processor-status").textContent=x.state+" · "+(x.current||"sem tarefa")+" · "+x.completed.length+" tarefas · "+(x.reason||"");if(j.campaign){const c=j.campaign;$("#campaign-status").textContent=c.status+" · "+c.remaining+" lotes restantes · "+(c.manual_paused?"pausa manual":"")}};paintProc({processor:state.processor});
 const processCall=async(route,d)=>{try{const j=await call("processor/"+route,d);if(j.processor)paintProc(j);}catch(e){$("#processor-status").textContent=e.message;}};
 $("#processor-start").onclick=()=>{let mode=$("#processor-mode").value,d={confirmed:true,mode,batch_size:Number($("#processor-batch").value)};if(mode==="series-r24"&&$("#processor-seed").value!=="")d.seed=Number($("#processor-seed").value);processCall("start",d);};
 $("#processor-pause").onclick=()=>processCall("pause",{confirmed:true});
 $("#processor-resume").onclick=()=>processCall("resume",{confirmed:true});
 $("#processor-bim").onchange=async e=>{try{await call("processor/bim-authorize",{confirmed:true,enabled:e.target.checked});}catch(x){$("#processor-status").textContent=x.message;}};
 $("#campaign-authorize").onclick=()=>{let mode=$("#campaign-mode").value;let seeds=$("#campaign-seeds").value.trim();if(!confirm("Autorizar somente o modo e orçamento indicados, sem publicação automática?"))return;processCall("campaign-authorize",{confirmed:true,enabled:true,mode,batch_size:Number($("#campaign-batch").value),max_batches:Number($("#campaign-max").value),max_minutes:Number($("#campaign-min").value),seeds:seeds?seeds.split(",").map(s=>Number(s.trim())):[]});};
 $("#campaign-disable").onclick=()=>processCall("campaign-authorize",{confirmed:true,enabled:false});
 const pTimer=setInterval(async()=>{if(tela!=="supermotor_serial"||!$("#processor-status")){clearInterval(pTimer);return;}try{let j=await (await fetch("/api/supermotor/processor/status")).json();paintProc(j);}catch(e){clearInterval(pTimer);}},2500);
 $("#serial-graph").onclick=async()=>{try{const j=await call("processor/importar-grafo",{confirmed:true});toast("Grafo consultivo: "+j.nodes_added+" nós, "+j.edges_added+" relações, zero peso aprendido");}catch(e){$("#serial-state").textContent=e.message;}};
 $("#serial-p0").onclick=async()=>{try{let j=await call("selecionar-p0",{confirmed:true});toast("Seleção P0: "+j.selected+" metadados");ir("supermotor_serial");}catch(e){$("#serial-state").textContent=e.message;}};
 $("#insp").innerHTML='<h3>Regras do Supermotor</h3><div class="mu">Três etapas, contrato tipado, hashes de proveniência, nenhuma alteração de programas ou ativação; decisão declara evidência e exige revisão humana. As etapas da fila registram recibos, não transformam um arquivo em motor por contagem.</div>';
};

nav(); render(); rodape(); setInterval(rodape, 2500);
