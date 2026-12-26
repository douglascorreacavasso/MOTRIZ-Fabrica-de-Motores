# MOTRIZ — consolidação 0.4.0 / Fusão 0.5.1, preservação e interface de experiência (25/12/2026)

**Um único projeto canônico MOTRIZ.** Objetivo autorizado: 0.5.1 Fusão como futura distribuição única ativa, preservando história e experiências. Estado nesta rodada: preservação aprovada; fusão atual de experiências e ativação **pendentes**, atalho/instalações intactos. Não eliminar histórico ou repos. Nenhum motor executado/inspecionado nesta auditoria.

## Qual é a entrada e o limite real

- 0.4.0 é instalação original; 0.5.1 Fusão é candidato separado, não novo projeto. O instalador studio.iss define o atalho da entrada `MOTRIZ-Studio-Fusao-0.5.1.exe`; `MOTRIZ-Federacao-0.5.1.exe` é utilitário separado, não a segunda fábrica ativa. Os executáveis não foram executados nem modificados.
- Manifesto histórico de reconciliação: 610 slugs, 679 chaves, 680 contratos, 1 conflito preservado, três restaurações verificadas, replay idêntico. Os três snapshots mantêm hashes e tamanhos do manifesto.
- A base federada 0.5.1 tem somente as tabelas `contratos` (680 registros) e `politica` (1). Não é uma base persistente de provas/treinos/grafo. O launcher 0.5.1 frozen usa BASE hardcoded de staging, copia o snapshot real teste-2 para pasta temporária por sessão, instancia a aplicação sobre essa cópia e encerra a conexão/pasta ao sair. Mesmo `--selftest` usa staging real e grava recibo. Não há override seguro do perfil nem destino persistente de experiência comprovado. Por isso não se deve usar esse caminho para teste em perfil sintético nem promover o atalho.

## Cinco backups opacos, sem ler payload

Backup nativo SQLite a partir das fontes acessíveis, contagens de tabelas preservadas, verificação independente dos cinco SHA-256 e integrity_check. Backup SQLite inclui estado transacional consistente; a leitura pode tocar metadados transitórios SHM, mas DB/WAL bytes originais permaneceram iguais. Não houve cópia de arquivos de motores, corpus, pesos ou publicação de DB. O checkout atual estava em uso/bloqueado; não se tentou contornar lock nem encerrá-lo.

| Origem | SHA-256 fonte DB | SHA-256 backup | bytes |
|---|---|---|---:|
| 0.4.0 atual | 861b0d2b99f5f2aa6fb78372a6042cadaa419e04f0a81ac8195a52f9b30b809d | eb14e926c9d695778ebaaa79b9a5d84f78eb5b36a58ffc2c9ecafca1a30200f7 | 2809856 |
| 0.5.1 federação | 40d178bb32dfa1795673e3be1982affab2ffee5e08a9a264b47c789b0bede8b7 | 0b79a8936576202a6d1a68cf4fe3159295cb17d3fe787ec4fa14b45af0837659 | 184320 |
| teste-2 histórico | 35e00b0de434792e99f3f7ee576975a47b3cf14784ae81e58c8f41c7ef59ebc5 | b6d47031a7f2c53bf41111d8037762717db29222e3923311ecee7458310a506f | 3497984 |
| lab-checkout histórico | 08c178a46e114909ee9e2850bec1ce2667e10f38bd34cb4892f4318f9d3804c9 | d0687464f16507fcbe4b8f23897e8c9d0207abb69510fa75bd9d671d94c48a74 | 4186112 |
| lab-instalado histórico | 745f06b54148db8e6fb50165f45899d1615e5c0a799761630d3f3618a09bb49f | eb14e926c9d695778ebaaa79b9a5d84f78eb5b36a58ffc2c9ecafca1a30200f7 | 2809856 |

