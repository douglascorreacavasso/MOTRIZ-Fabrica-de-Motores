# MNEMOS — Motor de Aprendizado Contínuo | 0.6.0

Infraestrutura local experimental de aprendizado incremental, memória, retenção e transferência de experiências para os programas do ecossistema.

![Ícone MNEMOS](assets/mnemos.svg)

## Executar
Python 3.10+. Na raiz:
```sh
python -m pip install -e ".[test]"
python -m mnemos --db ./demo.sqlite demo
python -m mnemos --db ./demo.sqlite studio
python -m pytest -q
```
O Studio usa servidor local 127.0.0.1, aberto no navegador; não é um serviço hospedado. No Windows pode-se executar ABRIR-MNEMOS.bat após instalar Python. O instalador EXE/MSI ainda não foi compilado. Motores opcionais: `python -m pip install -e ".[river,sklearn,test]"`.

## Desenvolvimento
- Núcleo SQLite, aprendizado incremental, retenção, snapshots, recuperação, auditoria, replay e transferência com passaportes.
- V0.6: avaliação de transferência no receptor, previsão validada por passaporte, matriz CI com dependências opcionais. [Rodada 06](docs/RODADA-V6.md)
- V0.5: quarentena manual, revisão explícita, recuperação normalizada.
- Interface Studio com 14 bancadas no código, API local, ícone vetorial próprio e fluxograma. A versão remota ainda necessita teste completo em Windows e verificação gráfica; o ícone PNG/ICO e o Studio clássico do pacote local não foram sincronizados.
- River e ADWIN não foram executados no ambiente local por falta da dependência. Os resultados de demonstração são sintéticos. Não é software de produção.

## Documentação
- [Arquitetura](docs/ARQUITETURA.md)
- [Plano mestre](docs/PLANO-MESTRE.md)
- [Pesquisa ampliada](docs/PESQUISA-AMPLIADA.md)
- [Integração tecnológica](docs/LEVANTAMENTO-INTEGRACAO-V3.md)
- [Fluxograma](docs/FLUXOGRAMA.svg)
- [Rodada 04](docs/RODADA-V4.md)
- [Rodada 05](docs/RODADA-V5.md)
- [Documentação consolidada](https://github.com/douglascorreacavasso/DOCUMENTA-O-BASE/tree/main/MNEMOS)

Autor: Douglas Corrêa Cavasso. Licenciamento próprio e auditoria de dependências ainda a definir.
