"""Reproduz o projeto inteiro: scripts, notebooks e dados da página.

Ordem:
1. scripts/01_baixar_rede.py      rede do OSM (pulado se o grafo já existe)
2. scripts/02_vincular_pontos.py  bairros e polos ligados aos nós do grafo
3. scripts/03_calcular_rotas.py   rota curta e segura de cada par bairro-polo
4. scripts/04_exportar_web.py     GeoJSON da página em docs/data/
5. notebooks 01 a 03, executados e gravados com as saídas

O download é pulado quando data/raw/rede_sul_leste.graphml já existe, porque
leva vários minutos e o OSM muda com o tempo: baixar de novo altera um pouco
os números dos notebooks.

Uso:
    python run_all.py                 usa a rede já baixada, se houver
    python run_all.py --baixar-rede   baixa a rede de novo
"""

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent

SCRIPTS = [
    "scripts/01_baixar_rede.py",
    "scripts/02_vincular_pontos.py",
    "scripts/03_calcular_rotas.py",
    "scripts/05_intervencao_kruskal.py",
    "scripts/04_exportar_web.py",
]

NOTEBOOKS = [
    "notebooks/01_rede_e_risco.ipynb",
    "notebooks/02_dijkstra_vs_astar.ipynb",
    "notebooks/03_diagnostico_desvio.ipynb",
    "notebooks/04_intervencao_kruskal.ipynb",
]

GRAFO = RAIZ / "data/raw/rede_sul_leste.graphml"

SAIDAS_ESPERADAS = [
    "data/raw/rede_sul_leste.graphml",
    "data/processed/origens_destinos_nos.csv",
    "data/processed/rotas_pares.csv",
    "data/processed/ligacoes_kruskal.csv",
    "data/processed/impacto_kruskal.csv",
    "docs/data/malha.geojson",
    "docs/data/bairros.geojson",
    "docs/data/polos.geojson",
    "docs/data/rotas.geojson",
    "docs/data/kruskal.geojson",
    "docs/data/grafo.json",
    "figures/02_nos_visitados_exemplo.png",
    "figures/03_fator_desvio_bairros.png",
    "figures/04_intervencao_kruskal.png",
]


def rodar(descricao, comando):
    print(f"\n=== {descricao}")
    inicio = time.time()
    ambiente = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    resultado = subprocess.run(comando, cwd=RAIZ, env=ambiente)
    if resultado.returncode != 0:
        sys.exit(f"Falhou: {descricao} (código {resultado.returncode})")
    print(f"--- ok em {time.time() - inicio:.0f} s")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--baixar-rede", action="store_true", help="baixa a rede do OSM mesmo que ela já exista")
    args = parser.parse_args()

    for script in SCRIPTS:
        if script.startswith("scripts/01") and GRAFO.exists() and not args.baixar_rede:
            print(f"\n=== {script}: pulado, a rede já existe em {GRAFO.relative_to(RAIZ)} (use --baixar-rede para baixar de novo)")
            continue
        rodar(script, [sys.executable, script])

    for notebook in NOTEBOOKS:
        rodar(notebook, [
            sys.executable, "-m", "jupyter", "nbconvert", "--to", "notebook", "--execute", "--inplace",
            "--ExecutePreprocessor.timeout=1800", notebook,
        ])

    faltando = [s for s in SAIDAS_ESPERADAS if not (RAIZ / s).exists()]
    if faltando:
        sys.exit("Arquivos esperados que não foram gerados:\n  " + "\n  ".join(faltando))
    print("\nTudo pronto. Para ver a página: cd docs && python -m http.server")


if __name__ == "__main__":
    main()
