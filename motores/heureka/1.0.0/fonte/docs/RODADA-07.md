# HEUREKA V0.7.0-alpha.1 — Rodada 07 (20/12/2026)
 
## Candidata de distribuição
- PyInstaller onedir, ícone original, servidor local e banco em LocalAppData/HEUREKA no Windows.
- Inno Setup (instalador único HEUREKA_Setup.exe; AppId fixo para reinstalação/atualização manual, dados fora da pasta do programa).
- CI Windows: compilar, executar autocheck, instalar silenciosamente, executar instalado, reinstalar preservando hash do SQLite, desinstalar preservando SQLite e publicar artefato com SHA-256.
- CI Linux: compilar e verificar pacote executável, publicar tar.gz.
- **Escopo offline do pacote:** NumPy e as 24 operações iniciais. PySR/PySINDy/DoWhy validados no modo fonte, não redistribuídos no pacote congelado. A instalação especializada dos motores e o atualizador automático seguem pendentes.
- A interface abre no navegador local por loopback, não depende de site.
 
## Segurança e recuperação
Correção de WinError 32 detectado no CI R05: context manager sqlite3 não fecha conexão; agora fechamento explícito, com commit/rollback da transação. A correção precisa ser reconfirmada no runner Windows.
Backup/restauração segura: `HEUREKA.exe --backup snapshot.sqlite` (ou `python launcher.py --backup snapshot.sqlite`); use o SHA-256 retornado. `HEUREKA.exe --restore-copy snapshot.sqlite recuperado.sqlite SHA256` cria cópia sem sobrescrever o banco ativo e valida integridade. Abra a cópia com `--db recuperado.sqlite`. Teste de recuperação e hash executado localmente.
 
## Ressalvas
Nenhuma publicação definitiva de release. Validação externa/independente, conectores interoperáveis, motor especializado empacotado, updater automático, macOS, teste manual em Windows e auditoria documental do Protocolo Universal/PTSA seguem necessários. Verificação manual de atualização: `HEUREKA.exe --verify-update HEUREKA_Setup.exe SHA256` compara o arquivo com o hash oficial antes de instalar. Não fornece assinatura digital nem baixa ou executa automaticamente. O pacote Windows depende da confirmação do job remoto; não confundir workflow com EXE homologado.
 
## Resultado local da revisão
40/40 testes aprovados (incluindo motores originais, sem skips), 24/24 operações GUI no Chromium, pacote Linux compilado e autoteste aprovado. Cópia SQLite por executável congelado com SHA-256 idêntico. Logs em docs/logs/R07-*.
 
## Atualização — CI concluído
Run 50649713659: Windows x64 e Linux aprovados. Windows: build, autoteste, compilação Inno, instalação, execução instalada, reinstalação + preservação do hash do banco, desinstalação + preservação do hash, artifact upload. O ZIP do Windows (17.018.676 bytes) foi baixado e o hash conferiu com digest do GitHub. EXE 17.520.551 bytes; SHA-256 3be22405061901d50843bdf6df6897350f18c656e47e3b74f54ef4ba4c11eebb. Testes Core Windows e Linux aprovados no run 50649713549; job science ainda rodando na consulta. Versão candidata offline, não homologação independente. Consulte release.json.

Confirmação final do run 50649713549: core Windows, core Ubuntu e science todos concluídos com sucesso. Os testes nativos foram executados na suíte science (HEUREKA_TEST_NATIVE=1). Nenhuma alteração posterior de código executável; commit documental apenas. A ciência externa e as demais limitações permanecem.
