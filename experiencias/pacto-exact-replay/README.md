# PACTO – reprova de integridade L5-01/L5-31/L6-07
Auditoria independente anterior encontrou divergência legítima entre bytes publicados e os pins/recibos de laboratório. **Não editar hashes históricos para ficar verde.** Os commits f9da64e5,63d37d7f,c8263b8f e respectivas provas permanecem.
## Causa original verificada
- L5-01 motor.py/provar.py e L5-31 adapter/test: arquivo local tinha CRLF final adicional em relação ao blob Git. Diferença somente no fim do arquivo.
- Contrato/manifestos de origem/pins JSON: CRLF local vs LF remoto, conteúdo semântico igual.
- L5-01 setup publicado parametrizou a origem DIAFRAGMA (diferença de portabilidade original ainda não exercitada na publicação).
- L5-01 recibo publicado por fluxo PowerShell/JSON/JS: 10 mensagens acentuadas viraram U+FFFD; dados numéricos e gates permaneceram. L5-31 recibo semanticamente igual em JS, mas reserializar converteu float integral (ex. 3.0) em inteiro (3), alterando SHA canônico Python dos manifestos. Isso não é equivalência de bytes. A contraprova PACTO é válida.
## Nova execução
Novo staging isolado no E, sem alterar perfis anteriores. Usados nove blobs Git exatos (fonte, contrato e harness). Em L5-31 e L6-07 o harness novo muda **apenas** o caminho da dependência para o replay exato; comparado byte a byte contra harness original. Não alterar motores/guard. L5-01 11/11 diretos e guard 6/6+300 (5→0 falsos positivos); L5-31 12/12 e 18/18 provas prereqs; L6-07 9/9 e 18/18 prereqs, 4 famílias e step/leak reproduzidos. 
- L5-01 raw SHA256 7bcd775ab517ba0dc977d7b48f4c8c3a9a944650bc9d77185f78e4bb717f3cf0
- L5-31 raw SHA256 edf757533b9bfcab45c2c6ec2853c700991cb626b39247d8dda871dfb2bcd11d
- L6-07 raw SHA256 0e9974487c56eea7ceb540d4edc83e9d1bcaaabbefb8da1865e0fd07f0a2c3c0
Publicados os textos raw por leitura em blocos ASCII JSON string e remontagem sem reserializar objetos; LF/CRLF e tipos numéricos permanecem. Hash canônico definido exatamente por Python `json.dumps(sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)` seguido de SHA256 UTF8. Não converter em objetos JS para republicar os recibos. 
Verificador produtor 12/12, 9 blobs exatos, L5-31 manifestos 2/2 e pins 6/6, L6-07 frozen 5/5, manifestos 4/4 e pins 12/12. A dependência integrador agora usa **bytes Git exatos**, portanto os novos hashes de manifestos diferem corretamente dos históricos. 
## Limites
Este é recibo de reprova do produtor; aguarda auditoria independente PACTO. O L7-02 não foi promovido, dependências herdadas CIS/RIP/RIP Studio continuam parciais/pendentes e não há execução de programa gerado, instalação ou alteração de produção. Não substitui resultado anterior retrospectivamente.
