# DIAFRAGMA 0.1.0 — candidato Nível 0
Corte temporal e prevenção de fuga de metadados por grupo, SHA-256 e componentes transitivos. Núcleo próprio independente de bibliotecas externas. Não é motor de treinamento, previsão, causalidade, recuperação de dados ou segurança da execução.

**Estado:** candidato comprovado em fixture cloud; não registrado/ativado nem instalado. Este diretório fica FORA da pasta de motores embarcados, não altera banco, versão ativa nem etapas posteriores. Gate dos 36 motores anteriores permanece separado.

## Contrato e novidade de escopo
O inventário federado de 610 IDs foi conferido por nome/slug normalizado: colisão exata zero. Metadados dos contratos próximos: VEREDITO (ajuste de múltiplas hipóteses, teste A/B), LASTRO (simulação e backtest), MRC (aprendizado de padrões) e mecanismos de dataset já existentes. DIAFRAGMA não replica cálculo de p-valor, aprendizado ou simulador: sua saída é manifesto de **divisão verificável** com fontes declaradas, união transitiva de grupo/fingerprint, embargo temporal e rejeição de conjunto insuficiente. Novidade é deste contrato explícito para o portfólio, não invenção de um algoritmo mundial. Antes de registro, comparar fingerprint com fonte real de eventuais motores de split não descritos.

## Uso
`executar(entrada,parametros)` recebe apenas JSON:
- `modo`: gerar ou auditar;
- `registros`: 3 a 10.000 dicionários com ID, grupo pseudonimizado, tempo inteiro único e fingerprint SHA-256 lowercase. Auditoria inclui `particao` declarada. Nenhum label ou dado bruto aceito.
- `cortes`: dois inteiros estritamente ordenados na mesma unidade temporal;
- `embargo`: faixa fechada simétrica em volta de cada corte (inclusive no valor do corte), `minimo`: amostras mínimas por partição.

A geração põe em quarentena o componente completo se algum membro tocar embargo ou se membros exigirem partições diferentes. A auditoria recusa componentes transitivos cruzados mesmo que o registro intermediário foi marcado descarte. Dados insuficientes resultam `resultado.auditoria.aprovado=false`, não treino automático. Forma inválida resulta `{"erro":"..."}`. Aceitar somente o veredito aprovado e revisar exclusões. As partições têm IDs pseudonimizados; não exportar manifests de dados reais publicamente. O contrato é determinístico sob permutação de registros. SHA exato não detecta near-duplicates, grupo omitido ou hashes incorretos; política de embargo não é garantia de ausência de leakage sem metadados corretos.

## Reproduzir
`python -B benchmark.py` com biblioteca padrão. O benchmark compara 100 conjuntos sintéticos próprios (8.300 linhas), explicitamente contra shuffle simples e cronologia sem grupos, com verificador BFS quadrático independente e 20 casos inválidos. Não é comparação contra bibliotecas maduras de group-aware split, nem prova para dados reais. Retenção 86,747% em troca de zero vazamento declarado; não reivindicar que descartar mais sempre é melhor.

Banco de Provas MOTRIZ original em pin `b7d5206a0f1d61c960220101b72b2efe4ba90fc2`, blobs SHA-1:
- motriz/contrato.py 978752af4898415cc0e3d9a3db6a1899247edd1c
- motriz/provas.py 0a3ffb1267024fb11fe751497df16eec16d40f1f
- motriz/executor.py 158f395244927d7bbe4307f9152867607b27f71a
- motriz/__init__.py df43a8751fde231fc9c19b8b153064313dec7ca8

Executor da versão acima é processo Python separado, não uma sandbox integral de arquivos. Este candidato não acessa rede, disco ou processos; testado apenas fonte autoral. Em checkout isolado do pin, importar `motriz.provas.rodar_provas(pasta_deste_candidato)` diretamente, sem abrir serviço ou banco de dados. Ver recibo anexo: seis gates aprovados, exemplos 4/4, 300 chamadas. Teste Windows nativo, revisão de fontes concorrentes, dados de destino e integração de camada 1 permanecem pendentes. Nenhuma promoção automática.
