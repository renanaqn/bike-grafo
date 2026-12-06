"""Calcula a rota curta e a rota segura de cada bairro até cada polo.

Para cada valor de α em ALFAS e cada par (bairro, polo), roda o A* duas vezes:
com o peso `length` (rota curta) e com o peso `length × (1 + α · risco)` (rota
segura). O fator de desvio é a distância da rota segura dividida pela
distância da rota curta. Com α = 0 as duas rotas coincidem e o fator é 1.

Para cada rota, grava também a exposição ao risco: o risco médio ao longo da
rota e a fração do comprimento em vias de risco alto (risco >= LIMIAR_RISCO_ALTO).

Usa o A* em vez do Dijkstra porque dá o mesmo custo visitando menos nós
(notebook 02).

Entradas:
- data/raw/rede_sul_leste.graphml           (scripts/01_baixar_rede.py)
- data/processed/origens_destinos_nos.csv   (scripts/02_vincular_pontos.py)

Saída em data/processed/:
- rotas_pares.csv  uma linha por (α, bairro, polo), com as distâncias, o fator
                   de desvio e os nós de cada rota (separados por ";")

Uso: python scripts/03_calcular_rotas.py
"""

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

import pandas as pd  # noqa: E402

from ciclo import rede, risco, rotas  # noqa: E402

ALFAS = (0.0, 0.5, 1.5, 3.0)  # decididos em documentos/modelagem.md; 1,5 é o principal
LIMIAR_RISCO_ALTO = 0.7  # risco base da secondary; ver a tabela de decisões em documentos/modelagem.md

PASTA_PROCESSED = RAIZ / "data" / "processed"


def nome_peso(alfa):
    """Nome do atributo criado por risco.aplicar_risco_e_custo para esse α."""
    return f"peso_alpha_{str(alfa).replace('.', '_')}"


def main():
    print("Carregando a rede e as origens e destinos...")
    G = rede.carregar_rede(RAIZ / "data/raw/rede_sul_leste.graphml")
    risco.aplicar_risco_e_custo(G, alphas_extras=ALFAS)

    od = pd.read_csv(PASTA_PROCESSED / "origens_destinos_nos.csv")
    bairros = od[od["tipo"] == "origem_bairro"]
    polos = od[od["tipo"] == "destino_polo"]

    print("Calculando as rotas curtas...")
    adj_curta = rotas.adjacencia(G, "length")
    curtas = {}
    for b in bairros.itertuples():
        for p in polos.itertuples():
            rota, custo, _ = rotas.astar(adj_curta, b.no_grafo, p.no_grafo, rotas.heuristica_reta(G, p.no_grafo))
            curtas[(b.id, p.id)] = (rota, custo)

    linhas = []
    for alfa in ALFAS:
        print(f"Calculando as rotas seguras com α = {alfa}...")
        peso = nome_peso(alfa)
        adj_segura = rotas.adjacencia(G, peso)
        for b in bairros.itertuples():
            for p in polos.itertuples():
                rota_curta, dist_curta = curtas[(b.id, p.id)]
                rota_segura, custo_seguro, _ = rotas.astar(
                    adj_segura, b.no_grafo, p.no_grafo, rotas.heuristica_reta(G, p.no_grafo)
                )
                dist_segura = rotas.comprimento_rota(G, rota_segura, peso)
                risco_curta, alto_curta = rotas.exposicao_risco(G, rota_curta, "length", LIMIAR_RISCO_ALTO)
                risco_segura, alto_segura = rotas.exposicao_risco(G, rota_segura, peso, LIMIAR_RISCO_ALTO)
                linhas.append({
                    "alfa": alfa,
                    "bairro_id": b.id,
                    "bairro": b.nome,
                    "polo_id": p.id,
                    "polo": p.nome,
                    "dist_curta_m": round(dist_curta, 1),
                    "dist_segura_m": round(dist_segura, 1),
                    "fator_desvio": round(dist_segura / dist_curta, 4) if dist_curta > 0 else 1.0,
                    "custo_seguro": round(custo_seguro, 1),
                    "risco_medio_curta": round(risco_curta, 4),
                    "risco_medio_segura": round(risco_segura, 4),
                    "frac_risco_alto_curta": round(alto_curta, 4),
                    "frac_risco_alto_segura": round(alto_segura, 4),
                    "nos_curta": ";".join(map(str, rota_curta)),
                    "nos_segura": ";".join(map(str, rota_segura)),
                })

    tabela = pd.DataFrame(linhas)
    caminho = PASTA_PROCESSED / "rotas_pares.csv"
    tabela.to_csv(caminho, index=False, encoding="utf-8")

    print("\nFator de desvio por α (todos os pares bairro-polo):")
    resumo = tabela.groupby("alfa")["fator_desvio"].agg(
        mediana="median", maximo="max", acima_de_1_2=lambda f: int((f > 1.2).sum())
    )
    print(resumo.to_string())
    print(f"\n{len(tabela)} linhas salvas em {caminho}")


if __name__ == "__main__":
    main()
