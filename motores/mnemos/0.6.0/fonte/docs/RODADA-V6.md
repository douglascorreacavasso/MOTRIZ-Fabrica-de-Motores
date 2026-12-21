# Rodada 06 — Transferência validada e testes de dependências

- Nova avaliação isolada no receptor: compara modelos treinados com e sem as experiências compartilhadas, usando acurácia balanceada em retenção e avaliação recente. Exige autorização e passaportes idênticos, no mínimo 20 exemplos e 5 por classe por partição. Rejeita conflitos de rótulos e coincidência exata com partições de avaliação. Duplicados iguais não são reaproveitados.
- Critério experimental: retenção mínima de 70%, perda de até 2 pontos percentuais; ganho recente de pelo menos 2 pontos percentuais frente ao modelo treinado sem transferência e tolerância de até 2 pontos frente ao ativo. Importação atômica e reavaliação no momento do commit. Nenhum modelo é promovido pela transferência.
- A transferência legada permanece disponível, explicitamente identificada como cópia sem teste de ganho. Não confundir avaliação reutilizada com teste final cego independente.
- Previsões agora respeitam passaportes existentes.
- Matriz de CI com Windows e Linux, dependências mínimas e opcionais River/scikit-learn, testes de ADWIN e regressões de transferência. Os resultados só são válidos após a conclusão da execução.
- Próximos bloqueios: verificação de desempenho em dados reais, FAISS, Avalanche/Deep River, integração com programas, instalador Windows, revisão de segurança e licenças, evidências gráficas atuais, PTSA integral.

## Distribuição Windows
Workflow de compilação com PyInstaller e Inno Setup, geração de ICO a partir do SVG próprio, teste do executável e SHA-256 do instalador. Artefato de CI, não release pública. Ainda é necessário confirmar compilação, instalação limpa, atualização sobre versão existente, encerramento do servidor e interface gráfica no Windows. O banco permanece no diretório de dados do usuário.
