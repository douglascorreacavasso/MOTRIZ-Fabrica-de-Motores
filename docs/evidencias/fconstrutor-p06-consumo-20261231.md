# Evidência de consumo SENTINELA DE ESTEIRAS em FCONSTRUTOR P06

O motor fixado `motor.py` blob f468276a4efe05f700ca6df5dc7291f3534afc42 foi reutilizado byte a byte como verificador estático do fluxo DAG de uma fábrica **virtual**. Contratos declarados e conexões validadas precedem a simulação, não executam ferramentas ou comandos.

Evidência sintética do consumidor:
- caminhos tipados e acíclicos aceitos; ciclos e conexões inválidas rejeitados;
- 37/37 testes da suíte do consumidor (incluindo geometria, contrato e eventos), 9/9 verificações smoke desktop oculto;
- 200 execuções de cenários e 250 comparações com 50 sementes comuns; conservação do simulador local em todos os cenários.
- D/D/1 independente verificou 5 conclusões, espera p50=1, p95=2, utilização=10/15.

Aprendizado: aprovação de DAG garante estrutura declarada, não vazão, desempenho ou execução bem-sucedida. O oráculo de eventos e conservação deve ser etapa separada. A fronteira Pareto do consumidor distingue vazão, espera e custo declarado; não deve existir aprovação de automação baseada somente na validação estática. O motor SENTINELA não foi alterado, nem recebeu acesso a ambiente real. Esta evidência é do contrato de integração, não alegação de desempenho ou segurança do motor em produção.

Manifesto consumidor SHA256 bd14c934d97ffdd7a91b5cdc3e66684455a846fbf473262e499af26eedd99389. Nenhuma fonte do programa novo, ativo, perfil, dados pessoais ou produção enviada. Não publicado em main.