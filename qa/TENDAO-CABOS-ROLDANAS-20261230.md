# TENDÃO — motor independente de transmissão por cabo

## Convergência

Consulta à árvore pública MOTRIZ main (e95f9c23c58d10f58f661233d8cf014d3cd79295): não há pacote correspondente por nome aos termos cabo, tendão, roldana, polia, antagonista ou músculo. Os contratos vizinhos ROBOFICINA·FISICA-MESA-V5 e ROBOFICINA·ROBOS tratam movimento de mesa/bola e construção de robôs, não o modelo de comprimento/tensão de tendões. Complementa ENGRENAR, BIELA e CAME; não os substitui e não cria outro programa.

## Modelo

Motor próprio, Python padrão, determinístico, em milímetros, newtons e radianos. **Somente mecanismo virtual; sem comandos, hardware ou validação física.**

- Comprimento de referência L0: fornecido diretamente, ou soma de segmentos retos já conhecidos e arcos circulares explícitos (raio × ângulo).
- Acoplamento por junta: raio efetivo assinado r_i(q), constante ou interpolado linearmente em tabela validada. A variação do comprimento é a integral de cada r_i desde zero até q_i; não extrapola tabelas.
- Recolhimento: valor linear direto ou integral de raio × rotação de um tambor; positivo encurta comprimento livre. Os dois modos são mutuamente exclusivos.
- Tensão: elasticidade unilateral ideal, T = k max(0, L − L_livre), nunca compressiva. Limite declarado só emite diagnóstico, não reduz artificialmente a tensão.
- O Jacobiano de comprimento contém r_i(q). Pelo trabalho virtual, torque da junta é −T dL/dq; o torque de reação no tambor é −T d(recolhimento)/dθ.
- Antagonistas: sinais opostos dos raios efetivos, marcando separadamente se as duas direções estão sob tensão. Molas passivas contribuem com torque −k(q−q_ref).
- Energia elástica U = ½ k max(0,L−L_livre)² mais molas passivas. Rigidez local é a Hessiana de U em relação às juntas, com tambor mantido fixo; null em pontos não diferenciáveis. Não implica estabilidade global.

Referência de princípio de trabalho virtual e braços de momento: [A Novel Synthesis of Computational Approaches Enables Optimization of Grasp Quality of Tendon-Driven Hands](https://pmc.ncbi.nlm.nih.gov/articles/PMC3546350/). Nenhum código dessa publicação foi copiado.

## Interface

`motor.py: executar(entrada, parametros=None)`. Contrato `motor.json` tem oito exemplos analíticos, entradas/saídas tipadas. Suporta 1–8 juntas, 1–16 cabos, até 128 pontos por perfil de raio, segmentos/arcos explícitos; rejeita valores inválidos/NaN, referências conflitantes, nomes duplicados, comprimento não positivo e extrapolação. Os limites são de cálculo, não limites físicos de segurança.

Saídas: comprimento, comprimento livre efetivo, extensão/folga, tensão, braço efetivo assinado, torque por cabo, energia, recolhimento/reação do tambor, torques totais, Jacobiano, matriz de rigidez quando diferenciável e diagnósticos.

## Testes e limitação

`python -m unittest testes.test_tensao_cabos_tendoes -v`: 10/10 controles, 12 entradas inválidas, 100 estados aleatórios determinísticos de dois graus de liberdade. Erro máximo por diferenças finitas do trabalho virtual 1,78e−8 N·mm e diferença da rigidez 5,60e−9. Os resultados verificam matemática implementada, não ensaios de materiais ou mecanismo real.

Não resolve tangência/roteamento automático, atrito nas polias, capstan, perdas, elasticidade não linear, enrolamento real complexo, pré-tensão dinâmica, inércia, histerese, auto-colisão, contato de objetos ou equilíbrio de garra. Não dimensiona motores nem produz controle. A eventual ROBOFICINA PRO precisará de modelo geométrico e ensaios separados; este candidato não altera a normal nem é ativado pela lista embarcada.
