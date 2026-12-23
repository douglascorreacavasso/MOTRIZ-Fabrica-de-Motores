# L7-02 — APRENDIZ + quatro Fábricas + programa finito (candidato)

Complemento independente à matriz imutável 61d0887b48b44a091b49d41c8a19f1086aef3f78. Não altera seus gates nem soma provas parciais como homologação. A reserva APRENDIZ apontada na auditoria era uma experiência de indução de ações booleanas, distinta da sequência/timestamps L3-07, da rota L5-01, do desempate L5-31 e da descoberta de fórmulas L6-07 anteriores.

## Ganho e falha real

18 famílias/seeds sintéticos congelados, 3 ações e universo de 7 fatos; treino, validação e teste disjuntos por estado e ação. O APRENDIZ original p_ver aprende a conjunção total de literais presentes/ausentes em todos os sucessos; pode abster por correlações incidentais. O candidato usa os efeitos aprendidos pela fonte nativa, minimiza a conjunção por sucessos/falhas do treino e conserva impedimentos. Hipóteses mínimas competidoras implicam abstenção; exige validação sem falsa aceitação e pelo menos uma confirmação por ação antes de propor plano. A avaliação reservada não reescolhe propostas. Teste adicional de guardas confusas verifica abstenção.

- 3.660 transições reservadas: 468 sucessos possíveis, 3.192 falhas.
- Baseline nativo 384/468 sucessos exatos, 84 abstenções de sucesso, 0 falsos aceites.
- Candidato 468/468, 0 abstenções de sucesso, 0 falsos aceites; 3.192 falhas abstidas. Resultado em modelos conjuntivos artificiais, não universal.
- Defeito específico confirmado: o motor APRENDIZ original elimina do plano todo impedimento que não também seja um efeito acrescente. Em 18/18 estados bloqueados produziu plano cujo replay pelo oráculo sintético falha. O planejador nativo Fábrica de Receitas, chamado com os impedimentos recuperados, retornou 0/18 planos inválidos bloqueados. 18/18 planos bons validados. Não se alterou o motor original ou sua ativação.

## Corredor completo restrito

1. RIP candidato real, IPC/preload/renderer em perfil separado: registro queued, dedupe, conserva 3 casos originais.
2. Adaptador manual explícito valida SHA da entrada/recibo; New API fonte autenticada e loopback, operação unicamente escolhida entre três famílias sintéticas. Recusa sem token, modelo desconhecido e campo de código extra; três jobs concluídos.
3. Fontes pinadas APRENDIZ, Fábricas de Regras (grafo 5 nós e 4 arestas), Receitas v31/v32 (aprendizado, replanejamento e conformidade), Fórmulas (interpretação e conferência de fórmula já conhecida, 5/5 MAE0), Metacognição (tokenização léxica, não inferência neural). Não é repetição de descoberta simbólica.
4. Emissão de três programas Python autorais por template fixo de estados booleanos, sem eval, shell, rede ou manipulação de arquivos. Entrada arbitrária não cria código; configurações vêm somente das fixtures internas pré-definidas. Código/recibo com SHA. Subprocessos isolados com Python -I -S -B testaram 384/384 estados (128/família), incluindo 64 sucessos e 320 recusas corretas, mais 6/6 entradas inválidas. 25 verificações no corredor.
5. Resultado external-verified separado, registrado no mesmo RIP via IPC real, dedupe e 3 casos preservados. A própria execução autônoma pelo RIP ainda pendente, sem falsificar aprendizado irrestrito.

## Reproduzir

Se possuir as fontes locais pinadas dos repositórios indicados, execute prepare_pins.py com --github-root e --native (nova pasta local); source-pins.json traz blob+SHA256. Este preparador não usa rede e extrai só os módulos e funções necessários. Em workspace separado copie o pedido/recibo sintético, configure MOTRIZ_CANDIDATE_WORKSPACE e RIP_CANDIDATE_SOURCE (RIP candidato cumulativo a587c4aa / 32de8d2), execute rip-harness.cjs com Electron oficial já disponível localmente. Use PYTHONPATH apontando à pasta native; prove_api.py recebe o workspace e executa benchmark, New API, geração e provas. O recibo de resultado liga SHA de proof.json; depois execute o harness com --result. As provas são offline exceto HTTP loopback, os tokens são de sessão efêmeros e não constam deste material. Os arquivos gerados são fixtures sintéticas benignas, não instaladores. Não publicar perfis, dados de usuário ou cópias de fonte externa. Não ativar sem revisão separada.

## Limites

L7-02 inteiro continua parcial: programas de estado finito, não engenharia de software geral, integração de todos os motores, automação autônoma RIP, atualização de programas em uso, metacognição neural, física, NERAEL ou FORJA. Não usar para decisões reais.
