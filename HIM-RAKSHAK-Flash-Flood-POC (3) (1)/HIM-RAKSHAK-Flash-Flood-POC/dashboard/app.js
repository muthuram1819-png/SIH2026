/**
 * HIM-RAKSHAK: Flash Flood & Landslide Early Warning System
 * Core Client Engine & Interactive GIS Controller
 */

// Global State
const appState = {
    basin: "mandakini",
    rainfallIntensity: 15, // mm/h
    soilMoisture: 22, // % VWC
    streamWaterLevel: 1.2, // m
    slopeTiltRate: 0.05, // deg/h
    activeScenario: "normal",
    layers: {
        wards: true,
        streams: true,
        sensors: true,
        shelters: true,
        routes: true
    }
};

// Basin Geo Data: Mandakini Catchment (Uttarakhand)
const basinData = {
    center: [30.640, 79.060],
    zoom: 12,
    wards: [
        {
            id: "UK-RUD-01",
            name: "Gaurikund Riverside Ward 1",
            center: [30.655, 79.030],
            coords: [
                [30.650, 79.022], [30.662, 79.025], [30.660, 79.038], [30.648, 79.035]
            ],
            population: 2150,
            areaSqKm: 6.8,
            slopeDeg: 36.5,
            streamBankHeight: 3.5,
            baseElevation: 1980
        },
        {
            id: "UK-RUD-02",
            name: "Sonprayag Confluence Ward",
            center: [30.630, 79.000],
            coords: [
                [30.622, 78.990], [30.638, 78.995], [30.635, 79.012], [30.618, 79.008]
            ],
            population: 3400,
            areaSqKm: 11.2,
            slopeDeg: 31.0,
            streamBankHeight: 4.2,
            baseElevation: 1820
        },
        {
            id: "UK-RUD-03",
            name: "Guptkashi Ridge Ward 3",
            center: [30.525, 79.075],
            coords: [
                [30.515, 79.062], [30.535, 79.068], [30.532, 79.088], [30.512, 79.082]
            ],
            population: 4800,
            areaSqKm: 14.5,
            slopeDeg: 22.0,
            streamBankHeight: 6.5,
            baseElevation: 1319
        },
        {
            id: "UK-RUD-04",
            name: "Triyuginarayan Upper Slope Ward",
            center: [30.645, 78.980],
            coords: [
                [30.638, 78.970], [30.655, 78.975], [30.652, 78.992], [30.635, 78.988]
            ],
            population: 1620,
            areaSqKm: 9.4,
            slopeDeg: 41.0,
            streamBankHeight: 5.0,
            baseElevation: 2200
        }
    ],
    streams: [
        {
            name: "Mandakini Main Stream",
            points: [
                [30.670, 79.040], [30.655, 79.030], [30.630, 79.000], [30.580, 79.040], [30.525, 79.075]
            ]
        },
        {
            name: "Vasuki Ganga Tributary",
            points: [
                [30.660, 78.970], [30.635, 78.995], [30.630, 79.000]
            ]
        }
    ],
    sensors: [
        { id: "IOT-MAN-01", name: "Gaurikund Ultrasonic & Tilt", pos: [30.656, 79.031], type: "stream_slope" },
        { id: "IOT-MAN-02", name: "Sonprayag TDR Soil & Rain", pos: [30.631, 79.002], type: "soil_rain" },
        { id: "IOT-MAN-03", name: "Vasuki Ridge Inclinometer", pos: [30.648, 78.978], type: "slope_tilt" }
    ],
    shelters: [
        { id: "SH-01", name: "Rudra Inter-College (Elev 2,120m)", pos: [30.658, 79.045], capacity: 1200 },
        { id: "SH-02", name: "Triyuginarayan Temple Compound (Elev 2,250m)", pos: [30.648, 78.968], capacity: 900 },
        { id: "SH-03", name: "Guptkashi Sports Ground (Elev 1,450m)", pos: [30.528, 79.085], capacity: 2500 }
    ],
    routes: [
        {
            name: "Gaurikund Safe Ridge Trail",
            status: "safe",
            points: [[30.655, 79.030], [30.658, 79.038], [30.658, 79.045]]
        },
        {
            name: "Valley Bottom Highway (Hazard)",
            status: "hazard",
            points: [[30.655, 79.030], [30.645, 79.020], [30.630, 79.000]]
        }
    ]
};

