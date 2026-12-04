"""Vincula os centróides dos bairros e os polos atratores aos nós mais próximos do grafo.

Lê a rede viária (data/raw/rede_sul_leste.graphml) e os polígonos dos bairros
(data/raw/bairros_area.geojson), calcula o ponto representativo interno de cada
bairro, projeta origens e destinos para o CRS métrico do grafo (EPSG:31985) e
encontra o nó mais próximo de cada ponto, verificando se nenhum caiu longe de vias.

Saídas em data/processed/:
- origens_destinos_nos.csv      tabela com IDs, nomes, nós do grafo e distâncias de snap
- origens_destinos_nos.geojson  pontos vinculados em WGS84 (EPSG:4326) para mapas

Uso: python scripts/02_vincular_pontos.py
"""

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

import geopandas as gpd  # noqa: E402
import pandas as pd  # noqa: E402

from ciclo import rede  # noqa: E402
from ciclo.pontos import (  # noqa: E402
    salvar_origens_destinos,
    vincular_bairros_ao_grafo,
    vincular_polos_ao_grafo,
)

PASTA_RAW = RAIZ / "data" / "raw"
PASTA_PROCESSED = RAIZ / "data" / "processed"

LIMIAR_ALERTA_BAIRRO_M = 400.0
LIMIAR_ALERTA_POLO_M = 300.0


def main():
    caminho_grafo = PASTA_RAW / "rede_sul_leste.graphml"
    caminho_bairros = PASTA_RAW / "bairros_area.geojson"

    print("1. Carregando grafo e polígonos dos bairros...")
    G = rede.carregar_rede(caminho_grafo)
    gdf_bairros = gpd.read_file(caminho_bairros).sort_values("name").reset_index(drop=True)
    print(f"   Bairros carregados: {len(gdf_bairros)}")

    print("2. Vinculando centróides dos bairros e polos aos nós mais próximos...")
    gdf_origens = vincular_bairros_ao_grafo(
        G, gdf_bairros, coluna_nome="name", limiar_alerta_m=LIMIAR_ALERTA_BAIRRO_M
    )
    gdf_destinos = vincular_polos_ao_grafo(G, limiar_alerta_m=LIMIAR_ALERTA_POLO_M)

    print("\n--- CONFERÊNCIA: BAIRROS (ORIGENS) ---")
    print(
        gdf_origens[["id", "nome", "no_grafo", "dist_snap_m", "alerta_distancia"]]
        .sort_values("dist_snap_m", ascending=False)
        .to_string(index=False)
    )

    print("\n--- CONFERÊNCIA: POLOS (DESTINOS) ---")
    print(
        gdf_destinos[["id", "nome", "no_grafo", "dist_snap_m", "alerta_distancia"]]
        .sort_values("dist_snap_m", ascending=False)
        .to_string(index=False)
    )

    alertas = pd.concat([gdf_origens, gdf_destinos], ignore_index=True).query(
        "alerta_distancia == True"
    )
    if len(alertas) > 0:
        print("\n[ATENÇÃO] Pontos com distância de snap acima do limiar:")
        print(
            alertas[
                ["id", "nome", "dist_snap_m", "ponto_lat", "ponto_lon", "no_lat", "no_lon"]
            ].to_string(index=False)
        )
    else:
        print("\n[OK] Todos os centróides e polos estão próximos de nós viários válidos!")

    caminho_salvo = salvar_origens_destinos(
        gdf_origens, gdf_destinos, pasta_saida=PASTA_PROCESSED
    )
    print(f"\n3. Arquivos salvos com sucesso em: {caminho_salvo} (e .geojson)")


if __name__ == "__main__":
    main()