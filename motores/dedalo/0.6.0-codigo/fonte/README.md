# DÉDALO v0.6.0 — contingência

Rodada 1/5. Repositório próprio ainda retorna 404. Este diretório contém as 14 alterações de código, modelos, testes e documentação sobre o pacote local v0.5.0, também em ZIP exato. Não é cópia integral da base anterior nem release homologado. Extraia o ZIP de delta sobre uma **cópia** do v0.5.0 (mesma raiz DEDALO). O ZIP de delta preserva a primeira candidata desta rodada. Após extraí-lo, **sobrescreva `dedalo/ui.py` com `delta/dedalo/ui.py` desta branch** (ajuste visual final que preserva o botão Aplicar e avaliar da aba Estrutura). A pasta `delta/` contém os arquivos finais da rodada, e o pacote completo v0.6.0, com evidências e assets preservados, está na conversa.

SHA-256 do delta: `148beb1f3fe47a865ad416bb6be7ec810e24bdb3c99a390cd812147296cff94a`.
SHA-256 da base v0.5.0: `cca8d161ad7381d44a15bd99d9c1836e0d6ab4b2161468c3678aa365207c2917`.

Para migrar: criar repositório vazio `DEDALO-Engenharia-Robotica-Evolutiva`, extrair a versão completa e executar `git init -b main`, `git add .`, `git commit -m "DÉDALO v0.6.0 experimental"`, `git remote add origin https://github.com/douglascorreacavasso/DEDALO-Engenharia-Robotica-Evolutiva.git` e `git push -u origin main`. Se houver histórico remoto, clonar e integrar em branch, sem force push. Revisar licenças e dados antes do envio.

Testes locais: 44 identificados, 41 aprovados, 3 omitidos por MuJoCo ausente. IK 30/30; 2 casos de tunneling detectados; coevolução geométrica 1.600 avaliações, fitness -0,2519014240 → -0,1199565090. Não homologada dinâmica 3D. Leia `delta/docs/RODADA_060.md`.
