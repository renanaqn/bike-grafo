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
- Em um MultiDiGraph pode haver mais de uma aresta entre dois nós. O custo da rota usa a a aresta de menor peso.
- Gargalos: para cada polo, conta-se em quantas das rotas seguras que chegam a ele cada trecho aparece.
- Exposição ao risco (análise exploratória, acrescentada depois dos resultados da H1): para cada rota, o risco médio ponderado pelo comprimento e a fração do comprimento em vias de risco alto (risco ≥ 0,7). O fator de desvio mede quanto custa fugir do risco, mas não mostra quanto risco sobra na rota segura. Um bairro pode ter fator baixo justamente porque não há alternativa.

## Parte 2: Kruskal

1. Cada fragmento conexo de ciclovia ou ciclofaixa existente é um componente já unido: o union-find começa com os fragmentos fundidos.
2. O custo de ligar cada par de fragmentos é a distância pelas ruas, calculada com Dijkstra a partir de todos os nós do fragmento ao mesmo tempo. Cada fragmento é ligado aos 12 fragmentos mais próximos, e esses são os candidatos do Kruskal.
3. Kruskal sobre esse grafo de fragmentos dá a rede mínima de ligação.
4. Validação: os trechos novos passam a ter risco de ciclovia (0,02) e as rotas seguras da Parte 1 são recalculadas. Além do fator de desvio, mede-se a parte do caminho em vias de risco alto, porque uma ciclovia nova pode deixar a rota mais segura e mais longa ao mesmo tempo.

A implementação do Kruskal é própria, com union-find, e é conferida com `networkx.minimum_spanning_tree`.

## Polos atratores

Sete polos distribuídos nas Zonas Sul e Leste, cobrindo ensino, saúde, comércio, transporte e lazer (coordenadas em WGS84 `EPSG:4326`, projetadas para `EPSG:31985` no código):

| ID | Polo | Bairro (Zona) | Coordenadas (Lat, Lon) |
|---|---|---|---|
| P1 | UFRN - Campus Central (Reitoria / Setores de Aula) | Lagoa Nova (Sul) | `-5.8425, -35.1994` |
| P2 | IFRN - Campus Natal-Central | Tirol (Leste) | `-5.8118, -35.2036` |
| P3 | Midway Mall (cruzamento Bernardo Vieira × Salgado Filho) | Tirol / Lagoa Nova (Leste/Sul) | `-5.8114, -35.2063` |
| P4 | Hospital Universitário Onofre Lopes (HUOL / UFRN) | Petrópolis (Leste) | `-5.7867, -35.1950` |
| P5 | Ribeira (Terminal / Largo Junqueira Aires) | Ribeira (Leste) | `-5.7766, -35.2054` |
| P6 | Praia de Ponta Negra (Calçadão / Morro do Careca) | Ponta Negra (Sul) | `-5.8824, -35.1660` |
| P7 | Parque das Dunas (Bosque dos Namorados) | Tirol (Leste) | `-5.8105, -35.1932` |

## Decisões

| Decisão | Situação | Escolha |
|---|---|---|
| Área de estudo | tomada em 01/12/2026 | Zona Sul e Zona Leste, mais a ciclovia da Via Costeira |
| Origens | tomada | centróides dos bairros da área de estudo |
| Valores de risco por tipo de via | tomada em 04/12/2026 | Risco base por `highway`: `cycleway = 0,05`; `living_street = 0,15`; `residential = 0,25`; `unclassified/service = 0,30`; `tertiary = 0,50`; `secondary = 0,70`; `primary = 0,90`; `trunk = 1,00` (padrão desconhecido `0,40`). Redução multiplicativa por `cycleway`: `track/separate = ×0,15`, `lane = ×0,45`, `shared_lane = ×0,75`. Ajustes aditivos por `maxspeed` (`≥60 km/h: +0,08`; `≥50 km/h: +0,04`; `≤30 km/h: −0,03`) e `lanes` (`≥3 faixas: +0,06`; `1 faixa: −0,02`), usando padrões da hierarquia viária quando ausentes, truncado em `[0,02; 1,00]`. |
| Valor(es) de α | tomada em 04/12/2026 | **Principal:** `α = 1,5` (ciclista aceita até 2,5× a distância no pior risco `r = 1`, alinhado à tolerância de desvio de ciclistas utilitários na literatura de *Level of Traffic Stress*). **Calculados:** `α ∈ {0; 0,5; 1,5; 3,0}` (rota mais curta, tolerante, base e avesso ao risco). **Controle na página** (alterado em 08/12/2026): `α ∈ {0,5; 1,5; 3,0}`, sem o 0, porque com α = 0 a rota segura coincide com a curta e as duas ficariam sobrepostas no mapa. |
| Lista de polos | tomada em 04/12/2026 | 7 polos (`P1` a `P7`, tabela acima): UFRN Campus Central, IFRN Natal-Central, Midway Mall, HUOL, Ribeira, Praia de Ponta Negra e Parque das Dunas. |
| Limiar de desvio alto e limiares das hipóteses | tomada em 04/12/2026 | Definidos em [problema.md](problema.md#hipóteses): desvio alto `> 1,2` (+20%); **H1** validada se `≥ 1/4` dos bairros tiverem desvio alto até a UFRN; **H3** validada se o número de bairros com desvio alto cair pelo menos `pela metade` após a intervenção do Kruskal. |
| H3 sem bairros com desvio alto | tomada em 08/12/2026, depois dos resultados | Quando nenhum bairro tem desvio alto até a UFRN antes da intervenção, o veredito da H3 é "não testável". Antes, a regra `0 ≤ 0/2` dava "confirmada". |
| Candidatos e custo das ligações do Kruskal | tomada em 06/12/2026 | Custo de uma ligação: distância pelas ruas (`length`), não o peso seguro, porque mede quanto de ciclofaixa seria construído. Candidatos: os 12 fragmentos mais próximos de cada um, para não calcular todos os pares. Trechos novos recebem o risco de ciclovia (0,02). |
| Efeito da rede proposta | tomada em 08/12/2026, depois dos resultados | Além do fator de desvio, o notebook 04 mede a parte do caminho em vias de risco alto antes e depois, o mesmo indicador da exposição ao risco. A troca do mapa de desvio para o cenário "depois" na página foi descartada, porque o fator de desvio quase não muda (mediana de 1,0590 para 1,0585). |
| Indicador de exposição ao risco | tomada em 06/12/2026, depois dos resultados da H1 | Análise exploratória, não hipótese. A H1 foi refutada (nenhum bairro com desvio alto até a UFRN), o que deixa a H3 sem como ser testada. Para dar um alvo à Parte 2, cada rota passa a ter também o risco médio e a fração em vias de risco alto. Limiar de risco alto: `0,7`, o risco base da secondary. Nenhuma tertiary, via residencial ou local chega a esse valor (a tertiary vai até 0,58), e cerca de 97% das arestas secondary, primary e trunk sem ciclofaixa ficam acima dele. |