"""Resultados em GeoDataFrames prontos para a página web (Leaflet, EPSG:4326)."""

import geopandas as gpd
from shapely.geometry import LineString

from ciclo import rotas


def malha(G, tolerancia_graus=0.00002):
    """Arestas com risco e nome, uma por via (ida e volta viram uma linha só).

    A geometria é simplificada com `tolerancia_graus` (0,00002° ≈ 2 m) para
    deixar o arquivo leve. Entre os dois sentidos fica o de maior risco.
    """
    gdf = gpd.GeoDataFrame(
        [
            {"u": min(u, v), "v": max(u, v), "risco": d["risco"], "nome": _nome(d), "geometry": _geometria(G, u, v, d)}
            for u, v, d in G.edges(data=True)
        ],
        crs="EPSG:4326",
    )
    gdf = gdf.sort_values("risco", ascending=False).drop_duplicates(["u", "v"])
    # Simplifica e já arredonda na grade de 5 casas decimais usada ao gravar. Vias com
    # menos de cerca de 1 m colapsam nesse arredondamento e são descartadas.
    gdf["geometry"] = gdf.geometry.simplify(tolerancia_graus).set_precision(1e-5)
    gdf = gdf[~gdf.geometry.is_empty & (gdf.geom_type == "LineString")]
    gdf["risco"] = gdf["risco"].round(2)
    return gdf[["risco", "nome", "geometry"]].reset_index(drop=True)


def rotas_web(G, tabela, nome_peso):
    """Uma linha por rota: a curta uma vez por par e a segura para cada α maior que zero.

    `tabela` é o rotas_pares.csv; `nome_peso(alfa)` dá o atributo de peso usado
    para encontrar a rota segura daquele α. Com α = 0 a rota segura é a curta,
    então a página usa a curta nesse caso.
    """
    linhas = []
    for (bairro, polo_id), grupo in tabela.groupby(["bairro", "polo_id"]):
        primeira = grupo.iloc[0]
        linhas.append({
            "bairro": bairro, "polo_id": polo_id, "tipo": "curta", "alfa": None,
            "dist_m": round(primeira["dist_curta_m"]),
            "fator_desvio": 1.0,
            "frac_risco_alto": round(primeira["frac_risco_alto_curta"], 3),
            "geometry": _linha_rota(G, primeira["nos_curta"], "length"),
        })
        for r in grupo[grupo["alfa"] > 0].itertuples():
            linhas.append({
                "bairro": bairro, "polo_id": polo_id, "tipo": "segura", "alfa": r.alfa,
                "dist_m": round(r.dist_segura_m),
                "fator_desvio": round(r.fator_desvio, 3),
                "frac_risco_alto": round(r.frac_risco_alto_segura, 3),
                "geometry": _linha_rota(G, r.nos_segura, nome_peso(r.alfa)),
            })
    return gpd.GeoDataFrame(linhas, crs="EPSG:4326")


def bairros_web(bairros_geo, tabela, polo_principal="P1"):
    """Polígonos dos bairros com os indicadores de cada α.

    Para cada α, cria as colunas fator_<polo_principal>_<α>, fator_mediano_<α> e
    risco_alto_segura_<α> (mediana dos polos), com α escrito como 1_5.
    """
    gdf = bairros_geo[["name", "geometry"]].rename(columns={"name": "bairro"}).to_crs("EPSG:4326")
    for alfa, grupo in tabela.groupby("alfa"):
        sufixo = str(alfa).replace(".", "_")
        mediana = grupo.groupby("bairro").agg(
            fator_mediano=("fator_desvio", "median"),
            risco_alto_segura=("frac_risco_alto_segura", "median"),
        )
        principal = grupo[grupo["polo_id"] == polo_principal].set_index("bairro")["fator_desvio"]
        gdf[f"fator_{polo_principal}_{sufixo}"] = gdf["bairro"].map(principal).round(3)
        gdf[f"fator_mediano_{sufixo}"] = gdf["bairro"].map(mediana["fator_mediano"]).round(3)
        gdf[f"risco_alto_segura_{sufixo}"] = gdf["bairro"].map(mediana["risco_alto_segura"]).round(3)
    return gdf


