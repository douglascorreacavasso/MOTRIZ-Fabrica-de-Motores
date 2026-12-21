# ÁGORA — Simulador de Mercados Artificiais v0.6.0 (experimental)

Cópia de preparação do código-fonte executável, publicada no DOCUMENTA-O-BASE em 17/12/2026. Idealização e direção: Douglas Corrêa Cavasso. O repositório independente AGORA-Simulador-de-Mercados ainda não foi localizado. O projeto final é desktop Windows; este protótipo é HTML local, sem instalador homologado e sem conexões financeiras reais.

Baixe [AGORA-Portatil.html](AGORA-Portatil.html) e abra em navegador de computador, com JavaScript; ou baixe esta pasta e abra app.html para a edição modular. A página index.html é apresentação, não executa o simulador.

Cinco motores preservados: engine.js (mercado), book.js (CDA), production.js (produção), credit.js (crédito), systemic.js (crise, redes e BC). Interfaces correspondentes, app.js, extras.js, style.css, worker-sources.js e multi-ui.js. O SVG original está em assets/. O HTML portátil incorpora todos os módulos. A cópia dos arquivos executáveis foi conferida por SHA de blob contra os arquivos locais.

[Documentação central do projeto](../../../projetos-em-preparacao/AGORA.md). A rodada 1/5 introduziu uma cascata de perdas em anel (não é o algoritmo Eisenberg-Noe completo), Taylor por ciclo, compulsório de concessão e ELA colateralizada aproximada. Todas as quantias, indicadores e experimentos são sintéticos. O BC atrasou, mas não evitou, a cascata no cenário principal. Sem choque o modelo também revelou fragilidade com BC; requer calibração e ablação.

O pacote local completo acompanha a conversa: testes de regressão, 25 capturas reais, relatórios, JSON, ícone ICO/PNG, históricos, candidatos de adaptadores, scripts e estrutura para o repositório definitivo. Os binários e a galeria completa não estão nesta cópia remota. Não há GitHub Release, CI executada aqui, integração externa validada ou homologação Windows/PTSA. Quando criar o repositório próprio, copie o conteúdo da pasta AGORA-v06 do ZIP, não a pasta de documentação central inteira. Preserve os ZIPs anteriores.
