from pathlib import Path
import geopandas as gpd
import networkx as nx
import osmnx as ox
import pandas as pd
from shapely.geometry import Point

# Polos atratores pré-registrados em documentos/modelagem.md (WGS84 - EPSG:4326)
POLOS_ATRATORES: list[dict] = [
    {
        "id": "P1",
        "nome": "UFRN — Campus Central (Reitoria / Setores de Aula)",
        "bairro": "Lagoa Nova",
        "zona": "Sul",
        "lat": -5.8425,
        "lon": -35.1994,
    },
    {
        "id": "P2",
        "nome": "IFRN — Campus Natal-Central",
        "bairro": "Tirol",
        "zona": "Leste",
        "lat": -5.8118,
        "lon": -35.2036,
    },
    {
        "id": "P3",
        "nome": "Midway Mall (Bernardo Vieira x Salgado Filho)",
        "bairro": "Tirol / Lagoa Nova",
        "zona": "Leste/Sul",
        "lat": -5.8114,
        "lon": -35.2063,
    },
    {
        "id": "P4",
        "nome": "Hospital Universitário Onofre Lopes (HUOL)",
        "bairro": "Petrópolis",
        "zona": "Leste",
        "lat": -5.7867,
        "lon": -35.1950,
    },
    {
        "id": "P5",
        "nome": "Ribeira (Terminal / Largo Junqueira Aires)",
        "bairro": "Ribeira",
        "zona": "Leste",
        "lat": -5.7766,
        "lon": -35.2054,
    },
    {
        "id": "P6",
        "nome": "Praia de Ponta Negra (Calçadão / Morro do Careca)",
        "bairro": "Ponta Negra",
        "zona": "Sul",
        "lat": -5.8824,
        "lon": -35.1660,
    },
    {
        "id": "P7",
        "nome": "Parque das Dunas (Bosque dos Namorados)",
        "bairro": "Tirol",
        "zona": "Leste",
        "lat": -5.8105,
        "lon": -35.1932,
    },
]


def vincular_bairros_ao_grafo(
    G: nx.MultiDiGraph,
    gdf_bairros: gpd.GeoDataFrame,
    coluna_nome: str = "name",
    limiar_alerta_m: float = 400.0,
) -> gpd.GeoDataFrame:
    """
    Calcula o ponto representativo (centróide interno) de cada bairro, projeta para o
    CRS do grafo (EPSG:31985), encontra o nó mais próximo e mede a distância de snap.
    """
    crs_grafo = G.graph.get("crs", "EPSG:31985")
    bairros_proj = gdf_bairros.to_crs(crs_grafo).copy()

    # representative_point() garante que o ponto fique dentro do polígono do bairro
    bairros_proj["geom_ponto"] = bairros_proj.geometry.representative_point()

    xs = bairros_proj["geom_ponto"].x.to_numpy()
    ys = bairros_proj["geom_ponto"].y.to_numpy()

    nos_proximos, dists_m = ox.nearest_nodes(G, X=xs, Y=ys, return_dist=True)

    # Coordenadas do nó vinculado no grafo
    nos_x = [G.nodes[n]["x"] for n in nos_proximos]
    nos_y = [G.nodes[n]["y"] for n in nos_proximos]

    # Coordenadas WGS84 (lat/lon) para mapas web (Folium/Leaflet)
    pontos_wgs84 = gpd.GeoSeries(bairros_proj["geom_ponto"], crs=crs_grafo).to_crs("EPSG:4326")
    nos_wgs84 = gpd.GeoSeries([Point(x, y) for x, y in zip(nos_x, nos_y)], crs=crs_grafo).to_crs("EPSG:4326")

    nome_col = coluna_nome if coluna_nome in bairros_proj.columns else bairros_proj.columns[0]

    df_resultado = pd.DataFrame(
        {
            "tipo": "origem_bairro",
            "id": [f"B{i+1:02d}" for i in range(len(bairros_proj))],
            "nome": bairros_proj[nome_col].astype(str).to_numpy(),
            "no_grafo": nos_proximos,
            "dist_snap_m": [round(float(d), 2) for d in dists_m],
            "alerta_distancia": [bool(d > limiar_alerta_m) for d in dists_m],
            "ponto_lat": pontos_wgs84.y.round(6).to_numpy(),
            "ponto_lon": pontos_wgs84.x.round(6).to_numpy(),
            "no_lat": nos_wgs84.y.round(6).to_numpy(),
            "no_lon": nos_wgs84.x.round(6).to_numpy(),
            "geometry": [Point(x, y) for x, y in zip(nos_x, nos_y)],
        }
    )

    return gpd.GeoDataFrame(df_resultado, geometry="geometry", crs=crs_grafo)


