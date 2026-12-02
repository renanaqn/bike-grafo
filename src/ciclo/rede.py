"""Baixar, recortar, salvar e carregar a rede cicloviária do OpenStreetMap."""

from pathlib import Path

import geopandas as gpd
import networkx as nx
import osmnx as ox

# Tags de via (way) que o OSMnx deve manter nas arestas.
# Por padrão o OSMnx descarta "cycleway" e as variantes por lado,
# que são essenciais para o fator de risco.
TAGS_ARESTA = [
    "highway",
    "name",
    "maxspeed",
    "lanes",
    "oneway",
    "oneway:bicycle",
    "cycleway",
    "cycleway:left",
    "cycleway:right",
    "cycleway:both",
    "bicycle",
    "segregated",
    "surface",
]

CRS_METRICO = "EPSG:31985"  # SIRGAS 2000 / UTM 25S, cobre Natal


def configurar_osmnx(pasta_cache):
    """Liga o cache local do OSMnx e acrescenta as tags de ciclovia às arestas."""
    ox.settings.use_cache = True
    ox.settings.cache_folder = str(pasta_cache)
    ox.settings.log_console = False
    tags = list(ox.settings.useful_tags_way)
    ox.settings.useful_tags_way = tags + [t for t in TAGS_ARESTA if t not in tags]


def baixar_divisoes(lugar):
    """Polígonos administrativos (cidade, zonas, bairros) que tocam o lugar.

    Devolve um GeoDataFrame com as colunas name, admin_level e geometry.
    Em Natal, admin_level 9 são as zonas (Zona Sul, Zona Leste...) e
    admin_level 10 são os bairros.
    """
    tags = {"boundary": "administrative"}
    gdf = ox.features_from_place(lugar, tags=tags)
    gdf = gdf[gdf.geom_type.isin(["Polygon", "MultiPolygon"])]
    return gdf[["name", "admin_level", "geometry"]].reset_index()


def bairros_da_area(divisoes, area, fracao_minima=0.5):
    """Bairros (admin_level 10) com pelo menos `fracao_minima` da área dentro de `area`."""
    bairros = divisoes[divisoes["admin_level"] == "10"].copy()
    bairros_m = bairros.to_crs(CRS_METRICO)
    area_m = gpd.GeoSeries([area], crs=divisoes.crs).to_crs(CRS_METRICO).iloc[0]
    fracao = bairros_m.geometry.intersection(area_m).area / bairros_m.geometry.area
    return bairros[fracao.values >= fracao_minima].reset_index(drop=True)


def area_das_zonas(divisoes, zonas):
    """União dos polígonos das zonas pedidas (por nome), em EPSG:4326."""
    sel = divisoes[divisoes["name"].isin(zonas)]
    faltando = set(zonas) - set(sel["name"])
    if faltando:
        raise ValueError(f"zonas não encontradas no OSM: {sorted(faltando)}")
    return sel.union_all()


def com_margem(poligono, metros):
    """Expande um polígono em EPSG:4326 por uma margem em metros."""
    s = gpd.GeoSeries([poligono], crs="EPSG:4326").to_crs(CRS_METRICO)
    return s.buffer(metros).to_crs("EPSG:4326").iloc[0]


def baixar_ciclovias(poligono):
    """Vias highway=cycleway que tocam o polígono, com a geometria inteira.

    O Overpass devolve a via completa mesmo quando só uma parte dela está
    dentro do polígono. Índice: id da via OSM (inteiro).
    """
    gdf = ox.features_from_polygon(poligono, tags={"highway": "cycleway"})
    gdf = gdf[gdf.geom_type == "LineString"]
    gdf = gdf.xs("way", level="element")
    return gdf[[c for c in ["name", "geometry"] if c in gdf]]


def baixar_costa(poligono):
    """Linha de costa do OSM (natural=coastline) recortada ao retângulo do polígono."""
    gdf = ox.features_from_polygon(poligono, tags={"natural": "coastline"})
    gdf = gdf[gdf.geom_type.isin(["LineString", "MultiLineString"])]
    return gdf[["geometry"]].clip(poligono.envelope).reset_index(drop=True)


def baixar_rede(poligono):
    """Rede de bicicleta (MultiDiGraph do OSMnx) dentro do polígono.

    Usa network_type="bike" e mantém só o maior componente fortemente
    conexo, para que toda origem alcance todo destino.
    """
    G = ox.graph_from_polygon(
        poligono,
        network_type="bike",
        simplify=True,
        retain_all=False,
        truncate_by_edge=True,
    )
    return ox.truncate.largest_component(G, strongly=True)


def salvar_rede(G, caminho):
    Path(caminho).parent.mkdir(parents=True, exist_ok=True)
    ox.save_graphml(G, caminho)


def carregar_rede(caminho):
    return ox.load_graphml(caminho)


def arestas(G):
    """Arestas do grafo como GeoDataFrame (índice u, v, key)."""
    return ox.graph_to_gdfs(G, nodes=False)


def resumo_rede(G):
    """Números básicos da rede, para conferência."""
    return {
        "nos": G.number_of_nodes(),
        "arestas": G.number_of_edges(),
        "km_arestas": sum(d["length"] for _, _, d in G.edges(data=True)) / 1000,
        "fortemente_conexo": nx.is_strongly_connected(G),
    }
