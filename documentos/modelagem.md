# Modelagem

Este documento registra como o problema de [problema.md](problema.md) vira um grafo, como os algoritmos são aplicados e quais decisões foram tomadas. Toda decisão que muda um resultado entra na tabela de decisões no fim.

## Grafo

| Elemento | Escolha |
|---|---|
| Fonte | OpenStreetMap via OSMnx, `network_type="bike"` |
| Nó | interseção |
| Aresta | trecho de via entre interseções |
| Direção | dirigida (MultiDiGraph do OSMnx), maior componente fortemente conexo |
| Peso da rota curta | `length` (metros) |
| Peso da rota segura | `length × (1 + α · risco)` |

## Área de estudo

- União das zonas administrativas "Zona Sul" e "Zona Leste" do OSM.
- Mais um corredor de 50 m em volta da ciclovia da Via Costeira (way 41201132). Ela liga Ponta Negra a Mãe Luiza entre o Parque das Dunas e o mar, numa faixa que não pertence a nenhum bairro no OSM. Sem o corredor, a ciclovia ficaria cortada ao meio.
- A rede é baixada com uma margem de 500 m em volta da área, para não cortar rotas perto da borda.

As justificativas e as conferências estão em `scripts/01_baixar_rede.py` e no notebook `01_rede_e_risco.ipynb`.

## Fator de risco

Valor entre 0 e 1 para cada aresta, derivado das tags OSM:

- `highway`: trunk e primary com risco alto; secondary e tertiary intermediário; residential e living_street baixo; cycleway mínimo.
- `cycleway` (lane, track etc.): reduz o risco da via.
- `maxspeed` e `lanes`: ajustam o risco quando existem.
- Tags ausentes recebem um valor padrão pelo tipo de via.

**α** controla quanto o ciclista aceita pedalar a mais para fugir do risco. Com α = 0, a rota segura é igual à rota mais curta.

A cobertura das tags é desigual: `highway` está em todas as arestas, `lanes` em quase todas as vias principais e `maxspeed` é rara. Por isso o risco depende principalmente de `highway`. Os números estão no notebook 01.

### Mão única para bicicleta

O OSMnx decide o sentido das arestas pela tag `oneway` e não lê `oneway:bicycle`. Uma rua de mão única com contrafluxo liberado para bicicleta entra no grafo só no sentido dos carros. O notebook 01 mede quantas arestas estão nesse caso.

## Parte 1: Dijkstra e A\*

- Para cada par (centróide de bairro, polo), calcular a rota mais curta (peso `length`) e a rota mais segura (peso de segurança).
- Comparar Dijkstra e A\* na mesma consulta: o custo da rota deve ser igual e o número de nós visitados é registrado.
- A heurística do A\* é a distância em linha reta até o destino. Ela é admissível enquanto o custo de cada aresta for maior ou igual ao seu comprimento. Se ciclovias recebessem bônus (fator menor que 1), a heurística poderia superestimar e o A\* perderia a garantia de rota ótima. A correção é multiplicar a heurística pelo menor fator possível. Esse caso é mostrado no notebook 02.
- Em um MultiDiGraph pode haver mais de uma aresta entre dois nós. O custo da rota usa a aresta de menor peso.
- Gargalos: para cada polo, conta-se em quantas das rotas seguras que chegam a ele cada trecho aparece.

## Parte 2: Kruskal

1. Cada fragmento conexo de ciclovia ou ciclofaixa existente é um componente já unido: o union-find começa com os fragmentos fundidos.
2. O custo de ligar cada par de fragmentos é a distância pelas ruas, calculada com Dijkstra.
3. Kruskal sobre esse grafo de fragmentos dá a rede mínima de ligação.
4. Validação: os trechos novos passam a ter risco de ciclovia e o fator de desvio da Parte 1 é recalculado.

A implementação do Kruskal é própria, com union-find, e é conferida com `networkx.minimum_spanning_tree`.

## Decisões

| Decisão | Situação | Escolha |
|---|---|---|
| Área de estudo | tomada em 01/12/2026 | Zona Sul e Zona Leste, mais a ciclovia da Via Costeira |
| Origens | tomada | centróides dos bairros da área de estudo |
| Valores de risco por tipo de via | em aberto | |
| Valor(es) de α | em aberto | |
| Lista de polos | em aberto | candidatos: UFRN, IFRN, Ponta Negra, shoppings, terminais de ônibus |
| Limiar de desvio alto e limiares das hipóteses | em aberto | proposta em [problema.md](problema.md#hipóteses): 1,2, 1/4 dos bairros, metade; decidir antes de calcular as rotas |
