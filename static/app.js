const form = document.querySelector("#chartForm");
const loading = document.querySelector("#loading");
const errorBox = document.querySelector("#error");
const clock = document.querySelector("#clock");
const divisionSelect = document.querySelector("#divisionSelect");
const divisionTitle = document.querySelector("#divisionTitle");
let divisionalCharts = [];

const fields = {
  ayanamsa: document.querySelector("#ayanamsa"),
  tithi: document.querySelector("#tithi"),
  nakshatra: document.querySelector("#nakshatra"),
  vaara: document.querySelector("#vaara"),
  planets: document.querySelector("#planetRows"),
  shadbala: document.querySelector("#shadbalaRows"),
  houses: document.querySelector("#houseRows"),
  houseGrid: document.querySelector("#houseGrid"),
  dashas: document.querySelector("#dashaRows"),
  divisionals: document.querySelector("#divisionRows"),
};

function wireTabs() {
  document.querySelectorAll(".tab").forEach((button) => {
    button.onclick = () => {
      document.querySelectorAll(".tab").forEach((tab) => tab.classList.remove("active"));
      document.querySelectorAll(".tab-panel").forEach((panel) => panel.classList.remove("active"));
      button.classList.add("active");
      document.querySelector(`#${button.dataset.tab}`).classList.add("active");
    };
  });
}

wireTabs();

function tickClock() {
  const now = new Date();
  const date = now.toLocaleDateString("en-CA");
  const time = now.toLocaleTimeString("en-GB", { hour12: false });
  clock.textContent = `${date} ${time}`;
}

tickClock();
setInterval(tickClock, 1000);

function renderDivisionalCharts(charts) {
  divisionalCharts = charts;
  divisionSelect.replaceChildren();
  charts.forEach((chart, index) => {
    const option = document.createElement("option");
    option.value = String(index);
    option.textContent = `${chart.code} - ${chart.name}`;
    divisionSelect.append(option);
  });
  renderSelectedDivisionalChart();
}

function renderSelectedDivisionalChart() {
  const chart = divisionalCharts[Number(divisionSelect.value) || 0];
  if (!chart) {
    divisionTitle.textContent = "-";
    setRows(fields.divisionals, [], ["house", "houseSign", "houseLord", "planets"]);
    return;
  }
  divisionTitle.textContent = `${chart.code} ${chart.name}`;
  setRows(fields.divisionals, chart.rows, ["house", "houseSign", "houseLord", "planets"]);
}

divisionSelect.addEventListener("change", renderSelectedDivisionalChart);

function cell(value) {
  const td = document.createElement("td");
  td.textContent = value === null || value === undefined || value === "" ? "-" : value;
  return td;
}

function setRows(tbody, rows, columns) {
  tbody.replaceChildren();
  if (!rows.length) {
    const tr = document.createElement("tr");
    const td = cell("No data");
    td.colSpan = columns.length;
    tr.append(td);
    tbody.append(tr);
    return;
  }

  rows.forEach((row) => {
    const tr = document.createElement("tr");
    if (row.current) {
      tr.classList.add("current-row");
    }
    columns.forEach((column) => {
      const value = Array.isArray(row[column]) ? row[column].join(", ") : row[column];
      tr.append(cell(value));
    });
    tbody.append(tr);
  });
}

function renderHouseGrid(houses) {
  fields.houseGrid.replaceChildren();

  houses.forEach((house) => {
    const card = document.createElement("article");
    card.className = "house-card";

    const header = document.createElement("div");
    header.className = "house-card-header";
    header.innerHTML = `<strong>House ${house.label}</strong><span>${house.sign}</span>`;

    const planets = document.createElement("div");
    planets.className = "house-planets";
    planets.innerHTML = `
      <span>Natal: ${house.planets.length ? house.planets.join(", ") : "-"}</span>
      <span>Transit: ${house.transitPlanets.length ? house.transitPlanets.join(", ") : "-"}</span>
    `;

    const aspectList = document.createElement("div");
    aspectList.className = "house-aspects";
    if (!house.aspects.length) {
      const empty = document.createElement("small");
      empty.textContent = "No drishti";
      aspectList.append(empty);
    } else {
      house.aspects.forEach((aspect) => {
        const item = document.createElement("small");
        const kind = aspect.kind === "Transit" ? "transit" : "natal";
        const prefix = aspect.kind === "Transit" ? "T" : "N";
        item.className = `aspect-note ${aspect.stage} ${kind}`;
        item.textContent = `${prefix} ${aspect.planet} ${aspect.stage} from H${aspect.fromHouse}`;
        aspectList.append(item);
      });
    }

    card.append(header, planets, aspectList);
    fields.houseGrid.append(card);
  });
}

function payloadFromForm() {
  const data = new FormData(form);
  return {
    name: data.get("name") || null,
    date: data.get("date"),
    time: data.get("time"),
    latitude: Number(data.get("latitude")),
    longitude: Number(data.get("longitude")),
    utc_offset: Number(data.get("utc_offset")),
  };
}

function render(data) {
  fields.ayanamsa.textContent = `${data.ayanamsa.name}: ${data.ayanamsa.value}`;
  fields.tithi.textContent = data.panchanga.tithi || "-";
  fields.nakshatra.textContent = data.panchanga.nakshatra || "-";
  fields.vaara.textContent = data.panchanga.vaara || "-";

  setRows(fields.planets, data.planets, [
    "planet",
    "sign",
    "degrees",
    "nakshatra",
    "pada",
    "lordship",
    "placementHouse",
    "motion",
  ]);
  renderHouseGrid(data.d1HouseChart || []);
  setRows(fields.shadbala, data.shadbala, [
    "planet",
    "sthanaBala",
    "digBala",
    "kalaBala",
    "cheshtaBala",
    "naisargikaBala",
    "drikBala",
    "total",
    "rupas",
  ]);
  setRows(fields.houses, data.houses, ["rank", "house", "sign", "lord", "bhavBala", "occupants"]);
  setRows(fields.dashas, data.dashas, ["md", "ad", "pd", "start", "end"]);
  renderDivisionalCharts(data.divisionalCharts || []);
}

async function calculate() {
  errorBox.hidden = true;
  loading.hidden = false;

  try {
    const response = await fetch("/api/chart", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payloadFromForm()),
    });
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.detail || "Calculation failed");
    }
    render(data);
  } catch (error) {
    errorBox.textContent = error.message;
    errorBox.hidden = false;
  } finally {
    loading.hidden = true;
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  calculate();
});

calculate();
