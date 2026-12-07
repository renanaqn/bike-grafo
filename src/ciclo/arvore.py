"""Árvore Geradora Mínima (Kruskal) para conectar fragmentos da rede cicloviária.

Passos da intervenção:
1. Identifica os componentes conexos de ciclovias e ciclofaixas existentes.
2. Calcula a menor distância pelas ruas (`length`) entre fragmentos próximos
   usando Dijkstra multi-origem com parada antecipada sobre `rotas.adjacencia`.
3. Executa Kruskal próprio com Union-Find (iniciando com os nós de cada
   fragmento já fundidos no mesmo conjunto) e confere o peso total com
   `networkx.minimum_spanning_tree`.
4. Aplica risco de ciclovia nos trechos novos selecionados e recalcula o fator
   de desvio seguro para avaliar a hipótese H3.
"""

import heapq
import math
import networkx as nx
import pandas as pd

from ciclo import risco, rotas

RISCO_CICLOVIA_NOVA = risco.calcular_risco_aresta({"highway": "cycleway"})  # 0.02


def eh_aresta_cicloviaria(dados: dict) -> bool:
    """Verifica se uma aresta possui infraestrutura cicloviária existente no OSM."""
    hw = risco._primeiro_valor(dados.get("highway"))
    if hw == "cycleway":
        return True
    return risco._extrair_cycleway(dados) is not None


def extrair_fragmentos_cicloviarios(
    G: nx.MultiDiGraph,
) -> tuple[list[set[int]], dict[int, int], list[tuple[int, int]]]:
    """Identifica os fragmentos conexos da infraestrutura cicloviária existente.

    Devolve:
    - lista de conjuntos de nós (um conjunto por fragmento conexo)
    - dicionário {no_do_grafo: id_do_fragmento}
    - lista de pares (u, v) das arestas cicloviárias existentes
    """
    H = nx.Graph()
    arestas_existentes = []

    for u, v, dados in G.edges(data=True):
        if eh_aresta_cicloviaria(dados):
            H.add_edge(u, v)
            arestas_existentes.append((u, v))

    componentes = sorted(nx.connected_components(H), key=len, reverse=True)
    no_para_frag = {}
    for idx, comp in enumerate(componentes):
        for no in comp:
            no_para_frag[no] = idx

    return componentes, no_para_frag, arestas_existentes


def _dijkstra_multi_origem_k_vizinhos(
    adj: dict[int, list[tuple[int, float]]],
    origens: set[int],
    no_para_frag: dict[int, int],
    frag_origem: int,
    k_vizinhos: int | None = 12,
) -> dict[int, tuple[float, list[int]]]:
    """Dijkstra multi-origem com parada antecipada ao atingir `k_vizinhos` fragmentos."""
    dist = {u: 0.0 for u in origens}
    anterior: dict[int, int] = {}
    fechados = set()
    fila = [(0.0, u) for u in origens]
    heapq.heapify(fila)

    encontrados: dict[int, tuple[float, int]] = {}

    while fila:
        custo_u, u = heapq.heappop(fila)
        if u in fechados:
            continue
        fechados.add(u)

        frag_u = no_para_frag.get(u)
        if frag_u is not None and frag_u != frag_origem:
            if frag_u not in encontrados:
                encontrados[frag_u] = (custo_u, u)
                if k_vizinhos is not None and len(encontrados) >= k_vizinhos:
                    break

        for v, w in adj[u]:
            if v in fechados:
                continue
            novo = custo_u + w
            if novo < dist.get(v, math.inf):
                dist[v] = novo
                anterior[v] = u
                heapq.heappush(fila, (novo, v))

    resultado: dict[int, tuple[float, list[int]]] = {}
    for frag_dest, (custo_min, no_dest) in encontrados.items():
        rota = [no_dest]
        while rota[-1] in anterior:
            rota.append(anterior[rota[-1]])
        resultado[frag_dest] = (custo_min, rota[::-1])

    return resultado


