# Nível 0 — fontes autorais candidatas (34/36)

Publicação independente sob **experiencias/**, não na raiz de motores embarcados. Não registra, importa, ativa nem promove motor. A branch principal e o banco do usuário permanecem intactos.

O conjunto de origem (36 motores, 26 próprios e 10 fusões entre pais próprios) declara em cada motor.json "própria do autor"; catálogo de origem informa que código foi escrito do zero a partir do estudo de ideias e não inclui fontes de terceiros. Esta revisão confere hashes com auditoria original, parse AST, imports, metadados, exemplos e pesquisa de strings sensíveis, sem reexecutar os motores. Não equivale a revisão jurídica independente ou comparação exaustiva contra todos os projetos externos. Publicados 34 motors (25 próprios e 9 fundidos), 127 arquivos de código e contratos com exemplos sintéticos; hashes Git conferidos por arquivo. Não foram publicados ZIP/TGZ, bancos, fontes de terceiros, provas brutas, caminhos locais, imagens pessoais ou perfis.

## Retidos

SONDA (próprio) e MURALHA (fundido, pai SONDA) possuem gerador de scripts de teste API que aceita URL arbitrária do operador e métodos mutantes (POST/DELETE). O teste de contrato é legítimo e exemplos são fictícios, mas a geração permite destino fora do loopback e não tem proteção comprovada para mutações. Fonte original retida por escopo; somente avaliação futura em fixture local isolada com proteção explícita e sem uso de credenciais reais. Não executada nesta revisão.

## Evidências existentes

A prova N0 anterior registrou 36/36 motores candidatos aprovados no ambiente isolado e nenhuma ativação: [candidato/n0-provas-windows](https://github.com/douglascorreacavasso/MOTRIZ-Fabrica-de-Motores/tree/candidato/n0-provas-windows/experiencias/n0-provas-windows). Não se repete essa prova nem se representa publicação como nova homologação. CAMADA 0.1.0 aparece aqui como fonte original auditada, não substitui a correção 0.1.1 separada.

manifesto.json contém cada slug, origem, pais, status e hashes dos 127 arquivos. Para validar byte a byte, use os hashes SHA-256 e SHA-1 do objeto Git, sem ativar os motores.