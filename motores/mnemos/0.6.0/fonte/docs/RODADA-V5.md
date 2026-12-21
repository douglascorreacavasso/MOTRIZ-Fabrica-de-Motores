# Rodada 05 — Quarentena e recuperação normalizada

- Quarentena manual: registros suspeitos ficam em tabela separada e não entram no treino até aprovação explícita; rejeição é registrada; IDs reservados e escopo validado. Não é detecção automática nem autenticação multiusuário. Uma aprovação não garante correção do rótulo e não compartilha o registro.
- Busca normalizada: distância RMS por intervalo do passaporte, exata em memória; sem FAISS e sem embeddings. Escopo e contrato obrigatórios. Busca antiga preservada.
- Studio local: nova aba Quarentena cognitiva (14 abas no código), botão de busca normalizada, correção da mensagem de importação atômica. API local com novas ações. Sem nova captura visual nesta rodada.
- Testes do pacote local: 18 aprovados, 2 ignorados por ausência de River. API de quarentena testada. Instalador Windows ainda não compilado, PTSA integral não certificado.
- Próximo: River/ADWIN, avaliação cega de transferência positiva, detecção automática de experiências suspeitas, Avalanche e instalador.
