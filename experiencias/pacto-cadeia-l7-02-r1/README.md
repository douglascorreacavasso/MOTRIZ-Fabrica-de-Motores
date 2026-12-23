# PACTO — cadeia estática L7-02 R1
Overlay opt-in dos documentos e blobs já publicados. Não integra nem executa motores, não reexecuta os ensaios dos agentes, não modifica branches origem. Cinco nós L5-01, L5-31, L6-07, L6-03 e L7-02. O digest de cada fonte é verificado contra o Git blob no caminho e commit exatos, depois SHA-256 dos bytes raw. SHA de fonte local declarada, Git blob e digest canônico de manifesto são grandezas distintas; conversão LF/CRLF apenas diagnosticada, jamais usada como aprovação automática.

## Regras
- L5-01 único motor.json formal deste conjunto, versão 0.1.0, licença textual declarada e evidência candidata numérica; runtime Python real declarado.
- L5-31, L6-07 e L6-03 são fontes de adapters/APIs escopados. L7-02 é laudo/revisor, não megazord. Não se cria contrato, licença, transport ou prova de escopo homologado para eles.
- Observações de recibos existentes (gate de fixture) não se convertem em trusted_receipts nem aprovação de produção. Nenhuma autorização externa de licenças ou recibos PACTO foi fornecida, listas explicitamente vazias. Não confundir source file verificado com pacote completo.
- Verifica consistência do pin-set L5-31/L6-07, digests de manifestos de revisão e lista de quatro hipóteses do laudo. Os hashes históricos L6-03 referem à prova anterior; nova prova RIP 14/14 fonte-only é uma evidência distinta e não substitui o hash antigo. 
- Node→Python não é interoperabilidade demonstrada por tipos de arquivo; sem map semântico, transporte e contrato, abstenção. Graph usa dependências declaradas, não declara os outros filhos omitidos desta amostra.
- Contraprova: alterar receipt raw, origin pin, versão, artefato, evidência RIP ou recibo anterior. PACTO verifica integridade e requalificação dos descendentes, sem ativação. 
CI hosted consulta apenas Git checkouts pinados. Não instala dependência de motor nem usa arquivos pessoais, C:, NERAEL. Resultado e recibo serão verificados antes da declaração de sucesso.
