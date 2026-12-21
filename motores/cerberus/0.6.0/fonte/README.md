# CERBERUS | Motor Universal de Validação
**Versão de desenvolvimento 0.6.0 candidata • publicação em branch dedicado, homologação pendente.**

Protótipo funcional de inventário, sintaxe, comparação de arquivos, gate conservador, memória de falhas, relatórios e autotestes. As 26 bancadas são catalogadas com estado real; as planejadas não executam testes. Não substitui PTSA.

## Abrir
Windows com Python 3.10+ e Tk disponíveis: extrair a pasta e abrir `Iniciar-CERBERUS.bat`. Não é um instalador. Linux/macOS: `python3 -m cerberus gui` (Tk necessário). O núcleo CLI não exige Tk nem bibliotecas externas.

```
python -m cerberus audit /caminho/projeto --policy examples/policy.json
python -m cerberus snapshot /caminho/projeto baseline.json
python -m cerberus audit /caminho/projeto --baseline baseline.json
python -m cerberus stress --cases 10000 --seed 42
python -m cerberus history
python -m unittest discover -s tests -p test_core.py -v
```
Use baseline fora da pasta do alvo e só após conferir sua origem. O snapshot não prova aprovação. O status do audit é 0 aprovado, 1 ressalvas, 2 inconclusivo, 3 reprovado; esta versão mantém teste funcional/estresse do alvo pendente e não aprova releases. Histórico e evidências em `%LOCALAPPDATA%/CERBERUS` (Windows) ou `~/CERBERUS`. Alternativa `python -m cerberus --home /outra/pasta audit /projeto`. Evite selecionar pastas com segredos. Para testes opcionais, instalar `requirements-dev.txt` em ambiente virtual; isso exige rede e é escolha do usuário. Para build Windows, consultar `windows/build.ps1` e `windows/CERBERUS.iss`, receitas não testadas.

## Documentação
- `docs/ARQUITETURA.md`: 26 bancadas, contratos, roadmap, critérios, integração e riscos.
- `docs/PESQUISA.md`: fontes oficiais e cruzamento de tecnologias.
- `evidencias/`: resultados de execução real no ambiente de desenvolvimento.
- `assets/`: ícone próprio SVG, PNG e ICO multirresolução.

Nenhum envio, publicação ou criação de repositório foi realizado. Nenhuma licença de distribuição foi presumida; definir titularidade/licença antes de redistribuir. Versões de dependências opcionais não estão travadas por hash. Não há atualizador automático ou instalador compilado nesta entrega.

## Nova interface CERBERUS Studio 0.2.0 (candidata)
Abra `Iniciar-CERBERUS-Studio.bat` no Windows com Python instalado ou `python -m cerberus.studio` no terminal. O programa abre uma página servida somente no próprio computador (127.0.0.1), sem depender de internet. Mantenha o terminal aberto; Ctrl+C encerra. A GUI anterior continua disponível. Não é instalador nem aplicativo WebView nativo. `--home` permite escolher pasta de dados; não use como alvo essa pasta. Planos persistem em `studio-plans.json` no diretório de dados. Não digite segredos nos campos. As ações externas de teste ainda não estão integradas. Para o levantamento ampliado e identidade: `docs/LEVANTAMENTO-V02.md` e `docs/IDENTIDADE-V02.md`. Capturas e validações da versão 0.2 em `evidencias/v02/`. Os arquivos de evidência anteriores correspondem à 0.1.0. O script de teste visual usa um transporte de teste via Python porque a navegação direta localhost foi bloqueada pelo Chromium do ambiente de avaliação. Windows e build pendentes. Nenhuma publicação externa.

## Evolução 0.3.0 — oito verificadores parciais adicionais
Use Python 3.11+ recomendado. Para os motores de contrato e malha, em um ambiente virtual execute `python -m pip install -r requirements-engines.txt` (requer acesso a pacotes). Inicie `python -m cerberus.studio` ou `Iniciar-CERBERUS-Studio.bat`. O núcleo continua local; sem publicação. O navegador deve abrir no endereço loopback impresso no terminal. Não exponha a porta nem compartilhe o token da sessão.

Leia `docs/EVOLUCAO-V03.md` para escopos e limites, `evidencias/v03/` para capturas e logs. Testes: `python -m pytest -q` com dependências de desenvolvimento. Para o build candidato da interface Studio, veja `windows/build-studio.ps1` e `windows/CERBERUS-Studio.iss`; não foram executados em Windows. A versão anterior continua preservada separadamente. Não há instalação automática, sandbox para executar o alvo ou aprovação integral de releases.

## Evolução 0.4.0 candidata
Preserva a interface e motores 0.3.0. Adiciona verificador documental G0–G6 do PTSA v1.0: `python -m cerberus.ptsa /pasta/evidencias examples/ptsa-gates.json`. Consulte `docs/EVOLUCAO-V04.md`. Não autoriza releases, não executa código de terceiros, não comprova independência do revisor. Esta versão continua local; a documentação central foi registrada separadamente no DOCUMENTA-O-BASE. O repositório próprio, sandbox e instalador seguem pendentes.

## Evolução 0.5.0 candidata
Quatro verificadores adicionais integrados ao Studio e detecção conservadora de cruzamentos 3D. Consulte `docs/EVOLUCAO-V05.md` para escopo, exemplos e evidências. Abra `python -m cerberus.studio`. `index.html` é apenas vitrine. Nenhum instalador homologado; documentação central publicada separadamente.

## Evolução 0.6.0 — Rodada 1/5

Executor Linux isolado para scripts Python autorizados, memória automática de regressões SQLite e campanha VOTRA/FrameClock. Comandos e escopos em [EVOLUCAO-V06](docs/EVOLUCAO-V06.md). Resultados locais: 67 testes passaram, 3 ignorados; 55 anteriores preservados; 26 bancadas verificadas na baseline e na candidata. O novo executor é CLI, não execução automática ao importar um projeto. A primeira CI com Hypothesis ficou bloqueada pelo ambiente de namespaces; verificar logs de CI para resultados seguintes. Os parágrafos de versões anteriores preservam seus estados históricos.
