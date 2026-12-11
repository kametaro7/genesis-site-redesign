/* ==========================================================================
   GENESIS — 3-Axis AND Works Filter (予算帯 × 敷地・特徴 × 工法)
   Live match counter, reset button, and URL query param synchronization
   ========================================================================== */
(function () {
  "use strict";

  const root = document.querySelector("[data-works-filter]");
  if (!root) return;

  const cards = Array.from(document.querySelectorAll("[data-work-card]"));
  const countEl = document.querySelector("[data-filter-count]");
  const countInlineEl = document.querySelector("[data-filter-count-inline]");
  const emptyEl = document.querySelector("[data-filter-empty]");
  const resetBtns = Array.from(document.querySelectorAll("[data-filter-reset]"));
  const mobileToggle = root.querySelector("[data-filter-mobile-toggle]");
  const mobileToggleIcon = root.querySelector(".filter-mobile-toggle__icon");

  function setMobileExpanded(expanded) {
    root.classList.toggle("is-expanded", expanded);
    if (mobileToggle) {
      mobileToggle.setAttribute("aria-expanded", expanded ? "true" : "false");
    }
    if (mobileToggleIcon) {
      mobileToggleIcon.textContent = expanded ? "−" : "+";
    }
  }

  if (mobileToggle) {
    mobileToggle.addEventListener("click", () => {
      setMobileExpanded(!root.classList.contains("is-expanded"));
    });
  }

  const state = {
    budget: "all",
    lot: "all",
    method: "all",
  };

  function readParams() {
    const params = new URLSearchParams(window.location.search);
    ["budget", "lot", "method"].forEach((axis) => {
      const val = params.get(axis);
      if (val && root.querySelector(`[data-axis="${axis}"][data-value="${CSS.escape(val)}"]`)) {
        state[axis] = val;
      }
    });
  }

  function writeParams() {
    try {
      const params = new URLSearchParams();
      ["budget", "lot", "method"].forEach((axis) => {
        if (state[axis] && state[axis] !== "all") {
          params.set(axis, state[axis]);
        }
      });
      const qs = params.toString();
      const nextUrl = qs ? `${window.location.pathname}?${qs}` : window.location.pathname;
      history.replaceState(null, "", nextUrl);
    } catch (_) {}
  }

  function updateButtons() {
    ["budget", "lot", "method"].forEach((axis) => {
      root.querySelectorAll(`[data-axis="${axis}"]`).forEach((btn) => {
        const isActive = (btn.getAttribute("data-value") || "all") === state[axis];
        btn.classList.toggle("is-active", isActive);
        btn.setAttribute("aria-pressed", isActive ? "true" : "false");
      });
    });
  }

  function applyFilter(syncUrl) {
    let visible = 0;

    cards.forEach((card) => {
      const cardBudget = (card.getAttribute("data-budget") || "").trim();
      const cardLots = (card.getAttribute("data-lots") || "")
        .split("|")
        .map((s) => s.trim())
        .filter(Boolean);
      const cardMethod = (card.getAttribute("data-method") || "").trim();

      const matchBudget = state.budget === "all" || cardBudget === state.budget;
      const matchLot =
        state.lot === "all" ||
        cardLots.some((tag) => tag === state.lot || tag.includes(state.lot));
      const matchMethod =
        state.method === "all" ||
        cardMethod === state.method ||
        cardMethod.includes(state.method);

      const show = matchBudget && matchLot && matchMethod;
      card.hidden = !show;
      if (show) {
        visible += 1;
        card.classList.add("is-visible");
      }
    });

    if (countEl) {
      countEl.textContent = `${visible} / ${cards.length} 邸を表示中`;
    }
    if (countInlineEl) {
      countInlineEl.textContent = `${visible} / ${cards.length} 邸`;
    }
    if (emptyEl) {
      emptyEl.hidden = visible > 0;
    }

    const isFiltered = state.budget !== "all" || state.lot !== "all" || state.method !== "all";
    resetBtns.forEach((btn) => {
      btn.disabled = !isFiltered;
    });

    updateButtons();
    if (syncUrl) writeParams();
  }

  root.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-axis]");
    if (!btn) return;
    const axis = btn.getAttribute("data-axis");
    const val = btn.getAttribute("data-value") || "all";
    if (!(axis in state)) return;

    // Clicking an active non-"all" chip toggles back to "all"
    state[axis] = state[axis] === val && val !== "all" ? "all" : val;
    applyFilter(true);
  });

  resetBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      state.budget = "all";
      state.lot = "all";
      state.method = "all";
      applyFilter(true);
    });
  });

  readParams();
  if (state.budget !== "all" || state.lot !== "all" || state.method !== "all") {
    setMobileExpanded(true);
  }
  applyFilter(false);
})();