def distancias_entre_fragmentos(
    G: nx.MultiDiGraph,
    componentes: list[set[int]],
    peso: str = "length",
    k_vizinhos: int | None = 12,
) -> list[tuple[float, int, int, list[int]]]:
    """Calcula a menor distância pelas ruas entre pares de fragmentos.

    Se `k_vizinhos` for definido, busca os K fragmentos mais próximos de cada
    componente (garantindo que a árvore seja conexa e reduzindo o tempo para ~1s).
    """
    adj = rotas.adjacencia(G, peso)
    n_comp = len(componentes)

    no_para_frag = {}
    for idx, comp in enumerate(componentes):
        for no in comp:
            no_para_frag[no] = idx

    melhor_dirigido: dict[tuple[int, int], tuple[float, list[int]]] = {}
    for i, comp_i in enumerate(componentes):
        vizinhos_i = _dijkstra_multi_origem_k_vizinhos(
            adj, comp_i, no_para_frag, frag_origem=i, k_vizinhos=k_vizinhos
        )
        for j, (d, caminho) in vizinhos_i.items():
            melhor_dirigido[(i, j)] = (d, caminho)

    arestas_candidatas = []
    for i in range(n_comp):
        for j in range(i + 1, n_comp):
            opcoes = []
            if (i, j) in melhor_dirigido:
                opcoes.append(melhor_dirigido[(i, j)])
            if (j, i) in melhor_dirigido:
                opcoes.append(melhor_dirigido[(j, i)])
            if opcoes:
                custo_min, caminho_min = min(opcoes, key=lambda x: x[0])
                arestas_candidatas.append((custo_min, i, j, caminho_min))

    return arestas_candidatas


class UnionFind:
    """Estrutura de conjuntos disjuntos (Disjoint-Set) com compressão de caminho e rank."""

    def __init__(self, elementos):
        self.pai = {x: x for x in elementos}
        self.rank = {x: 0 for x in elementos}

    def find(self, x):
        while self.pai[x] != x:
            self.pai[x] = self.pai[self.pai[x]]
            x = self.pai[x]
        return x

    def union(self, a, b) -> bool:
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self.rank[ra] < self.rank[rb]:
            ra, rb = rb, ra
        self.pai[rb] = ra
        if self.rank[ra] == self.rank[rb]:
            self.rank[ra] += 1
        return True


def kruskal_fragmentos(
    componentes: list[set[int]],
    arestas_candidatas: list[tuple[float, int, int, list[int]]],
) -> tuple[list[tuple[float, int, int, list[int]]], float, int]:
    """Kruskal próprio com Union-Find começando com os fragmentos já fundidos."""
    todos_nos = [no for comp in componentes for no in comp]
    uf = UnionFind(todos_nos)
    representante_frag = {}

    for idx, comp in enumerate(componentes):
        nos_comp = list(comp)
        rep = nos_comp[0]
        for no in nos_comp[1:]:
            uf.union(rep, no)
        representante_frag[idx] = uf.find(rep)

    ordenadas = sorted(arestas_candidatas, key=lambda x: x[0])
    escolhidas = []
    peso_total = 0.0

    for custo, fa, fb, caminho in ordenadas:
        ra = representante_frag[fa]
        rb = representante_frag[fb]
        if uf.union(ra, rb):
            escolhidas.append((custo, fa, fb, caminho))
            peso_total += custo

    componentes_finais = len({uf.find(no) for no in todos_nos})
    return escolhidas, peso_total, componentes_finais


def conferir_mst_networkx(
    n_fragmentos: int,
    arestas_candidatas: list[tuple[float, int, int, list[int]]],
) -> float:
    """Calcula o peso total da MST via `networkx.minimum_spanning_tree` para conferência."""
    G_frag = nx.Graph()
    G_frag.add_nodes_from(range(n_fragmentos))
    for custo, fa, fb, _ in arestas_candidatas:
        G_frag.add_edge(fa, fb, weight=custo)

    mst = nx.minimum_spanning_tree(G_frag, weight="weight", algorithm="kruskal")
    return float(sum(d["weight"] for _, _, d in mst.edges(data=True)))


