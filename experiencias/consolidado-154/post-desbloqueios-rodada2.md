# Consolidação pós-desbloqueios, rodada 2
Preserva matriz histórica 154/154 examinadas: 98 parciais, 9 gates nativos de escopo limitado, 3 rejeitadas, 44 bloqueadas, zero homologações produtivas. Da primeira rodada pós-matriz (oito candidatos com gate nativo) mais sete candidatos delimitados foram testados, todos com 6/6 provas da Fábrica, 300 chamadas de stress e nenhum ativo. Os positivos adicionais foram executados no guard original, sem relaxá-lo. Não converter os 15 resultados a "15 receitas completas".

| Receita | Candidato | Testes diretos / verificação adicional | Prova |
|---|---|---|---|
| L3-01 | MÉTRON 0.1.2 | 10/10; quatro filhos juntos, positivo idêntico | c69057ad2c375fd38fef6d177ff93079e7f72868 |
| L4-02 | Olho de Câmera 0.1.0 | 8/8; círculos gerados internamente, 3 filhos; sem câmera/sonar | f4411143eebdd3b76566b880c0679f53a3d6d758 |
| L2-13 | Medidor de Vídeo 0.1.1 | 8/8; reset de IDs geométricos em corte .5s | 3d559cf7d5604ce37b8b97440aa4adf32f6776a6 |
| L2-17 | Críticos de Vídeo 0.1.0 | 9/9 e 256 pares contra ótimo bruto; sem ações | afb471d123993f44cd9a1ca7d9155d3d2374cd0d |
| L2-08 | Manequim 0.1.1 | 6/6 e 12 quadros validados no rig ÂNIMA real; eixo virtual único | 4a812c8f926bccd33bba046e76da775485e14ab3 |
| L2-06 | Réplica por ângulos 0.1.1 | 11/11, malha voxel fechada e topologia; sem reconstrução real | d7124f75c4449c300b13ae09fa5cabd8fd46b92a |
| L2-05 | Rastreio geométrico 0.1.1 | 9/9, quinas/fronteiras de malha e linhas ortogonais; sem temporal | 5a813fe4fe147c970a8ac5bacbf8be7852f74867 |

## Bloqueadores que não são resolvidos por estes gates
1. Fontes originais: ONIRIA v0.7 SHA256 6c9681a8a5ee499efa9a572b62690e80e722445f2e95a508862e4c0293e1c532 (v0.8 também não recuperada); MORFOGENESE V0.7 SHA256 f7f9e8ecbfc1eefe994fdde81f304d41d0644e331b195f59213b1e7e48746a4d; DÉDALO base v0.5 SHA256 cca8d161ad7381d44a15bd99d9c1836e0d6ab4b2161468c3678aa365207c2917 (delta v0.6 disponível e não executável sozinho), CINÉTICA v0.6, HEFESTO v0.6, MATÉRIA v0.6, ATLAS v0.6, IMAGINE, New API/CMP, MIMESIS dependências ausentes. Não inferir código original a partir de documentação.
2. Dependências externas: ORFEU Demucs htdemucs_6s pesos e dependências não verificados offline; não instalar/baixar em contexto atual. MIMESIS COLMAP não comprovado. Alternativa voxel L2-06 não é marching cubes, não soluciona nuvem densa, reconstrução ou precisão métrica.
3. Contraprovas preservadas: GÊNESIS duas variantes sem ganho; PRÁXIS três atalhos em novos holdouts, mas agregado 1.012x abaixo gate 20%; PERSUAS rejeitada e escopo técnico agregado. Não reexecutar as mesmas seeds para escolher sucesso.
4. Semântica e uso real: imagem com OCR, interpretação de materiais, áudio/voz natural, captura de dispositivos, posição métrica, integração com consumidores reais, física/hardware ou ações externas não foram demonstrados. Candidatos CPU não substituem os módulos específicos de domínio nem os gates ponta-a-ponta.
5. NERAEL: nenhuma integração, banco ou produção tocados.

## Continuidade concreta
Recuperar pacotes/contratos originais em ambiente autorizado e confirmar hashes; executar testes dos componentes reais com novas hipóteses predefinidas, entrada/saída e baseline; só então retestar descendentes na ordem. Manter versões anteriores, reavaliar usuário para operações externas, jamais promover pelo mero resultado sintético.
