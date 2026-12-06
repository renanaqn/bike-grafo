import re
import numpy as np
import pandas as pd
import networkx as nx

# Risco base por tipo de via (highway) — valores calibrados para Natal/RN
RISCO_BASE_HIGHWAY: dict[str, float] = {
    "cycleway": 0.05,
    "path": 0.10,
    "footway": 0.12,
    "pedestrian": 0.12,
    "living_street": 0.15,
    "residential": 0.25,
    "unclassified": 0.30,
    "service": 0.30,
    "tertiary": 0.50,
    "tertiary_link": 0.50,
    "secondary": 0.70,
    "secondary_link": 0.70,
    "primary": 0.90,
    "primary_link": 0.90,
    "trunk": 1.00,
    "trunk_link": 1.00,
}

RISCO_PADRAO_DESCONHECIDO = 0.40

# Fator multiplicativo quando há infraestrutura cicloviária associada à via
FATOR_CYCLEWAY: dict[str, float] = {
    "track": 0.15,           # ciclovia segregada (reduz 85% do risco da via)
    "separate": 0.15,        # ciclovia separada fisicamente
    "lane": 0.45,            # ciclofaixa pintada (reduz 55% do risco da via)
    "opposite_lane": 0.45,
    "shared_lane": 0.75,     # ciclorrota / compartilhada (reduz 25%)
    "share_busway": 0.70,
}

# Valores padrão de velocidade (km/h) e faixas quando a tag está ausente no OSM
PADRAO_MAXSPEED: dict[str, float] = {
    "cycleway": 20.0,
    "living_street": 20.0,
    "residential": 30.0,
    "unclassified": 40.0,
    "service": 30.0,
    "tertiary": 40.0,
    "secondary": 50.0,
    "primary": 60.0,
    "trunk": 70.0,
}

PADRAO_LANES: dict[str, int] = {
    "cycleway": 1,
    "living_street": 1,
    "residential": 2,
    "unclassified": 2,
    "service": 1,
    "tertiary": 2,
    "secondary": 2,
    "primary": 3,
    "trunk": 3,
}


def _primeiro_valor(valor) -> str | None:
    """Normaliza atributos do OSMnx que podem vir como str, list, float(nan) ou None."""
    if valor is None or (isinstance(valor, float) and np.isnan(valor)):
        return None
    if isinstance(valor, (list, tuple, set)):
        return str(valor[0]).strip().lower() if len(valor) > 0 else None
    return str(valor).strip().lower()


def _extrair_numero(valor) -> float | None:
    """Extrai o primeiro número de strings como '60', '60 km/h' ou ['40', '60']."""
    texto = _primeiro_valor(valor)
    if not texto:
        return None
    match = re.search(r"(\d+(?:\.\d+)?)", texto)
    return float(match.group(1)) if match else None


def _extrair_cycleway(dados_aresta: dict) -> str | None:
    """Verifica tags cycleway, cycleway:left, cycleway:right e cycleway:both."""
    chaves = ("cycleway", "cycleway:both", "cycleway:right", "cycleway:left")
    melhor_fator = 1.0
    melhor_tipo = None
    for chave in chaves:
        val = _primeiro_valor(dados_aresta.get(chave))
        if val in FATOR_CYCLEWAY and FATOR_CYCLEWAY[val] < melhor_fator:
            melhor_fator = FATOR_CYCLEWAY[val]
            melhor_tipo = val
    return melhor_tipo


def calcular_risco_aresta(dados_aresta: dict) -> float:
    """Calcula o fator de risco ∈ [0, 1] de uma aresta a partir das tags OSM."""
    hw = _primeiro_valor(dados_aresta.get("highway")) or "unclassified"
    risco = RISCO_BASE_HIGHWAY.get(hw, RISCO_PADRAO_DESCONHECIDO)

    # 1. Redução por infraestrutura cicloviária (se a via não for ela própria uma cycleway)
    tipo_cw = _extrair_cycleway(dados_aresta)
    if hw != "cycleway" and tipo_cw is not None:
        risco *= FATOR_CYCLEWAY[tipo_cw]

    # 2. Ajuste por velocidade máxima (ou padrão da hierarquia viária)
    vel = _extrair_numero(dados_aresta.get("maxspeed"))
    if vel is None:
        vel = PADRAO_MAXSPEED.get(hw, 40.0)

    if vel >= 60:
        risco += 0.08
    elif vel >= 50:
        risco += 0.04
    elif vel <= 30:
        risco -= 0.03

    # 3. Ajuste por número de faixas (ou padrão da hierarquia viária)
    faixas = _extrair_numero(dados_aresta.get("lanes"))
    if faixas is None:
        faixas = float(PADRAO_LANES.get(hw, 2))

    if faixas >= 3:
        risco += 0.06
    elif faixas == 1:
        risco -= 0.02

    # Garante intervalo fechado [0.02, 1.00] (nunca negativo para preservar heurística A*)
    return float(np.clip(round(risco, 4), 0.02, 1.0))


def aplicar_risco_e_custo(
    G: nx.MultiDiGraph,
    alpha: float = 1.5,
    alphas_extras: tuple[float, ...] = (0.0, 0.5, 1.5, 3.0),
) -> nx.MultiDiGraph:
    """
    Atribui 'risco' e 'peso_seguro' (além de 'peso_alpha_<val>') a todas as arestas do grafo.
    """
    for u, v, k, data in G.edges(keys=True, data=True):
        length = float(data.get("length", 1.0))
        risco = calcular_risco_aresta(data)
        data["risco"] = risco
        data["peso_seguro"] = length * (1.0 + alpha * risco)

        for a in alphas_extras:
            data[nome_peso_alpha(a)] = length * (1.0 + a * risco)

    return G


def nome_peso_alpha(alfa: float) -> str:
    """Nome do atributo de peso criado por aplicar_risco_e_custo para esse α (ex.: 1.5 -> 'peso_alpha_1_5')."""
    return f"peso_alpha_{str(alfa).replace('.', '_')}"


def tabela_parametros_risco() -> pd.DataFrame:
    """Retorna DataFrame resumindo os riscos base e padrões aplicados por tipo de via."""
    linhas = []
    for hw, r_base in RISCO_BASE_HIGHWAY.items():
        vel_padrao = PADRAO_MAXSPEED.get(hw, 40.0)
        faixas_padrao = PADRAO_LANES.get(hw, 2)
        r_efetivo_sem_cw = calcular_risco_aresta({"highway": hw})
        linhas.append(
            {
                "highway": hw,
                "risco_base": r_base,
                "maxspeed_padrao_kmh": int(vel_padrao),
                "lanes_padrao": int(faixas_padrao),
                "risco_efetivo_padrao": r_efetivo_sem_cw,
                "custo_relativo_alpha_1_5": round(1.0 + 1.5 * r_efetivo_sem_cw, 2),
            }
        )
    return pd.DataFrame(linhas).sort_values("risco_efetivo_padrao", ascending=True).reset_index(drop=True)