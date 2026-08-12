(() => {
  const calendarEl = document.getElementById("calendar");
  const chipsEl = document.getElementById("year-chips");
  const metaEl = document.getElementById("calendar-meta");
  const errorEl = document.getElementById("calendar-error");

  function showError(message) {
    errorEl.hidden = !message;
    errorEl.textContent = message || "";
  }

  function daysInYear(year) {
    const start = new Date(Date.UTC(year, 0, 1));
    const end = new Date(Date.UTC(year + 1, 0, 1));
    const out = [];
    for (let t = start.getTime(); t < end.getTime(); t += 86400000) {
      out.push(new Date(t));
    }
    return out;
  }

  function isoDay(d) {
    return d.toISOString().slice(0, 10);
  }

  /** GitHub-style weeks: columns are weeks, rows Sun..Sat */
  function buildYearGrid(year, dayMap) {
    const section = document.createElement("section");
    section.className = "contrib-year";
    section.id = `year-${year}`;

    const heading = document.createElement("h2");
    heading.textContent = String(year);
    section.appendChild(heading);

    const wrap = document.createElement("div");
    wrap.className = "contrib-grid-wrap";

    const grid = document.createElement("div");
    grid.className = "contrib-grid";
    grid.setAttribute("role", "grid");
    grid.setAttribute("aria-label", `${year} contribution calendar`);

    const days = daysInYear(year);
    const firstDow = days[0].getUTCDay();
    const cells = [];
    for (let i = 0; i < firstDow; i++) cells.push(null);
    for (const d of days) cells.push(d);
    while (cells.length % 7 !== 0) cells.push(null);

    const weekCount = cells.length / 7;

    for (let week = 0; week < weekCount; week++) {
      for (let dow = 0; dow < 7; dow++) {
        const d = cells[week * 7 + dow];
        if (!d) {
          const pad = document.createElement("span");
          pad.className = "contrib-cell pad";
          pad.dataset.level = "0";
          grid.appendChild(pad);
          continue;
        }
        const key = isoDay(d);
        const info = dayMap[key];
        const level = info ? info.level : 0;
        const count = info ? info.count : 0;
        const title = `${key}: ${count} of your messages`;
        if (count > 0) {
          const cell = document.createElement("a");
          cell.className = "contrib-cell";
          cell.dataset.level = String(level);
          cell.href = `/history/${key}`;
          cell.title = title;
          cell.setAttribute("aria-label", title);
          grid.appendChild(cell);
        } else {
          const cell = document.createElement("span");
          cell.className = "contrib-cell";
          cell.dataset.level = "0";
          cell.title = title;
          grid.appendChild(cell);
        }
      }
    }

    wrap.appendChild(grid);

    const legend = document.createElement("div");
    legend.className = "contrib-legend hint";
    legend.innerHTML =
      "Less " +
      [0, 1, 2, 3, 4]
        .map((l) => `<span class="contrib-cell" data-level="${l}"></span>`)
        .join("") +
      " More";
    section.appendChild(wrap);
    section.appendChild(legend);
    return section;
  }

  function renderChips(years) {
    chipsEl.innerHTML = "";
    years.forEach((year) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "year-chip";
      btn.textContent = year;
      btn.addEventListener("click", () => {
        const target = document.getElementById(`year-${year}`);
        if (target) target.scrollIntoView({ behavior: "smooth", block: "start" });
      });
      chipsEl.appendChild(btn);
    });
  }

  async function load() {
    showError("");
    try {
      const res = await fetch("/api/history/calendar");
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        throw new Error(body?.detail?.error || `HTTP ${res.status}`);
      }
      const data = await res.json();
      const years = data.years || [];
      metaEl.textContent =
        data.context_n === 0
          ? `${data.active_day_count || 0} active days · day view: all chats`
          : `${data.active_day_count || 0} active days · context ±${data.context_n}`;
      renderChips(years);
      calendarEl.innerHTML = "";
      years.forEach((year) => {
        calendarEl.appendChild(buildYearGrid(Number(year), data.days || {}));
      });
      if (!years.length) {
        metaEl.textContent = "No messages from you found in the corpus.";
      }
    } catch (err) {
      showError(err.message || String(err));
    }
  }

  load();
})();