// Scenario Configurations
const scenarios = {
    normal: {
        rainfall: 15,
        soil: 22,
        stream: 1.2,
        tilt: 0.05,
        title: "STATUS: NORMAL CONDITIONS",
        desc: "Routine monitoring active. No flash flood or slope hazard in any ward.",
        level: "level-green",
        leadTime: "-- MIN"
    },
    soaking: {
        rainfall: 45,
        soil: 44,
        stream: 2.8,
        tilt: 0.45,
        title: "STATUS: ORANGE WATCH - HIGH SOIL SATURATION",
        desc: "Prolonged rainfall has saturated hill regolith. High vulnerability of debris flow and localized stream overflow.",
        level: "level-orange",
        leadTime: "110 MIN"
    },
    cloudburst: {
        rainfall: 125,
        soil: 48,
        stream: 4.6,
        tilt: 1.85,
        title: "STATUS: RED ALERT - CRITICAL FLASH SURGE IMMINENT",
        desc: "Severe cloudburst detected upstream. River discharge exceeding bankfull capacity. Evacuate riverside wards immediately!",
        level: "level-red",
        leadTime: "38 MIN"
    },
    glof: {
        rainfall: 20,
        soil: 30,
        stream: 5.4,
        tilt: 0.90,
        title: "STATUS: RED ALERT - GLACIAL LAKE OUTBURST / DAM SURGE",
        desc: "Sudden high-velocity wave propagation detected at upstream IoT gauge. Direct wave impact expected downstream.",
        level: "level-red",
        leadTime: "25 MIN"
    }
};

let map, hydroChart;
let wardLayers = [], streamLayers = [], sensorLayers = [], shelterLayers = [], routeLayers = [];

// Initialize Dashboard
document.addEventListener("DOMContentLoaded", async () => {
    initClock();
    initMap();
    initChart();
    setupEventListeners();
    updateCalculations();
    await loadLiveWeather();
});
async function loadLiveWeather() {

    try {

        console.log("=================================");
        console.log("Loading LIVE weather data...");

        const response = await fetch("/api/weather");

        console.log("Weather API status:", response.status);

        if (!response.ok) {
            throw new Error(
                "Failed to fetch weather data. HTTP Status: " +
                response.status
            );
        }

        const weather = await response.json();

        console.log("LIVE WEATHER DATA RECEIVED:");
        console.log(weather);

        if (!weather.success) {
            throw new Error(
                weather.error || "Weather API error"
            );
        }

        // ==========================================
        // LIVE RAINFALL
        // ==========================================

        const liveRain =
            Number(weather.current_precipitation_mm || 0);

        appState.rainfallIntensity = liveRain;


        // ==========================================
        // LIVE SOIL MOISTURE
        // ==========================================

        const liveSoil =
            Number(weather.soil_moisture_vwc || 0) * 100;

        appState.soilMoisture = liveSoil;


        // ==========================================
        // UPDATE RAINFALL UI
        // ==========================================

        const rainSlider =
            document.getElementById("slider-rain");

        const rainValue =
            document.getElementById("val-rain");

        if (rainSlider) {
            rainSlider.value = liveRain;
        }

        if (rainValue) {
            rainValue.textContent =
                `${liveRain.toFixed(2)} mm/h`;
        }


        // ==========================================
        // UPDATE SOIL UI
        // ==========================================

        const soilSlider =
            document.getElementById("slider-soil");

        const soilValue =
            document.getElementById("val-soil");

        if (soilSlider) {
            soilSlider.value = liveSoil;
        }

        if (soilValue) {
            soilValue.textContent =
                `${liveSoil.toFixed(1)} %`;
        }


        // ==========================================
        // RECALCULATE FLOOD RISK
        // ==========================================

        updateCalculations();
        



        console.log("=================================");
        console.log("LIVE WEATHER CONNECTED SUCCESSFULLY");
        console.log("Rainfall:", liveRain, "mm/h");
        console.log("Soil Moisture:", liveSoil, "%");
        console.log("=================================");


    } catch (error) {

        console.error("=================================");
        console.error("LIVE WEATHER CONNECTION FAILED");
        console.error(error);
        console.error("=================================");

    }
}
async function runBackendSimulation() {

    try {

        console.log("Running backend simulation...");
        

        const response = await fetch("/api/simulate", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                rainfall: appState.rainfallIntensity,
                soil_moisture: appState.soilMoisture,
                stream_water_level: appState.streamWaterLevel,
                slope_tilt_rate: appState.slopeTiltRate
            })
        });

        console.log("Simulation API status:", response.status);

        if (!response.ok) {
            throw new Error(
                "Simulation API failed with status " + response.status
            );
        }

        const result = await response.json();

        console.log("BACKEND SIMULATION RESULT:", result);

        updateDashboardFromBackend(result);
        return result;

    } catch (error) {

        console.error(
            "BACKEND SIMULATION ERROR:",
            error
        );
        return null;
    }
}
function initClock() {
    function tick() {
        const d = new Date();
        document.getElementById("live-clock").textContent = d.toLocaleTimeString("en-IN") + " IST";
    }
    tick();
    setInterval(tick, 1000);
}

function initMap() {
    map = L.map("map", {
        zoomControl: false
    }).setView(basinData.center, basinData.zoom);

    L.control.zoom({ position: 'topleft' }).addTo(map);

    // High quality Dark Topo Basemap
    L.tileLayer('https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png', {
        attribution: '&copy; OpenStreetMap &copy; CARTO',
        maxZoom: 18
    }).addTo(map);

    renderMapLayers();
}

