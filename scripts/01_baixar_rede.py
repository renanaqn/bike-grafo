"""Baixa do OSM a rede de bicicleta da zona sul e leste de Natal.

A área de estudo é a união das zonas "Zona Sul" e "Zona Leste" do OSM com um
corredor de FAIXA_CICLOVIA_M em volta de cada ciclovia de CICLOVIAS_INTEIRAS.
A rede é baixada na área de estudo com uma margem de MARGEM_M, para não
cortar rotas perto da borda.

A ciclovia da Via Costeira (8,4 km, de Ponta Negra a Mãe Luiza) fica entre o
Parque das Dunas e o mar, numa faixa que não pertence a nenhum bairro no OSM.
Sem o corredor, o trecho do meio ficava fora e a ciclovia virava duas pontas
soltas. Ela entra inteira porque é a ligação segregada entre a zona sul e a
zona leste. O corredor tem 50 m porque a ciclovia fica a no mínimo 78 m da
linha de costa: com 50 m ele cobre a ciclovia e a pista ao lado sem chegar ao mar.

Saídas em data/raw/:
- divisoes_natal.geojson  polígonos de cidade, zonas e bairros
- bairros_area.geojson    bairros da área de estudo
- area_estudo.geojson     polígono da área de estudo (zonas + corredor da Via Costeira)
- area_rede.geojson       área de estudo com a margem, onde a rede foi baixada
- costa.geojson           linha de costa, para os mapas
- rede_sul_leste.graphml  grafo dirigido (MultiDiGraph) da rede de bicicleta

Uso: python scripts/01_baixar_rede.py
"""

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

import geopandas as gpd  # noqa: E402

from ciclo import rede  # noqa: E402

LUGAR = "Natal, Rio Grande do Norte, Brasil"
ZONAS = ["Zona Sul", "Zona Leste"]
MARGEM_M = 500
CICLOVIAS_INTEIRAS = {41201132: "Ciclovia da Via Costeira"}
FAIXA_CICLOVIA_M = 50

PASTA = RAIZ / "data" / "raw"


def salvar_poligono(poligono, nome, caminho):
    gpd.GeoDataFrame({"nome": [nome]}, geometry=[poligono], crs="EPSG:4326").to_file(
        caminho, driver="GeoJSON"
    )


def main():
    rede.configurar_osmnx(PASTA / "cache")

    print(f"Baixando divisões administrativas de {LUGAR}...")
    divisoes = rede.baixar_divisoes(LUGAR)
    divisoes.to_file(PASTA / "divisoes_natal.geojson", driver="GeoJSON")

    zonas = rede.area_das_zonas(divisoes, ZONAS)
    bairros = rede.bairros_da_area(divisoes, zonas)
    bairros.to_file(PASTA / "bairros_area.geojson", driver="GeoJSON")
    print(f"{len(bairros)} bairros na área: {', '.join(sorted(bairros['name']))}")

    area = zonas
    ciclovias = rede.baixar_ciclovias(rede.com_margem(zonas, MARGEM_M))
    for osmid, nome in CICLOVIAS_INTEIRAS.items():
        if osmid not in ciclovias.index:
            raise ValueError(f"via {osmid} ({nome}) não encontrada no OSM")
        corredor = rede.com_margem(ciclovias.loc[osmid, "geometry"], FAIXA_CICLOVIA_M)
        area = area.union(corredor)
        print(f"Incluído o corredor de {FAIXA_CICLOVIA_M} m em volta de: {nome} (way {osmid})")
    nome_area = " + ".join(ZONAS + list(CICLOVIAS_INTEIRAS.values()))
    salvar_poligono(area, nome_area, PASTA / "area_estudo.geojson")

    area_rede = rede.com_margem(area, MARGEM_M)
    salvar_poligono(area_rede, f"área de estudo + margem de {MARGEM_M} m", PASTA / "area_rede.geojson")

    print("Baixando a linha de costa...")
    costa = rede.baixar_costa(rede.com_margem(area_rede, 1000))
    costa.to_file(PASTA / "costa.geojson", driver="GeoJSON")

    print("Baixando a rede de bicicleta...")
    G = rede.baixar_rede(area_rede)
    rede.salvar_rede(G, PASTA / "rede_sul_leste.graphml")

    r = rede.resumo_rede(G)
    print(
        f"Rede: {r['nos']} nós, {r['arestas']} arestas, {r['km_arestas']:.0f} km de arestas, "
        f"fortemente conexa: {r['fortemente_conexo']}"
    )


if __name__ == "__main__":
    main()
