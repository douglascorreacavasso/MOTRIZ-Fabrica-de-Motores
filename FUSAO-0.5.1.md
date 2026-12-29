# MOTRIZ 0.5.1 — núcleo funcional e Federação

## Decisão de unificação
- Um único AppId: DouglasCorreaCavasso.MOTRIZ. O entrypoint, a Fábrica, as rotas nativas, o executor, os motores existentes e os fluxos CAIN R24 do núcleo 0.4.2 atualizado são preservados.
- A Federação integra a janela principal: catálogo público, registro funcional e histórico 0.4.2 de consulta; filtros, seleção e retorno de visão, identidade de contrato, proveniência e prova ECO pública isolada e explicitamente confirmada.
- A consulta nova não ativa motores, não funde bases, não aceita caminhos indicados pelo navegador e não publica bases privadas. A edição e as provas nativas continuam na Fábrica.
- 447 versões públicas com identificadores semanticamente válidos e escopo autorizado na navegação federada; demais contratos não são removidos do repositório nem ativados automaticamente. O índice público é identificado pelo commit 4a75dd73155839c9660aa509acb034de681b7655.
- A prova ECO utiliza apenas os dois blobs públicos fixados, uma fixture existente e o executor nativo em diretório temporário. Sem histórico do usuário, sem entrada arbitrária, e sem gerar previsão ou alterar registro.

## Dados locais (não incluídos neste repositório)
Na implantação, fazer a reconciliação do registro funcional consultado pelo usuário com o histórico 0.4.2. Não substituir um arquivo de dados por outro sem verificar a procedência e integridade. O histórico único pode ser conservado em dados/federacao/registro-042.sqlite, somente leitura, dentro da única instalação; não é um segundo aplicativo. Não importar pesos, dados NERAEL ou contratos de origem indefinida automaticamente. O instalador deve manter o AppId e preservar perfis e dados locais existentes.

## QA
python -m unittest discover -s testes -p test_fusao_unificada.py -v
Verificações: servidor HTTP original, UI em Edge isolado com troca e retorno de fonte, filtro, rejeição de origens/rotas inválidas, bases de teste separadas sem mutação, e prova ECO real. No Windows local os 5 testes passaram. A compilação, a homologação do executável/instalador e a migração real de dados são etapas adicionais obrigatórias antes de remover a instalação existente.
