# Pedalar com segurança em Natal

Projeto final de Algoritmos e Estrutura de Dados II (DCA3702), DCA/UFRN, Prof. Ivanovitch Silva.

O projeto modela as ruas de Natal como um grafo e usa caminhos mínimos (Dijkstra e A\*) e árvore geradora mínima (Kruskal) para responder duas perguntas: **quanto custa pedalar com segurança na cidade e onde investir em ciclofaixas para reduzir esse custo**.

- **Página web:** _(link do GitHub Pages)_
- **Vídeo:** _(link do vídeo)_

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

Os números citados nos notebooks são da rede baixada em 01/12/2026 e podem mudar se a rede for baixada de novo.

## Modelagem

| Elemento | Escolha |
|---|---|
| Nó | interseção |
| Aresta | trecho de via entre interseções |
| Direção | dirigida (MultiDiGraph do OSMnx) |
| Peso da rota curta | `length` (metros) |
| Peso da rota segura | `length × (1 + α · risco)`, com risco entre 0 e 1 derivado das tags OSM |
| α | quanto o ciclista aceita pedalar a mais para fugir do risco; α = 0 é a rota mais curta |
| Origens e destinos | centróides dos bairros até polos (UFRN, Ponta Negra etc.) |

Fator de risco, área de estudo, limitações do OSMnx e o registro de decisões estão em [documentos/modelagem.md](documentos/modelagem.md).

## Conteúdo do curso utilizado

Itens marcados com _(previsto)_ ainda não foram implementados. A tabela é atualizada conforme o projeto avança.

| Conceito | Onde aparece | Para que serve |
|---|---|---|
| Grafo dirigido e ponderado (MultiDiGraph) | `src/ciclo/rede.py`, `baixar_rede` | modelar as ruas com sentido e comprimento |
| Componente fortemente conexo | `src/ciclo/rede.py`, `baixar_rede` | garantir que toda origem alcança todo destino |
| Dijkstra | `src/ciclo/rotas.py` _(previsto)_ | rota mais curta e rota mais segura entre bairro e polo |
| A\* e heurística admissível | `src/ciclo/rotas.py`, notebook 02 _(previsto)_ | mesma rota com menos nós visitados; mostrar quando a heurística deixa de ser admissível |
| Union-find | `src/ciclo/arvore.py` _(previsto)_ | começar o Kruskal com os fragmentos de ciclovia já unidos |
| Kruskal (árvore geradora mínima) | `src/ciclo/arvore.py`, notebook 04 _(previsto)_ | menor conjunto de trechos novos que liga a rede cicloviária |

## Como executar

```bash
# cria e ativa o ambiente virtual
python -m venv .venv
.venv\Scripts\activate      # Linux/macOS: source .venv/bin/activate

# instala as dependências
pip install -r requirements.txt

# baixa a rede do OSM para data/raw/
python scripts/01_baixar_rede.py
```

Depois, abrir os notebooks em `notebooks/` na ordem.

_(Os próximos scripts e o `run_all.py` serão acrescentados aqui conforme forem criados.)_

## Resultados

_(A preencher com o fator de desvio por bairro, os gargalos, a comparação Dijkstra × A\* e a rede proposta.)_

| Notebook | O que responde |
|---|---|
| [`01_rede_e_risco`](notebooks/01_rede_e_risco.ipynb) | a rede, a cobertura das tags OSM e o fator de risco |
| `02_dijkstra_vs_astar` _(previsto)_ | H2: nós visitados e admissibilidade da heurística |
| `03_diagnostico_desvio` _(previsto)_ | **Parte 1:** fator de desvio por bairro (H1) e gargalos |
| `04_rede_minima_kruskal` _(previsto)_ | **Parte 2:** rede mínima de ligação e melhora do desvio (H3) |

## Página web

_(A preencher.)_ A página mostra a malha colorida pelo risco, as rotas curta e segura de cada bairro até um polo, os bairros coloridos pelo fator de desvio e a rede proposta pela Parte 2. Ela usa só resultados pré-calculados, exportados em GeoJSON para `docs/data/`.

## Limitações e próximos passos

**Limitações**

- **O risco vem só das tags do OSM.** Volume de tráfego, iluminação, horário e elevação ficam de fora, e `maxspeed` está em poucas vias.
- **O OSMnx ignora `oneway:bicycle`.** Ruas com contrafluxo liberado para bicicleta entram no grafo só no sentido dos carros.
- **Origens são centróides de bairro,** não endereços reais de quem pedala.

**Próximos passos**

_(A preencher.)_

## Declaração de uso de IA

_(A preencher: quais modelos foram usados, em quais etapas (código, página, textos, vídeo), que tipo de pedido foi feito e como a equipe revisou o resultado.)_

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
│   └── 01_baixar_rede.py         # baixa a rede de bicicleta da zona sul e leste
│
├── src/ciclo/                    # biblioteca (sem gráficos nem caminhos fixos)
│   └── rede.py                   # baixar, recortar, salvar e carregar a rede
│
├── notebooks/
│   └── 01_rede_e_risco.ipynb
│
├── docs/                         # página web (GitHub Pages) e GeoJSON exportados
└── figures/                      # figuras geradas pelos notebooks
```
