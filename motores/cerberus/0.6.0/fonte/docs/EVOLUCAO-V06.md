# CERBERUS 0.6.0 — Rodada 1/5

Candidata de 17/12/2026. Backups 0.3.0, 0.4.0 e 0.5.0 preservados. Não homologada. A interface Studio mantém 26 bancadas; o novo executor é CLI explícita, sem execução automática na importação ou pela rota HTTP.

## Resultados reais

- Baseline 0.5.0: 55 aprovados, 1 ignorado. Bateria visual repetida integralmente após a mudança geométrica: 26/26 abas, 12 verificadores especializados, persistência, JUnit, PNG, fluxograma e autoteste JSON de 10.000 casos. Repetida também na 0.6.0. Sem erro JavaScript observado. Chromium Linux com transporte de teste conectado ao backend real; não homologação Windows.
- 0.6.0: 67 aprovados, 3 ignorados (Hypothesis ausente localmente); cobertura Python 67% por linhas (844 instruções, 275 não cobertas). Todos os 55 testes anteriores aprovados.
- Sandbox real Linux: namespaces usuário/montagem/rede/PID, chroot temporário, runtime somente leitura, privilégios descartados, memória virtual por processo, timeout, captura stdout/stderr/exit code. Limite de saída 1 MiB. Testes reais: isolamento, exit 7, timeout 1 s, MemoryError sob limite 64 MiB. Fail closed se namespaces indisponíveis. Apenas scripts Python autônomos + stdlib em Linux compatível; faltam cgroups/VM, orçamento agregado e Windows. Não homologado para código hostil.
- Regressões SQLite: entrada, esperado, alvo, SHA, limites e histórico; reexecução antes de casos novos. Fixture controlada: falha persistida e reexecutada automaticamente após correção (1 caso, 2 observações). Não conecta ainda todos os validadores antigos.
- VOTRA FrameClock (blob Git original b8e7ddd3dcdc2978c4989e6af384026fcbe264db): 24/24 casos determinísticos reais no sandbox (não Hypothesis). CI independente com Hypothesis 6.151.8 verificou 100 casos reais no componente original: 1 teste aprovado em 0,78 s. Campanha Hypothesis dentro do sandbox CI bloqueada pelo runner (uid_map, Operation not permitted, código 2); não executou o alvo. Não houve contorno de segurança. CI total reprovada, 4 testes adicionais aprovados e 9 ignorados por namespaces. Não certifica todo VOTRA.
- CI: https://github.com/douglascorreacavasso/DOCUMENTA-O-BASE/actions/runs/50128025849

## Comandos

```sh
python -m cerberus.execution alvo.py casos.json --target projeto/componente --db dados/regressions.sqlite3 --timeout 3 --memory-mb 128
python -m cerberus.votra_campaign examples/ecosystem/votra_timebase.py --db dados/votra.sqlite3 --count 24
python -m cerberus.votra_campaign examples/ecosystem/votra_timebase.py --db dados/votra.sqlite3 --count 24 --fixed
python -m coverage run --source=cerberus,ui -m pytest -q
python -m coverage report -m
python tests/check_studio_v06.py
```

Usar apenas alvo autorizado; --fixed não é Hypothesis. Código 0/2/3: passou/bloqueado/falhou. Sem instalador compilado ou release homologada. Próxima prioridade: RESTler/Schemathesis/Pact em API local autorizada, mantendo pendência de Hypothesis integrado ao sandbox em CI compatível.
