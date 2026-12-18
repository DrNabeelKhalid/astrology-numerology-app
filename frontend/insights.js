/* "Timing & Transits" tab. Self-contained; reads the birth details form. */
(function () {
    const $ = id => document.getElementById(id);
    const T = "︎";
    const G = { Sun: "☉", Moon: "☽", Mercury: "☿", Venus: "♀", Mars: "♂", Jupiter: "♃", Saturn: "♄", Uranus: "♅", Neptune: "♆", Pluto: "♇", Ascendant: "↑" };
    const TENSE = ["square", "opposite"];
    const at = p => `${p.sign} ${p.degree}° ${String(p.minute).padStart(2, "0")}′`;

    async function load() {
        const box = $("insights-body");
        const [year, month, day] = $("birth_date").value.split("-").map(Number);
        const [hour, minute] = $("birth_time").value.split(":").map(Number);
        if (!year) { box.innerHTML = `<p class="placeholder-msg">Enter a birth date above first.</p>`; return; }
        box.innerHTML = `<p class="placeholder-msg">Calculating…</p>`;
        try {
            const res = await fetch("/api/insights", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ full_name: $("full_name").value || "-", year, month, day, hour, minute,
                    latitude: Number($("latitude_val").value), longitude: Number($("longitude_val").value) })
            });
            if (!res.ok) throw new Error((await res.json()).detail);
            render(box, await res.json());
        } catch (err) {
            box.innerHTML = `<p class="placeholder-msg">Could not load timing insights.</p>`;
            console.error(err);
        }
    }

    function render(box, d) {
        const p = d.personal, sr = d.solar_return;
        const moon = (label, m) => `<div class="stat"><span class="eyebrow">${label}</span><strong>${m.name}</strong><small>${m.illumination}% lit · Moon in ${m.moon.sign}</small></div>`;
        box.innerHTML = `
            <p class="as-of">As of ${d.as_of}. Positions here use the Swiss Ephemeris.</p>
            <div class="stat-row">
                <div class="stat accent"><span class="eyebrow">Personal year ${p.year}</span><strong>${p.theme}</strong><small>${p.advice}</small></div>
                <div class="stat"><span class="eyebrow">This month · today</span><strong>${p.month} · ${p.day}</strong><small>Personal month and day numbers</small></div>
                ${moon("Moon today", d.moon_today)}
                ${moon("Moon at your birth", d.moon_birth)}
            </div>

            <h4>Next 12 months</h4>
            <div class="month-strip">${d.months.map(m => `<div><small>${m.label}</small><b>${m.number}</b><small>${m.theme}</small></div>`).join("")}</div>

            <h4>Transits to your birth chart</h4>
            <div class="row-grid">${d.transits.map(t => `
                <div class="row ${TENSE.includes(t.aspect) ? "tense" : ""}">
                    <span class="row-glyph">${G[t.transit]}${T}</span>
                    <span><strong>${t.transit} ${t.aspect} your ${t.natal}</strong><small>orb ${t.orb}° · ${t.applying ? "building" : "fading"}</small></span>
                </div>`).join("") || `<p class="placeholder-msg">No close transits today.</p>`}</div>

            <div class="two-col">
                <div>
                    <h4>Solar return (your astrological birthday)</h4>
                    <dl>
                        <dt>Latest return</dt><dd>${sr.date}, ${sr.time}</dd>
                        <dt>Return rising sign</dt><dd>${at(sr.rising)}</dd>
                        <dt>Return Moon</dt><dd>${at(sr.moon)}</dd>
                    </dl>
                </div>
                <div>
                    <h4>Progressed chart (inner development)</h4>
                    <dl>${Object.entries(d.progressed).map(([k, v]) => `<dt>${k}</dt><dd>${at(v)}</dd>`).join("")}</dl>
                </div>
            </div>

            <h4>The sky right now</h4>
            <div class="sky">${d.sky.map(s => `<span>${G[s.name]}${T} ${s.name} <b>${at(s)}</b>${s.retrograde ? ` <em>retrograde</em>` : ""}</span>`).join("")}</div>`;
    }

    const tabButton = document.querySelector('[data-tab="insights-tab"]');
    tabButton.addEventListener("click", load);
    $("profile-form").addEventListener("submit", () => { if ($("insights-tab").classList.contains("active")) load(); });
})();