def vincular_polos_ao_grafo(
    G: nx.MultiDiGraph,
    polos: list[dict] = POLOS_ATRATORES,
    limiar_alerta_m: float = 300.0,
) -> gpd.GeoDataFrame:
    """
    Projeta os polos atratores (WGS84) para o CRS do grafo (EPSG:31985),
    vincula ao nó mais próximo e calcula a distância de snap.
    """
    crs_grafo = G.graph.get("crs", "EPSG:31985")
    df_polos = pd.DataFrame(polos)

    geom_wgs84 = [Point(lon, lat) for lon, lat in zip(df_polos["lon"], df_polos["lat"])]
    gdf_wgs84 = gpd.GeoDataFrame(df_polos, geometry=geom_wgs84, crs="EPSG:4326")
    gdf_proj = gdf_wgs84.to_crs(crs_grafo)

    xs = gdf_proj.geometry.x.to_numpy()
    ys = gdf_proj.geometry.y.to_numpy()

    nos_proximos, dists_m = ox.nearest_nodes(G, X=xs, Y=ys, return_dist=True)

    nos_x = [G.nodes[n]["x"] for n in nos_proximos]
    nos_y = [G.nodes[n]["y"] for n in nos_proximos]
    nos_wgs84 = gpd.GeoSeries([Point(x, y) for x, y in zip(nos_x, nos_y)], crs=crs_grafo).to_crs("EPSG:4326")

    df_resultado = pd.DataFrame(
        {
            "tipo": "destino_polo",
            "id": df_polos["id"],
            "nome": df_polos["nome"],
            "bairro": df_polos["bairro"],
            "zona": df_polos["zona"],
            "no_grafo": nos_proximos,
            "dist_snap_m": [round(float(d), 2) for d in dists_m],
            "alerta_distancia": [bool(d > limiar_alerta_m) for d in dists_m],
            "ponto_lat": df_polos["lat"].round(6),
            "ponto_lon": df_polos["lon"].round(6),
            "no_lat": nos_wgs84.y.round(6).to_numpy(),
            "no_lon": nos_wgs84.x.round(6).to_numpy(),
            "geometry": [Point(x, y) for x, y in zip(nos_x, nos_y)],
        }
    )

    return gpd.GeoDataFrame(df_resultado, geometry="geometry", crs=crs_grafo)


def salvar_origens_destinos(
    gdf_bairros_nos: gpd.GeoDataFrame,
    gdf_polos_nos: gpd.GeoDataFrame,
    pasta_saida: str | Path = "data/processed",
) -> Path:
    """
    Salva origens (bairros) e destinos (polos) consolidados em CSV e GeoJSON.
    """
    pasta = Path(pasta_saida)
    pasta.mkdir(parents=True, exist_ok=True)

    gdf_total = pd.concat([gdf_bairros_nos, gdf_polos_nos], ignore_index=True)
    gdf_total = gpd.GeoDataFrame(gdf_total, geometry="geometry", crs=gdf_bairros_nos.crs)

    caminho_csv = pasta / "origens_destinos_nos.csv"
    caminho_geojson = pasta / "origens_destinos_nos.geojson"

    # CSV sem coluna geometry para leitura rápida
    gdf_total.drop(columns=["geometry"]).to_csv(caminho_csv, index=False, encoding="utf-8")

    # GeoJSON em WGS84 (padrão oficial GeoJSON)
    gdf_total.to_crs("EPSG:4326").to_file(caminho_geojson, driver="GeoJSON")

    return caminho_csv