function renderMapLayers() {
    // Clear old
    [wardLayers, streamLayers, sensorLayers, shelterLayers, routeLayers].forEach(group => {
        group.forEach(layer => map.removeLayer(layer));
    });
    wardLayers = []; streamLayers = []; sensorLayers = []; shelterLayers = []; routeLayers = [];

    // 1. Wards
    basinData.wards.forEach(ward => {
        const poly = L.polygon(ward.coords, {
            color: "#3b82f6",
            fillColor: "#3b82f6",
            fillOpacity: 0.25,
            weight: 2,
            dashArray: "4"
        }).addTo(map);

        poly.bindPopup(`
            <div style="color: #0f172a; font-family: sans-serif; font-size: 12px;">
                <strong style="font-size: 14px;">${ward.name}</strong><br>
                <b>Population:</b> ${ward.population.toLocaleString()}<br>
                <b>Slope:</b> ${ward.slopeDeg}° | <b>Regolith:</b> Phyllite<br>
                <b>Elevation:</b> ${ward.baseElevation} m
            </div>
        `);
        ward.layerRef = poly;
        wardLayers.push(poly);
    });

    // 2. Streams
    basinData.streams.forEach(stream => {
        const polyline = L.polyline(stream.points, {
            color: "#06b6d4",
            weight: 5,
            opacity: 0.85
        }).addTo(map);
        polyline.bindTooltip(stream.name, { sticky: true });
        streamLayers.push(polyline);
    });

    // 3. IoT Sensors
    basinData.sensors.forEach(sensor => {
        const iconHtml = `<div style="background: #2563eb; border: 2px solid white; border-radius: 50%; width: 22px; height: 22px; display: flex; align-items: center; justify-content: center; color: white; font-size: 10px; box-shadow: 0 0 10px #2563eb;"><i class="fa-solid fa-satellite-dish"></i></div>`;
        const customIcon = L.divIcon({ html: iconHtml, className: 'iot-sensor-icon', iconSize: [22, 22] });
        const marker = L.marker(sensor.pos, { icon: customIcon }).addTo(map);
        marker.bindPopup(`<b>IoT Node: ${sensor.id}</b><br>${sensor.name}<br><small>LoRaWAN Uplink: Nominal (865 MHz)</small>`);
        sensorLayers.push(marker);
    });

    // 4. Safe Shelters
    basinData.shelters.forEach(shelter => {
        const iconHtml = `<div style="background: #10b981; border: 2px solid white; border-radius: 6px; width: 24px; height: 24px; display: flex; align-items: center; justify-content: center; color: white; font-size: 11px; box-shadow: 0 0 10px #10b981;"><i class="fa-solid fa-person-shelter"></i></div>`;
        const customIcon = L.divIcon({ html: iconHtml, className: 'shelter-icon', iconSize: [24, 24] });
        const marker = L.marker(shelter.pos, { icon: customIcon }).addTo(map);
        marker.bindPopup(`<b>Safe Shelter:</b> ${shelter.name}<br><b>Capacity:</b> ${shelter.capacity} persons`);
        shelterLayers.push(marker);
    });

    // 5. Evacuation Routes
    basinData.routes.forEach(route => {
        const color = route.status === "safe" ? "#10b981" : "#ef4444";
        const dash = route.status === "safe" ? null : "6, 6";
        const line = L.polyline(route.points, {
            color: color,
            weight: 4,
            dashArray: dash,
            opacity: 0.9
        }).addTo(map);
        line.bindTooltip(`${route.name} (${route.status.toUpperCase()})`);
        routeLayers.push(line);
    });
}

function initChart() {
    const ctx = document.getElementById("hydrographChart").getContext("2d");
    hydroChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: ['0h', '0.5h', '1h', '1.5h', '2h', '2.5h', '3h', '3.5h', '4h', '5h', '6h'],
            datasets: [
                {
                    label: 'Discharge Q (m³/s)',
                    data: [15, 22, 38, 75, 140, 95, 60, 42, 30, 20, 15],
                    borderColor: '#38bdf8',
                    backgroundColor: 'rgba(56, 189, 248, 0.15)',
                    borderWidth: 2.5,
                    fill: true,
                    tension: 0.35
                },
                {
                    label: 'Bankfull Overflow Limit (120 m³/s)',
                    data: [120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120],
                    borderColor: '#ef4444',
                    borderWidth: 2,
                    borderDash: [5, 5],
                    fill: false,
                    pointRadius: 0
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    labels: { color: '#94a3b8', font: { size: 10 } }
                }
            },
            scales: {
                x: {
                    grid: { color: 'rgba(255,255,255,0.05)' },
                    ticks: { color: '#64748b', font: { size: 9 } }
                },
                y: {
                    grid: { color: 'rgba(255,255,255,0.05)' },
                    ticks: { color: '#64748b', font: { size: 9 } }
                }
            }
        }
    });
}

