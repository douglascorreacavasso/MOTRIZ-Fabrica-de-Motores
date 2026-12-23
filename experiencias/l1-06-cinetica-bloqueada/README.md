# L1-06 CINÉTICA — fonte bloqueada e contraprova IMPACTO N0
Consumidor 0.5.0 só manifesto; histórico V0.6 archive em sandbox indisponível, sem fonte GitHub/Library localizada. Não é integração CINÉTICA e não executamos MuJoCo/Drake/SOFA.

Fixture independente de blocos virtuais: queda livre antes de contato e repouso sobre piso. Quadro final 0,2s converge ao analítico (erros 0,004867→0,002467→0,001267m); porém `fim` difere do quadro final por 0,04171→0,02021→0,00992m. A rotina simular percorre round(T/dt)+1 incluindo integração após registrar último quadro. Diagnóstico: resultado `fim` temporalmente desalinhado. Contato/repouso sem penetração e entrada inválida passaram. Gate REPROVADO. A prova original N0 não cobria esse caso. Motor anterior preservado, sem ativação/alteração.
