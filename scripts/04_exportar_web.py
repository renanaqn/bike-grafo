"""Exporta os resultados em GeoJSON para a página web (docs/data/).

Entradas:
- data/raw/rede_sul_leste.graphml          (scripts/01_baixar_rede.py)
- data/raw/bairros_area.geojson            (scripts/01_baixar_rede.py)
- data/processed/origens_destinos_nos.csv  (scripts/02_vincular_pontos.py)
- data/processed/rotas_pares.csv           (scripts/03_calcular_rotas.py)

Saídas em docs/data/:
- malha.geojson    ruas com o fator de risco, uma linha por via
- bairros.geojson  polígonos com o fator de desvio e o risco residual de cada α
- polos.geojson    os polos
- rotas.geojson    rota curta de cada par e rota segura de cada α > 0

Uso: python scripts/04_exportar_web.py
"""

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

import geopandas as gpd  # noqa: E402
import pandas as pd  # noqa: E402

from ciclo import exportar, rede, risco  # noqa: E402

PASTA_WEB = RAIZ / "docs" / "data"


def main():
    print("Carregando a rede e os resultados...")
    tabela = pd.read_csv(RAIZ / "data/processed/rotas_pares.csv")
    alfas = tuple(sorted(tabela["alfa"].unique()))
    G = rede.carregar_rede(RAIZ / "data/raw/rede_sul_leste.graphml")
    risco.aplicar_risco_e_custo(G, alphas_extras=alfas)
    bairros = gpd.read_file(RAIZ / "data/raw/bairros_area.geojson")
    od = pd.read_csv(RAIZ / "data/processed/origens_destinos_nos.csv")

    PASTA_WEB.mkdir(parents=True, exist_ok=True)
    camadas = {
        "malha.geojson": exportar.malha(G),
        "bairros.geojson": exportar.bairros_web(bairros, tabela),
        "polos.geojson": exportar.polos_web(od),
        "rotas.geojson": exportar.rotas_web(G, tabela, risco.nome_peso_alpha),
    }
    for nome, gdf in camadas.items():
        caminho = PASTA_WEB / nome
        exportar.salvar_geojson(gdf, caminho)
        print(f"{nome}: {len(gdf)} feições, {caminho.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    camadas = {
        "malha.geojson": exportar.malha(G),
        "bairros.geojson": exportar.bairros_web(bairros, tabela),
        "polos.geojson": exportar.polos_web(od),
        "rotas.geojson": exportar.rotas_web(G, tabela, risco.nome_peso_alpha),
    }

    caminho_kruskal = RAIZ / "data/processed/ligacoes_kruskal.csv"
    if caminho_kruskal.exists():
        df_kruskal = pd.read_csv(caminho_kruskal)
        camadas["kruskal.geojson"] = exportar.intervencao_web(G, df_kruskal)

    for nome, gdf in camadas.items():
        caminho = PASTA_WEB / nome
        exportar.salvar_geojson(gdf, caminho)
        print(f"{nome}: {len(gdf)} feições, {caminho.stat().st_size / 1e6:.2f} MB")
