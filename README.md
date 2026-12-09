# Pedalar com segurança em Natal

Projeto final de Algoritmos e Estrutura de Dados II (DCA3702), DCA/UFRN, Prof. Ivanovitch Silva.

O projeto modela as ruas de Natal como um grafo e usa caminhos mínimos (Dijkstra e A\*) e árvore geradora mínima (Kruskal) para responder duas perguntas: **quanto custa pedalar com segurança na cidade e onde investir em ciclofaixas para reduzir esse custo**.

- **Página web:** https://renanaqn.github.io/bike-grafo/
- [Link do Vídeo no Youtube](https://youtu.be/Ym2PzVgZArE)

## Integrantes

- Marcelo dos Santos Vieira
- Renan de Aquino Pereira

## Problema e pergunta

Em Natal, a rede cicloviária é pequena e fragmentada: na zona sul e leste, só 3% dos quilômetros de via têm ciclovia ou ciclofaixa. Quem pedala escolhe entre a rota mais curta, que costuma passar por avenidas movimentadas, e uma rota mais tranquila, que pode ser bem mais longa.

**Parte 1. Diagnóstico.** Quanto custa, em metros a mais, pedalar com segurança, e onde esse custo é maior? Para cada par (bairro, polo), calculamos a rota mais curta e a rota mais segura e medimos o **fator de desvio seguro**:

```
fator de desvio = distância da rota segura / distância da rota mais curta
```

Bairros com fator alto não têm alternativa segura para chegar aos polos (UFRN, Ponta Negra, shoppings, terminais etc.).

**Parte 2. Intervenção.** Qual o menor conjunto de trechos novos de ciclofaixa que conecta a rede cicloviária existente, e quanto ele reduz o desvio seguro?

**Quem decide:** a prefeitura (SEMOB), no planejamento cicloviário. **Quem se beneficia:** quem pedala até a UFRN e pela cidade.

**Hipóteses**

Chamamos de **desvio alto** um fator de desvio acima de 1,2 (rota segura pelo menos 20% mais longa).

- **H1. Diagnóstico.** Pedalar com segurança custa caro em boa parte da cidade: pelo menos 1/4 dos bairros tem desvio alto até a UFRN.
- **H2. Algoritmo.** O A\* encontra a mesma rota que o Dijkstra visitando menos da metade dos nós.
- **H3. Intervenção.** A rede proposta pelo Kruskal reduz pelo menos pela metade o número de bairros com desvio alto.

Contexto, critérios de refutação de cada hipótese e escopo estão em [documentos/problema.md](documentos/problema.md).

## Dados

- **Fonte:** [OpenStreetMap](https://www.openstreetmap.org/copyright), baixado com OSMnx (`network_type="bike"`). Ruas, ciclovias, ciclofaixas e as divisões administrativas de Natal (zonas e bairros).
- **Área de estudo:** Zona Sul e Zona Leste (21 bairros) e a ciclovia da Via Costeira, que liga as duas.
- **Tags usadas no fator de risco:** `highway`, `cycleway`, `maxspeed` e `lanes`. A cobertura de cada uma está no notebook 01.
- **Obtenção:** `scripts/01_baixar_rede.py` baixa a rede e os polígonos para `data/raw/`. O grafo (`.graphml`) e o cache do OSM não são versionados; os polígonos são.

Os números citados aqui e nos notebooks são da rede baixada em 06/12/2026 (13.153 nós e 30.946 arestas) e podem mudar se a rede for baixada de novo.

## Modelagem

| Elemento | Escolha |
|---|---|
| Nó | interseção |
| Aresta | trecho de via entre interseções |
| Direção | dirigida (MultiDiGraph do OSMnx) |
| Peso da rota curta | `length` (metros) |
| Peso da rota segura | `length x (1 + α · risco)`, com risco entre 0 e 1 derivado das tags OSM |
| α | quanto o ciclista aceita pedalar a mais para fugir do risco; α = 0 é a rota mais curta |
| Origens e destinos | centróides dos bairros até polos (UFRN, Ponta Negra etc.) |

Fator de risco, área de estudo, limitações do OSMnx e o registro de decisões estão em [documentos/modelagem.md](documentos/modelagem.md).

## Conteúdo do curso utilizado

| Conceito | Onde aparece | Para que serve |
|---|---|---|
| Grafo dirigido e ponderado (MultiDiGraph) | `src/ciclo/rede.py`, `baixar_rede` | modelar as ruas com sentido e comprimento |
| Componente fortemente conexo | `src/ciclo/rede.py`, `baixar_rede` | garantir que toda origem alcança todo destino |
| Componentes conexos | `src/ciclo/arvore.py`, `extrair_fragmentos_cicloviarios` | encontrar os fragmentos de ciclovia e ciclofaixa que já existem |
| Dijkstra | `src/ciclo/rotas.py`, `dijkstra`; notebook 02 | rota mais curta e rota mais segura entre bairro e polo; referência para conferir o A\* |
| Dijkstra com várias origens | `src/ciclo/arvore.py`, `distancias_entre_fragmentos` | custo, pelas ruas, de ligar cada fragmento de ciclovia aos mais próximos |
| A\* e heurística admissível | `src/ciclo/rotas.py`, `astar` e `heuristica_reta`; notebook 02; página | mesma rota com menos nós visitados; mostrar quando a heurística deixa de ser admissível e como corrigir |
| Union-find | `src/ciclo/arvore.py`, `UnionFind` | começar o Kruskal com os fragmentos de ciclovia já unidos e evitar ciclos |
| Kruskal (árvore geradora mínima) | `src/ciclo/arvore.py`, `kruskal_fragmentos`; notebook 04 | menor conjunto de trechos novos que liga a rede cicloviária, conferido com `networkx.minimum_spanning_tree` |

## Bibliotecas e o papel de cada uma

Os algoritmos do projeto (Dijkstra, A\*, union-find e Kruskal) são implementações próprias. As bibliotecas obtêm os dados, conferem os resultados e desenham os mapas.

| Biblioteca | Papel na solução |
|---|---|
| [OSMnx](https://github.com/gboeing/osmnx) | baixa a rede de bicicleta e os limites dos bairros do OpenStreetMap, mantém o maior componente fortemente conexo e liga cada bairro e polo ao nó mais próximo do grafo |
| [NetworkX](https://github.com/networkx/networkx) | guarda o grafo (MultiDiGraph), acha componentes conexos e confere os nossos resultados: `shortest_path_length` para o Dijkstra e o A\*, `minimum_spanning_tree` para o Kruskal |
| [GeoPandas](https://github.com/geopandas/geopandas), shapely e pyproj | geometrias dos bairros, das rotas e da malha, troca de projeção (graus e metros) e gravação dos GeoJSON da página |
| pandas | tabelas de pares bairro-polo, rotas e resultados |
| scikit-learn | usado internamente pelo OSMnx para achar o nó mais próximo de um ponto |
| matplotlib | figuras dos notebooks |
| Jupyter | notebooks de análise, executados pelo `run_all.py` com `nbconvert` |
| [Leaflet](https://github.com/Leaflet/Leaflet) 1.9.4 | mapa interativo da página, carregado de CDN; o mapa de fundo vem dos tiles do OpenStreetMap |

As versões estão fixadas em `requirements.txt`.

## Como executar

```bash
# cria e ativa o ambiente virtual
python -m venv .venv
.venv\Scripts\activate      # Linux/macOS: source .venv/bin/activate

# instala as dependências
pip install -r requirements.txt

# reproduz tudo: rede, rotas, dados da página e notebooks (cerca de 6 minutos sem o download)
python run_all.py

# para ver a página localmente
cd docs
python -m http.server
```

O `run_all.py` executa, em ordem:

1. `scripts/01_baixar_rede.py`: baixa a rede de bicicleta do OSM para `data/raw/`. É pulado quando o grafo já existe; use `python run_all.py --baixar-rede` para baixar de novo. Como o OSM muda com o tempo, uma rede nova pode alterar um pouco os números dos notebooks.
2. `scripts/02_vincular_pontos.py`: liga os centróides dos bairros e os polos aos nós do grafo.
3. `scripts/03_calcular_rotas.py`: calcula a rota curta e a rota segura de cada par bairro-polo, para cada α.
4. `scripts/05_intervencao_kruskal.py`: encontra os fragmentos de ciclovia, escolhe as ligações com o Kruskal e recalcula as rotas seguras com a rede proposta.
5. `scripts/04_exportar_web.py`: exporta a malha, os bairros, os polos, as rotas e a rede proposta em GeoJSON, e o grafo compacto usado pela página, para `docs/data/`.
6. Os notebooks 01 a 04, gravando as saídas neles.

As etapas também podem ser rodadas separadamente, na mesma ordem. O script 05 roda antes do 04 porque a camada da rede proposta depende dele.

## Resultados

| Notebook | O que responde |
|---|---|
| [`01_rede_e_risco`](notebooks/01_rede_e_risco.ipynb) | a rede, a cobertura das tags OSM e o fator de risco |
| [`02_dijkstra_vs_astar`](notebooks/02_dijkstra_vs_astar.ipynb) | H2: nós visitados e admissibilidade da heurística |
| [`03_diagnostico_desvio`](notebooks/03_diagnostico_desvio.ipynb) | **Parte 1:** fator de desvio por bairro (H1), risco residual e trechos mais usados |
| [`04_intervencao_kruskal`](notebooks/04_intervencao_kruskal.ipynb) | **Parte 2:** rede mínima de ligação e efeito nas rotas (H3) |

Os resultados abaixo usam α = 1,5 e os 147 pares bairro-polo (21 bairros x 7 polos).

| Hipótese | Resultado | Em números |
|---|---|---|
| H1. Pelo menos 1/4 dos bairros tem desvio alto até a UFRN | **refutada** | nenhum dos 21 bairros; o maior fator é 1,145 (Praia do Meio), e nem com α = 3 algum passa de 1,2 |
| H2. O A\* visita menos da metade dos nós do Dijkstra | **confirmada na rota curta, refutada na segura** | na mediana dos pares, o A\* visita 24% dos nós do Dijkstra na rota curta e 55% na rota segura |
| H3. A rede proposta reduz pelo menos pela metade os bairros com desvio alto | **não testável** | como nenhum bairro tinha desvio alto até a UFRN, não havia o que reduzir |

### Parte 1. Quanto custa pedalar com segurança

Fugir do risco custa pouca distância: na mediana dos pares, a rota segura é 6% mais longa que a rota curta (fator 1,06), e a parte do caminho em vias de risco alto cai de 59% para 14%. Só 14 dos 147 pares têm desvio alto, e eles se concentram na zona sul: em Pitimbu, o fator mediano até os 7 polos é 1,24.

![Fator de desvio por bairro](figures/03_fator_desvio_bairros.png)

Como a H1 foi refutada, acrescentamos uma análise exploratória, registrada como posterior ao resultado: quanto risco sobra na rota segura (a parte do caminho em vias de risco 0,7 ou mais). Ela separa dois problemas diferentes:

- Na zona leste (Tirol, Areia Preta, Mãe Luiza, Praia do Meio), o desvio é pequeno porque não existe alternativa. Em Tirol, a rota segura ainda passa 54% do caminho em vias de risco alto, na mediana dos polos.
- Na zona sul (Pitimbu, Neópolis), a alternativa existe, mas é mais longa.

As vias de risco alto que mais rotas seguras não conseguem evitar são a Avenida Hermes da Fonseca, a Avenida Almirante Alexandrino de Alencar e a Avenida Nevaldo Rocha.

![Risco que sobra na rota segura, por bairro](figures/03_risco_residual_bairros.png)

### Dijkstra e A\*

O Dijkstra e o A\* deram o mesmo custo nos 294 casos (147 pares, rota curta e segura), conferidos também com o `networkx`. A H2 depende do peso. Na rota curta, a linha reta é uma estimativa próxima do custo que falta, e o A\* visita cerca de 1/4 dos nós. Na rota segura, cada metro custa entre 1,03 e 2,5 vezes o seu comprimento, a linha reta subestima mais o custo, e o A\* visita pouco mais da metade.

O notebook 02 também mostra uma heurística inadmissível: com um bônus de 50% nas ciclovias, o A\* sem correção errou a rota em 15 dos 147 pares.

![Proporção de nós visitados pelo A* em relação ao Dijkstra](figures/02_proporcao_nos_visitados.png)

### Parte 2. Rede proposta pelo Kruskal

A rede existente tem 29 fragmentos de ciclovia e ciclofaixa. O Kruskal os liga com 28 trechos novos, que somam 6,3 km, e o resultado confere com o `networkx.minimum_spanning_tree`. O efeito nas rotas é pequeno:

- 16 das 28 ligações têm menos de 50 m e somam só 257 m. São falhas de mapeamento no OSM, como uma ciclofaixa que termina antes do cruzamento;
- a rota segura muda em 39 dos 147 pares, e a parte do caminho em vias de risco alto cai, em média, de 20,0% para 19,1%;
- os pares com desvio alto passam de 14 para 9.

O Kruskal liga os fragmentos mais próximos entre si, e não os trechos por onde as rotas passam. Além disso, o fator de desvio não mede bem o efeito de uma ciclovia nova: de Santos Reis até a Ribeira, a parte em via de risco alto cai de 32% para 4%, mas o fator de desvio sobe de 1,00 para 1,06, porque a rota segura passa a desviar para usar a ligação nova.

![Rede existente e rede proposta pelo Kruskal](figures/04_intervencao_kruskal.png)

## Página web

A [página](https://renanaqn.github.io/bike-grafo/) mostra:

- a malha colorida pelo risco, ou os bairros coloridos pelo fator de desvio ou pelo risco que sobra na rota segura;
- ao clicar num bairro, a rota curta e a rota segura até o destino escolhido, com a distância e a parte em vias de risco alto de cada uma;
- um controle de α (0,5, 1,5 e 3), que troca a rota segura e o mapa de desvio;
- o Dijkstra e o A\* rodando no navegador, com os nós visitados por cada um, para a rota curta e a segura;
- a rede proposta pelo Kruskal, com o efeito dela nas rotas.

As rotas e os mapas usam resultados pré-calculados, exportados em GeoJSON para `docs/data/`. Para os nós visitados, a página baixa um grafo compacto (`docs/data/grafo.json`) e roda em JavaScript o mesmo A\* de `src/ciclo/rotas.py`; nos 294 casos conferidos, o custo e o número de nós visitados são iguais aos do Python. A página é publicada pelo GitHub Pages a partir da pasta `docs/` da branch `main`.

## Limitações e próximos passos

**Limitações**

- **O risco vem só das tags do OSM.** Volume de tráfego, iluminação, horário e elevação ficam de fora, e `maxspeed` está em poucas vias.
- **O OSMnx ignora `oneway:bicycle`.** Ruas com contrafluxo liberado para bicicleta entram no grafo só no sentido dos carros.
- **Origens são centróides de bairro,** não endereços reais de quem pedala.
- **Os valores de risco são uma escolha da equipe.** Eles seguem a hierarquia viária, mas não vêm de dados de acidentes, e a classificação de cada via depende de quem a cadastrou no OSM.
- **A H3 não pôde ser testada,** porque a H1 foi refutada. A análise de risco residual foi feita depois desse resultado e é exploratória.

**Próximos passos**

- **Kruskal com bairros e polos.** Incluir os bairros e os polos no Kruskal como fragmentos de um nó só, o que é a aproximação clássica da árvore de Steiner. Usa o mesmo código e deve atacar o risco residual da zona leste.
- **Ciclofaixa nas avenidas sem alternativa.** Simular ciclofaixa na Hermes da Fonseca, na Alexandrino de Alencar e na Nevaldo Rocha e medir quanto o risco residual cai.
- **Medir a intervenção pelo risco.** Avaliar ciclovias novas pelo risco residual, que mostra o ganho de segurança mesmo quando a rota fica mais longa.
- **Melhorar o risco.** Considerar o contrafluxo para bicicleta (`oneway:bicycle`) e, se houver, dados de acidentes ou de volume de tráfego.

## Declaração de uso de IA

Os dois integrantes usaram o mesmo modelo, o **Claude Opus 5.5 (Anthropic)**, pelo Claude Code no VS Code. Seguimos as regras de [CLAUDE.md](CLAUDE.md): as decisões de escopo e de modelagem foram da equipe, e todo código foi rodado antes de entrar.

| Etapa | Uso da IA |
|---|---|
| Problema e hipóteses | revisão de texto e sugestões; as hipóteses e os limiares foram decididos e registrados pela equipe antes dos cálculos |
| Código (`src/`, `scripts/`, `run_all.py`) | ajuda na arquitetura e implementação, correção de erros e revisão |
| Notebooks | criação das figuras e revisão dos resultados em busca de outras conclusões |
| Página web | feita inteiramente com apoio da IA: HTML, CSS e JavaScript, incluindo o Dijkstra e o A\* em JavaScript |
| Textos (README, documentos, roteiro) | revisão e sugestão |
| Vídeo | nenhum |

Os pedidos foram feitos em português, um por vez, e quase sempre ligados a uma issue. Alguns exemplos:

- "como implementar o A\* com contagem de nós visitados e conferir com o Dijkstra e o networkx";
- "revisar o notebook 04 e apontar erros de algoritmo";
- "quais são as possíveis melhorias para o Kruskal ter um melhor desempenho na questão de diferença no fator de desvio?";
- "revisar o texto e sugerir melhorias de organização".

### Como a equipe revisou

- A maior parte das mudanças foi feita numa branch, com pull request. O código que entrou direto na `main` (parte da Parte 2) foi revisado depois, e os erros encontrados foram corrigidos em pull requests próprios.
- A página foi testada no navegador, no computador e em largura de celular.
- Os erros encontrados na revisão foram corrigidos e registrados nos commits, como o veredito da H3, que saía "confirmada" com 0 bairros antes e depois.

## Referências

- BOEING, G. OSMnx: New methods for acquiring, constructing, analyzing, and visualizing complex street networks. *Computers, Environment and Urban Systems*, v. 65, p. 126-139, 2017.
- DIJKSTRA, E. W. A note on two problems in connexion with graphs. *Numerische Mathematik*, v. 1, p. 269-271, 1959.
- HART, P. E.; NILSSON, N. J.; RAPHAEL, B. A formal basis for the heuristic determination of minimum cost paths. *IEEE Transactions on Systems Science and Cybernetics*, v. 4, n. 2, p. 100-107, 1968.
- KRUSKAL, J. B. On the shortest spanning subtree of a graph and the traveling salesman problem. *Proceedings of the American Mathematical Society*, v. 7, n. 1, p. 48-50, 1956.
- OPENSTREETMAP. Dados © colaboradores do OpenStreetMap, licença ODbL. Disponível em: https://www.openstreetmap.org/copyright.

## Estrutura do repositório

```
bike-grafo/
├── README.md
├── CLAUDE.md                     # instruções para o Claude Code
├── requirements.txt              # dependências com versões fixadas
├── run_all.py                    # reproduz tudo em um comando
│
├── data/
│   ├── raw/                      # rede do OSM e polígonos da área (grafo e cache não versionados)
│   └── processed/                # grafo com custos, polos e resultados
│
├── documentos/
│   ├── problema.md               # problema, perguntas, hipóteses e escopo
│   └── modelagem.md              # grafo, fator de risco, algoritmos e decisões
│
├── scripts/
│   ├── 01_baixar_rede.py         # baixa a rede de bicicleta da zona sul e leste
│   ├── 02_vincular_pontos.py     # liga bairros e polos aos nós do grafo
│   ├── 03_calcular_rotas.py      # rota curta e segura de cada par bairro-polo
│   ├── 04_exportar_web.py        # GeoJSON e grafo compacto da página em docs/data/
│   └── 05_intervencao_kruskal.py # rede proposta pelo Kruskal e efeito nas rotas
│
├── src/ciclo/                    # biblioteca (sem gráficos nem caminhos fixos)
│   ├── rede.py                   # baixar, recortar, salvar e carregar a rede
│   ├── risco.py                  # fator de risco e peso seguro das arestas
│   ├── pontos.py                 # polos e ligação de bairros e polos ao grafo
│   ├── rotas.py                  # Dijkstra, A*, comprimento e exposição ao risco
│   ├── arvore.py                 # fragmentos de ciclovia, union-find e Kruskal
│   └── exportar.py               # camadas GeoJSON e grafo compacto para a página
│
├── notebooks/
│   ├── 01_rede_e_risco.ipynb
│   ├── 02_dijkstra_vs_astar.ipynb
│   ├── 03_diagnostico_desvio.ipynb
│   └── 04_intervencao_kruskal.ipynb
│
├── docs/                         # página web (GitHub Pages)
│   ├── index.html, app.js, estilo.css
│   └── data/                     # GeoJSON e grafo.json exportados pelo script 04
└── figures/                      # figuras geradas pelos notebooks
```
