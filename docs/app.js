// Página do diagnóstico: malha de risco, fator de desvio por bairro e rotas.
// Todos os dados são pré-calculados pelos scripts e lidos de data/*.geojson.

const ALFA = 1.5; // valor principal (documentos/modelagem.md)
const RISCO_ALTO = 0.7;

// Faixas de cor de cada modo: [limite superior, cor, rótulo]
const FAIXAS = {
  risco: [
    [0.2, "#1a9641", "até 0,2 (ciclovia, rua local)"],
    [0.4, "#a6d96a", "0,2 a 0,4 (rua residencial)"],
    [0.7, "#fdae61", "0,4 a 0,7 (via coletora)"],
    [Infinity, "#d7191c", "0,7 ou mais (risco alto)"],
  ],
  desvio: [
    [1.02, "#fef0d9", "até 1,02"],
    [1.05, "#fdcc8a", "1,02 a 1,05"],
    [1.10, "#fc8d59", "1,05 a 1,10"],
    [1.20, "#e34a33", "1,10 a 1,20"],
    [Infinity, "#b30000", "acima de 1,20 (desvio alto)"],
  ],
  residual: [
    [0.10, "#fee5d9", "até 10%"],
    [0.20, "#fcae91", "10% a 20%"],
    [0.30, "#fb6a4a", "20% a 30%"],
    [Infinity, "#cb181d", "30% ou mais"],
  ],
};

const EXPLICACAO = {
  risco: "Cada rua está colorida pelo seu fator de risco, de 0 a 1, calculado a partir das tags do OpenStreetMap.",
  desvio: "Cada bairro está colorido pelo fator de desvio da sua rota segura até o destino escolhido.",
  residual: "Cada bairro está colorido pela parte da rota segura até o destino que ainda passa por vias de risco alto. Valores altos indicam bairros sem alternativa segura.",
};

const estado = { modo: "risco", polo: "P1", bairro: null };
const rotas = {}; // rotas["Alecrim|P1|curta"] e rotas["Alecrim|P1|1.5"]
const nomesPolos = {};
let camadaMalha, camadaBairros, camadaRotas, marcadoresPolos;

const mapa = L.map("mapa", { zoomSnap: 0.25 }).setView([-5.83, -35.2], 13);
// Mapa base do OpenStreetMap, em tons de cinza pelo CSS (.leaflet-tile-pane em estilo.css).
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">colaboradores do OpenStreetMap</a>',
  maxZoom: 19,
}).addTo(mapa);

// Painéis separados para controlar a ordem: malha embaixo, depois bairros, rotas e polos.
mapa.createPane("malha").style.zIndex = 350;
mapa.createPane("bairros").style.zIndex = 400;
mapa.createPane("rotas").style.zIndex = 450;
mapa.createPane("polos").style.zIndex = 500;

