// Página interativa: diagnóstico de risco cicloviário, fator de desvio e intervenção Kruskal.
// Lê os dados pré-calculados em data/*.geojson.

const ALFA = 1.5;

const FAIXAS = {
  risco: [
    [0.12, "#2ee56b", "Ciclovia (≤0,12)"],
    [0.35, "#475569", "Local (0,12-0,35)"],
    [0.69, "#f59e0b", "Coletora (0,35-0,7)"],
    [Infinity, "#ff3b30", "Risco alto (≥0,7)"],
  ],
  desvio: [
    [1.02, "#2b5c8f", "≤1.02"],
    [1.08, "#388bfd", "1.02-1.08"],
    [1.15, "#f59e0b", "1.08-1.15"],
    [1.20, "#f97316", "1.15-1.20"],
    [Infinity, "#ef4444", ">1.20"],
  ],
  residual: [
    [0.10, "#10b981", "≤10%"],
    [0.20, "#f59e0b", "10%-20%"],
    [0.30, "#f97316", "20%-30%"],
    [Infinity, "#ef4444", "≥30%"],
  ],
};

const GRADIENTES = {
  risco: "linear-gradient(90deg, #2ee56b 0%, #475569 33%, #f59e0b 66%, #ff3b30 100%)",
  desvio: "linear-gradient(90deg, #2b5c8f 0%, #388bfd 25%, #f59e0b 55%, #f97316 80%, #ef4444 100%)",
  residual: "linear-gradient(90deg, #10b981 0%, #f59e0b 35%, #f97316 70%, #ef4444 100%)",
};

const EXPLICACAO = {
  risco: "Cada via é colorida pelo fator de risco (0 a 1) calculado a partir das tags do OpenStreetMap.",
  desvio: "Cada bairro é colorido pelo fator de desvio da rota segura até o destino escolhido.",
  residual: "Fração da rota segura que ainda passa por vias de risco alto (≥ 0,7) por falta de alternativa calma.",
};

const estado = { modo: "risco", polo: "P1", bairro: null, mostrarKruskal: true };
const rotas = {};
const nomesPolos = {};
const listaBairros = [];
let camadaMalha, camadaBairros, camadaRotas, camadaKruskal, marcadoresPolos;

const mapa = L.map("mapa", { zoomSnap: 0.25 }).setView([-5.83, -35.2], 12.5);

// Mapa base oficial do OpenStreetMap (gratuito e sem necessidade de API Key)
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  attribution:
    'DCA/UFRN &bull; Dados: <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> &bull; Algoritmos: Dijkstra, A* e Kruskal',
  maxZoom: 19,
}).addTo(mapa);

mapa.createPane("malha").style.zIndex = 350;
mapa.createPane("bairros").style.zIndex = 400;
mapa.createPane("kruskal").style.zIndex = 430;
mapa.createPane("rotas").style.zIndex = 460;
mapa.createPane("polos").style.zIndex = 500;

