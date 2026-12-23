# MEGAZORD L7-03 — R2: interface autoral de assistência reversível

**Resultado parcial, não homologado em produção.** Continuidade da experiência anterior, commit 8b27104eb2e962d02b6177df67b83ad7e98cc70e. A lacuna desta rodada era uma interface real de operador, com consentimento explícito e pós-condição protegida, e não a repetição do teste de nome acessível.

## Funcionamento

1. A interface observa somente o DOM da própria página de demonstração, em iframe de mesma origem, com hash SHA-256 dos bytes, estado e geometria.
2. New API nativa executa um job HTTP loopback autenticado. MotorRegras, Metacognição e Receitas V32 nativos decidem/planejam em escopo fechado, com oito módulos fixados por SHA-256 (provenance.json).
3. A interface mostra o plano e os hashes antes/depois; exige marcação explícita de consentimento vinculada ao hash do plano. O job apenas planeja; o controller autoral faz o patch fixo no arquivo descartável. Antes de gravar, recusa bytes divergentes.
4. O operador verifica o estado real do botão por DOM/teclado, sem alterar geometria. O controlador valida a pós-condição, vincula recibo ao hash e restaura os bytes automaticamente se a pós-condição falha e o candidato está intacto.
5. A restauração manual exige consentimento e hash do candidato; recusa sobrescrever bytes externos divergentes. Recibo de restauração vinculado ao SHA original.

O alvo é uma página inteiramente autoral, não BIM, sem acesso ao desktop, aplicativos reais, arquivos pessoais, NERAEL ou Forja. Não existe campo de caminhos, código ou comandos arbitrários. Servidor somente loopback; navegador em perfil descartável, sem rede externa permitida. Confirmações foram simuladas pelos testes por cliques reais. Não são consentimentos humanos para atuação externa.

## Evidência executada (Windows Edge headless)

34/34 verificações aprovadas; sete jobs New API efetivos (queued/running/completed). Bloqueios: falta de autenticação, operação não cadastrada, campos inesperados, escopo falso, evidência contraditória, plano bloqueado, estado já correto, falta de consentimento/hash incorreto, conflito pré-edição e conflito de rollback. Falha deliberada na pós-condição restaurou automaticamente o original; rollback explícito também restaurou os bytes originais. Enter abriu e fechou o painel e sincronizou aria-expanded. Geometria preservada; três PNGs diretos antes/depois/rollback byte-idênticos. Capturas do iframe registraram 68 e 29 pixels divergentes (ambas <0,05%); não são idênticas. Nenhum erro de página. Quatorze tentativas de script externo injetado pelo produto de segurança do ambiente foram bloqueadas; zero requests externos permitidos. Sem instalação, reboot ou alteração de app real.

- `proof.json`: trilha causal, checks, oito pins, hashes e recibos. SHA-256: e8db9552983814f04df7c6f20a7d63c98070dcfe4f0b890a43a82735598b3d4e.
- Capturas reais: 02-ui-plan.png, 03-ui-stale.png, 04-ui-auto-rollback.png, 05-ui-keyboard-open.png, 07-ui-verified.png, 08-ui-rollback.png.
- Imagens diretas canônicas: 01-direct-before.png, 06-direct-after.png, 08-direct-rollback.png.

## Reproduzir de forma isolada

Python, Playwright, Pillow e Edge Windows (já presentes na máquina de prova). Prepare os oito módulos exatos conforme provenance.json e a experiência anterior; source/rules, source/recipe, source/meta e source/api. Não incluímos cópias de módulos nativos. Em PowerShell, a partir desta pasta, use caminhos absolutos para source, pins e um diretório de stage que ainda não exista:

```powershell
$env:L703_SOURCE='C:\teste\source'
$env:L703_PINS=(Join-Path $PWD 'provenance.json')
$env:L703_STAGE='C:\teste\proof-novo'
$env:OMP_NUM_THREADS='2'
$env:OPENBLAS_NUM_THREADS='2'
python -B ui-test.py
```

Para abrir a interface manualmente em uma sessão isolada, configure as mesmas variáveis com outro stage novo e execute o seguinte; abra somente o endereço loopback impresso. Ctrl+C encerra e libera os servidores.

```powershell
python -B -c "import os; from controller import Workshop; w=Workshop(os.environ['L703_STAGE'],os.environ['L703_SOURCE'],os.environ['L703_PINS']); print(w.web(),flush=True); input('Enter para fechar: '); w.close()"
```

Limites: não é prova de percepção generalizada, Olho/Mão de Tela reais, Conversa Natural, voz, aprendizagem autônoma ou integração dos sete níveis. A observação DOM vem do próprio navegador local e não é verificação independente de páginas arbitrárias. A autorização é do contrato local fechado, não um mecanismo de segurança contra processos host maliciosos. L7-03 continua **parcial, gate principal bloqueado, sem promoção**; somente a lacuna UI→plano→consentimento→alteração reversível foi validada no escopo fixo.  