def ligacoes_para_dataframe(
    ligacoes_kruskal: list[tuple[float, int, int, list[int]]],
) -> pd.DataFrame:
    """Converte as ligações escolhidas pelo Kruskal em DataFrame serializável em CSV."""
    linhas = []
    for idx, (custo, fa, fb, caminho) in enumerate(ligacoes_kruskal, start=1):
        linhas.append(
            {
                "ligacao_id": f"L{idx:02d}",
                "frag_origem": fa,
                "frag_destino": fb,
                "comprimento_m": round(custo, 1),
                "nos_caminho": ";".join(map(str, caminho)),
            }
        )
    return pd.DataFrame(linhas)


def aplicar_intervencao_no_grafo(
    G: nx.MultiDiGraph,
    ligacoes_kruskal: list[tuple[float, int, int, list[int]]],
    alfa: float = 1.5,
) -> tuple[nx.MultiDiGraph, set[tuple[int, int]]]:
    """Cria uma cópia do grafo aplicando risco de ciclovia nos novos trechos do Kruskal."""
    G_novo = G.copy()
    pares_novos: set[tuple[int, int]] = set()

    for _, _, _, caminho in ligacoes_kruskal:
        for u, v in zip(caminho[:-1], caminho[1:]):
            pares_novos.add((u, v))
            for a, b in ((u, v), (v, u)):
                if G_novo.has_edge(a, b):
                    for _, dados in G_novo[a][b].items():
                        dados["risco"] = RISCO_CICLOVIA_NOVA
                        dados["ciclovia_proposta"] = True
                        length = float(dados["length"])
                        dados["peso_seguro"] = length * (1.0 + alfa * RISCO_CICLOVIA_NOVA)
                        dados[risco.nome_peso_alpha(alfa)] = dados["peso_seguro"]

    return G_novo, pares_novos


def avaliar_impacto_desvio(
    G_antes: nx.MultiDiGraph,
    G_depois: nx.MultiDiGraph,
    df_od: pd.DataFrame,
    alfa: float = 1.5,
) -> pd.DataFrame:
    """Recalcula as rotas seguras antes e depois da intervenção para todos os pares bairro-polo."""
    bairros = df_od[df_od["tipo"] == "origem_bairro"]
    polos = df_od[df_od["tipo"] == "destino_polo"]
    peso = risco.nome_peso_alpha(alfa)

    adj_curta = rotas.adjacencia(G_antes, "length")
    adj_antes = rotas.adjacencia(G_antes, peso)
    adj_depois = rotas.adjacencia(G_depois, peso)

    linhas = []
    for b in bairros.itertuples():
        for p in polos.itertuples():
            h = rotas.heuristica_reta(G_antes, p.no_grafo)
            rota_c, dist_c, _ = rotas.astar(adj_curta, b.no_grafo, p.no_grafo, h)
            rota_a, _, _ = rotas.astar(adj_antes, b.no_grafo, p.no_grafo, h)
            rota_d, _, _ = rotas.astar(adj_depois, b.no_grafo, p.no_grafo, h)

            dist_a = rotas.comprimento_rota(G_antes, rota_a, peso)
            dist_d = rotas.comprimento_rota(G_depois, rota_d, peso)

            risco_a, alto_a = rotas.exposicao_risco(G_antes, rota_a, peso)
            risco_d, alto_d = rotas.exposicao_risco(G_depois, rota_d, peso)

            linhas.append(
                {
                    "bairro_id": b.id,
                    "bairro": b.nome,
                    "polo_id": p.id,
                    "polo": p.nome,
                    "dist_curta_m": round(dist_c, 1),
                    "dist_segura_antes_m": round(dist_a, 1),
                    "dist_segura_depois_m": round(dist_d, 1),
                    "fator_desvio_antes": round(dist_a / dist_c, 4) if dist_c > 0 else 1.0,
                    "fator_desvio_depois": round(dist_d / dist_c, 4) if dist_c > 0 else 1.0,
                    "risco_medio_antes": round(risco_a, 4),
                    "risco_medio_depois": round(risco_d, 4),
                    "frac_risco_alto_antes": round(alto_a, 4),
                    "frac_risco_alto_depois": round(alto_d, 4),
                }
            )

    return pd.DataFrame(linhas)