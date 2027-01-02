# MOTRIZ: laboratório OctoPrint — observação apenas

- Referência cooperativa RIP: OctoPrint 2.0.3, commit [7bcf9431](https://github.com/OctoPrint/OctoPrint/tree/7bcf9431e3d9fa06484fcebc24dda7fb41ac2c5e), AGPL-3.0. O extrator AST nativo MOTRIZ (c918b326) examinou 180 módulos sob src/octoprint sem corte de tempo/arquivo; 21 candidatos por heurística. Nenhum módulo de terceiros é incorporado nem executado.
- Segunda inspeção de 5 arquivos de referência API/estado/análise/eventos no dev [7ec56f4b](https://github.com/OctoPrint/OctoPrint/tree/7ec56f4b563c3d410651f188ddf71403fae34764). Evidência de classes/rotas, não de execução.
- Contratos próprios de observação por fixtures sintéticas: consistência de estado (6 exemplos), identidade/progresso (5), resumo temporal de temperaturas (3). Documentação pública do protocolo é referência; não há código upstream AGPL incorporado.
- Execução real do serviço Fabrica.registrar e Fabrica.provar da fonte MOTRIZ c918b326, em base isolada: 3 candidatas, 0 ativas entre estas, 3 aprovadas (6/6 portões cada, 100% dos exemplos e 900 chamadas de estresse). Nenhuma alteração na instalação de uso.
- Duplicação: pesquisa em registros MOTRIZ por OctoPrint/G-code/telemetria/impressora encontrou somente dois motores Mesa3D de ferramentas G-code e simulação; os contratos observacionais novos têm responsabilidade distinta. Não assegura equivalência semântica universal.
- Sem comunicação, acesso a dispositivo, credenciais, estado real, comandos, decisão de segurança ou acionamento físico. Uma leitura coerente não é certificado de segurança física.
- Integração proposta RIP/Mesa3D: após autorização e revisão, consumidor explícito recebe um snapshot previamente coletado; não chamar estes motores para liberar aquecedor, retomar, parar ou iniciar impressão. Nenhuma alteração na Mesa3D deste PR.

## Contagem auditada antes deste PR (30/12/2026)
Contagem de slugs únicos em árvores completas GitHub main + PRs #1–#8, sem somar versões duplicadas.
- main e95f9c23: 386 slugs, 458 contratos de versão, 101 slugs com motor.py/motor.mjs.
- PR3 c918b326: 405 slugs, 477 contratos, 120 slugs com código direto.
- União de main e oito PRs: 412 slugs contratuais, 484 pares slug/versão, 127 slugs com motor.py/motor.mjs. Os 64 candidatos por fonte no PR5 não entram nesse total se não aparecem em diretório de contrato.
- Catálogo local 536 slugs; interseção local/pública 364, apenas locais 172, apenas publicados 48, união 584. Não equivale a 584 executáveis validados. A base local tem 515 versões ativas, 71 slugs com prova aprovada e 608 versões.
- Este PR acrescenta 3 slugs próprios ainda candidatos, sem ativação e sem instalação.
