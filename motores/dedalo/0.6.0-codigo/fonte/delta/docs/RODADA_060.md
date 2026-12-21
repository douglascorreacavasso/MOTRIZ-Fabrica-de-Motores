# Rodada 1/5 — DÉDALO v0.6.0

Base: ZIP v0.5.0, sem alteração dos pacotes anteriores. Nova aba 13 Avançado. Núcleo independente de MuJoCo e de NumPy; Python e Tcl/Tk. A topologia compartilhada é usada pela IK, CCD, biblioteca e coevolução. Não há ensaio físico real ou dinâmica 3D homologada.

## 1. IK
Jacobiano analítico de posição, DLS `Jᵀ(JJᵀ + λ²I)⁻¹e`, passo global limitado, projeção de limites, busca linear e estados converged/stalled_or_limited/max_iter. Caminho da raiz até o link escolhido; aceita juntas prismáticas, revolutas e contínuas, e ponto local opcional. Não resolve orientação, restrições de colisão ou garantia global de convergência. Outras juntas mantidas. Em 30 alvos alcançáveis do braço (seed 46), 30/30 convergiram a ≤10 µm, erro máximo 9,366 µm, média 3,267 µm, 4–9 iterações (média 6,67). Testes adicionais de cadeia espacial, prisma, alvo inalcançável e ramificações. Estes alvos foram gerados por cinemática direta conhecida, não medições de hardware. Uma tentativa inicial com corte independente do passo falhou em 13/30; a correção escalou o vetor inteiro e os testes foram repetidos.

## 2. CCD
Distância mínima de segmentos 3D + raios. Para cápsulas de extremidades lineares, limite de Lipschitz é a soma das velocidades máximas das extremidades; para pares da topologia, limita o deslocamento pelo comprimento dos braços de alavanca e deslocamentos das juntas ancestrais. Avalia a trajetória de juntas interpolada, subdivide intervalos, descarta apenas os com separação superior ao deslocamento máximo + margem. `hit` contém uma testemunha avaliada; `possible` significa que o orçamento/tolerância não exclui contato; `clear` é separação dentro do modelo de cápsulas e aritmética numérica. O intervalo de possível primeiro contato não é um tempo físico. Cápsulas envolventes superestimam caixas; colisão de cápsula não prova interpenetração de caixas. Não certifica colisão contínua de CAD, tolerâncias de fabricação ou robustez formal em ponto flutuante. UI testa um par escolhido por vez; vizinhos são incluídos, contato mecânico não é automaticamente permitido.

Dois casos de tunneling com 41 amostras sem contato: segmento linear 0/41, CCD hit [0,5054931641; 0,5055007935] (53 avaliações); topologia prismática 0/41, CCD hit [0,4992523193; 0,4992599487] (39 avaliações). Caso de rotação, separação e limite de orçamento incluídos nos testes.

## 3. Biblioteca
`modelos/{braco,perna,mao,garra}.json`, todos esquema `dedalo.topology/1`. Presets dimensionáveis com escalas comprimento/global, largura/transversal e multiplicador de massa (0,5–2). O JSON é carregável pela aba Topologia. São modelos geométricos conceituais, sem validação de encaixe, destreza ou fabricação.

## 4. Coevolução
Genes de escalas isotrópicas dos links da cadeia (0,7–1,3) e setpoints por alvo; cruzamento, mutação gaussiana, limites e elitismo. Recalcula massas e deslocamentos/pivôs para manter âncoras. Fitness = negativo de erro médio posicional + 0,025×massa + 0,01×variação acumulada de setpoints + 0,2×sobreposições OBB não adjacentes em poses finais. É uma função heurística, não energia real. Vizinhos são excluídos da penalidade, sem validar conexão. Topologia/parentesco fixos, sem mutação de número de links; política de setpoints em malha aberta, não controle neural, nem coevolução dinâmica. Não usa CCD na função de fitness. Interface 24×30 para um alvo, gráfico melhor/média, aplicação e exportação do candidato. API aceita até 8 alvos. Rodada de evidência separada: seed 42, 32×50 = 1.600 candidatos, 3 alvos, fitness -0,2519014240 → -0,1199565090 (redução de 52,38% na função de custo); erros finais 0,0772064; 0,0186022; 0,0347343 m, massa 1,94434 kg; 0 sobreposições não adjacentes nas três poses finais. Não representa robustez fora desses alvos.

## 5. MuJoCo no Windows x64
Na pasta do pacote, use Python 3.12 x64, Prompt de Comando:
```
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install "mujoco==3.3.7"
.venv\Scripts\python.exe -m unittest discover -s tests -v
.venv\Scripts\python.exe -m dedalo --mujoco --assembly evidencias/montagem/montagem.json --seconds 3 --terrain piso
.venv\Scripts\python.exe -m dedalo
```
PyPI disponibiliza wheel Windows x86-64 CPython 3.12 para 3.3.7: https://pypi.org/project/mujoco/3.3.7/. Documentação: https://mujoco.readthedocs.io/en/stable/python.html. A versão foi selecionada como alvo de homologação, não testada aqui. Dependência opcional, sem fallback. Novo `check_topology` compara centros de geometrias do MuJoCo em pose não neutra com a cinemática DÉDALO. O teste só roda com biblioteca instalada; o motor de rover continua separado. Não interpretar trabalho mecânico como consumo elétrico. Sem acionamento de robô real.

## 6. Testes e próximas etapas
44 testes: 41 aprovados, 3 omitidos por falta do MuJoCo; zero falhas. Regressão dos testes antigos preservada e smoke GUI 13 abas + operações novas. Logs e JSON em `evidencias/`. SHA-256 de todos os arquivos, salvo o próprio manifesto. Windows, instalador, revisão independente, validação de CAD/ROS, física 3D, Revolve2, Evolution Gym, Menagerie e demais motores ainda pendentes. Próxima prioridade: coevolução com mutações de topologia/controle em tarefas múltiplas, integração de CCD no fitness e memória/checkpoints; homologar MuJoCo quando disponível. Não declarar PTSA integralmente homologado.