function setupEventListeners() {
    // Scenario Buttons
    document.querySelectorAll(".btn-scenario").forEach(btn => {
        btn.addEventListener("click", () => {
            document.querySelectorAll(".btn-scenario").forEach(b => b.classList.remove("active"));
            btn.classList.add("active");
            const scKey = btn.dataset.scenario;
            applyScenario(scKey);
        });
    });

    // Sliders
    const sliderRain = document.getElementById("slider-rain");
    const sliderSoil = document.getElementById("slider-soil");
    const sliderStream = document.getElementById("slider-stream");
    const sliderTilt = document.getElementById("slider-tilt");

    sliderRain.addEventListener("input", (e) => {
        appState.rainfallIntensity = parseFloat(e.target.value);
        document.getElementById("val-rain").textContent = `${appState.rainfallIntensity} mm/h`;
        console.log(
        "STREAM WATER LEVEL CHANGED:",
        appState.streamWaterLevel,
        "m"
    );s
        updateCalculations();
    });

    sliderSoil.addEventListener("input", (e) => {
        appState.soilMoisture = parseFloat(e.target.value);
        document.getElementById("val-soil").textContent = `${appState.soilMoisture} %`;
        updateCalculations();
    });

    sliderStream.addEventListener("input", (e) => {
        appState.streamWaterLevel = parseFloat(e.target.value);
        document.getElementById("val-stream").textContent = `${appState.streamWaterLevel.toFixed(1)} m`;
        updateCalculations();
    });

    sliderTilt.addEventListener("input", (e) => {
        appState.slopeTiltRate = parseFloat(e.target.value);
        document.getElementById("val-tilt").textContent = `${appState.slopeTiltRate.toFixed(2)} °/h`;
        updateCalculations();
    });

    // Layer Toggles
    document.querySelectorAll(".layer-btn").forEach(btn => {
        btn.addEventListener("click", () => {
            btn.classList.toggle("active");
            const layerKey = btn.dataset.layer;
            const isActive = btn.classList.contains("active");
            toggleMapLayer(layerKey, isActive);
        });
    });

    // CAP Modal
    const modal = document.getElementById("cap-modal");
    document.getElementById("btn-broadcast-alert").addEventListener("click", () => {
        generateCAPPayload();
        modal.classList.remove("hidden");
    });

    document.getElementById("close-modal").addEventListener("click", () => {
        modal.classList.add("hidden");
    });

    // Modal Tabs
    document.querySelectorAll(".tab-btn").forEach(btn => {
        btn.addEventListener("click", () => {
            document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
            document.querySelectorAll(".tab-content").forEach(c => c.classList.remove("active"));
            btn.classList.add("active");
            document.getElementById(`tab-${btn.dataset.tab}`).classList.add("active");
        });
    });

    document.getElementById("btn-copy-cap").addEventListener("click", () => {
        const text = document.getElementById("cap-xml-content").textContent;
        navigator.clipboard.writeText(text);
        alert("CAP XML payload copied to clipboard!");
    });

    document.getElementById("btn-confirm-send").addEventListener("click", () => {
        alert("Alert broadcast successfully dispatched to NDMA SACHET Gateway and CDAC Cell Towers!");
        modal.classList.add("hidden");
    });
}

function toggleMapLayer(key, show) {
    const mapLayers = {
        wards: wardLayers,
        streams: streamLayers,
        sensors: sensorLayers,
        shelters: shelterLayers,
        routes: routeLayers
    };
    if (mapLayers[key]) {
        mapLayers[key].forEach(l => {
            if (show) map.addLayer(l);
            else map.removeLayer(l);
        });
    }
}

function applyScenario(key) {
    const sc = scenarios[key];
    if (!sc) return;

    appState.rainfallIntensity = sc.rainfall;
    appState.soilMoisture = sc.soil;
    appState.streamWaterLevel = sc.stream;
    appState.slopeTiltRate = sc.tilt;

    document.getElementById("slider-rain").value = sc.rainfall;
    document.getElementById("val-rain").textContent = `${sc.rainfall} mm/h`;

    document.getElementById("slider-soil").value = sc.soil;
    document.getElementById("val-soil").textContent = `${sc.soil} %`;

    document.getElementById("slider-stream").value = sc.stream;
    document.getElementById("val-stream").textContent = `${sc.stream.toFixed(1)} m`;

    document.getElementById("slider-tilt").value = sc.tilt;
    document.getElementById("val-tilt").textContent = `${sc.tilt.toFixed(2)} °/h`;

    updateCalculations();
}

