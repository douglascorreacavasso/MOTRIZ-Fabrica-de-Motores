# MOTRIZ: inventário incremental sem refazer o aprendizado

O grafo existente deve ser a base. Não apague a base SQLite, não reimporte por cima
e não dispare `Extrair Todos` como migração. Faça backup consistente do banco
(SQLite Backup API ou feche a aplicação após finalizar tarefas) e preserve junto
as pastas versionadas `motores`; o JSON sozinho não é a instalação.

Este candidato adiciona três tabelas auxiliares locais e usa as tabelas de
motores, versões, grafo e provas apenas para consulta. A primeira passagem
lê os bytes elegíveis dos projetos escolhidos para criar a linha de base; não
extrai nem treina tudo de novo. Passagens seguintes leem os bytes para conferir
o SHA-256 e fazem a análise estática somente quando os bytes mudam, o arquivo é
novo ou a versão do analisador muda. Se a revisão muda mas os bytes não,
reaproveita a análise e registra a nova proveniência. A ausência é marcada no
índice atual e preservada no histórico, sem apagar o arquivo antigo nem o grafo.

**API local experimental:** `POST /api/varrer_incremental`, JSON
`{"programa":"NexSQL"}`, que retorna ID; consulte `GET /api/trabalho/ID`.
Use a pasta que já está configurada como raiz dos programas. A API reconhece
checkouts Git com remote GitHub, um programa por vez, e nunca faz `fetch`, não
executa módulo encontrado, não ativa motores e não modifica fontes ou código do
checkout. A proveniência guarda URL canônica, SHA do HEAD e SHA dos bytes, e
marca o conteúdo local diferente do blob no HEAD. Filtros de checkout excluem
arquivos não rastreados, links, diretórios de dependências e arquivos acima do
limite. No Windows, bytes alterados por CRLF serão marcados como locais;
não confundir isso automaticamente com edição funcional.

**Estados:** fonte; catalogado (detecção do extrator ou ficha já existente);
executável (adaptador no disco + mesma fonte arquivada); provado (prova histórica
aprovada para aquela versão com a mesma fonte arquivada). Prova histórica não é
homologação recém-executada. SHA-1 legado só pode ser usado para identificar o
arquivo arquivado e não substitui o SHA-256 de comparação dos bytes. Fichas sem
vínculo confiável de conteúdo não progridem de estado. O JSON de seed existente
não inclui as tabelas do índice novo; backup SQLite as mantém.

## Reproduzir

Use o Python 3.12 e dois checkouts descartáveis diretamente sob uma mesma pasta;
não rode a prova sobre a sua pasta de trabalho original, ela altera e restaura
intencionalmente um arquivo da fixture. Use NexSQL `1157f24d1a9b94b33dd9535d2e6086a39079ab7a`
e `-Arquiteto-Infinity` `708d6abf2fdf9e40744c70a193221498e617c295`.
O ensaio original fez checkout parcial de `APP/grafo_relacional.py`,
`APP/receitas.py`, `APP/memoria_investigativa.py` e
`ferramentas_instalador/detectar.py` no NexSQL, e `app.py`, `ui/app.js` no
Arquiteto. Para conferir o estado histórico do detector no ensaio, mantenha
a versão publicada com sua fonte sob `motores/nexsqldetectar/0.1.1/`.

```bash
python -B testes/prova_inventario_incremental.py /raiz/descartavel
python -B -m unittest discover -s testes
```

Não foi utilizada a base Windows privada. Sem alteração na main ou no
instalador. O passo seguinte é ensaiar a migração em cópia da base ativa,
e só depois decidir se é necessário exportar/instalar.
