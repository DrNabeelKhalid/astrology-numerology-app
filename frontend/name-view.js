// Name numerology section: verdict, letter values, suggested spellings and a "try your own" checker.
function renderNameAnalysis(data) {
    const grid = document.getElementById("name-spelling-grid");
    const badge = document.getElementById("name-harmony-badge");
    const current = data.current;
    if (!grid) return;
    if (!current) {
        grid.innerHTML = "<p>Name analysis needs the server connection.</p>";
        return;
    }
    const esc = v => String(v).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
    const tone = r => ({ "Excellent": "good", "Good": "fine", "Fair": "mid", "Needs attention": "bad" }[r]);
    const checks = o => o.checks.map(c =>
        `<li class="${c.bad ? "bad" : c.ok ? "good" : "mid"}"><b>${esc(c.label)}</b><span>${esc(c.detail)}</span></li>`).join("");
    const letters = o => o.words.map(w => `
        <div class="nm-word">
            <div class="nm-tiles">${w.letters.map(([l, v]) => `<span><b>${esc(l.toUpperCase())}</b><i>${v}</i></span>`).join("")}</div>
            <small>${esc(w.word)} = ${w.total}</small>
        </div>`).join("");
    const result = o => `
        <div class="nm-head">
            <div class="nm-number ${tone(o.rating)}"><b>${o.chaldean_compound}</b><small>reduces to ${o.chaldean_expression}</small></div>
            <div><h4>${esc(o.spelling)}</h4><span class="nm-pill ${tone(o.rating)}">${o.rating}</span>
                <p><strong>${esc(o.chaldean_name)}.</strong> ${esc(o.meaning.vibe)}</p></div>
        </div>
        <ul class="nm-checks">${checks(o)}</ul>
        <div class="nm-words">${letters(o)}</div>`;

    if (badge) badge.textContent = data.current_harmony_status;
    const options = data.recommended_variations;
    grid.innerHTML = `
        <div class="nm-card nm-current">${result(current)}</div>
        <p class="nm-note">Numbers that suit both your Driver (${data.driver_number}) and Life Path (${data.life_path_number}):
            <strong>${data.target_numbers.join(", ") || "none, so neutral numbers are used"}</strong>.</p>
        <h4 class="nm-title">${options.length ? "Suggested spellings" : "No higher-scoring spelling found"}</h4>
        <div class="nm-options">${options.map(o => `
            <button type="button" class="nm-card nm-option" data-spelling="${esc(o.spelling)}">
                <span class="nm-pill ${tone(o.rating)}">${o.rating}</span>
                <h5>${esc(o.spelling)}</h5>
                <p>${esc(o.change)}</p>
                <p class="nm-compare">Total <s>${current.chaldean_compound}</s> <strong>${o.chaldean_compound}</strong> · ${esc(o.chaldean_name)}</p>
                <small>See the full check</small>
            </button>`).join("")}</div>
        <form class="nm-card nm-try">
            <label for="nm-input">Try your own spelling</label>
            <div><input id="nm-input" maxlength="80" value="${esc(current.spelling)}"><button type="submit">Check</button></div>
            <div class="nm-result" aria-live="polite"></div>
        </form>`;

    const form = grid.querySelector(".nm-try");
    const output = form.querySelector(".nm-result");
    async function check(name) {
        if (!name.trim()) return;
        try {
            const response = await fetch(`${API_BASE}/numerology/name-check`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ name, driver: data.driver_number, life_path: data.life_path_number })
            });
            if (!response.ok) throw new Error(response.status);
            output.innerHTML = result(await response.json());
        } catch (err) {
            output.textContent = "That name could not be checked. Please try again.";
        }
    }
    form.addEventListener("submit", e => { e.preventDefault(); check(form.querySelector("input").value); });
    grid.querySelectorAll(".nm-option").forEach(button => button.addEventListener("click", () => {
        form.querySelector("input").value = button.dataset.spelling;
        check(button.dataset.spelling);
        form.scrollIntoView({ behavior: "smooth", block: "start" });
    }));
}

// Mobile numbers: ranked cards with the three checks and the digit make-up.
function renderMobileAnalysis(data) {
    const grid = document.getElementById("mobile-analysis-grid");
    if (!grid) return;
    const list = data.mobile_analysis_list || [];
    if (list.length && !list[0].checks) {
        grid.innerHTML = "<p>Mobile analysis needs the server connection.</p>";
        return;
    }
    const esc = v => String(v).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
    const tone = r => ({ "Excellent": "good", "Good": "fine", "Fair": "mid", "Needs attention": "bad" }[r]);
    const targets = (data.target_numbers || []).join(", ");
    const invalid = (data.invalid_numbers || []).map(esc).join(", ");

    grid.innerHTML = `
        ${targets ? `<p class="nm-note">When choosing a number, look for a total of <strong>${targets}</strong>: these suit both your birth numbers.</p>` : ""}
        ${invalid ? `<p class="nm-note bad">Not checked (a number needs 7 to 15 digits): ${invalid}</p>` : ""}
        <div class="mb-list">${list.map((m, i) => `
            <article class="nm-card${i === 0 && list.length > 1 ? " mb-best" : ""}">
                <div class="nm-head">
                    <div class="nm-number ${tone(m.compatibility_label)}"><b>${m.compatibility_score}</b><small>out of 100</small></div>
                    <div>
                        ${i === 0 && list.length > 1 ? '<span class="nm-pill good">Best of your numbers</span>' : ""}
                        <h4>${esc(m.mobile_number)}</h4>
                        <span class="nm-pill ${tone(m.compatibility_label)}">${m.compatibility_label}</span>
                        <p>Digits add to ${m.raw_sum}, which reduces to <strong>${m.total_single_digit}</strong> (${esc(m.ruling_planet)}). ${esc(m.vibe)}</p>
                    </div>
                </div>
                <ul class="nm-checks">${m.checks.map(c => `<li class="${c.bad ? "bad" : c.ok ? "good" : "mid"}"><b>${esc(c.label)}</b><span>${esc(c.detail)} · +${c.points}</span></li>`).join("")}</ul>
                <div class="mb-digits" role="img" aria-label="How often each digit appears">${m.digit_counts.map((n, d) =>
                    `<span class="${n ? "on" : ""}"><b>${d}</b><i>${n ? "×" + n : "–"}</i></span>`).join("")}</div>
                <p class="mb-info"><strong>Suited to:</strong> ${esc(m.best_suited_for)}</p>
                ${m.supplies_missing.length ? `<p class="mb-info"><strong>Adds digits missing from your birth grid:</strong> ${m.supplies_missing.join(", ")}</p>` : ""}
                ${m.better_endings.length ? `<p class="mb-info"><strong>Stronger last digit:</strong> ${m.better_endings.map(e => `${e.digit} (total ${e.total})`).join(", ")}</p>` : ""}
            </article>`).join("")}</div>`;
}