**Descoberta relevante:** apesar do SHA do arquivo físico 0.4.0 atual diferir do snapshot lab-instalado, suas duas cópias SQLite consistentes são byte-idênticas (SHA eb14e926...). Logo a experiência da instalação estável já está preservada no snapshot da federação; não se deve duplicá-la/reprocessá-la. Comparação adicional de IDs e apenas metadados neutros em 10 tabelas: zero IDs novos/removidos, zero divergências nos campos neutros selecionados. Contagens 364 motores, 429 versões, 86 provas, 1 treino, 3854 nós, 5174 arestas, 77 programas, 466 consumo, 0 retorno, 30 diário. Nenhum payload lido na comparação; backups opacos permitidos não equivalem a ativação de motor.

## Candidato de fonte, somente QA sintético

`qa_profile.py`, `guard_patch.py` e `test_qa_profile.py`: opção `--qa-profile` bifurca **antes** de qualquer import de federation_host/motriz ou acesso ao BASE real. Recusa perfil relativo, caminho real, links/arquivos extras, digest adulterado, registro falsificado. Cria fixture temporária com dois slugs genéricos e três contratos sintéticos, HTTP loopback GET status/catalog com estrutura compatível e paridade exata da fixture; POST, Host errado, query malformada e rotas desconhecidas recusados. 7/7 testes de guarda + 11 chamadas HTTP verificadas, DB/marker SHA idênticos, nenhum import broad. Não há build, instalação ou GUI real homologada.
- O construtor guard_patch exige o SHA normalizado de fonte local histórica `5deb2fd4ef84619548263b19331921ebdd5504a855f9e856ed5b87e0692cadc3`; gera apenas novo arquivo candidato, cujo guard é provado por AST e original restante idêntico. A variante publicada anteriormente `a3c623049f53c8171ab827102d6140adaeb4a196` possui launcher SHA diferente `2c0e35dd1b67f15654bcf43ca7825853cc876d9b144535351c0fc127d05df890`; por isso não substituir esse arquivo remoto automaticamente. Este candidato fica no mesmo repositório, não novo projeto.
- Reproduzir em pasta descartável: `python guard_patch.py --source <fonte local histórica exata> --output studio_launcher_qa_candidate.py`; `python test_qa_profile.py`; `python studio_launcher_qa_candidate.py --qa-profile`.
- `neutral_ledger.py` e `test_neutral_ledger.py`: proposta de contrato separado de experiência para **apenas QA software benigno**, com marcador e perfil sintético explícitos, IDs/hashes opacos, schema fechado, proveniência por origem e transações FULL. Duplicatas idênticas unem proveniência sem duplicar evento; conflito de identidade ou registro da mesma origem mantém ambas as evidências. Rejeita domínio/payload desconhecido, métrica inválida, DB estranha, corrupção; rollback por cópia nova preserva original. 10/10 testes incluindo backup/rollback, restart/idempotência. Não adapta base real, não importa pesos, não aciona motor e não representa a fusão real. 

## Protocolo para a futura fusão única (não executado sobre experiências atuais)

1. Aguardar encerramento natural e confirmação do checkout ativo; não contornar lock. Criar backup SQLite consistente incl. WAL em cópia privada nova e verificar SHA/integridade/contagens/IDs. Comparar cópia lógica com histórico; se idêntica, preservar referência sem duplicar.
2. Registrar proveniência de cada fonte e contrato/versão do catálogo, manter o conflito histórico 1 com ambas as origens. Nenhum overwrite silencioso, nenhuma exclusão do original. Para registros verdadeiramente distintos, somente adaptação de experiências de domínio benigno identificado e prova compatível; conteúdos desconhecidos/incompatíveis ficam opacos no backup e não acionados/convertidos.
3. Definir destino **persistente** separado da sessão temporária e contrato de importação para o legado, com validação independente de schema/IDs/digests/proveniência, dedupe, conflitos, integrity_check/restart e restauração. O ledger sintético acima é proposta de interface, não substituto do catálogo ou grafo existente. Sem expandir funções de motores específicos.
4. Somente após paridade do catálogo (610/680 ou deltas explicitamente reconciliados), preservação de experiências e prova GUI genérica read-only em perfil isolado, adaptar shell frameless sem motor amplo. Só então redirecionar um único atalho normal para sucessor homologado, arquivando a entrada anterior como rollback. Não apagar versões, repos ou peso algum. Até lá 0.4.0 permanece entrada ativa e 0.5.1 alvo candidato, no mesmo projeto.