const formatoKm = new Intl.NumberFormat("pt-BR", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const formatoInt = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 0 });
const formatoFator = new Intl.NumberFormat("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const formatoPct = new Intl.NumberFormat("pt-BR", { style: "percent", maximumFractionDigits: 0 });

function corDaFaixa(modo, valor) {
  for (const [limite, cor] of FAIXAS[modo]) {
    if (valor <= limite) return cor;
  }
  return FAIXAS[modo][FAIXAS[modo].length - 1][1];
}

function nomeCurto(nome) {
  return nome.split(" (")[0].replace(" — ", " - ");
}

function mediana(valores) {
  if (!valores.length) return 0;
  const ord = [...valores].sort((a, b) => a - b);
  const meio = Math.floor(ord.length / 2);
  return ord.length % 2 !== 0 ? ord[meio] : (ord[meio - 1] + ord[meio]) / 2;
}

function valorBairro(bairro) {
  const segura = rotas[`${bairro}|${estado.polo}|${ALFA}`];
  if (!segura) return null;
  return estado.modo === "residual" ? segura.frac_risco_alto : segura.fator_desvio;
}

function estiloMalha(feicao) {
  if (estado.modo === "risco") {
    const r = feicao.properties.risco;
    const destaque = r <= 0.12 || r >= 0.7;
    return {
      color: corDaFaixa("risco", r),
      weight: destaque ? 2.2 : 1.0,
      opacity: destaque ? 0.95 : 0.55,
    };
  }
  return { color: "#4b5563", weight: 0.6, opacity: 0.35 };
}

function estiloBairro(feicao) {
  const selecionado = feicao.properties.bairro === estado.bairro;
  const base = {
    // Cinza para não confundir com a rota curta, que é branca.
    color: selecionado ? "#94a3b8" : "#4b5563",
    weight: selecionado ? 2.5 : 1,
  };
  if (estado.modo === "risco") {
    return { ...base, fill: true, fillColor: "#ffffff", fillOpacity: selecionado ? 0.08 : 0, opacity: selecionado ? 0.9 : 0.45 };
  }
  const valor = valorBairro(feicao.properties.bairro);
  return { ...base, fill: true, fillColor: corDaFaixa(estado.modo, valor), fillOpacity: 0.55, opacity: 0.85 };
}

function textoTooltip(bairro) {
  if (estado.modo === "risco") return bairro;
  const valor = valorBairro(bairro);
  const formatado = estado.modo === "residual" ? formatoPct.format(valor) : `${formatoFator.format(valor)}x`;
  return `${bairro}: ${formatado}`;
}

function desenharLegenda() {
  const rotulos = FAIXAS[estado.modo].map(([, , r]) => `<span>${r}</span>`).join("");
  document.getElementById("legenda").innerHTML = `
    <div class="barra-gradiente" style="background: ${GRADIENTES[estado.modo]}"></div>
    <div class="rotulos-gradiente">${rotulos}</div>
  `;
  document.getElementById("explicacao-modo").textContent = EXPLICACAO[estado.modo];
}

function desenharPolos() {
  marcadoresPolos.eachLayer((marcador) => {
    const ativo = marcador.poloId === estado.polo;
    marcador.setStyle({
      radius: ativo ? 8 : 5.5,
      fillColor: ativo ? "#388bfd" : "#ffffff",
      color: ativo ? "#ffffff" : "#0f1315",
      weight: 2,
      fillOpacity: 1,
    });
    if (ativo) marcador.bringToFront();
  });
}

function atualizarMetricas() {
  const detalhes = document.getElementById("detalhes-rota");

  if (!estado.bairro) {
    // Mostra resumo mediano de todos os bairros para o polo selecionado
    const fatores = [];
    const acrescimos = [];
    for (const b of listaBairros) {
      const c = rotas[`${b}|${estado.polo}|curta`];
      const s = rotas[`${b}|${estado.polo}|${ALFA}`];
      if (c && s) {
        fatores.push(s.fator_desvio);
        acrescimos.push(Math.max(0, s.dist_m - c.dist_m));
      }
    }
    document.getElementById("resultado-titulo").textContent = `Métricas & Resultados (${nomesPolos[estado.polo]})`;
    document.getElementById("label-fator").textContent = "Fator de Desvio Mediano:";
    document.getElementById("valor-fator").textContent = `${formatoFator.format(mediana(fatores))}x`;
    document.getElementById("label-acrescimo").textContent = "Acréscimo seguro (mediana):";
    document.getElementById("valor-acrescimo").textContent = `+${formatoInt.format(mediana(acrescimos))}m`;
    detalhes.hidden = true;
    return;
  }

  const curta = rotas[`${estado.bairro}|${estado.polo}|curta`];
  const segura = rotas[`${estado.bairro}|${estado.polo}|${ALFA}`];
  if (!curta || !segura) {
    detalhes.hidden = true;
    return;
  }

  const acrescimoM = Math.max(0, segura.dist_m - curta.dist_m);
  document.getElementById("resultado-titulo").textContent = `${estado.bairro} → ${nomesPolos[estado.polo]}`;
  document.getElementById("label-fator").textContent = "Fator de Desvio:";
  document.getElementById("valor-fator").textContent = `${formatoFator.format(segura.fator_desvio)}x`;
  document.getElementById("label-acrescimo").textContent = "Acréscimo seguro:";
  document.getElementById("valor-acrescimo").textContent = `+${formatoInt.format(acrescimoM)}m`;

  document.getElementById("dist-curta").textContent = `${formatoKm.format(curta.dist_m / 1000)} km`;
  document.getElementById("dist-segura").textContent = `${formatoKm.format(segura.dist_m / 1000)} km`;
  document.getElementById("risco-curta").textContent = formatoPct.format(curta.frac_risco_alto);
  document.getElementById("risco-segura").textContent = formatoPct.format(segura.frac_risco_alto);

  const extra = Math.round((segura.fator_desvio - 1) * 100);
  let texto =
    extra > 0
      ? `A rota segura é ${extra}% mais longa (+${formatoInt.format(acrescimoM)} m) que a rota curta.`
      : "A rota segura tem praticamente o mesmo comprimento da rota curta.";
  if (segura.frac_risco_alto >= 0.3) {
    texto += ` Ainda passa ${formatoPct.format(segura.frac_risco_alto)} em vias de risco alto por falta de alternativa calma.`;
  }
  document.getElementById("resultado-texto").textContent = texto;
  detalhes.hidden = false;
}

function desenharRota() {
  camadaRotas.clearLayers();
  if (!estado.bairro) return;

  const curta = rotas[`${estado.bairro}|${estado.polo}|curta`];
  const segura = rotas[`${estado.bairro}|${estado.polo}|${ALFA}`];
  if (!curta || !segura) return;

  const opcoes = { pane: "rotas", interactive: false };
  // Cores fora da escala de risco da malha: segura em azul, curta em branco tracejado.
  // Os contornos escuros vêm primeiro e separam a rota da via colorida embaixo dela.
  // Nos trechos em comum, o tracejado branco aparece por dentro do azul.
  const contorno = { color: "#0b0f14", opacity: 0.9 };
  L.geoJSON(curta.geometria, { ...opcoes, style: { ...contorno, weight: 6 } }).addTo(camadaRotas);
  L.geoJSON(segura.geometria, { ...opcoes, style: { ...contorno, weight: 9 } }).addTo(camadaRotas);
  L.geoJSON(segura.geometria, { ...opcoes, style: { color: "#4c8dff", weight: 6, opacity: 1 } }).addTo(camadaRotas);
  L.geoJSON(curta.geometria, { ...opcoes, style: { color: "#f8fafc", weight: 2.5, opacity: 1, dashArray: "8 6" } }).addTo(camadaRotas);

  mapa.fitBounds(camadaRotas.getBounds(), { padding: [45, 45] });
}

function atualizar() {
  camadaMalha.setStyle(estiloMalha);
  camadaBairros.setStyle(estiloBairro);
  camadaBairros.eachLayer((camada) => camada.setTooltipContent(textoTooltip(camada.feature.properties.bairro)));
  if (camadaKruskal) {
    if (estado.mostrarKruskal && !mapa.hasLayer(camadaKruskal)) camadaKruskal.addTo(mapa);
    if (!estado.mostrarKruskal && mapa.hasLayer(camadaKruskal)) mapa.removeLayer(camadaKruskal);
  }
  desenharLegenda();
  desenharPolos();
  desenharRota();
  atualizarMetricas();
}

async function carregar(nome) {
  const resposta = await fetch(`data/${nome}.geojson`);
  if (!resposta.ok) throw new Error(`não foi possível carregar data/${nome}.geojson`);
  return resposta.json();
}

async function iniciar() {
  const [malha, bairros, polos, dadosRotas] = await Promise.all(["malha", "bairros", "polos", "rotas"].map(carregar));

  for (const f of dadosRotas.features) {
    const p = f.properties;
    const chave = p.tipo === "curta" ? `${p.bairro}|${p.polo_id}|curta` : `${p.bairro}|${p.polo_id}|${p.alfa}`;
    rotas[chave] = { ...p, geometria: f.geometry };
  }

  camadaMalha = L.geoJSON(malha, {
    renderer: L.canvas({ pane: "malha" }),
    interactive: false,
    style: estiloMalha,
  }).addTo(mapa);

  camadaBairros = L.geoJSON(bairros, {
    pane: "bairros",
    style: estiloBairro,
    onEachFeature: (feicao, camada) => {
      listaBairros.push(feicao.properties.bairro);
      camada.bindTooltip(feicao.properties.bairro, { sticky: true });
      camada.on("click", () => {
        estado.bairro = estado.bairro === feicao.properties.bairro ? null : feicao.properties.bairro;
        atualizar();
      });
    },
  }).addTo(mapa);
  mapa.fitBounds(camadaBairros.getBounds());

  // Camada opcional da intervenção Kruskal (carregada se data/kruskal.geojson existir)
  try {
    const dadosKruskal = await carregar("kruskal");
    camadaKruskal = L.geoJSON(dadosKruskal, {
      pane: "kruskal",
      style: { color: "#00e5ff", weight: 3.5, opacity: 0.9 },
      onEachFeature: (f, layer) => {
        layer.bindTooltip(`Ligação Kruskal ${f.properties.ligacao_id} (${Math.round(f.properties.comprimento_m)} m)`);
      },
    }).addTo(mapa);
    document.getElementById("box-kruskal").hidden = false;
    document.getElementById("legenda-kruskal-item").hidden = false;
    document.getElementById("toggle-kruskal").addEventListener("change", (e) => {
      estado.mostrarKruskal = e.target.checked;
      atualizar();
    });
  } catch {
    // Se kruskal.geojson ainda não foi gerado, mantém o toggle oculto sem quebrar a página
  }

  camadaRotas = L.featureGroup().addTo(mapa);

  const seletor = document.getElementById("polo");
  marcadoresPolos = L.featureGroup().addTo(mapa);
  for (const f of polos.features) {
    const { id, nome } = f.properties;
    nomesPolos[id] = nomeCurto(nome);
    seletor.add(new Option(nomesPolos[id], id));
    const [lon, lat] = f.geometry.coordinates;
    const marcador = L.circleMarker([lat, lon], { pane: "polos" }).bindTooltip(nomesPolos[id]);
    marcador.poloId = id;
    marcador.on("click", () => {
      estado.polo = id;
      seletor.value = id;
      atualizar();
    });
    marcador.addTo(marcadoresPolos);
  }
  seletor.value = estado.polo;
  seletor.addEventListener("change", () => {
    estado.polo = seletor.value;
    atualizar();
  });

  const seletorModo = document.getElementById("modo");
  seletorModo.value = estado.modo;
  seletorModo.addEventListener("change", () => {
    estado.modo = seletorModo.value;
    atualizar();
  });

  atualizar();
}

iniciar().catch((erro) => {
  document.getElementById("explicacao-modo").textContent =
    `Erro ao carregar os dados (${erro.message}). Abra a página por um servidor, por exemplo com "python -m http.server" na pasta docs/.`;
});