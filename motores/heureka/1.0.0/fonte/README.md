# HEUREKA — Motor de Descoberta Científica
Autor e idealizador: Douglas Corrêa Cavasso.
Versão V1.0.0 — release estável publicada e validada em CI. [Windows (.exe)](https://github.com/douglascorreacavasso/HEUREKA-Motor-de-Descoberta-Cient-fica/releases/download/v1.0.0/Instalar_Windows.exe) · [Linux x64](https://github.com/douglascorreacavasso/HEUREKA-Motor-de-Descoberta-Cient-fica/releases/download/v1.0.0/HEUREKA-linux-candidate.tar.gz) · [Release oficial](https://github.com/douglascorreacavasso/HEUREKA-Motor-de-Descoberta-Cient-fica/releases/tag/v1.0.0) · [Manual](docs/MANUAL-V1.md).

## Missão
Coordenar perguntas, hipóteses concorrentes, experimentos, refutação, reprodução e evidências. Uma equação ajustada não é prova de causalidade nem descoberta inédita.

## Fronteiras verificadas nos READMEs
- FABRICA_DE_FORMULAS V2.4.4: descoberta de expressões, cálculo, dimensões e biblioteca. HEUREKA delega geração/avaliação matemática quando houver contrato disponível; PySR é backend opcional compartilhável, não uma segunda fábrica.
- Fabrica_Metacognicao MMC 31.3.3: diagnóstico, receitas, memória e avaliação do raciocínio. HEUREKA solicita auditoria metodológica, sem escrever na memória alheia.
- MRC: padrões candidatos; HEUREKA testa explicações. CAIN/BIM: ambientes e agentes; Mesa3D: simulações; Bolsa de Valores: pesquisa histórica, sem execução financeira.
Integrações ainda não certificadas; nenhum repositório vizinho alterado.

## Arquitetura
Interface desktop local → cadastro de investigação → protocolo pré-registrado → fila de workers isolados → adaptadores → avaliação em dados reservados → refutação → reprodução independente → registro SQLite e exportação JSON/RO-Crate.
Modos manual, assistido e automático limitado por orçamento, tempo e permissões. Sem executar código gerado por IA por padrão. Sem acesso a rede ou instrumentos físicos sem autorização.
Estados: proposta, planejada, executada, inconclusiva/refutada, evidência favorável, reproduzida, validada externamente. Estado externo exige evidência externa.
Contrato de intercâmbio: versão, id, origem, hipótese, pressupostos, dataset SHA256, divisão, seed, ambiente, método, métricas, incerteza, limitações, artefatos.
Dados pessoais locais, logs, backups, migrações reversíveis. 32 GB RAM/12 GB VRAM: iniciar com 2 workers CPU, teto configurável; GPU opcional.

## Bancadas
1. Observações e dados; 2. Hipóteses; 3. Equações (delegação); 4. Grafos causais; 5. Planejamento experimental; 6. Simulações; 7. Refutação; 8. Reprodução; 9. Literatura; 10. Biblioteca de evidências; 11. Auditoria metacognitiva; 12. Modo aula.

## Pesquisa de tecnologias
- PySR https://pysr.ai/ — regressão simbólica via Julia; comparar com Fábrica.
- DoWhy https://www.pywhy.org/dowhy/ — modelar, identificar, estimar, refutar; não garante identificação.
- PySINDy https://github.com/dynamicslab/pysindy — dinâmica esparsa.
- Tetrad https://www.cmu.edu/dietrich/philosophy/tetrad/ — descoberta causal Java, verificação cruzada.
- Tigramite https://jakobrunge.github.io/tigramite/ — séries temporais; GPL, revisar distribuição.
- DAGitty https://www.dagitty.net/ e pcalg https://cran.r-project.org/package=pcalg — grafos e controles de ajuste.
- BoTorch https://botorch.org/ — seleção de experimentos caros.
- OpenModelica https://openmodelica.org/ — simulações físicas via FMI.
- NIST https://www.nist.gov/programs-projects/nistsematech-engineering-statistics-handbook — desenho experimental.
- SRBench https://cavalab.org/srbench/ — benchmark simbólico.
- RO-Crate https://www.researchobject.org/ro-crate/ — proveniência e intercâmbio.
Candidatos adicionais: SciPy, statsmodels, PyMC, Pint, DuckDB, MLflow, OpenAlex, Crossref, Zenodo, OSF. Licenças e versões precisam de auditoria antes de empacotar.

## Homologação
Testes com verdade conhecida: recuperação de relações, confundimento, efeito nulo, ruído, dados ausentes, extrapolação, vazamento temporal, múltiplas comparações, reprodução por seeds e falhas de workers. Bolsa: walk-forward, custos e viés de sobrevivência; nenhuma promessa de retorno.
Instalador Windows x64 EXE/MSI único, atualização e rollback, ícone único, modo aula opcional, index somente informativo e downloads liberados após CI nativa. Protocolo Universal/PTSA/OBase: conferir documentos oficiais antes de declarar conformidade. Não atribuir licença ao código autoral sem autorização.

## Rodada 04 — execução científica
Consulte [registro R04](docs/RODADA-04.md) e os logs em docs/logs. A API antiga é preservada; use CLI com --task e --mode para os motores novos. O modo fallback é offline; o modo native não substitui a biblioteca especializada. O PySR pode inicializar Julia e baixar dependências quando expressamente selecionado.
 
## Rodada 05 — interface local
`python -m pip install numpy` e `python -m heureka.server`; abra a URL exibida (loopback). Opcional: `pip install -r requirements-science.txt` para os motores originais. Dados persistidos em heureka.sqlite (ou --db caminho). Consulte [R05](docs/RODADA-05.md). Não é um instalador homologado.
 
## R06/R07 — benchmark e distribuição candidata
- `python -m heureka.validation`: benchmark histórico, ruído, confundimento e estresse. [R06](docs/RODADA-06.md).
- `python launcher.py`: aplicação local; `python launcher.py --self-test`: teste de distribuição.
- `python launcher.py --backup snapshot.sqlite`: cópia SQLite verificada; `--restore-copy snapshot.sqlite recuperado.sqlite SHA256`: restauração em arquivo novo.
- [R07](docs/RODADA-07.md) contém limites do empacotamento, instalação, recuperação e pendências. Nenhuma declaração de release final.

### R08 — candidata em validação
A candidata V0.8 foi posteriormente aprovada no Windows e no Linux (CI 50720006582). A R08 acrescenta runtime científico privado Windows e preparação de atualização com snapshot. Veja [R08](docs/RODADA-08.md).

### R09 — métodos científicos e intercâmbio
Veja [R09](docs/RODADA-09.md) e o [contrato](docs/EXCHANGE.md).

### R10 — V1 operacional
[Registro final](docs/RODADA-10.md) · [Matriz de escopo V1](docs/MATRIZ-V1.md). Atualizações: abra Atualizações, habilite a verificação ao iniciar se desejar, ou consulte manualmente. O Windows disponibiliza download verificado e snapshot local; a instalação só é executada pelo usuário após fechar HEUREKA. O canal é a release estável do repositório oficial; a ausência de SHA-256 verificável bloqueia download. O modo fonte usa `python launcher.py --check-channel`. Em caso de regressão, preserve o banco, use a release anterior e restaure somente em nova cópia (README acima). Sem assinatura digital ou validação científica externa.
