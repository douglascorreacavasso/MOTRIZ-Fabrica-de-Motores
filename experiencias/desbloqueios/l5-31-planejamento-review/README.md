# L5-31 MOTRIZ: pré-revisão de proposta numérica candidata
Integra diretamente APIs reais do MOTRIZ 0.5.0 (`motores`, `versao_pasta`, `planejar`, `provar`, `contrato.rodar`), com três candidatos de autoria conhecida já comprovados: DIAFRAGMA 0.1.0, MÉTRON 0.1.2, Integrador das quatro Fábricas 0.1.0. Nenhuma produção, instalação, execução de código gerado, rede ou alteração de guard. Só executa versões candidatas específicas de código preexistente, com hash checado no perfil de laboratório.

## Gate
- Fluxograma linear restrito entrada → estatística. Não transforma concorrência em sequência nem etapa livre em função pronta.
- Busca catálogo, exige versão explícita, prova aprovada e fonte pinada antes de qualquer execução candidata.
- Ordem dos pré-requisitos declarada e verificada: DIAFRAGMA (partição) → MÉTRON (estatística descritiva) → integrador (quatro Fábricas, matemática restrita).
- Em caso positivo, manifesta somente hash de preview textual, hash da tarefa, versões, hashes de fonte e evidências. Nunca salva código gerado, não chama construir/ativar. Rollback: descartar o manifesto (catálogo não muda).
- Pins são âncora confiável do laboratório, não aceitação de código de fora. Essa API não é fronteira de segurança para chamadas não autenticadas.

## A/B e regressão
12/12 fixtures de matemática e fluxos novos com resultado esperado. Dois positivos geram manifesto reproduzível e preservam as etapas da API legada. Em dez negativos a API legada retornou preview textual, **não aprovação**; revisão nova bloqueia ciclo, órfão, duplicata, etapa livre, ramo ambíguo, versão/pin, dependência incorreta, vazamento e sobreajuste. Oito casos não acionam nenhum filho, vazamento para no DIAFRAGMA, sobreajuste recusado depois dos três filhos. Três motores passaram 6/6 provas nativas cada na nova configuração e ficam candidatos sem versão ativa. Snapshot das tabelas do catálogo/grafo/provas/diário/consumo/retorno idêntico antes e depois da revisão. Não há criação de programa nem homologação completa do nível 7.

## Reprodução
Usar ambiente autorizado com fontes prévias (no manifesto de pins), MOTRIZ 0.5.0 com guard de laboratório e dependência NumPy já auditada, perfis originais dos candidatos e pasta nova. O teste recebe diretório autorizado de DIAFRAGMA como argumento e confirma hash. Não baixa código ou modelos. A inicialização/prova acontece no novo perfil isolado; a API de revisão posterior é leitura e execução nativa limitada, sem alteração de catálogo. Fonte própria do integrador está no commit f9da64e58c730d720daab016abfd3ad53c09bf20. 
