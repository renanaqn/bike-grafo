"""Dijkstra e A*, com contagem de nós visitados.

Os dois algoritmos trabalham sobre uma lista de adjacência simples, montada uma
vez por peso com `adjacencia`. Isso resolve o MultiDiGraph: entre dois nós fica
só a aresta de menor peso.

"Nós visitados" são os nós retirados da fila de prioridade e fechados (com a
distância final conhecida), na ordem em que foram fechados. O tamanho dessa
lista é a medida usada para comparar Dijkstra e A*.
"""

import heapq
import math

RAIO_TERRA_M = 6_371_009  # mesmo raio que o OSMnx usa para calcular `length`


def adjacencia(G, peso):
    """Lista de adjacência {u: [(v, custo), ...]} com a aresta de menor `peso` entre u e v."""
    menor = {u: {} for u in G.nodes}
    for u, v, dados in G.edges(data=True):
        w = dados[peso]
        if v not in menor[u] or w < menor[u][v]:
            menor[u][v] = w
    return {u: list(vizinhos.items()) for u, vizinhos in menor.items()}


def distancia_reta(G, a, b):
    """Distância em linha reta (great-circle, em metros) entre os nós a e b."""
    lat1, lon1 = math.radians(G.nodes[a]["y"]), math.radians(G.nodes[a]["x"])
    lat2, lon2 = math.radians(G.nodes[b]["y"]), math.radians(G.nodes[b]["x"])
    h = (
        math.sin((lat2 - lat1) / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    )
    return 2 * RAIO_TERRA_M * math.asin(math.sqrt(min(1.0, h)))


def heuristica_reta(G, destino, fator=1.0):
    """Heurística do A*: `fator` × distância em linha reta até o destino.

    É admissível quando o custo de toda aresta é pelo menos `fator` vezes o seu
    comprimento. Com o peso `length × (1 + α · risco)` e risco ≥ 0, isso vale
    para fator = 1.
    """
    return lambda no: fator * distancia_reta(G, no, destino)


def _refazer_rota(anterior, destino):
    rota = [destino]
    while rota[-1] in anterior:
        rota.append(anterior[rota[-1]])
    return rota[::-1]


def astar(adj, origem, destino, heuristica):
    """Menor caminho de origem a destino com A*.

    Devolve (rota, custo, lista de nós visitados). Se não houver caminho, a rota
    é vazia e o custo é infinito.
    """
    custo = {origem: 0.0}
    anterior = {}
    fechados = set()
    visitados = []
    fila = [(heuristica(origem), origem)]

    while fila:
        _, u = heapq.heappop(fila)
        if u in fechados:
            continue  # entrada antiga na fila, o nó já foi fechado com custo menor
        fechados.add(u)
        visitados.append(u)
        if u == destino:
            return _refazer_rota(anterior, destino), custo[u], visitados
        for v, w in adj[u]:
            novo = custo[u] + w
            if novo < custo.get(v, math.inf):
                custo[v] = novo
                anterior[v] = u
                heapq.heappush(fila, (novo + heuristica(v), v))

    return [], math.inf, visitados


def arestas_da_rota(G, rota, peso):
    """Atributos das arestas de uma rota encontrada com `peso`.

    Entre dois nós seguidos da rota, usa a mesma aresta que `adjacencia`
    escolheu: a de menor `peso`.
    """
    return [min(G[u][v].values(), key=lambda dados: dados[peso]) for u, v in zip(rota[:-1], rota[1:])]


def comprimento_rota(G, rota, peso):
    """Comprimento em metros de uma rota encontrada com `peso`."""
    return sum(aresta["length"] for aresta in arestas_da_rota(G, rota, peso))


def exposicao_risco(G, rota, peso, limiar_alto=0.7):
    """Risco médio da rota (ponderado pelo comprimento) e fração do comprimento em vias de risco alto.

    Devolve (risco_medio, fracao_risco_alto). As arestas precisam do atributo
    `risco` (ver risco.aplicar_risco_e_custo).
    """
    arestas = arestas_da_rota(G, rota, peso)
    total = sum(a["length"] for a in arestas)
    if total == 0:
        return 0.0, 0.0
    risco_medio = sum(a["length"] * a["risco"] for a in arestas) / total
    fracao_alto = sum(a["length"] for a in arestas if a["risco"] >= limiar_alto) / total
    return risco_medio, fracao_alto


def dijkstra(adj, origem, destino):
    """Menor caminho de origem a destino com Dijkstra.

    É o A* com heurística zero: a fila fica ordenada só pelo custo acumulado.
    Devolve (rota, custo, lista de nós visitados).
    """
    return astar(adj, origem, destino, lambda no: 0.0)
