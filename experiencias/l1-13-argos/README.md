# L1-13 ARGOS — integração de contraprova virtual
Fonte oficial pin 554f61e97310c6ae7524872a6df39eeab768c04e, engine/world/__init__ e hashes no recibo; originais não republicados. Mundo de brinquedo 3x3, defeitos deliberadamente injetados. CARRASCO N0 nativo produz contraexemplo `dx=-1`, que vira replay exato no ARGOS existente, não pesquisa externa.

8/8 estados: normal passou 100% transições, sete defeitos detectados; teleporte/congelamento/exceção limitam cobertura, consequentemente sem alegar cobertura integral para esses. Regressão bounds→normal comparável, mesma cobertura, achados não reproduzidos, gate passou. CARRASCO encontrou -1 em 1 tentativa; replay defeituoso sai do mapa, corrigido mantém origem. Não altera motor principal; sem instalação/ativação.
