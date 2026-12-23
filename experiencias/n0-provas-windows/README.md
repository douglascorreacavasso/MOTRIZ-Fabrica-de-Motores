# MOTRIZ — recibo candidato Nível 0 (Windows)

Aprendizagem e metodologia; ramo de estudo. Sem instalação, ativação, ZIP, arquivos privados, banco/árvore original, modelos ou código de terceiros. Os 36 motores fornecidos não foram copiados ao GitHub neste registro. Nenhuma nova ligação a programa produtivo. O teste de gate/guard (8/8 unitários) é código próprio portável e não muda o executor principal.

## Evidência verificável
- MOTRIZ Federação 0.5.1 candidato instalado em modo de leitura dos perfis (610 IDs e 680 contratos); 0.5.0 fonte real da bancada usada em perfil novo. Dedupe 130 nomes: 20/20 edição 0.4 presentes, 74/74 edição 0.5 presentes, 36 N0 ausentes antes do registro. Não confundir dedupe nominal com equivalência semântica.
- 46/46 arquivos externos com SHA256 conferido. Inventário de 67.386 entradas e 11.555 fontes potencialmente suportadas pelo parser; amostra local limitada de 3.137 arquivos (44.022.524 bytes), sem executar ou extrair arquivos terceiros como motores. Fonte MOTRIZ extrator estático realmente varreu 46/46, 3.128 módulos, 217 candidatos (212 Python e 5 JavaScript), não motores executáveis. Ozz/Recast sem módulo efetivo devido à ausência de C/C++ no parser; manter como estudo de metadados.
- 36/36 motores autorais N0 existentes no pacote registrado como CANDIDATOS no perfil separado. Auditoria AST de 100 arquivos Python, guardas de leitura/escrita/rede/processo reforçadas somente no executor isolado. Zero ativações.
- Primeira prova Windows: 2/36 aprovados e 34 bloqueados por NumPy indisponível em Python -I. Dependência instalada copiada somente para área de teste independente após verificação RECORD de 946 arquivos, 41.920.228 bytes. Sem ativar site-packages global, sem instalação adicional, sem relaxar guardas. OPENBLAS_MAIN_FREE=1 fornecido só ao processo porque NumPy verificado usa essa chave interna, sem permissão geral para putenv. Fixture voltou soma6 e versão2.5.5. Negativos de leitura externa, gravação e processo mantidos bloqueados.
- Rerun 34/34 aprovados, total FINAL 36/36 e **216/216 provas nativas** (contrato, exemplos, reprodutibilidade, inválidas, desempenho, estresse 300 chamadas). Histórico completo preserva 70 provas, incluindo 34 bloqueios iniciais. Os 36 permanecem candidatos, zero ativos.

## Fábricas e aprendizagem
- Regras: a regra antiga de prever módulo isolado teve 67% no teste e foi rejeitada. Não ensinar regra reprovada como verdade.
- Fórmulas: lei cúbica da viga observada; na queda família errada, não extrapolar sem dados discriminantes.
- Receitas: rota módulo puro de oito passos, execução complementar em fixture própria isolada, 8/8 etapas, 6/6 provas nativas, 103/103 verificações independentes, rollback/idempotência. Rota de nove passos permanece simulada.
- Metacognição: evidência histórica 66,7% confirmação e nenhuma abstensão; não declarar corrigida sem nova prova. Reusar CERTEZA/ORÁCULO existentes antes de propor duplicata.
- Grafo isolado: 214→439 nós e 269→490 arestas; 217 SHA únicos como observações estáticas e quatro eventos de aprendizado de Fábricas. Não renomear candidatos como motores ativos.
- Entrada/saída observadas pelos contratos nativos: SENDA achou caminho em malha sintética; CARRASCO encontrou contraexemplo x=[100] à regra sum(x)<100; SONDA gerou testes de contrato de API sintética sem enviar requisições; VIGÍLIA analisou série sintética; OLHEIRO parseou HTML de fixture local. Recibos detalhados mantidos na área autorizada.

## Gates
1. N0: 46 SHA, 46 estudos reais, 36 contratos e provas locais, evidência de licença, nenhum ativo; catálogo/fingerprints deduplicados.
2. L1: primeiro GÊNESIS (pyribs, POET, TeachMyAgent), baseline e integração real isolada; não pular ordem.
3. L2: subprogramas e composição por contrato testada; L3: novos motores só após dedupe semântico; L4: capacidades integradas e fallback; L5: regressão por programa; L6: ecossistemas com fronteiras e dados autorizados; L7: topologia de interação verificável.
Nenhuma camada é automaticamente promovida por este recibo. O código de guarda não é sandbox de nível SO e não deve executar código hostil. Somente motores autorais auditados e dados sintéticos.
