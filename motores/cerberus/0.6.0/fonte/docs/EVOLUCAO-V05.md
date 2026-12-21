# CERBERUS 0.5.0 — candidata local

## Alterações e evidências
Base 0.4.0 preservada; 40 testes aprovados, 1 ignorado na linha de base. Agora 55 aprovados, 1 ignorado (Hypothesis ausente); cobertura de linhas Python 68%, não cobertura funcional. Novos verificadores: inventário CycloneDX de lista principal (identificação e referências, sem CVEs), comparação de respostas textuais importadas (exact match, regressões por ID), amostragem breve de arquivo (2–20 leituras, até 10 s de espera, 1 MiB), PTSA G0–G6 via Studio, e detecção conservadora de cruzamentos transversais estritos de triângulos OBJ não adjacentes. O detector usa AABB para filtrar, depois interseção interior aresta/plano/triângulo; AABB isolada não constitui falha. Limites 1500 faces, 10000 pares candidatos, 100 cruzamentos registrados. Faces coplanares, contato, vértices compartilhados, precisão em casos degenerados e movimento contínuo não certificados. Nenhuma alegação sobre ORIGAMI real sem executar dados reais autorizados.

## Interface
26 bancadas têm ao menos operação inicial, planejamento salvo, importação ou verificação local; nenhuma promessa de completude. As antigas configurações de planos continuam em seus arquivos originais; planos incompatíveis com novos campos não migram automaticamente. O teste visual anterior à última mudança geométrica executou as 26 abas, 12 verificadores parciais, importação JUnit, comparação de imagens, plano, histórico de defeitos, fluxograma e autoteste JSON via transporte de teste conectado ao backend real. A repetição após a última mudança geométrica excedeu o limite de tempo do ambiente; a validação final de UI permanece pendente. Os testes unitários do motor geométrico e integração direta do validador passaram. Capturas da primeira revisão 0.5 são históricas e não provam a revisão geométrica final. O portal raiz foi adicionado como vitrine, sem link de instalador fictício.

## Exemplos de entrada
- Segurança: `{"bomFormat":"CycloneDX","components":[{"name":"demo","version":"1","type":"library","bom-ref":"demo"}]}`.
- IA: `{"cases":[{"id":"a","expected":"42","baseline":"41","candidate":"42"}]}`. Acurácia mínima 100, queda máxima 0 p.p.
- Estabilidade: caminho de arquivo regular fechado, 3 amostras, intervalo 0.05 (ponto decimal).
- PTSA: pasta de evidências e `examples/ptsa-gates.json`. Hash válido não autentica autoria ou execução. Nunca autoriza release.
- OBJ: faces triangulares, índices positivos, coordenadas finitas. Use malhas sintéticas para reproduzir os testes.

## Pendências impeditivas
Sandbox real do alvo, automação de programas e instaladores Windows, RESTler/Schemathesis/Pact em execução, carga prolongada, vulnerabilidades reais em escopo autorizado, inferência de IA, colisão dinâmica e coplanaridade, retomada persistente de campanhas, rollback efetivo, validação independente, instalação limpa Windows, licença de distribuição, release e publicação de código. Nenhuma homologação de produção. Não substituir PTSA nem rebaixar critérios para obter aprovação.