const formatoKm = new Intl.NumberFormat("pt-BR", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const formatoFator = new Intl.NumberFormat("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const formatoPct = new Intl.NumberFormat("pt-BR", { style: "percent", maximumFractionDigits: 0 });

function corDaFaixa(modo, valor) {
  for (const [limite, cor] of FAIXAS[modo]) {
    if (valor <= limite) return cor;
  }
  return FAIXAS[modo][FAIXAS[modo].length - 1][1];
}

function nomeCurto(nome) {
  return nome.split(" (")[0].replace(" — ", " ");
}

// Valor do bairro no modo atual, até o polo escolhido.
function valorBairro(bairro) {
  const segura = rotas[`${bairro}|${estado.polo}|${ALFA}`];
  if (!segura) return null;
  return estado.modo === "residual" ? segura.frac_risco_alto : segura.fator_desvio;
}

function estiloMalha(feicao) {
  if (estado.modo === "risco") {
    return { color: corDaFaixa("risco", feicao.properties.risco), weight: 1.3, opacity: 0.9 };
  }
  return { color: "#9aa4ad", weight: 0.6, opacity: 0.5 };
}

function estiloBairro(feicao) {
  const selecionado = feicao.properties.bairro === estado.bairro;
  const base = { color: selecionado ? "#1f2328" : "#59636e", weight: selecionado ? 3 : 1 };
  if (estado.modo === "risco") {
    return { ...base, fill: true, fillOpacity: 0, opacity: 0.6 };
  }
  const valor = valorBairro(feicao.properties.bairro);
  return { ...base, fill: true, fillColor: corDaFaixa(estado.modo, valor), fillOpacity: 0.75, opacity: 0.9 };
}

function textoTooltip(bairro) {
  if (estado.modo === "risco") return bairro;
  const valor = valorBairro(bairro);
  const formatado = estado.modo === "residual" ? formatoPct.format(valor) : formatoFator.format(valor);
  return `${bairro}: ${formatado}`;
}

function desenharLegenda() {
  const linha = estado.modo === "risco" ? " linha" : "";
  document.getElementById("legenda").innerHTML = FAIXAS[estado.modo]
    .map(([, cor, rotulo]) => `<div class="item"><span class="cor${linha}" style="background:${cor}"></span>${rotulo}</div>`)
    .join("");
  document.getElementById("explicacao-modo").textContent = EXPLICACAO[estado.modo];
}

function desenharPolos() {
  marcadoresPolos.eachLayer((marcador) => {
    const ativo = marcador.poloId === estado.polo;
    marcador.setStyle({ radius: ativo ? 9 : 6, fillColor: ativo ? "#1f2328" : "#ffffff", color: "#1f2328", weight: 2, fillOpacity: 1 });
    if (ativo) marcador.bringToFront();
  });
}

function desenharRota() {
  camadaRotas.clearLayers();
  const painel = document.getElementById("resultado");
  if (!estado.bairro) {
    painel.hidden = true;
    return;
  }
  const curta = rotas[`${estado.bairro}|${estado.polo}|curta`];
  const segura = rotas[`${estado.bairro}|${estado.polo}|${ALFA}`];
  if (!curta || !segura) {
    painel.hidden = true;
    return;
  }

  const opcoes = { pane: "rotas", interactive: false };
  L.geoJSON(segura.geometria, { ...opcoes, style: { color: "#ffffff", weight: 9, opacity: 0.9 } }).addTo(camadaRotas);
  L.geoJSON(segura.geometria, { ...opcoes, style: { color: "#2166ac", weight: 5, opacity: 1 } }).addTo(camadaRotas);
  L.geoJSON(curta.geometria, { ...opcoes, style: { color: "#333333", weight: 3, opacity: 1, dashArray: "6 6" } }).addTo(camadaRotas);
  mapa.fitBounds(camadaRotas.getBounds(), { padding: [30, 30] });

  document.getElementById("resultado-titulo").textContent = `${estado.bairro} até ${nomesPolos[estado.polo]}`;
  document.getElementById("dist-curta").textContent = `${formatoKm.format(curta.dist_m / 1000)} km`;
  document.getElementById("dist-segura").textContent = `${formatoKm.format(segura.dist_m / 1000)} km`;
  document.getElementById("risco-curta").textContent = formatoPct.format(curta.frac_risco_alto);
  document.getElementById("risco-segura").textContent = formatoPct.format(segura.frac_risco_alto);

  const extra = Math.round((segura.fator_desvio - 1) * 100);
  let texto = `Fator de desvio ${formatoFator.format(segura.fator_desvio)}. `;
  texto += extra > 0 ? `A rota segura é ${extra}% mais longa que a curta.` : "A rota segura tem praticamente o mesmo comprimento da curta.";
  if (segura.frac_risco_alto >= 0.3) {
    texto += ` Mesmo a rota segura passa ${formatoPct.format(segura.frac_risco_alto)} do caminho em vias de risco alto, porque não há alternativa por ruas mais calmas.`;
  }
  document.getElementById("resultado-texto").textContent = texto;
  painel.hidden = false;
}

function atualizar() {
  camadaMalha.setStyle(estiloMalha);
  camadaBairros.setStyle(estiloBairro);
  camadaBairros.eachLayer((camada) => camada.setTooltipContent(textoTooltip(camada.feature.properties.bairro)));
  desenharLegenda();
  desenharPolos();
  desenharRota();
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
      camada.bindTooltip(feicao.properties.bairro, { sticky: true });
      camada.on("click", () => {
        estado.bairro = feicao.properties.bairro;
        atualizar();
      });
    },
  }).addTo(mapa);
  mapa.fitBounds(camadaBairros.getBounds());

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

  for (const opcao of document.querySelectorAll('input[name="modo"]')) {
    opcao.addEventListener("change", () => {
      estado.modo = opcao.value;
      atualizar();
    });
  }

  atualizar();
}

iniciar().catch((erro) => {
  document.getElementById("explicacao-modo").textContent =
    `Erro ao carregar os dados (${erro.message}). Abra a página por um servidor, por exemplo com "python -m http.server" na pasta docs/.`;
});
