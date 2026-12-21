# Contrato de intercâmbio de evidências HEUREKA v1
UTF-8 JSON, arquivo local, até 4 MB de payload. Campos exatos: schema ("heureka.exchange/1"), source, kind, payload_json (texto UTF-8 contendo objeto JSON canônico), sha256. O digest é SHA-256 do objeto sem sha256, com chaves ordenadas, UTF-8, sem espaços de serialização, ensure_ascii=false e sem NaN. O conteúdo numérico é preservado como texto opaco durante o trânsito pelo navegador: não fazer parse/re-serialização de payload_json antes de verificar. Conferir hash com a função make em heureka/exchange.py. Após verificar, o destinatário pode interpretar payload_json como dados.
Origens previstas: HEUREKA, FABRICA_DE_FORMULAS, FABRICA_METACOGNICAO, MRC, CAIN, BIM, MESA3D, BOLSA_DE_VALORES, MNEMOS. Categorias: evidence, hypothesis, observations, simulation, method-review. Nenhuma execução de código, conexão de rede, escrita em banco externo ou publicação automática.

Exemplo gerado pelo adaptador (não representa execução do CAIN):
```python
from heureka.exchange import make, verify
package=make("CAIN","observations",{"x":[1,2],"y":[3,4]})
print(verify(package))  # estado recebido_nao_validado
```
Pelo HEUREKA: Integrações → Preparar pacote de evidência → ID local → Executar. O resultado contém package. Copiar esse objeto JSON para outro HEUREKA ou parceiro que implemente o contrato. Na importação: Integrações → Validar pacote de outro programa → incluir o objeto em package. O registro é persistido localmente. A origem é autodeclarada; o hash não é assinatura digital. Isso não comprova que os programas externos já adotaram este formato.
