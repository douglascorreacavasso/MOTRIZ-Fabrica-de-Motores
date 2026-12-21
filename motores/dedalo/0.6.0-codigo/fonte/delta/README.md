# DÉDALO — Forja Evolutiva • v0.6.0
Pacote local, experimental e não publicado. Evolução da versão v0.5.0; v0.4.0 e v0.5.0 preservadas em ZIPs separados. Interface própria em Tkinter, inspirada em Webots e Choreonoid. Ícone e paleta mantidos.

## Executar
Extraia o ZIP, instale Python 3.10+ com Tcl/Tk e execute `ABRIR_DEDALO.bat` ou `python -m dedalo`. Não é instalador Windows; homologação Windows pendente. Capturas refeitas em Linux/Xvfb a 1360×850. Interface otimizada para tela de desktop.

Abas 01–08: funções anteriores de evolução planar 4R. Aba 09 Montagem: presets 4R e 6R, edição de chassi, rodas, massa, torque, lastro e posição; rejeição de sobreposição longitudinal e lastro fora da base; cálculo de massa, CG e margem estática aproximada. Importe JSON de montagem, converta o genoma planar selecionado ou exporte JSON/URDF/MJCF. Montagem não altera o genoma nem participa da evolução planar; a topologia continua limitada a um chassi, 4/6 rodas e lastro opcional.

Aba 10 Física 3D: adaptador ampliado para MuJoCo, opcional. **Não foi homologado:** a instalação da dependência falhou no ambiente de testes (nenhuma distribuição disponível). Não há medições físicas 3D nesta entrega. Para tentar localmente, em um ambiente Python isolado, `python -m pip install -r requirements-mujoco.txt`, depois `python -m unittest discover -s tests -v`. Não há fallback silencioso. A opção cascalho representa atrito reduzido, não partículas. O trabalho mecânico não equivale ao consumo elétrico.

CLI planar: `python -m dedalo --cli --seed 42 --population 24 --generations 12 --output resultados`.
CLI opcional MuJoCo: `python -m dedalo --mujoco --assembly evidencias/montagem/montagem.json --seconds 3 --terrain piso`.

## Evidências e documentação
- `docs/RODADA_030.md`: alterações, fontes oficiais, pendências.
- `docs/fluxograma.png` e `.svg`: arquitetura atualizada, tracejado = integração não validada/planejada.
- `docs/PESQUISA.md` e `docs/PLANO_DIRETOR.md`: planejamento anterior; RODADA_030 prevalece no estado atual.
- `evidencias/telas/`: doze capturas reais; `evidencias/painel-abas.jpg`: conjunto das telas.
- `evidencias/montagem/`: modelo 6R com lastro, JSON, MJCF e URDF; sem resultado físico 3D.
- `evidencias/testes_v050.txt`: testes da versão atual; `evidencias/testes.txt` e `evidencias_v010/`: registros anteriores.
- `SHA256SUMS.txt`: integridade dos arquivos distribuídos.

## Limitações
Não é um editor CAD arbitrário nem certificação de engenharia. A margem estática usa o retângulo dos centros de contato no chão ideal plano, não simula tombamento. Validação URDF/MJCF é estrutural via parser XML, não por ROS/MuJoCo. Outros motores externos (Menagerie, Revolve2, Evolution Gym, etc.) continuam pendentes. Nenhum upload, GitHub ou controle de hardware. Instalador único, integração com demais programas e auditoria integral PTSA/Protocolo Universal pendentes.

## Rodada 04 — Topologia modular
Aba 11: árvore de até 128 componentes rígidos (caixas); escolha o pai e adicione ou remova uma folha, configure dimensões, massa, deslocamento relativo, eixo unitário e tipo de junta. Importação JSON e exportação JSON/URDF. Métricas de massa e centro de massa em pose neutra, diagnóstico de sobreposição de caixas alinhadas. Sem dinâmica, sem colisões em movimento, sem edição de pivôs independentes; os limites de junta usam valores iniciais no formulário (ajustáveis no JSON). Não integra a evolução planar. Consulte `docs/RODADA_040.md`.

Registro documental confirmado no DOCUMENTA-O-BASE: https://github.com/douglascorreacavasso/DOCUMENTA-O-BASE/blob/main/DEDALO.md (commit 4aa252d68ade74846328a44fc89217f49797b0fb). Repositório próprio não localizado; criação indisponível no conector. Código permanece local.

## Rodada 05 — Cinemática articulada
Aba 12: selecione a junta, mova o controle e examine pivôs, CG e interferências em caixas orientadas. Edite pivôs e limites, verifique trajetória de 41 poses entre zero e pose atual ou exporte JSON/URDF/MJCF + relatório de pose. Sem dinâmica ou detecção contínua. O novo leitor aceita JSON antigo; a versão anterior não aceita o campo pivot do novo formato. A varredura não certifica ausência de colisões. Evidências e alternativa experimental em `evidencias/cinematica/`; consulte `docs/RODADA_050.md`.

## Rodada 06 — IK, CCD e coevolução
Aba 13 Avançado: biblioteca de quatro modelos, alvo XYZ e IK, CCD de pares, coevolução e aplicação do melhor candidato. Tudo geométrico, sem física 3D. Veja `docs/RODADA_060.md` para métricas, limitações e instalação opcional MuJoCo. `evidencias/testes_v060.txt` é o log atual; evidências anteriores permanecem históricas.