function updateCalculations() {
    runBackendSimulation();
    const rain = appState.rainfallIntensity;
    const soil = appState.soilMoisture / 100.0;
    const streamLvl = appState.streamWaterLevel;
    const tilt = appState.slopeTiltRate;

    // 1. SCS-CN Runoff & Peak Discharge (Rational Formula + Hydrograph scaling)
    const cn = (soil > 0.35) ? 88 : (soil < 0.20 ? 65 : 78);
    const S = (25400 / cn) - 254;
    const Ia = 0.15 * S;
    const directRunoff = rain > Ia ? Math.pow(rain - Ia, 2) / (rain - Ia + S) : 0;
    const peakQ = Math.round((0.208 * 35.0 * directRunoff / 0.8) + (streamLvl * 25));

    // Update Hydrograph Chart
    const hydroData = [
        Math.round(streamLvl * 10),
        Math.round(peakQ * 0.25),
        Math.round(peakQ * 0.65),
        Math.round(peakQ * 1.0),
        Math.round(peakQ * 0.82),
        Math.round(peakQ * 0.55),
        Math.round(peakQ * 0.35),
        Math.round(peakQ * 0.22),
        Math.round(peakQ * 0.15),
        Math.round(peakQ * 0.10),
        Math.round(streamLvl * 10)
    ];
    hydroChart.data.datasets[0].data = hydroData;
    hydroChart.update();
    document.getElementById("peak-discharge-badge").textContent = `Q_Peak: ${peakQ} m³/s`;

    // 2. Geotechnical Factor of Safety (Fs) calculation for slope
    const cPrime = 12.0; // kPa
    const phiPrime = 32.0 * (Math.PI / 180.0);
    const theta = 36.0 * (Math.PI / 180.0);
    const z = 2.4; // m
    const gammaSoil = 18.5;
    const gammaWater = 9.81;
    const m = Math.min(Math.max((soil - 0.15) / 0.30, 0), 1.0);

    const normalStress = (gammaSoil * z - gammaWater * m * z) * Math.pow(Math.cos(theta), 2);
    const shearStrength = cPrime + Math.max(normalStress, 0) * Math.tan(phiPrime);
    const shearStress = gammaSoil * z * Math.sin(theta) * Math.cos(theta);
    let fs = shearStrength / shearStress;
    if (tilt > 0.5) fs -= (tilt * 0.25);
    fs = Math.max(0.65, Math.min(fs, 2.2));

    // Update Fs Gauge UI
    const fsFillPct = Math.max(0, Math.min(100, ((2.2 - fs) / (2.2 - 0.6)) * 100));
    document.getElementById("fs-meter-fill").style.width = `${100 - fsFillPct}%`;
    
    let fsStatusText = "Stable";
    if (fs < 1.0) fsStatusText = "Failure Imminent";
    else if (fs < 1.25) fsStatusText = "Critical";
    else if (fs < 1.5) fsStatusText = "Warning";
    document.getElementById("fs-badge").textContent = `Fs: ${fs.toFixed(2)} (${fsStatusText})`;
    document.getElementById("val-pore-pressure").textContent = `${(gammaWater * m * z).toFixed(1)} kPa`;
    document.getElementById("val-shear-stress").textContent = `${shearStress.toFixed(1)} kPa`;

    // 3. Composite Risk & Ward Evaluation
    const wardContainer = document.getElementById("ward-cards-list");
    wardContainer.innerHTML = "";

    let maxRisk = 0;
    basinData.wards.forEach(ward => {
        const freeboard = ward.streamBankHeight - streamLvl;
        let wardRisk = 0;

        if (freeboard <= 0) wardRisk += 45;
        else if (freeboard < 1.0) wardRisk += 30 + (1.0 - freeboard) * 15;
        else wardRisk += Math.max(0, (3.0 - freeboard) * 6);

        if (fs < 1.0) wardRisk += 40;
        else if (fs < 1.3) wardRisk += 25;
        else wardRisk += 10;

        wardRisk += (rain / 150.0) * 20;
        wardRisk = Math.min(100, Math.round(wardRisk));
        if (wardRisk > maxRisk) maxRisk = wardRisk;

        let badgeClass = "green", alertTag = "LOW";
        let polyColor = "#10b981";
        if (wardRisk >= 75) {
            badgeClass = "red"; alertTag = "RED ALERT"; polyColor = "#ef4444";
        } else if (wardRisk >= 50) {
            badgeClass = "orange"; alertTag = "ORANGE WATCH"; polyColor = "#f97316";
        } else if (wardRisk >= 30) {
            badgeClass = "yellow"; alertTag = "YELLOW ADV"; polyColor = "#f59e0b";
        }

        if (ward.layerRef) {
            ward.layerRef.setStyle({
                color: polyColor,
                fillColor: polyColor,
                fillOpacity: wardRisk >= 75 ? 0.45 : 0.25
            });
        }

        const card = document.createElement("div");
        card.className = "ward-card";
        card.innerHTML = `
            <div class="ward-card-head">
                <span class="ward-name">${ward.name}</span>
                <span class="ward-risk-badge ${badgeClass}">${alertTag} (${wardRisk}%)</span>
            </div>
            <div class="ward-stats-row">
                <span>Pop: ${ward.population.toLocaleString()}</span>
                <span>Freeboard: ${freeboard.toFixed(1)}m</span>
                <span>Slope: ${ward.slopeDeg}°</span>
            </div>
        `;
        card.addEventListener("click", () => {
            map.flyTo(ward.center, 14, { duration: 1.2 });
            ward.layerRef.openPopup();
        });
        wardContainer.appendChild(card);
    });

    // 4. Update Banner & Lead Time
    const banner = document.getElementById("threat-banner");
    const bannerTitle = document.getElementById("banner-title");
    const bannerDesc = document.getElementById("banner-desc");
    const leadTimeVal = document.getElementById("lead-time-val");

    banner.className = "threat-banner";
    if (maxRisk >= 75) {
        banner.classList.add("level-red");
        bannerTitle.textContent = "CRITICAL RED ALERT: FLASH FLOOD & LANDSLIDE IMMINENT";
        bannerDesc.textContent = "Severe discharge and slope shear failure breach detected. Initiate evacuation of Gaurikund and Sonprayag Wards!";
        const leadMin = Math.max(15, Math.round(45 - (rain / 10)));
        leadTimeVal.textContent = `${leadMin} MIN`;
    } else if (maxRisk >= 50) {
        banner.classList.add("level-orange");
        bannerTitle.textContent = "ORANGE WARNING: RUNOFF ACCUMULATION & UNSTABLE SLOPES";
        bannerDesc.textContent = "High soil moisture and rising stream hydrograph. Stage rescue teams and clear riverbank infrastructure.";
        leadTimeVal.textContent = "95 MIN";
    } else {
        banner.classList.add("level-green");
        bannerTitle.textContent = "STATUS: NORMAL CONDITIONS";
        bannerDesc.textContent = "Routine monitoring active. No imminent flash flood or slope failure threat detected.";
        leadTimeVal.textContent = "-- MIN";
    }
}

