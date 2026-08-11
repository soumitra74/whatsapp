(() => {
  const feedEl = document.getElementById("day-feed");
  const errorEl = document.getElementById("day-error");
  const titleEl = document.getElementById("day-title");
  const prevSentinel = document.getElementById("load-prev");
  const nextSentinel = document.getElementById("load-next");

  const loaded = new Set();
  let oldestDate = null;
  let newestDate = null;
  let loadingPrev = false;
  let loadingNext = false;
  let hasPrev = true;
  let hasNext = true;

  function showError(message) {
    errorEl.hidden = !message;
    errorEl.textContent = message || "";
  }

  function formatDayTitle(iso) {
    const d = new Date(iso + "T12:00:00");
    return d.toLocaleDateString(undefined, {
      weekday: "long",
      year: "numeric",
      month: "long",
      day: "numeric",
    });
  }

  function formatHour(hourKey) {
    // hourKey: YYYY-MM-DDTHH:00
    const d = new Date(hourKey + ":00");
    return d.toLocaleString(undefined, {
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  }

  function renderDaySection(data) {
    const section = document.createElement("section");
    section.className = "day-section";
    section.dataset.date = data.date;

    const heading = document.createElement("h2");
    heading.className = "day-section-title";
    heading.innerHTML = `${formatDayTitle(data.date)} <span class="hint">· ${data.count} of yours · ±${data.context_n}</span>`;
    section.appendChild(heading);

    if (!data.hours || !data.hours.length) {
      const empty = document.createElement("p");
      empty.className = "hint";
      empty.textContent = "No messages.";
      section.appendChild(empty);
      return section;
    }

    let prevSubgroup = null;
    data.hours.forEach((block) => {
      const hourEl = document.createElement("div");
      hourEl.className = "hour-block";

      const hourLabel = document.createElement("div");
      hourLabel.className = "hour-label";
      hourLabel.textContent = formatHour(block.hour);
      hourEl.appendChild(hourLabel);

      block.messages.forEach((msg) => {
        const bubble = document.createElement("article");
        bubble.className = "msg-bubble" + (msg.is_me ? " me" : "");

        const subgroupKey = msg.subgroup_id || msg.chat_label || msg.chat_id || "";
        const showTag = Boolean(subgroupKey) && subgroupKey !== prevSubgroup;
        prevSubgroup = subgroupKey;

        const meta = document.createElement("div");
        meta.className = "msg-meta";
        const time = (msg.timestamp || "").slice(11, 16);

        const speakerSpan = document.createElement("span");
        speakerSpan.textContent = msg.speaker;
        meta.appendChild(speakerSpan);

        if (showTag) {
          meta.appendChild(document.createTextNode(" · "));
          const tag = document.createElement("span");
          tag.className = "subgroup-tag";
          if (msg.subgroup_id) {
            tag.dataset.subgroup = msg.subgroup_id;
          }
          tag.textContent = msg.subgroup_label || msg.chat_label || msg.chat_id;
          meta.appendChild(tag);
        }

        meta.appendChild(document.createTextNode(` · ${time}`));

        const body = document.createElement("pre");
        body.className = "msg-text";
        body.textContent = msg.text;
        bubble.appendChild(meta);
        bubble.appendChild(body);
        hourEl.appendChild(bubble);
      });

      section.appendChild(hourEl);
    });

    return section;
  }

  async function fetchDay(day) {
    const res = await fetch(`/api/history/day/${day}`);
    if (res.status === 404) return null;
    if (!res.ok) {
      const body = await res.json().catch(() => ({}));
      throw new Error(body?.detail?.error || `HTTP ${res.status}`);
    }
    return res.json();
  }

  async function loadInitial(day) {
    showError("");
    try {
      const data = await fetchDay(day);
      if (!data) {
        showError(`No messages of yours on ${day}.`);
        prevSentinel.hidden = true;
        nextSentinel.hidden = true;
        return;
      }
      loaded.add(data.date);
      oldestDate = data.date;
      newestDate = data.date;
      hasPrev = Boolean(data.prev_date);
      hasNext = Boolean(data.next_date);
      titleEl.textContent = formatDayTitle(data.date);
      feedEl.appendChild(renderDaySection(data));
      updateSentinels();
      // Update URL without reload when scrolling later
      history.replaceState({ day: data.date }, "", `/history/${data.date}`);
    } catch (err) {
      showError(err.message || String(err));
    }
  }

  function updateSentinels() {
    prevSentinel.textContent = hasPrev ? "Loading earlier…" : "Beginning of history";
    nextSentinel.textContent = hasNext ? "Loading later…" : "End of history";
    prevSentinel.classList.toggle("done", !hasPrev);
    nextSentinel.classList.toggle("done", !hasNext);
  }

  async function loadPrev() {
    if (loadingPrev || !hasPrev || !oldestDate) return;
    loadingPrev = true;
    try {
      const current = await fetchDay(oldestDate);
      const prev = current && current.prev_date;
      if (!prev || loaded.has(prev)) {
        hasPrev = false;
        updateSentinels();
        return;
      }
      const data = await fetchDay(prev);
      if (!data) {
        hasPrev = false;
        updateSentinels();
        return;
      }
      const prevScroll = feedEl.getBoundingClientRect().top;
      const first = feedEl.firstChild;
      const section = renderDaySection(data);
      feedEl.insertBefore(section, first);
      // Preserve scroll position after prepend
      const delta = section.getBoundingClientRect().height;
      window.scrollBy(0, delta);
      loaded.add(data.date);
      oldestDate = data.date;
      hasPrev = Boolean(data.prev_date);
      updateSentinels();
      void prevScroll;
    } catch (err) {
      showError(err.message || String(err));
    } finally {
      loadingPrev = false;
    }
  }

  async function loadNext() {
    if (loadingNext || !hasNext || !newestDate) return;
    loadingNext = true;
    try {
      const current = await fetchDay(newestDate);
      const next = current && current.next_date;
      if (!next || loaded.has(next)) {
        hasNext = false;
        updateSentinels();
        return;
      }
      const data = await fetchDay(next);
      if (!data) {
        hasNext = false;
        updateSentinels();
        return;
      }
      feedEl.appendChild(renderDaySection(data));
      loaded.add(data.date);
      newestDate = data.date;
      hasNext = Boolean(data.next_date);
      updateSentinels();
      history.replaceState({ day: data.date }, "", `/history/${data.date}`);
    } catch (err) {
      showError(err.message || String(err));
    } finally {
      loadingNext = false;
    }
  }

  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        if (entry.target === prevSentinel) loadPrev();
        if (entry.target === nextSentinel) loadNext();
      });
    },
    { rootMargin: "200px" }
  );

  observer.observe(prevSentinel);
  observer.observe(nextSentinel);

  const initial = window.__HISTORY_DAY__;
  if (initial) loadInitial(initial);
})();
