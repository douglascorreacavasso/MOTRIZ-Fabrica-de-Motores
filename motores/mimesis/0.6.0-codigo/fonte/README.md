# MIMESIS 0.6 — staging parcial de código
Autor: Douglas Corrêa Cavasso. Repositório próprio reservado: MIMESIS-Reconstrucao-Visual (consulta retornou 404). Este diretório é temporário e não é release nem cópia integral do projeto.
O adaptador dense_colmap.py pertence a src/ do pacote local 0.6. Depende de motor.py, numpy e trimesh do pacote completo. COLMAP real ainda não executado nesta revisão; o teste confirma tratamento de binário ausente. Instalar o pacote Windows CUDA oficial em https://github.com/colmap/colmap/releases e apontar --exe para colmap.exe, não para o BAT.
```powershell
python src/dense_colmap.py C:\Fotos\objeto --out trabalhos\colmap --exe C:\COLMAP\bin\colmap.exe --max-size 1600
```
O pacote integral, GLB, LODs, mapas PBR, evidências e testes permanecem no ZIP local. Quando o repositório próprio estiver criado, extrair o ZIP, entrar em MIMESIS_0.6, conferir os arquivos e licenças, inicializar Git, fazer commit e enviar para o remoto próprio. Não copiar dados privados ou pesos/binários sem autorização.
Documentação central: [MIMESIS](../MIMESIS.md).