function generateCAPPayload() {
    const rain = appState.rainfallIntensity;
    const alertLevel = rain > 80 ? "RED" : (rain > 35 ? "ORANGE" : "YELLOW");
    const headline = alertLevel === "RED" ? "EXTREME FLASH FLOOD & DEBRIS FLOW WARNING" : "SEVERE HYDROLOGICAL WATCH";
    const leadMin = alertLevel === "RED" ? 38 : 95;

    document.getElementById("modal-alert-badge").textContent = `${alertLevel} ALERT (ITU-T X.1303)`;
    document.getElementById("modal-headline").textContent = headline;
    document.getElementById("modal-desc").textContent = `Predictive model detected rapid runoff in Mandakini basin. Estimated discharge peak exceeding safe channel capacity within ${leadMin} minutes.`;
    document.getElementById("modal-instruction").textContent = alertLevel === "RED" 
        ? "Move immediately to designated High School & Temple shelters. Avoid all valley floor roads."
        : "Prepare emergency evacuation kit and avoid riverbed areas.";

    const xml = `<?xml version="1.0" encoding="UTF-8"?>
<alert xmlns="urn:oasis:names:tc:emergency:cap:1.2">
  <identifier>CAP-IN-UK-FFW-${Date.now()}</identifier>
  <sender>IN-UK-SDMA-EOC-SYSTEM</sender>
  <sent>${new Date().toISOString()}</sent>
  <status>Actual</status>
  <msgType>Alert</msgType>
  <scope>Public</scope>
  <info>
    <language>en-IN</language>
    <category>Met</category>
    <event>Flash Flood & Landslide</event>
    <urgency>${alertLevel === 'RED' ? 'Immediate' : 'Expected'}</urgency>
    <severity>${alertLevel === 'RED' ? 'Extreme' : 'Severe'}</severity>
    <certainty>Observed</certainty>
    <headline>${headline}</headline>
    <description>Predictive models indicate rapid runoff. Lead time: ${leadMin} min.</description>
    <instruction>Evacuate to elevated shelters via marked safe ridge routes.</instruction>
    <area>
      <areaDesc>Mandakini Basin (Gaurikund / Sonprayag Wards)</areaDesc>
      <polygon>30.650,79.022 30.662,79.025 30.660,79.038 30.648,79.035</polygon>
    </area>
  </info>
</alert>`;

    const jsonObj = {
        capIdentifier: `CAP-IN-UK-FFW-${Date.now()}`,
        sender: "IN-UK-SDMA-EOC-SYSTEM",
        timestamp: new Date().toISOString(),
        severity: alertLevel === "RED" ? "Extreme" : "Severe",
        urgency: alertLevel === "RED" ? "Immediate" : "Expected",
        event: "Flash Flood & Debris Flow",
        targetWards: ["UK-RUD-01", "UK-RUD-02"],
        estimatedLeadTimeMinutes: leadMin,
        action: "Evacuate to High Ground"
    };



    document.getElementById("cap-xml-content").textContent = xml;
    document.getElementById("cap-json-content").textContent = JSON.stringify(jsonObj, null, 2);
}
function updateDashboardFromBackend(result) {

    console.log("Updating dashboard from backend...");

    if (!result) {
        console.error("No backend result received");
        return;
    }

    // =====================================================
    // 1. HYDROLOGY RESULTS
    // =====================================================

    const hydrology = result.hydrology;

    console.log("Hydrology result:", hydrology);

    if (hydrology) {

        const peakQ =
            hydrology.peak_discharge_m3_s ??
            hydrology.peak_discharge ??
            hydrology.q_peak ??
            0;

        console.log("Python Peak Discharge:", peakQ);

        const peakBadge =
            document.getElementById("peak-discharge-badge");

        if (peakBadge) {

            peakBadge.textContent =
                `Q_Peak: ${Number(peakQ).toFixed(1)} m³/s`;

        }

        // Update hydrograph if Python sends hydrograph data
        if (
            typeof hydroChart !== "undefined" &&
            hydroChart
        ) {

            let hydroData =
                hydrology.hydrograph ??
                hydrology.discharge_series ??
                hydrology.discharge;

            if (Array.isArray(hydroData)) {

                // If objects are returned, extract discharge values
                hydroData = hydroData.map(point => {

                    if (typeof point === "number") {
                        return point;
                    }

                    return (
                        point.discharge_m3_s ??
                        point.discharge ??
                        point.q ??
                        0
                    );

                });

                hydroChart.data.datasets[0].data =
                    hydroData;

                hydroChart.update();

            }

        }

    }


    // =====================================================
    // 2. GEOTECHNICAL RESULTS
    // =====================================================

    const geotechnical = result.geotechnical;

    console.log("Geotechnical result:", geotechnical);

    if (geotechnical) {

        const fs =
            geotechnical.factor_of_safety ??
            geotechnical.fs ??
            0;

        const stabilityStatus =
            geotechnical.stability_status ??
            geotechnical.status ??
            "UNKNOWN";

        console.log("Python Factor of Safety:", fs);
        console.log("Python Stability Status:", stabilityStatus);


        // -----------------------------------------------
        // Update Fs Badge
        // -----------------------------------------------

        const fsBadge =
            document.getElementById("fs-badge");

        if (fsBadge) {

            fsBadge.textContent =
                `Fs: ${Number(fs).toFixed(2)} (${stabilityStatus})`;

        }


        // -----------------------------------------------
        // Update Fs Meter
        // -----------------------------------------------

        const fsMeter =
            document.getElementById("fs-meter-fill");

        if (fsMeter) {

            const safeFs = Math.max(
                0.6,
                Math.min(Number(fs), 2.2)
            );

            const percentage =
                ((safeFs - 0.6) / (2.2 - 0.6)) * 100;

            fsMeter.style.width =
                `${Math.max(0, Math.min(100, percentage))}%`;

        }


        // -----------------------------------------------
        // Update Pore Pressure
        // -----------------------------------------------

        const porePressure =
            geotechnical.pore_water_pressure_kpa ??
            geotechnical.pore_pressure_kpa ??
            geotechnical.pore_pressure;

        const porePressureElement =
            document.getElementById("val-pore-pressure");

        if (
            porePressureElement &&
            porePressure !== undefined
        ) {

            porePressureElement.textContent =
                `${Number(porePressure).toFixed(1)} kPa`;

        }


        // -----------------------------------------------
        // Update Shear Stress
        // -----------------------------------------------

        const shearStress =
            geotechnical.shear_stress_kpa ??
            geotechnical.driving_shear_stress_kpa ??
            geotechnical.shear_stress;

        const shearStressElement =
            document.getElementById("val-shear-stress");

        if (
            shearStressElement &&
            shearStress !== undefined
        ) {

            shearStressElement.textContent =
                `${Number(shearStress).toFixed(1)} kPa`;

        }

    }


    // =====================================================
    // 3. UPDATE WARD RISK CARDS
    // =====================================================

    const wards = result.wards;

    console.log("Ward results:", wards);

    if (Array.isArray(wards)) {

        const wardContainer =
            document.getElementById("ward-cards-list");

        if (wardContainer) {

            wardContainer.innerHTML = "";

            wards.forEach((wardResult, index) => {

                // Find matching ward in frontend data
                const frontendWard =
                    basinData.wards[index];

                const wardName =
                    wardResult.ward_name ??
                    wardResult.name ??
                    frontendWard?.name ??
                    "Unknown Ward";

                const wardId =
                    wardResult.ward_id ??
                    wardResult.id ??
                    "";

                const risk =
                    Number(
                        wardResult.composite_risk_index ??
                        wardResult.risk_index ??
                        wardResult.risk ??
                        0
                    );

                const leadTime =
                    wardResult.lead_time_minutes ??
                    "--";

                const population =
                    frontendWard?.population ??
                    0;

                // -----------------------------------------
                // Determine risk color
                // -----------------------------------------

                let badgeClass = "green";
                let alertTag = "LOW";
                let polyColor = "#10b981";

                if (risk >= 75) {

                    badgeClass = "red";
                    alertTag = "RED ALERT";
                    polyColor = "#ef4444";

                }
                else if (risk >= 50) {

                    badgeClass = "orange";
                    alertTag = "ORANGE WATCH";
                    polyColor = "#f97316";

                }
                else if (risk >= 30) {

                    badgeClass = "yellow";
                    alertTag = "YELLOW ADV";
                    polyColor = "#f59e0b";

                }


                // -----------------------------------------
                // Create Ward Card
                // -----------------------------------------

                const card =
                    document.createElement("div");

                card.className = "ward-card";

                card.innerHTML = `

                    <div class="ward-card-head">

                        <span class="ward-name">
                            ${wardName}
                        </span>

                        <span class="ward-risk-badge ${badgeClass}">
                            ${alertTag} (${risk.toFixed(1)}%)
                        </span>

                    </div>

                    <div class="ward-stats-row">

                        <span>
                            Pop: ${Number(population).toLocaleString()}
                        </span>

                        <span>
                            ID: ${wardId}
                        </span>

                        <span>
                            Lead: ${leadTime} min
                        </span>

                    </div>

                `;


                // -----------------------------------------
                // Ward Card Click
                // -----------------------------------------

                card.addEventListener("click", () => {

                    if (frontendWard) {

                        map.flyTo(
                            frontendWard.center,
                            14,
                            {
                                duration: 1.2
                            }
                        );

                        if (
                            frontendWard.layerRef
                        ) {

                            frontendWard.layerRef.openPopup();

                        }

                    }

                });


                wardContainer.appendChild(card);


                // -----------------------------------------
                // Update Ward Polygon Color
                // -----------------------------------------

                if (
                    frontendWard &&
                    frontendWard.layerRef
                ) {

                    frontendWard.layerRef.setStyle({

                        color: polyColor,

                        fillColor: polyColor,

                        fillOpacity:
                            risk >= 75
                                ? 0.45
                                : 0.25

                    });

                }

            });

        }

    }


    // =====================================================
    // 4. UPDATE OVERALL ALERT BANNER
    // =====================================================

    const riskLevel =
        result.primary_risk_level ??
        "GREEN";

    const maxRisk =
        Number(
            result.max_risk_index ?? 0
        );

    const leadTime =
        result.lead_time_minutes ??
        "--";


    console.log(
        "Overall Risk Level:",
        riskLevel
    );

    console.log(
        "Maximum Risk:",
        maxRisk
    );

    console.log(
        "Lead Time:",
        leadTime
    );


    const banner =
        document.getElementById("threat-banner");

    const bannerTitle =
        document.getElementById("banner-title");

    const bannerDesc =
        document.getElementById("banner-desc");

    const leadTimeVal =
        document.getElementById("lead-time-val");


    if (banner) {

        banner.className = "threat-banner";

    }


    if (riskLevel === "RED") {

        if (banner) {

            banner.classList.add("level-red");

        }

        if (bannerTitle) {

            bannerTitle.textContent =
                "CRITICAL RED ALERT: FLASH FLOOD & LANDSLIDE IMMINENT";

        }

        if (bannerDesc) {

            bannerDesc.textContent =
                "Python risk model has detected critical conditions. Immediate evacuation is recommended.";

        }

    }
    else if (riskLevel === "ORANGE") {

        if (banner) {

            banner.classList.add("level-orange");

        }

        if (bannerTitle) {

            bannerTitle.textContent =
                "ORANGE WARNING: HIGH HYDROLOGICAL RISK";

        }

        if (bannerDesc) {

            bannerDesc.textContent =
                "Python models indicate elevated runoff and slope instability.";

        }

    }
    else if (riskLevel === "YELLOW") {

        if (banner) {

            banner.classList.add("level-yellow");

        }

        if (bannerTitle) {

            bannerTitle.textContent =
                "YELLOW ADVISORY: ELEVATED RISK DETECTED";

        }

        if (bannerDesc) {

            bannerDesc.textContent =
                "Python predictive models indicate developing hazard conditions. Continue close monitoring.";

        }

    }
    else {

        if (banner) {

            banner.classList.add("level-green");

        }

        if (bannerTitle) {

            bannerTitle.textContent =
                "STATUS: NORMAL CONDITIONS";

        }

        if (bannerDesc) {

            bannerDesc.textContent =
                "Python models indicate no significant immediate threat.";

        }

    }


    // =====================================================
    // 5. UPDATE LEAD TIME
    // =====================================================

    if (leadTimeVal) {

        leadTimeVal.textContent =
            `${leadTime} MIN`;

    }


    // =====================================================
    // 6. STORE RESULT
    // =====================================================

    window.latestSimulationResult =
        result;


    console.log(
        "DASHBOARD UPDATED SUCCESSFULLY"
    );

}