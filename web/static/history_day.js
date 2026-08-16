(() => {
  const feedEl = document.getElementById("day-feed");
  const errorEl = document.getElementById("day-error");
  const titleEl = document.getElementById("day-title");
  const prevSentinel = document.getElementById("load-prev");
  const nextSentinel = document.getElementById("load-next");

  const loaded = new Set();
  let oldestDate = null;
  let newestDate = null;
  /** Next/prev *active* day cursors from the API (skip calendar gaps). */
  let prevCursor = null;
  let nextCursor = null;
  let loadingPrev = false;
  let loadingNext = false;
  let filling = false;
  const ROOT_MARGIN_PX = 200;
  const params = new URLSearchParams(window.location.search);
  const highlightNeedle = (
    window.__HIGHLIGHT_QUERY__ ||
    params.get("q") ||
    ""
  ).trim();
  const targetTs = (params.get("t") || "").trim();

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

  function formatDayShort(iso) {
    const d = new Date(iso + "T12:00:00");
    return d.toLocaleDateString(undefined, {
      day: "numeric",
      month: "short",
      year: "numeric",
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

  function dayMs(iso) {
    return new Date(iso + "T12:00:00").getTime();
  }

  function addDays(iso, n) {
    const d = new Date(iso + "T12:00:00");
    d.setDate(d.getDate() + n);
    const y = d.getFullYear();
    const m = String(d.getMonth() + 1).padStart(2, "0");
    const day = String(d.getDate()).padStart(2, "0");
    return `${y}-${m}-${day}`;
  }

  /** Calendar days between two active dates (0 if adjacent). */
  function gapDays(fromIso, toIso) {
    const delta = Math.round((dayMs(toIso) - dayMs(fromIso)) / 86400000);
    return Math.max(0, delta - 1);
  }

  function nearViewport(el) {
    const rect = el.getBoundingClientRect();
    const vh = window.innerHeight || document.documentElement.clientHeight || 0;
    return rect.bottom >= -ROOT_MARGIN_PX && rect.top <= vh + ROOT_MARGIN_PX;
  }

  function nextFrame() {
    return new Promise((resolve) => requestAnimationFrame(() => resolve()));
  }

  function renderGapMarker(fromDate, toDate) {
    const gap = gapDays(fromDate, toDate);
    if (gap <= 0) return null;
    const el = document.createElement("p");
    el.className = "day-gap hint";
    el.textContent =
      gap === 1
        ? `No messages on ${formatDayShort(addDays(fromDate, 1))} — continuing to ${formatDayShort(toDate)}`
        : `No messages for ${gap} days — continuing to ${formatDayShort(toDate)}`;
    return el;
  }

  /** HH:MM from an ISO timestamp (ignore seconds). */
  function minuteKey(timestamp) {
    return (timestamp || "").slice(0, 16);
  }

  /**
   * Merge consecutive messages from the same sender that share the same
   * hour:minute into one card.
   */
  function groupConsecutiveMessages(messages) {
    const groups = [];
    for (const msg of messages || []) {
      const minute = minuteKey(msg.timestamp);
      const last = groups[groups.length - 1];
      if (last && last.speaker === msg.speaker && last.minute === minute) {
        last.texts.push(msg.text);
        continue;
      }
      groups.push({
        speaker: msg.speaker,
        minute,
        time: minute.slice(11, 16),
        is_me: Boolean(msg.is_me),
        subgroup_id: msg.subgroup_id,
        subgroup_label: msg.subgroup_label,
        chat_label: msg.chat_label,
        chat_id: msg.chat_id,
        texts: [msg.text],
      });
    }
    return groups;
  }

  function renderDaySection(data) {
    const section = document.createElement("section");
    section.className = "day-section";
    section.dataset.date = data.date;

    const heading = document.createElement("h2");
    heading.className = "day-section-title";
    heading.innerHTML = `${formatDayTitle(data.date)} <span class="hint">· ${data.count} of yours · ${
      data.context_n === 0 ? "all chats" : `±${data.context_n}`
    }</span>`;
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

      groupConsecutiveMessages(block.messages).forEach((group) => {
        const bubble = document.createElement("article");
        bubble.className = "msg-bubble" + (group.is_me ? " me" : "");
        bubble.dataset.minute = group.minute;

        const subgroupKey = group.subgroup_id || group.chat_label || group.chat_id || "";
        const showTag = Boolean(subgroupKey) && subgroupKey !== prevSubgroup;
        prevSubgroup = subgroupKey;

        const meta = document.createElement("div");
        meta.className = "msg-meta";

        const speakerSpan = document.createElement("span");
        speakerSpan.textContent = group.speaker;
        meta.appendChild(speakerSpan);

        if (showTag) {
          meta.appendChild(document.createTextNode(" · "));
          const tag = document.createElement("span");
          tag.className = "subgroup-tag";
          if (group.subgroup_id) {
            tag.dataset.subgroup = group.subgroup_id;
          }
          tag.textContent = group.subgroup_label || group.chat_label || group.chat_id;
          meta.appendChild(tag);
        }

        meta.appendChild(document.createTextNode(` · ${group.time}`));
        bubble.appendChild(meta);

        group.texts.forEach((text) => {
          const body = document.createElement("pre");
          body.className = "msg-text";
          body.appendChild(highlightQuery(text, highlightNeedle));
          bubble.appendChild(body);
        });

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

  function dayUrl(day) {
    const next = new URLSearchParams();
    if (highlightNeedle) next.set("q", highlightNeedle);
    if (targetTs && targetTs.slice(0, 10) === day) next.set("t", targetTs);
    const qs = next.toString();
    return `/history/${day}${qs ? `?${qs}` : ""}`;
  }

  function scrollToTarget() {
    if (!targetTs && !highlightNeedle) return;
    const minute = targetTs.slice(0, 16);
    const bubbles = [...feedEl.querySelectorAll(".msg-bubble")];
    let hit = null;
    if (minute) {
      hit =
        bubbles.find((el) => el.dataset.minute === minute && el.querySelector("mark")) ||
        bubbles.find((el) => el.dataset.minute === minute);
    }
    if (!hit) {
      hit = feedEl.querySelector(".msg-bubble mark")?.closest(".msg-bubble");
    }
    if (!hit) return;
    hit.classList.add("msg-bubble--target");
    hit.scrollIntoView({ block: "center" });
  }

  function updateSentinels() {
    prevSentinel.textContent = prevCursor
      ? `Loading ${formatDayShort(prevCursor)}…`
      : "Beginning of history";
    nextSentinel.textContent = nextCursor
      ? `Loading ${formatDayShort(nextCursor)}…`
      : "End of history";
    prevSentinel.classList.toggle("done", !prevCursor);
    nextSentinel.classList.toggle("done", !nextCursor);
  }

  /**
   * Keep loading adjacent *active* days while sentinels stay on-screen.
   * Uses API prev_date/next_date so calendar gaps (e.g. Nov 28 → Nov 30) are skipped.
   */
  async function fillWhileSentinelsVisible() {
    if (filling) return;
    filling = true;
    try {
      let guard = 0;
      while (guard++ < 40) {
        await nextFrame();
        const wantPrev = Boolean(prevCursor) && !loadingPrev && nearViewport(prevSentinel);
        const wantNext = Boolean(nextCursor) && !loadingNext && nearViewport(nextSentinel);
        if (!wantPrev && !wantNext) return;
        await Promise.all([
          wantPrev ? loadPrev() : Promise.resolve(),
          wantNext ? loadNext() : Promise.resolve(),
        ]);
      }
    } finally {
      filling = false;
    }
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
      prevCursor = data.prev_date || null;
      nextCursor = data.next_date || null;
      titleEl.textContent = formatDayTitle(data.date);
      feedEl.appendChild(renderDaySection(data));
      updateSentinels();
      history.replaceState({ day: data.date }, "", dayUrl(data.date));
      observer.observe(prevSentinel);
      observer.observe(nextSentinel);
      // Layout may not be ready in the same turn; settle then fill across gaps.
      await nextFrame();
      await nextFrame();
      await fillWhileSentinelsVisible();
      scrollToTarget();
    } catch (err) {
      showError(err.message || String(err));
    }
  }

  async function loadPrev() {
    if (loadingPrev || !prevCursor || !oldestDate) return;
    const target = prevCursor;
    if (loaded.has(target)) {
      prevCursor = null;
      updateSentinels();
      return;
    }
    loadingPrev = true;
    try {
      const data = await fetchDay(target);
      if (!data) {
        // Active-day cursor pointed at a missing day — stop this direction.
        prevCursor = null;
        updateSentinels();
        return;
      }
      const gap = renderGapMarker(data.date, oldestDate);
      const section = renderDaySection(data);
      const first = feedEl.firstChild;
      if (gap) feedEl.insertBefore(gap, first);
      feedEl.insertBefore(section, gap || first);
      const delta =
        section.getBoundingClientRect().height +
        (gap ? gap.getBoundingClientRect().height : 0);
      window.scrollBy(0, delta);
      loaded.add(data.date);
      oldestDate = data.date;
      prevCursor = data.prev_date || null;
      updateSentinels();
    } catch (err) {
      showError(err.message || String(err));
    } finally {
      loadingPrev = false;
    }
  }

  async function loadNext() {
    if (loadingNext || !nextCursor || !newestDate) return;
    const target = nextCursor;
    if (loaded.has(target)) {
      nextCursor = null;
      updateSentinels();
      return;
    }
    loadingNext = true;
    try {
      const data = await fetchDay(target);
      if (!data) {
        nextCursor = null;
        updateSentinels();
        return;
      }
      const gap = renderGapMarker(newestDate, data.date);
      if (gap) feedEl.appendChild(gap);
      feedEl.appendChild(renderDaySection(data));
      loaded.add(data.date);
      newestDate = data.date;
      nextCursor = data.next_date || null;
      updateSentinels();
      history.replaceState({ day: data.date }, "", dayUrl(data.date));
    } catch (err) {
      showError(err.message || String(err));
    } finally {
      loadingNext = false;
    }
  }

  const observer = new IntersectionObserver(
    (entries) => {
      if (entries.some((entry) => entry.isIntersecting)) {
        fillWhileSentinelsVisible();
      }
    },
    { rootMargin: `${ROOT_MARGIN_PX}px` }
  );

  const initial = window.__HISTORY_DAY__;
  if (initial) loadInitial(initial);
})();
