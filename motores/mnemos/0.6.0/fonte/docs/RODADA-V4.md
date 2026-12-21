# Rodada 04 | Governança e retenção experimental

- Passaporte de conhecimento: campos, unidades, limites, significado dos rótulos e licença declarada. Contrato imutável por escopo; hash SHA-256; verifica dados legados; não comprova origem/licença legal.
- Importação atômica: transação SQLite única, reverte lote inteiro em conflito; até 5000 registros, 2 MB por solicitação HTTP.
- Transferência: autorização e contratos idênticos; não é teste de transferência positiva. Experiências importadas não podem ser reexportadas por padrão.
- Replay: compara histórico completo, somente a metade mais recente e metade recente com amostra determinística do histórico. Usa ordem de chegada e avaliações existentes; não altera modelo ativo. Não é Avalanche nem EWC.
- ADWIN: adaptador opcional, aplica update(error) e verifica drift_detected conforme https://github.com/online-ml/river/blob/main/river/drift/adwin.py. Dependência River não disponível no ambiente (tentativa de instalação falhou). O detector de janelas permanece disponível.
- UI: 13 abas; capturas offline do código real com dados de API, não prova de funcionamento visual integral no Windows.
- Próxima prioridade: obter River e testar ADWIN; retenção neural com Avalanche, testes cegos, quarentena e validação de transferência no receptor. Integrar serviços pesados somente mediante validação de licenças e dependências.

Experimento capturado: 700 registros sintéticos, mais 100 observações deliberadamente alteradas (50 rótulos corretos e 50 invertidos). Não generalizar os resultados. Nenhuma publicação externa.
