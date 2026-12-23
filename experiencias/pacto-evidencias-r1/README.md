# PACTO R1 — evidências verificadas
[CI Linux verde 51318031888](https://github.com/douglascorreacavasso/MOTRIZ-Fabrica-de-Motores/actions/runs/51318031888), artefato de prova [17655477614](https://github.com/douglascorreacavasso/MOTRIZ-Fabrica-de-Motores/actions/runs/51318031888/artifacts/17655477614). Commit ensaiado `4e2fa95ea019c91e3d365c648296fb48f8924ef5`, branch isolada `candidate/pacto-compatibilidade-r1`. Readback código/teste idêntico ao publicado.
- 6/6 unittest; 20/20 casos da matriz: 3 positivos resolvidos como candidatos, 17 negativos abstidos; 0 falsos aceites. Baseline `validar()` aceita todos estruturalmente, como se espera do seu escopo. Não corresponde a promoção automática pelo MOTRIZ.
- Regressão estrutural 5/5 contratos reais ECO, MÉTRON, JANUS, VEREDITO e APRENDIZ, sem rodar código dos motores.
- Cascata direta a→b→c, recibo determinístico, mudança de artefato ainda que com novo pino coerente exige requalificação a/b/c, adulteração de recibo recusada.
- Desenvolvimento opt-in, sem registro, instalação, ativação, dados privados, execução de motores ou NERAEL. Contrato de transporte proposto, não prova de interoperabilidade real. A autoridade externa precisa mapear recibo confiável, licença e escopo reais; PACTO não inventa homologação.
[JSON detalhado](receipt.json).
