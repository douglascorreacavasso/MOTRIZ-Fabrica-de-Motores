# Motor candidato CorelDRAW 26
Adaptador original que utiliza o COM/SDK oficial instalado. Nenhum codigo, biblioteca, executavel ou binario Corel/pywin32 e redistribuido. 
Modo planejar: puro Python, validacao de SVG autocontido, arquivos nao escritos, PTSA reproduzivel.
Modo executar: exige Windows, CorelDRAW 26 registrado, Python local com pywin32 disponivel no ambiente do usuario; nao suportado no MOTRIZ empacotado/frozen. Chamar via contrato.rodar(...,limite_s=70), um job por vez; subprocesso aguarda no maximo 45 s. 
Entrada dados: svg, nome_saida seguro e unico, modo planejar/executar. SVG limitado a 250 KB, 1200 elementos, sem scripts, href externo, DTD, texto; largura/altura 64..4096; viewBox inteiro 0 0 W H, primeiro elemento retangulo opaco de fundo integral.
Saida projeto novo em saidas/nome_saida, sem sobrescrever. Mutex comum e bloqueio de Corel aberto; nenhum documento do usuario aberto. Se bloqueio/timeout, motor nao encerra Corel a forca; arquivo parcial isolado fica para auditoria. 
Vetor: CDR editavel e SVG exportado; prova de 4 formas nativas, tipos [3,3,2,1], sem bitmap. A exportacao SVG oficial inclui DOCTYPE; para previa independente local removemos exclusivamente a declaracao externa.
Prova host local CorelDRAW OEM 26.1.0.143; nao constitui validacao portatil ou pacote standalone. PTSA testa modo planejar, validacao e desempenho, nao 300 sessoes COM. Controle visual 4 formas originais: fidelidade, nao superioridade artistica. Resultados CDR podem variar metadados entre chamadas, SVG/PNG permaneceram hash-identicos.
