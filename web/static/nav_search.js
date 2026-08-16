(() => {
  const RETURN_KEY = "whatsapp-search-return";
  const DRAFT_KEY = "whatsapp-playground-draft";
  const RESTORE_KEY = "whatsapp-playground-restore";

  const form = document.querySelector("form.site-search");
  if (!form) return;
  const input = form.querySelector('input[name="q"]');
  const clearBtn = form.querySelector(".site-search-clear");
  if (!input || !clearBtn) return;

  function isSearchView() {
    if (location.pathname === "/search") return true;
    const onDay = /^\/history\/\d{4}-\d{2}-\d{2}$/.test(location.pathname);
    return onDay && new URLSearchParams(location.search).has("q");
  }

  function returnUrl() {
    const url = new URL(location.href);
    url.searchParams.delete("q");
    url.searchParams.delete("t");
    return url.pathname + url.search + url.hash;
  }

  function savePlaygroundDraft() {
    const styleEl = document.getElementById("style");
    const moodEl = document.getElementById("mood");
    const extraEl = document.getElementById("extra-context");
    const chatEl = document.getElementById("chat-text");
    const replyEl = document.getElementById("reply");
    const draft = {
      style_id: styleEl ? styleEl.value : "",
      mood: moodEl ? moodEl.value : "",
      extra_context: extraEl ? extraEl.value : "",
      chat_text: chatEl ? chatEl.value : "",
      reply: replyEl ? replyEl.textContent || "" : "",
    };
    sessionStorage.setItem(DRAFT_KEY, JSON.stringify(draft));
  }

  function clearAndReturn() {
    input.value = "";
    if (!isSearchView()) return;

    const saved = sessionStorage.getItem(RETURN_KEY);
    sessionStorage.removeItem(RETURN_KEY);
    let target = saved || "";
    if (!target) {
      if (location.pathname === "/search") target = "/history";
      else target = returnUrl();
    }
    if (target === "/" || target.startsWith("/?")) {
      sessionStorage.setItem(RESTORE_KEY, "1");
    }
    if (target === location.pathname + location.search + location.hash) return;
    location.assign(target);
  }

  form.addEventListener("submit", () => {
    if (isSearchView()) return;
    sessionStorage.setItem(RETURN_KEY, returnUrl());
    if (location.pathname === "/") savePlaygroundDraft();
  });

  clearBtn.addEventListener("click", clearAndReturn);
})();
