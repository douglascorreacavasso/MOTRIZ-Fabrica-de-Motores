# Seed público reutilizável RoboDK / Oficina R1

Este pacote permite transferir evidência de engenharia própria para um catálogo MOTRIZ limpo, sem levar banco do usuário, dados de impressão, credenciais, binários de terceiros nem pesos treinados. O seed registra seis candidatos e recibos públicos, 14 nós semânticos de proveniência e 19 relações, incluindo a composição CAIN validada. Não ativa motores nem treina. O grafo descreve o que foi comprovado, não uma certificação industrial.

No checkout de revisão que contém os seis pacotes em motores/, com ambiente Python MOTRIZ nativo instalado/importável, faça backup primeiro, feche o aplicativo, crie um catálogo MOTRIZ padrão e execute:

```
python experiencias/robodk-r1/import_seed.py --db CAMINHO/dados/motriz.db --bundle . --seed experiencias/robodk-r1/seed.json
```

O importador usa Fabrica.registrar_embarcados e Banco.no/liga, verifica 18 hashes Git do pacote, rejeita colisões existentes, não usa importar_base (substitui IDs), importa recibos como evidência publicada sem alegar replay local. O replay em perfil limpo comparou todas as tabelas e não acrescentou qualquer nó, aresta, contrato ou prova na segunda execução. As instalações que já têm os motores podem omitir --bundle para adicionar apenas as relações. Não distribuir como substituição automática de banco. A integração do seed ao instalador futuro fica condicionada a merge/release e opção explícita do usuário; o PR ainda é candidato.

## Bootstrap distribuído candidato

`instalador.json` carrega seed e seis pacotes públicos em `experiencias/robodk-r1/bundle`, separados do banco e dos diretórios de motor preservados no upgrade. `Fabrica.__init__` chama `motriz.seed_robodk.bootstrap`: hash de seed fixado, 18 blobs conferidos, importação somente candidatos, recusa de colisão, `experiencias_publicas_auto=false` desativa. Smoke da fonte testou primeira instalação, inclusive pastas dos seis motores já copiadas, upgrade preservando todas as linhas existentes, replay exato, seed adulterado e opt-out. Não foi compilado ou entregue um novo binário nesta etapa; PR draft aguarda revisão e build/release.
