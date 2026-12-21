# PRÁXIS Studio V0.6.0 — candidato experimental
Motor de manipulação e aprendizado motor. Python 3.11+; Python 3.12 x64 recomendado no Windows para adaptadores. Execute python run.py e abra http://127.0.0.1:8765/. O programa usa navegador local, não é instalador nem controle de hardware. A memória usa SQLite. O cabeçalho abre Física 3D e Mãos / Paralelismo; as 16 bancadas anteriores são preservadas, nem todas funcionais.
- [Relatório da rodada](docs/RODADA_V06.md)
- [Adaptadores Windows](docs/ADAPTADORES_WINDOWS.md)
- [Criação do repositório independente](docs/CRIAR_REPOSITORIO.md)
- [Documentação central](../../../PRAXIS.md)
Testes: python -m unittest discover -s tests -p "test*.py" -v. Benchmark: python -m tests.bench_v06. SciPy e NumPy opcionais para epsilon; instalar conforme documentação. A pasta evidence deve existir antes de executar benchmark. O ZIP local é a cópia integral, com histórico, capturas e ícones PNG/ICO; esta pasta publica fontes de execução, testes, benchmark e documentação, com SVG de fallback. Licença própria ainda a definir. Nenhuma homologação Windows ou de robô real.
