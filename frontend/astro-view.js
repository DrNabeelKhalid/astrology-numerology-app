/* Natal Chart tab presentation. Replaces updateAstrologyUI from app.js (load after it). */
(function () {
    const TEXT = "︎"; // force text (not emoji) rendering of astrology glyphs
    const SIGNS = {
        Aries: ["♈", "Fire", "Bold, direct and quick to start."],
        Taurus: ["♉", "Earth", "Steady, practical and comfort-loving."],
        Gemini: ["♊", "Air", "Curious, adaptable and talkative."],
        Cancer: ["♋", "Water", "Protective, intuitive and home-centred."],
        Leo: ["♌", "Fire", "Warm, expressive and confident."],
        Virgo: ["♍", "Earth", "Precise, helpful and analytical."],
        Libra: ["♎", "Air", "Diplomatic, fair and relationship-minded."],
        Scorpio: ["♏", "Water", "Intense, private and perceptive."],
        Sagittarius: ["♐", "Fire", "Optimistic, candid and exploratory."],
        Capricorn: ["♑", "Earth", "Ambitious, patient and disciplined."],
        Aquarius: ["♒", "Air", "Independent, inventive and idealistic."],
        Pisces: ["♓", "Water", "Imaginative, empathetic and fluid."]
    };
    const RULERS = { Aries: "Mars", Taurus: "Venus", Gemini: "Mercury", Cancer: "Moon", Leo: "Sun", Virgo: "Mercury",
        Libra: "Venus", Scorpio: "Pluto", Sagittarius: "Jupiter", Capricorn: "Saturn", Aquarius: "Uranus", Pisces: "Neptune" };
    const MAX_ORB = { Conjunction: 8, Sextile: 6, Square: 7, Trine: 8, Opposition: 8 };

    const $ = id => document.getElementById(id);
    const glyph = s => s + TEXT;
    const element = sign => SIGNS[sign][1].toLowerCase();
    const top = obj => Object.entries(obj).sort((a, b) => b[1] - a[1])[0][0];
    const tone = a => a.aspect === "Conjunction" ? "neutral" : a.nature.includes("Challenging") ? "hard" : "soft";

    let chart, filter = "all";

    function open(el, type, item) {
        el.addEventListener("click", () => openAstrologyGuideModal(type, item));
    }

    function bigThree(d) {
        const items = [["Sun", "Core identity", d.planets.Sun], ["Moon", "Emotional nature", d.planets.Moon], ["Rising", "How others see you", d.planets.Ascendant]];
        $("astro-big-three").innerHTML = items.map(([label, role, p]) => `
            <button type="button" class="big-card el-${element(p.sign)}">
                <span class="big-glyph">${glyph(SIGNS[p.sign][0])}</span>
                <span class="eyebrow">${label} · ${role}</span>
                <span class="big-sign">${p.sign}</span>
                <span class="big-meta">${p.deg}° ${String(p.minutes).padStart(2, "0")}′ · House ${p.house}</span>
                <span class="big-line">${SIGNS[p.sign][2]}</span>
            </button>`).join("");
        [...$("astro-big-three").children].forEach((el, i) => open(el, "planet", items[i][2]));
    }

    function signature(d) {
        const hard = d.aspects.filter(a => tone(a) === "hard").length;
        const soft = d.aspects.filter(a => tone(a) === "soft").length;
        const ruler = d.planets[RULERS[d.rising_sign]];
        const facts = [
            ["Dominant element", top(d.elements)],
            ["Dominant mode", top(d.modalities)],
            ["Chart ruler", `${ruler.name} in ${ruler.sign}`],
            ["Aspect balance", `${soft} flowing · ${hard} tense`]
        ];
        $("astro-signature").innerHTML = facts.map(([k, v]) => `<div><span class="eyebrow">${k}</span><strong>${v}</strong></div>`).join("");
    }

    function balance(id, counts) {
        const total = Object.values(counts).reduce((a, b) => a + b, 0) || 1;
        $(id).innerHTML = `
            <div class="stack">${Object.entries(counts).map(([k, v]) => `<i class="seg-${k.toLowerCase()}" style="flex:${v}" title="${k}: ${v}"></i>`).join("")}</div>
            <div class="legend">${Object.entries(counts).map(([k, v]) => `<span><i class="seg-${k.toLowerCase()}"></i>${k}<b>${Math.round(v / total * 100)}%</b></span>`).join("")}</div>`;
    }

    function planets(d) {
        const list = Object.values(d.planets).filter(p => p.name !== "Ascendant" && p.name !== "Midheaven");
        $("astro-planets").innerHTML = list.map(p => `
            <button type="button" class="placement el-${element(p.sign)}">
                <span class="p-glyph">${glyph(p.symbol)}</span>
                <span class="p-main"><strong>${p.name} in ${p.sign}</strong><small>${p.archetype.replace(/^The /, "")}</small></span>
                <span class="p-side"><strong>${p.deg}° ${String(p.minutes).padStart(2, "0")}′</strong><small>House ${p.house}</small></span>
            </button>`).join("");
        [...$("astro-planets").children].forEach((el, i) => open(el, "planet", list[i]));
    }

    function houses(d) {
        $("astro-houses").innerHTML = d.houses.map(h => `
            <button type="button" class="house el-${element(h.sign)}${h.residents.length ? " occupied" : ""}">
                <span class="house-top"><b>${h.house}</b><span>${glyph(SIGNS[h.sign][0])} ${h.sign}</span></span>
                <strong>${h.name.replace(/^\d+\w+ House of /, "")}</strong>
                <small>${h.domain}</small>
                <span class="chips">${h.residents.map(r => `<span class="chip">${glyph(d.planets[r].symbol)} ${r}</span>`).join("")}</span>
            </button>`).join("");
        [...$("astro-houses").children].forEach((el, i) => open(el, "house", d.houses[i]));
    }

    function aspects(d) {
        const strength = a => Math.max(5, Math.round((1 - a.orb / MAX_ORB[a.aspect]) * 100));
        const list = d.aspects.filter(a => filter === "all" || tone(a) === filter).sort((a, b) => strength(b) - strength(a));
        const names = { soft: "Flowing", hard: "Tense", neutral: "Fused" };
        $("astro-aspects").innerHTML = list.map(a => `
            <button type="button" class="aspect tone-${tone(a)}">
                <span class="a-glyph">${glyph(a.symbol)}</span>
                <span class="p-main"><strong>${a.body1} ${a.aspect.toLowerCase()} ${a.body2}</strong><small>${a.theme}</small></span>
                <span class="a-meter"><small>${names[tone(a)]} · orb ${a.orb.toFixed(1)}°</small><span><i style="width:${strength(a)}%"></i></span></span>
            </button>`).join("") || `<p class="placeholder-msg">No aspects in this group.</p>`;
        [...$("astro-aspects").querySelectorAll(".aspect")].forEach((el, i) => open(el, "aspect", list[i]));
    }

    window.updateAstrologyUI = function (data) {
        chart = data;
        bigThree(data);
        signature(data);
        renderNatalWheel($("svg-wheel-container"), data);
        balance("elements-grid", data.elements);
        balance("modalities-grid", data.modalities);
        planets(data);
        houses(data);
        aspects(data);
    };

    document.addEventListener("click", e => {
        const view = e.target.closest("[data-astro-view]");
        if (view) {
            document.querySelectorAll("[data-astro-view]").forEach(b => b.classList.toggle("active", b === view));
            document.querySelectorAll(".astro-panel").forEach(p => p.hidden = p.id !== view.dataset.astroView);
        }
        const f = e.target.closest("[data-aspect-filter]");
        if (f) {
            filter = f.dataset.aspectFilter;
            document.querySelectorAll("[data-aspect-filter]").forEach(b => b.classList.toggle("active", b === f));
            if (chart) aspects(chart);
        }
    });
})();
