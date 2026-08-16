(() => {
  const resultsEl = document.getElementById("search-results");
  const metaEl = document.getElementById("search-meta");
  const errorEl = document.getElementById("search-error");
  const query = (window.__SEARCH_QUERY__ || "").trim();

  function showError(message) {
    errorEl.hidden = !message;
    errorEl.textContent = message || "";
  }

  function formatWhen(iso) {
    const d = new Date(iso || "");
    if (Number.isNaN(d.getTime())) return iso || "";
    return d.toLocaleString(undefined, {
      year: "numeric",
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  }

  function renderHit(msg) {
    const article = document.createElement("article");
    article.className = "msg-bubble" + (msg.is_me ? " me" : "");

    const meta = document.createElement("div");
    meta.className = "msg-meta";

    const speaker = document.createElement("span");
    speaker.textContent = msg.speaker || "";
    meta.appendChild(speaker);

    const label = msg.subgroup_label || msg.chat_label || msg.chat_id;
    if (label) {
      meta.appendChild(document.createTextNode(" · "));
      const tag = document.createElement("span");
      tag.className = "subgroup-tag";
      if (msg.subgroup_id) tag.dataset.subgroup = msg.subgroup_id;
      tag.textContent = label;
      meta.appendChild(tag);
    }

    meta.appendChild(document.createTextNode(" · "));
    const when = document.createElement("a");
    when.className = "search-when";
    const params = new URLSearchParams();
    if (query) params.set("q", query);
    if (msg.timestamp) params.set("t", msg.timestamp);
    when.href = `/history/${encodeURIComponent(msg.day || "")}?${params.toString()}`;
    when.textContent = formatWhen(msg.timestamp);
    meta.appendChild(when);
    article.appendChild(meta);

    const body = document.createElement("pre");
    body.className = "msg-text";
    body.appendChild(highlightQuery(msg.text || "", query));
    article.appendChild(body);
    return article;
  }

  async function run() {
    if (!query) return;
    showError("");
    try {
      const res = await fetch(`/api/history/search?q=${encodeURIComponent(query)}`);
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        throw new Error(body?.detail?.error || `HTTP ${res.status}`);
      }
      const data = await res.json();
      const total = data.total || 0;
      const hits = data.messages || [];
      if (total === 0) {
        metaEl.textContent = `No matches for “${query}”.`;
        return;
      }
      const shown = hits.length;
      metaEl.textContent =
        shown < total
          ? `${total} matches for “${query}” — showing the ${shown} newest`
          : `${total} match${total === 1 ? "" : "es"} for “${query}”`;
      hits.forEach((msg) => resultsEl.appendChild(renderHit(msg)));
    } catch (err) {
      showError(err.message || String(err));
    }
  }

  run();
})();
