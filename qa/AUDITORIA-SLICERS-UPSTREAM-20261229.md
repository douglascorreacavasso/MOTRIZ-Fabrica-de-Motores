# Motores de fatiamento — auditoria de origem e fronteira de integração

## Escopo e evidência

- OrcaSlicer 2.5.5, commit `3c88cf761ea11187b6b7fb48b2e0dd85ddf8a49a`, PrusaSlicer 2.9.8, commit `9d6d12461f0ac466fa3f923a266a6ba818ef464a`; comparação com PrusaSlicer 2.9.5 embutido, commit `9a583bd438b195856f3bcf7ea99b69ba4003a961`. Ambas as licenças raiz foram lidas diretamente e verificadas como GNU AGPL v3. Os hashes estão no catálogo.
- 64 famílias distintas por finalidade, 56 compartilhadas pelos produtos atuais, 520 referências por família/versão. Essas referências não são 520 programas nem 64 executáveis. Em 1.695 blobs indexados das três árvores libslic3r, os selecionados incluem arquivos de implementação e headers. Para comparar 2.9.5 e 2.9.8: 144 referências iguais e 19 alteradas (contagem por família; um blob pode sustentar mais de uma família).
- Contratos candidatos validados e registrados efetivamente por `Fabrica.registrar` em banco temporário. Todos os 64 foram submetidos ao Banco de Provas; corretamente não homologados porque são fonte registrada sem adaptador executável. O recibo registra 0 ativa/0 prova aprovada. Nenhuma base produtiva, arquivo do usuário ou guarda alterada.
- A evidência real de Orca 2.5.5 para cubo sintético já está no [laboratório Mesa3D PR27](https://github.com/douglascorreacavasso/Mesa3D/blob/72c728ab5b146c2c43e7ca5032a29627c03bff26/docs/EVIDENCIA_LAB_ORCA_CURA.json). É um resultado de CLI completo, não a prova independente de cada módulo. Não autoriza envio à máquina.
- Atribuição legal: não foi copiado código fonte, binário ou perfil para este catálogo; só referências a repositórios oficiais, nomes de paths e hashes de blobs. A licença por arquivo e por dependência deve ser revisada antes de redistribuir componentes. A separação por CLI não dispensa automaticamente obrigações de licença.

## Contrapontos para extração real

O Extrator atual do MOTRIZ analisa Python/JavaScript por AST/padrões; **não** analisa C/C++ e informa licença própria do autor por padrão. Portanto não foi executado diretamente em fontes de terceiros. A extensão de análise C++ deve separar identificação de código/licença, criar grafo de includes e ter classificação de fonte externa explícita. Os contratos deste PR tratam os módulos como registros e não substituem esse trabalho.

As árvores públicas declaram dependências como Boost, Eigen, CGAL, GMP, MPFR, NLopt, OCCT, Qhull, TBB, ZLIB, EXPAT, wxWidgets; Orca também Assimp. Isso é inventário de projetos de dependências, **não** confirmação de dependência por motor. A etapa seguinte é compilar por família com flags de origem, includes e licença individual; variantes compartilhadas não devem virar duplicatas.

Ordens de validação propostas: geometria sintética (contornos, booleanas, componentes; comparação por área/volume/topologia), formatos sintéticos (roundtrip STL/OBJ/3MF), previews com imagem verificada, parâmetros e herança de perfis com fixtures, planejamento offline com dados nominais e saída de análise (sem hardware). O worker CLI deve ter versão e hash fixos, entrada e saída em pasta temporária e tempo limite. O executor MOTRIZ não deve abrir processos nem rede no contrato de motor extraído. A Mesa3D já tem frente separada de integração/isolamento CLI: reutilizar suas provas quando pertinentes e não duplicar instalação.

## Reproduzir

```sh
python qa/catalogar_slicers_upstream.py --manifest qa/catalogo-slicers-upstream-20261229.json --proof /tmp/motriz-slicers-proof.json
```

Sem opções de caminho de produção. Para refazer origem, passe também `--orca`, `--prusa`, `--prusa-embedded` com checkouts oficiais dos commits fixados. O registro usa apenas pasta temporária, e a rotina não ativa motores candidatos. Compare os hashes de arquivos upstream antes de ampliar o catálogo.
