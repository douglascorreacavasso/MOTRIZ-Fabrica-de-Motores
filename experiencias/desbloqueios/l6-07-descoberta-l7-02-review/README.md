# L6-07 Laboratório de descoberta / L7-02 laudo parcial
Integra a descoberta numérica real da Fábrica de Fórmulas (conjunto de famílias delimitado, advanced=False) com HEUREKA v1.0.0 fallback quadrático como baseline real; usa L5-31 e L5-01 registrados no MOTRIZ, DIAFRAGMA e MÉTRON. O pipeline de proposta recebe somente treino, congela as duas fórmulas e suas impressões digitais antes de adjudicar nos holdouts externos. As expressões são interpretadas numericamente por AST matemático restrito, não executadas como código de programa. Não chama PySR/DoWhy/Julia, construir/ativar, geração ou execução de programas.

## Experimento refutável
48 posições de x novas por família, partições fixas intercaladas, referências independentes math.sin/sqrt/exp e recíproca; quatro seeds congeladas 7200–7203. Os dois motores recebem as mesmas linhas de treino; têm procedimentos internos próprios. A hipótese é que a família ampliada recupera as quatro leis conhecidas e refuta a função degrau, sem selecionar pelo holdout externo.
| Família | HEUREKA RMSE teste externo | Fórmulas RMSE teste externo | Revisão |
|---|---:|---:|---|
| seno | 0.109239 | 8.11e-16 | candidato |
| raiz | 0.100830 | 1.62e-15 | candidato |
| recíproca | 2.103893 | 6.45e-16 | candidato |
| exponencial | 1.242347 | 4.96e-15 | candidato |
| degrau | 1.522017 | 1.492774 | refutado |
Os quatro candidatos passam validação independente e revisão real L5-31; HEUREKA baseline falha nesses quatro casos. Degrau não recebe manifesto; cruzamento de grupo bloqueado por DIAFRAGMA antes da descoberta. 9/9 checks, três candidatos registraram 6/6 provas cada em perfil de laboratório, nenhuma ativação e catálogo/grafo preservado durante descoberta. Resultados numéricos sintéticos não comprovam lei científica, extrapolação, causalidade ou generalização universal.

## L7-02
Laudo usa gate original da árvore. L5-31 e L6-07 agora têm evidência fresca e escopo limitado; L6-03 RIP continua bloqueante (prova anterior somente serialização de esquema). 9/9 checks da transferência incluindo rejeição de recibo adulterado/ausente e quatro hashes de manifestos. O estado continua **blocked_main**, sem homologação ou criação de programa.
## Proveniência e reprodução
Setup usa fonte Fórmulas pinada e HEUREKA v1.0.0 com hashes LF, extrai apenas funções matemáticas e reutiliza códigos próprios registrados previamente; todos os arquivos dos pré-requisitos são comparados aos pins. Os arquivos fonte originais não republicados. Usar workspace autorizado, NumPy já comprovado, MOTRIZ 0.5.0 de laboratório com guard intacto, diretórios relativos das evidências anteriores; executar setup, provar, review-l7-02 em perfil separado. Não adquirir ou executar código externo/gerado. Os hashes raw locais da cadeia são reportados separadamente no laudo.
