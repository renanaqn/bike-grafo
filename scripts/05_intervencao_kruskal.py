"""Calcula a intervenção mínima (Kruskal) para conectar a rede cicloviária e avalia H3.

Entradas:
- data/raw/rede_sul_leste.graphml          (scripts/01_baixar_rede.py)
- data/processed/origens_destinos_nos.csv  (scripts/02_vincular_pontos.py)

Saídas em data/processed/:
- ligacoes_kruskal.csv  trechos selecionados pelo Kruskal para conectar os fragmentos
- impacto_kruskal.csv   comparação do fator de desvio e risco antes vs. depois (α = 1,5)

Uso: python scripts/05_intervencao_kruskal.py
"""

import math
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

import pandas as pd  # noqa: E402

from ciclo import arvore, rede, risco  # noqa: E402

ALFA_PRINCIPAL = 1.5
LIMIAR_DESVIO_ALTO = 1.2
PASTA_PROCESSED = RAIZ / "data" / "processed"


def main():
    print("Carregando a rede e os pontos de origem/destino...")
    G = rede.carregar_rede(RAIZ / "data/raw/rede_sul_leste.graphml")
    risco.aplicar_risco_e_custo(G, alphas_extras=(0.0, 0.5, 1.5, 3.0))
    od = pd.read_csv(PASTA_PROCESSED / "origens_destinos_nos.csv")

    print("1. Extraindo fragmentos conexos da infraestrutura cicloviária existente...")
    componentes, _, _ = arvore.extrair_fragmentos_cicloviarios(G)
    print(f"   Fragmentos encontrados: {len(componentes)}")

    print("2. Calculando distâncias pelas ruas entre fragmentos e executando Kruskal...")
    candidatas = arvore.distancias_entre_fragmentos(G, componentes, peso="length", k_vizinhos=12)
    ligacoes, peso_kruskal_m, comp_finais = arvore.kruskal_fragmentos(componentes, candidatas)
    peso_nx_m = arvore.conferir_mst_networkx(len(componentes), candidatas)

    if not math.isclose(peso_kruskal_m, peso_nx_m, rel_tol=1e-9):
        sys.exit(f"Erro: Kruskal próprio ({peso_kruskal_m}) != NetworkX ({peso_nx_m})")

    df_ligacoes = arvore.ligacoes_para_dataframe(ligacoes)
    caminho_ligacoes = PASTA_PROCESSED / "ligacoes_kruskal.csv"
    df_ligacoes.to_csv(caminho_ligacoes, index=False, encoding="utf-8")

    print(f"   Trechos novos: {len(ligacoes)} | Componentes finais: {comp_finais}")
    print(f"   Extensão somada das ligações: {peso_kruskal_m / 1000:.2f} km")

    print("3. Recalculando rotas seguras após intervenção (α = 1,5)...")
    G_depois, _ = arvore.aplicar_intervencao_no_grafo(G, ligacoes, alfa=ALFA_PRINCIPAL)
    df_impacto = arvore.avaliar_impacto_desvio(G, G_depois, od, alfa=ALFA_PRINCIPAL)

    caminho_impacto = PASTA_PROCESSED / "impacto_kruskal.csv"
    df_impacto.to_csv(caminho_impacto, index=False, encoding="utf-8")

    df_ufrn = df_impacto[df_impacto["polo_id"] == "P1"]
    antes = int((df_ufrn["fator_desvio_antes"] > LIMIAR_DESVIO_ALTO).sum())
    depois = int((df_ufrn["fator_desvio_depois"] > LIMIAR_DESVIO_ALTO).sum())
    # Sem bairro com desvio alto antes, não há o que reduzir: a H3 não pode ser testada.
    if antes == 0:
        veredito = "NÃO TESTÁVEL (nenhum bairro com desvio alto antes da intervenção)"
    elif depois <= antes / 2.0:
        veredito = "CONFIRMADA"
    else:
        veredito = "REFUTADA"

    print(f"\nHipótese H3 (UFRN): bairros com desvio > 1,2 passaram de {antes} para {depois} -> {veredito}")
    print(f"Arquivos salvos em {PASTA_PROCESSED}")


if __name__ == "__main__":
    main()