# R08 — HEUREKA 0.8.0-alpha.1 (candidata, não release)

## Distribuição científica e segurança operacional
- O executável congelado mantém o NumPy offline e o mesmo banco SQLite.
- O instalador Windows proposto carrega um CPython 3.12.10 x64 privado, em `science_runtime`, separado do interpretador pessoal. O arquivo de CPython é baixado do python.org e validado por SHA-256 fixado; as dependências Python são fixadas em `installer/science-win.lock`.
- PySR, PySINDy e DoWhy são invocados por protocolo JSON local, em subprocesso limitado por tempo. Não é permitido fornecer comandos ou caminhos de executável pela interface HTTP.
- PySR precisa preparar Julia em cache do usuário na primeira escolha nativa/automática; pode necessitar de internet. Em modo NumPy nada disso acontece. O resultado indica o motor e a versão efetivamente usados. Erros de identificação causal não acionam fallback.
- Execute `HEUREKA.exe --native-status` para verificar presença do runtime; `--native-self-test` executa três experimentos sintéticos estritos (sem fallback).
- Inventário de terceiros acompanha o runtime, mas não equivale a auditoria de licenças concluída.

## Atualização e recuperação
`HEUREKA.exe --stage-update CAMINHO.exe SHA256_OFICIAL NOVA_PASTA` copia e revalida o instalador, cria snapshot SQLite íntegro e grava o manifesto de preparação. A pasta deve ser nova. O usuário confere o hash do canal oficial, encerra a aplicação e executa manualmente o novo instalador; não há execução silenciosa nem assinatura digital implementada. Guarde o instalador anterior para rollback. `--restore-copy SNAPSHOT NOVO_BANCO SHA256` só restaura para um novo destino.
A CI foi configurada para baixar e verificar o instalador V0.7 aprovado, instalar, atualizar para V0.8, executar três testes científicos no programa instalado, reinstalar, desinstalar e reinstalar V0.7 sem alterar o banco. A configuração não comprova aprovação enquanto os jobs não terminarem.

## Evidência inicial
Regressão local: 47 testes descobertos, 44 aprovados e 3 nativos separados (opt-in), nenhuma falha. Testes de protocolo são fixtures operacionais e não experimentos científicos.
As 24 bancadas anteriores permanecem; este incremento não completa os 28 motores previstos nem as integrações com os outros produtos.
A distribuição estável candidata permanece V0.7.0-alpha.1 até a confirmação da CI. Não substituir o instalador aprovado pela R08 sem evidência.

## Execução local dos três motores privados
12/12 testes do roteamento e motor (3 nativos, 9 de contratos) aprovados. O processo privado em Linux, sem fallback, produziu PySR 2.7.3: x+x+x+2, RMSE 0; PySINDy 2.1.0: RMSE 5,49228e-6; DoWhy 0.14: efeito 3,0403132 (referência 3). Log: docs/logs/R08-private-native.txt. Primeira preparação Julia no cache isolado: 199,2 s. Esse runtime Linux usa o Python local para verificar o protocolo; não comprova a distribuição Windows embutida.