def polos_web(origens_destinos):
    """Pontos dos polos (posição original, não o nó do grafo)."""
    polos = origens_destinos[origens_destinos["tipo"] == "destino_polo"]
    return gpd.GeoDataFrame(
        polos[["id", "nome"]],
        geometry=gpd.points_from_xy(polos["ponto_lon"], polos["ponto_lat"]),
        crs="EPSG:4326",
    ).reset_index(drop=True)


def grafo_web(G, origens_destinos):
    """Grafo compacto para a página rodar Dijkstra e A* no navegador.

    Os nós são numerados na ordem do id do OSM, para que a fila de prioridade da
    página desempate como o `heapq` do Python, que compara o id do nó. As arestas
    seguem a ordem de `G.edges`, a mesma usada por `rotas.adjacencia`.
    """
    nos = sorted(G.nodes)
    indice = {no: i for i, no in enumerate(nos)}
    od = origens_destinos
    return {
        # [lon, lat]: o OSM grava coordenadas com 7 casas, então o arredondamento não muda nada
        "nos": [[round(G.nodes[n]["x"], 7), round(G.nodes[n]["y"], 7)] for n in nos],
        # [origem, destino, comprimento em m, risco]
        "arestas": [[indice[u], indice[v], d["length"], d["risco"]] for u, v, d in G.edges(data=True)],
        "bairros": {r.nome: indice[r.no_grafo] for r in od[od["tipo"] == "origem_bairro"].itertuples()},
        "polos": {r.id: indice[r.no_grafo] for r in od[od["tipo"] == "destino_polo"].itertuples()},
    }


def salvar_geojson(gdf, caminho, casas=5):
    """Grava em GeoJSON (RFC 7946) com as coordenadas arredondadas em `casas` decimais."""
    gdf.to_file(caminho, driver="GeoJSON", COORDINATE_PRECISION=casas, RFC7946="YES")


def _nome(dados):
    nome = dados.get("name")
    if isinstance(nome, list):
        return ", ".join(nome)
    return nome if isinstance(nome, str) else None


def _geometria(G, u, v, dados):
    """Geometria da aresta de u para v. Arestas retas não têm `geometry` no OSMnx."""
    if "geometry" in dados:
        return dados["geometry"]
    return LineString([(G.nodes[u]["x"], G.nodes[u]["y"]), (G.nodes[v]["x"], G.nodes[v]["y"])])


def _distancia2(ponto, G, no):
    return (ponto[0] - G.nodes[no]["x"]) ** 2 + (ponto[1] - G.nodes[no]["y"]) ** 2


def _linha_rota(G, texto_nos, peso):
    """LineString da rota, juntando a geometria das arestas que o algoritmo escolheu."""
    nos = [int(n) for n in texto_nos.split(";")]
    pontos = []
    for u, v, dados in zip(nos[:-1], nos[1:], rotas.arestas_da_rota(G, nos, peso)):
        coords = list(_geometria(G, u, v, dados).coords)
        if _distancia2(coords[-1], G, u) < _distancia2(coords[0], G, u):
            coords.reverse()  # garante que a geometria vai de u para v
        pontos.extend(coords if not pontos else coords[1:])
    return LineString(pontos)
def intervencao_web(G, ligacoes_df):
    """GeoDataFrame com as ligações propostas pelo Kruskal em EPSG:4326."""
    linhas = []
    for r in ligacoes_df.itertuples():
        linhas.append(
            {
                "ligacao_id": r.ligacao_id,
                "frag_origem": int(r.frag_origem),
                "frag_destino": int(r.frag_destino),
                "comprimento_m": float(r.comprimento_m),
                "geometry": _linha_rota(G, r.nos_caminho, "length"),
            }
        )
    return gpd.GeoDataFrame(linhas, crs="EPSG:4326")