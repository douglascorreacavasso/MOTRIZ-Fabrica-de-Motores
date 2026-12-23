# N0 — inventário C/C++ declarativo (candidato MOTRIZ)

Base real: MOTRIZ-Fabrica-de-Motores main **b7d5206a0f1d61c960220101b72b2efe4ba90fc2**, edição remota 0.4.0; blob original motriz/extrator.py b455c5d06f2140e5abb7521ff7a6a9e3a37233ed. O ambiente 0.5.0 local não foi alterado ou homologado; a compatibilidade precisa ser reconciliada antes de aplicar o patch lá.

## O que foi implementado
- Novo reconhecedor **lexical declarativo limitado**, não uma AST C++ completa, em motriz/cpp_estatico.py. Extensões c/cc/cpp/cxx/h/hh/hpp/hxx/inl/ixx/cppm; header .h marcado C/C++ ambíguo. Leitura UTF-8 de arquivos regulares contidos na raiz explicitamente escolhida, sem seguir symlinks de arquivo, tamanho máximo 400 KB, 60 mil tokens, profundidade 48 e mil símbolos por arquivo. O scanner limita a fila ao orçamento configurado e 20 mil símbolos globais; Python/JS continuam primeiro e a análise C/C++ usa apenas o tempo restante. Resultado parcial sinalizado.
- Ignora comentários, strings e raw literals; não expande macros, não interpreta condicionais/template, não executa pré-processador; registra assinaturas/namespace/classes de escopo conhecido e sobrecargas, parâmetros declarados, retorno, declaração/definição, linhas iniciais/finais, SHA-256 da fonte e da assinatura. Dependências include literais seguras são **somente referências declaradas**, nunca abertas/resolvidas. Includes inseguros/dinâmicos geram aviso sem expor o valor. Macro/template/condicional marcado parcial. Contrato declarativo é hipótese a revisar, não ABI verificada.
- Filtra testes, fixtures, vendor/third_party, demos, benchmarks, código gerado e outros paths de exclusão para C/C++; não alterar seleção legada Python/JS. Dedupe por SHA-256 do arquivo e grupos de assinatura com ocorrências; assinatura igual não prova implementação equivalente nem se mistura entre projetos. Proveniência relativa e sem texto-fonte copiado na resposta estática. Licença não é inferida por nome; sai não verificada. Nenhum achado tem prova executável ou aptidão à extração.
- Integração em motriz/extrator.py e motriz/servico.py: resultados `analise_cpp` e `candidatos_estaticos` separados dos candidatos legados. Guarda por metadado e extensão impede auto-extração, seleção explícita, geração/registro de um motor C/C++ via fluxo legado. Não estende COPIAR/importador executável. O serviço devolve projeção limitada da fila de revisão; não há mudança de esquema/registro de motores. Serviço testado com objeto mock sem banco; não há homologação visual desta tela nem instalação.
- Recursos legados Python/JS abertos em context manager, sem mudar os resultados de análise. O cálculo de escala de candidatos antigos usa apenas total legado.

## Limites de segurança e precisão
Não há compilação, execução de fonte upstream, subprocess de compilador, biblioteca de parser carregada da fonte, CMake, make, shell, resolução de includes ou acesso a sites durante a varredura. Não há análise semântica, otimização, verificação de tipos, chamadas, ABI, side effects, dependência binária ou validade de licenças por AST. Construções ambíguas como inicialização por função, callbacks/ponteiros de função, macros que geram código, arrays em assinatura, variádicos, operadores sobrecarregados, especializações e alguns sufixos são omitidas, podendo gerar falsos negativos. O reconhecimento limitado não certifica acesso efetivo nem semântica de métodos definidos fora da classe; visibilidade desconhecida é rotulada. Declarações condicionais não representam configuração compilada. Fontes incompletas/limites geram estado incompleta e não entram na fila de candidatos. Arquivo não suportado ou link é recusado, não tratado como motor inexistente.

## Provas reais, apenas análise estática
10/10 testes Python unitários: fixtures autorais, negativos, strings/comentários/macros, includes não seguidos, symlinks, limites, dedupe, preservação Python/JS, guardas, projeção serviço com mock, interceptação de subprocess para garantir nenhum compilador é chamado.
A/B com extrator baseline real pinado, mesmas fixtures autorais de código não executado:
- A: 0 TP, 0 FP, 12 FN; recall 0; precisão indefinida (sem resultados).
- B: 12 TP, 0 FP, 0 FN; recall/precisão 100% **somente nesta fixture rotulada**, 23 negativos nomeados não detectados em ambas as condições; ausência de falsos positivos não é garantia em C++ arbitrário.
- 2 módulos Python/JS legados idênticos, 0 achados C/C++ aptos à ativação em ambas.
- Upstream benigno, 7 arquivos lidos em bancada isolada com Git SHA verificado (somente metadados/contagens no GitHub; nenhum código upstream publicado).
  - Ozz-animation [commit](https://github.com/guillaumeblanc/ozz-animation/tree/744eb9d99f606eda849acb0b1204f7a3dc20bca1), [MIT](https://github.com/guillaumeblanc/ozz-animation/blob/744eb9d99f606eda849acb0b1204f7a3dc20bca1/LICENSE.md): 4 arquivos, 0→4 módulos, 14 assinaturas estáticas; 6/6 API-alvo manuais Run/Validate dos três jobs. Não avaliado o conjunto completo de 375 fontes/headers nem testado runtime.
  - RecastNavigation [commit](https://github.com/recastnavigation/recastnavigation/tree/9f4ce64458dfae86e1239c525ddc219c4e9e06f1), [Zlib](https://github.com/recastnavigation/recastnavigation/blob/9f4ce64458dfae86e1239c525ddc219c4e9e06f1/License.txt): 3 arquivos, 0→3 módulos, 127 assinaturas estáticas; 6/6 APIs-alvo manuais de construção/consulta de navmesh. Não avaliado todo o repositório nem testado runtime.
Os 14+127 grupos de assinatura são evidência de inventário, não correspondem a 141 motores ou provas. Não há ground truth completo nas fontes upstream: não inferir precisão/recall global a partir das doze verificações manuais. 0 testes C/C++ ou terceiros executados.

## Reproduzir
Na raiz da branch, Python:
```sh
python -m unittest discover -s tests -p test_cpp_estatico_n0.py -v
```
Para o A/B, configure BANCA_AUTORIZADA e o diretório temporário do processo para a bancada de testes autorizada (no Windows, somente no disco E conforme orientação do proprietário). Obtenha o baseline de autoria do MOTRIZ pelo commit pinado e use a bancada isolada:
```sh
git show b7d5206a0f1d61c960220101b72b2efe4ba90fc2:motriz/extrator.py > "$BANCA_AUTORIZADA/extrator-baseline-verificado.py"
python tests/benchmark_cpp_estatico_n0.py --baseline "$BANCA_AUTORIZADA/extrator-baseline-verificado.py"
```
Opcional `--upstream DIRETORIO_DE_AMOSTRAS_PUBLICAS` com os sete arquivos mencionados no teste, todos com hashes pinados. O benchmark verifica Git blobs antes de ler e analisa cópia explicitamente limitada a esses arquivos; não procura fontes arbitrárias. Não inclui binários ou fontes upstream na publicação.
Próximos gates N0: revisão por extrator de AST de gramática pinada quando disponível (sem preprocessing/execução), teste em corpus amplo rotulado, reconciliação 0.5.0 local, verificação de licenças por módulo, comparação com catálogo e contratos existentes. Não ativar, não promover camada, não integrar Nerael.
