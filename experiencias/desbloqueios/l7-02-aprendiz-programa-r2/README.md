# L7-02 R2 — botão nativo do RIP aciona candidato finito

Continuação de a424147a12dbc443fd2a2036230459214633b43d. Esta rodada elimina a troca manual de recibo **para um único fixture sintético**, não a lacuna de geração irrestrita. No RIP candidato, o Dossiê Multimídia recebe referência textual autoral exata (69 bytes, SHA f171aa7bdfcfefe12ed03283aab99f0d5416dce4147f55e032044515c33c3681), registra o projeto, exige confirmação e oferece o botão “Gerar e verificar programa finito pelo RIP”. Ele chama IPC com id fechado; o processo principal aciona somente a operação autenticada e loopback do New API. O serviço usa as mesmas fontes pinadas de APRENDIZ e quatro Fábricas da prova R1 e emite um programa finito específico. Não aceita código ou comandos na entrada. O resultado fica no perfil isolado com SHA e recibo do **mesmo projeto** (não é um recibo externo separado). O card permanece incompleto, sem instalar ou ativar.

## Evidência real

- Electron local 39.8.10, janela oculta, perfil separado, renderer isolado/sandbox, bloqueio de rede externa. Dossiê real `project-brief.html` e seleção de arquivo sintético por automação de teste. Seletor nativo de pasta substituído apenas no harness para apontar a área descartável; confirmar booleano no UI. Captura `proof-after.png` é real, não mockup.
- 14 controles UI/IPC/registro aprovados, incluindo rejeição sem confirmação, projeto diferente, três cards legados preservados, uma entrada persistida, SHA do arquivo gerado, segunda ação idempotente, zero pedidos de rede no renderer. Três controles negativos HTTP (401 sem Bearer, 422 referência errada e campo code extra).
- Uma execução real do servidor New API pinado: queued → running → completed. Token efêmero criado em memória, não exportado. 4 verificações de fábricas, sem promover sincronização total.
- Novo domínio sintético catalogue, seed fixo 61103, 110 treino / 57 validação / 217 reserva: 5 sucessos exatos, 212 recusas corretas, zero falso aceite em ambos os modelos. Não houve ganho nessa reserva; guardas no planejador corrigiram o caso bloqueado em que o APRENDIZ original propunha plano inválido.
- Programa gerado: 128 estados exaustivos, 8 sucessos / 120 abstidos corretamente, 4 inválidos abstidos; verificação em Python -I -S -B por predicado independente, não contra a própria resposta do candidato. SHA fonte e39d1c0c976c4ccf5c52aac4c9d03f3127ce8c7225f284862b210ed3c6ba5e2d.
- `proof-r2.json` contém apenas evidência sintética e IDs efêmeros de jobs, sem segredo/perfil/caminho pessoal.

## Reproduzir (sem alterar programa instalado)

Prepare nova pasta de trabalho em disco E: contendo cópia isolada do RIP candidato cumulativo R1 a587c4aa/32de8d2 (pastas src, dependências Node necessárias), e Electron 39.8.10 oficial em electron/. Copie `run-r2.py`, `ui-test.cjs` e `planner_program.py` do diretório R1 para raiz de trabalho (o planner permanece byte idêntico). Execute `prepare_pins.py --github-root <checkouts-próprios> --native <workspace>/native` do R1. Com Python e NumPy locais, aplique `python apply-rip-patch.py --workspace <workspace>` deste diretório; o script recusa bases diferentes, verifica SHA antes das alterações e inclui finite-controller-r2.cjs. Execute `python -B <workspace>/run-r2.py`. Perfil de teste deve estar ausente. Não use perfil de produção. O harness não depende de n8n, nenhum serviço é exposto, e a execução dos programas é limitada à emissão autoral finita.

## Limite

Não interpreta referência livre nem cria código geral. O SHA do anexo só admite o fixture interno; **não** é prova de aprendizagem multimodal, engenharia geral, autonomia irrestrita ou de todo o Megazord. A funcionalidade foi testada em cópia candidata local, não integrada na instalação oficial. Próxima etapa: contrato de dados finitos declarado pelo usuário, não código arbitrário, validado e com recusa explícita; somente depois ampliar domínios.
