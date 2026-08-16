(() => {
  const HISTORY_KEY = "whatsapp-style-playground-history";
  const TTL_MS = 30 * 60 * 1000;

  const styleEl = document.getElementById("style");
  const moodEl = document.getElementById("mood");
  const extraEl = document.getElementById("extra-context");
  const chatEl = document.getElementById("chat-text");
  const generateBtn = document.getElementById("generate");
  const formError = document.getElementById("form-error");
  const replyEl = document.getElementById("reply");
  const copyBtn = document.getElementById("copy");
  const copyStatus = document.getElementById("copy-status");
  const historyEl = document.getElementById("history");

  function showError(message) {
    formError.hidden = !message;
    formError.textContent = message || "";
  }

  function pruneHistory(entries) {
    const cutoff = Date.now() - TTL_MS;
    return entries.filter((e) => typeof e.ts === "number" && e.ts >= cutoff);
  }

  function loadHistory() {
    try {
      const raw = localStorage.getItem(HISTORY_KEY);
      const parsed = raw ? JSON.parse(raw) : [];
      const list = Array.isArray(parsed) ? pruneHistory(parsed) : [];
      localStorage.setItem(HISTORY_KEY, JSON.stringify(list));
      return list;
    } catch {
      return [];
    }
  }

  function saveHistory(entries) {
    localStorage.setItem(HISTORY_KEY, JSON.stringify(pruneHistory(entries)));
  }

  function renderHistory() {
    const entries = loadHistory().slice().reverse();
    historyEl.innerHTML = "";
    if (!entries.length) {
      const empty = document.createElement("li");
      empty.className = "hint";
      empty.textContent = "No recent turns yet.";
      historyEl.appendChild(empty);
      return;
    }
    for (const entry of entries) {
      const li = document.createElement("li");
      const meta = document.createElement("div");
      meta.className = "meta";
      const when = new Date(entry.ts).toLocaleTimeString();
      meta.textContent = `${when} · ${entry.style_id} · ${entry.mood}`;
      const snippet = document.createElement("div");
      snippet.className = "snippet";
      const replyPreview = (entry.reply || "").slice(0, 240);
      snippet.textContent = replyPreview + ((entry.reply || "").length > 240 ? "…" : "");
      li.appendChild(meta);
      li.appendChild(snippet);
      historyEl.appendChild(li);
    }
  }

  function fillSelect(select, options, valueKey, labelKey) {
    select.innerHTML = "";
    for (const opt of options) {
      const el = document.createElement("option");
      if (typeof opt === "string") {
        el.value = opt;
        el.textContent = opt;
      } else {
        el.value = opt[valueKey];
        el.textContent = opt[labelKey];
      }
      select.appendChild(el);
    }
  }

  async function loadMeta() {
    const res = await fetch("/api/meta");
    if (!res.ok) {
      throw new Error("Failed to load /api/meta");
    }
    const data = await res.json();
    fillSelect(styleEl, data.styles || [], "id", "label");
    fillSelect(moodEl, data.moods || [], null, null);
  }

  async function generate() {
    showError("");
    copyStatus.hidden = true;
    const chatText = chatEl.value.trim();
    if (!chatText) {
      showError("Paste a chat snippet first.");
      return;
    }

    const payload = {
      chat_text: chatText,
      style_id: styleEl.value,
      mood: moodEl.value,
      extra_context: extraEl.value,
    };

    generateBtn.disabled = true;
    replyEl.textContent = "Generating…";
    copyBtn.disabled = true;

    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        const err =
          (data.detail && data.detail.error) ||
          (typeof data.detail === "string" ? data.detail : null) ||
          data.error ||
          `Request failed (${res.status})`;
        replyEl.textContent = "";
        showError(String(err));
        return;
      }
      replyEl.textContent = data.reply || "";
      copyBtn.disabled = !data.reply;

      const entries = loadHistory();
      entries.push({
        ts: Date.now(),
        style_id: payload.style_id,
        mood: payload.mood,
        chat_text: payload.chat_text,
        extra_context: payload.extra_context,
        reply: data.reply || "",
      });
      saveHistory(entries);
      renderHistory();
    } catch (err) {
      replyEl.textContent = "";
      showError(err.message || String(err));
    } finally {
      generateBtn.disabled = false;
    }
  }

  async function copyReply() {
    const text = replyEl.textContent || "";
    if (!text) return;
    copyStatus.hidden = false;
    try {
      await navigator.clipboard.writeText(text);
      copyStatus.textContent = "Copied.";
    } catch {
      const range = document.createRange();
      range.selectNodeContents(replyEl);
      const sel = window.getSelection();
      sel.removeAllRanges();
      sel.addRange(range);
      copyStatus.textContent = "Select the reply and copy manually (Ctrl+C).";
    }
  }

  generateBtn.addEventListener("click", generate);
  copyBtn.addEventListener("click", copyReply);

  function restorePlaygroundDraft() {
    const RESTORE_KEY = "whatsapp-playground-restore";
    const DRAFT_KEY = "whatsapp-playground-draft";
    try {
      if (sessionStorage.getItem(RESTORE_KEY) !== "1") return;
      sessionStorage.removeItem(RESTORE_KEY);
      const raw = sessionStorage.getItem(DRAFT_KEY);
      if (!raw) return;
      const draft = JSON.parse(raw);
      if (draft.style_id) styleEl.value = draft.style_id;
      if (draft.mood) moodEl.value = draft.mood;
      if (typeof draft.extra_context === "string") extraEl.value = draft.extra_context;
      if (typeof draft.chat_text === "string") chatEl.value = draft.chat_text;
      if (typeof draft.reply === "string" && draft.reply) {
        replyEl.textContent = draft.reply;
        copyBtn.disabled = !draft.reply;
      }
    } catch {
      /* ignore malformed drafts */
    }
  }

  loadMeta()
    .then(() => {
      restorePlaygroundDraft();
      renderHistory();
    })
    .catch((err) => showError(err.message || String(err)));
})();
