# Oficina de Fábrica — lacunas inspiradas em RoboDK (R1)

Escopo exclusivamente virtual, civil e industrial. RoboDK 6.2.6 foi encontrado no C: (metadados da instalação e de diretórios), sem consultar licenças/credenciais, acionar simulador, abrir modelos ou copiar arquivos proprietários. Catálogo de seleção já preparado no E: registra 91 itens, entre estes 11 esteiras, 12 estações, duas ferramentas de troca, sensores/visão e calibração. Metadados de referências, não arquivos de fabricação. Nenhum modelo incluído.

Referências públicas de conceitos: [API](https://robodk.com/doc/en/PythonAPI/intro.html), [eventos de simulação e manipulação](https://www.robodk.com/doc/en/Robot-Programs.html), [TCP](https://robodk.com/doc/en/Interface-Robot-Tool-TCP.html), [calibração e validação independente](https://robodk.com/doc/en/Robot-Calibration-LaserTracker-Robot-calibration.html). Implementações independentes, sem SDK, fonte ou modelo proprietário RoboDK. 

Comparação: CAPACIDADES DÉDALO/PRÁXIS/CINÉTICA/ATLAS cobrem engenharia, cinemática planar, colisão e otimização genérica. Roboficina 0.7.0 local possui fabricação de peças (malhas, organização para impressão), engenharia (massa, torque, colisão), animação e arenas. Não detectamos equivalentes contratuais especializados para os seis motores abaixo na base auditada; isso não certifica equivalência semântica universal. RIP trabalha separadamente topologia e trajetórias; não duplicamos.

| Motor | Lacuna | Prova independente |
|---|---|---|
| fabrica-janela-esteira | Janelas temporais de presença e capacidade FIFO de estação com esteira ideal | 40 casos por intervalos racionais |
| fabrica-alocacao-celula-otima | Atribuição exata limitada com ordem fixa e objetivo atraso/makespan | 45 casos, oráculo produto cartesiano, comparação gulosa |
| fabrica-troca-ferramenta-dp | Sequência de ferramentas compatíveis minimizando custo de transição | 45 enumerações independentes, transição ausente |
| fabrica-custodia-fluxo-virtual | Integridade de transferência e capacidade de recursos virtuais | 40 replays independentes por conjuntos |
| fabrica-calibracao-residual-holdout | Auditoria somente de evidência residual fornecida e holdout distinto | 31 casos, erro conhecido e sobreposição recusada |
| fabrica-inspecao-intervalo-incerteza | Tolerâncias com incerteza explícita, inclusive resultado inconclusivo | 40 casos, oráculo intervalo discreto |

6 candidatos registrados pelo serviço nativo Fabrica em banco isolado, 0 ativos. 36/36 portões aprovados, 18 exemplos contratuais 100%, 1800 chamadas de estresse, 241 casos independentes. Uma fixture por motor executada com sucesso pelo EXE MOTRIZ 0.5.1 instalado. Sem conexão ao RoboDK, robô, máquina ou sensores físicos; nenhuma execução de movimento, programa de controlador ou decisão de segurança. Contratos limitados a dados sintéticos ou observações declaradas.

## CAIN
Manifesto de 33 arquivos do CAIN Studio R24 instalado conferido. Preparados dois contratos tipados de composição das seis análises, incluindo ausência de reserva de medição. A guarda de recursos do CAIN recusou a execução com CPU 93%/88,3%, RAM >17 GiB. O recibo guarda essa recusa; **não houve proposta CAIN executada**, os seis motores são implementações independentes. Não contornar guarda. A execução da composição é pendência separada.

Todos os candidatos ficam sem ativação automática; uso futuro no Roboficina/Oficina de Fábrica requer integração e teste de entrada/fonte nativos, avaliação de riscos físicos independente e aprovação explícita. Nenhuma alegação de clonagem ou homologação de RoboDK.


### Reexecução CAIN — resultado homologado apenas como composição

Após a primeira recusa, a guarda permitiu execução em 51,8% e 41,2% de CPU (RAM 18+ GiB). CAIN R24 instalado executou dois contratos abstratos: no cenário válido propôs `janela → alocacao → troca → custodia → holdout → inspecao → relatorio`, sete ações verificadas pelo replay independente e BFS. R24 usou 154 transições contabilizadas contra 147 do BFS (sem vantagem neste caso; rota fallback por ausência de evidência). O cenário sem holdout foi corretamente abstido, 42 transições, nenhuma proposta, concordando com BFS. Um plano válido, não três e não criação autônoma de seis algoritmos. Perfil e memória CAIN permanecem intocados. Ver recibo adicional em qa/robodk/oficina-r1/prova-cain-composicao-reexec.json.
