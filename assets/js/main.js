/* ==========================================================================
   GENESIS — Core Site Interactions (Zero External Dependencies)
   Header state, Hero slider, Reveals, Mobile Drawer, Sticky Bar, Cookie Bar,
   Tabs, Voice Filter, Accordions, Brand Kit copy & Checklist
   ========================================================================== */
(function () {
  "use strict";

  const root = document.documentElement;
  root.classList.add("js-ready");

  const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ------------------------------------------------------------------------
     1. Scroll Header State (Transparent over Hero -> Frosted #F7F5F0/95)
     ------------------------------------------------------------------------ */
  const header = document.querySelector("[data-site-header]");
  function updateHeaderScroll() {
    if (!header) return;
    header.classList.toggle("is-scrolled", window.scrollY > 48);
  }
  updateHeaderScroll();
  window.addEventListener("scroll", updateHeaderScroll, { passive: true });

  /* ------------------------------------------------------------------------
     2. Hero Slider (Smooth Crossfade + Progress Bar + Keyboard Controls)
     ------------------------------------------------------------------------ */
  const heroSlider = document.querySelector("[data-hero-slider]");
  if (heroSlider) {
    const slides = Array.from(heroSlider.querySelectorAll("[data-hero-slide]"));
    const counterEl = heroSlider.querySelector("[data-hero-counter]");
    const captionEl = heroSlider.querySelector("[data-hero-caption]");
    const progressBar = heroSlider.querySelector("[data-hero-progress]");
    const prevBtn = heroSlider.querySelector("[data-hero-prev]");
    const nextBtn = heroSlider.querySelector("[data-hero-next]");

    let activeIndex = 0;
    let timerId = null;
    const INTERVAL = 6500;

    function pad2(n) {
      return String(n).padStart(2, "0");
    }

    function restartProgress() {
      if (!progressBar) return;
      progressBar.style.transition = "none";
      progressBar.style.transform = "scaleX(0)";
      if (prefersReducedMotion || slides.length <= 1) {
        progressBar.style.transform = "scaleX(1)";
        return;
      }
      // Force reflow for clean animation restart
      void progressBar.offsetWidth;
      progressBar.style.transition = `transform ${INTERVAL}ms linear`;
      progressBar.style.transform = "scaleX(1)";
    }

    function showSlide(nextIdx) {
      if (!slides.length) return;
      activeIndex = (nextIdx + slides.length) % slides.length;
      slides.forEach((slide, i) => {
        const isCurrent = i === activeIndex;
        slide.classList.toggle("is-active", isCurrent);
        slide.setAttribute("aria-hidden", isCurrent ? "false" : "true");
      });
      if (counterEl) {
        counterEl.textContent = `${pad2(activeIndex + 1)} / ${pad2(slides.length)}`;
      }
      if (captionEl) {
        captionEl.textContent = slides[activeIndex].getAttribute("data-caption") || "";
      }
      restartProgress();
    }

    function startAuto() {
      stopAuto();
      if (prefersReducedMotion || slides.length <= 1) return;
      timerId = window.setInterval(() => showSlide(activeIndex + 1), INTERVAL);
    }

    function stopAuto() {
      if (timerId !== null) {
        window.clearInterval(timerId);
        timerId = null;
      }
    }

    if (prevBtn) {
      prevBtn.addEventListener("click", () => {
        showSlide(activeIndex - 1);
        startAuto();
      });
    }
    if (nextBtn) {
      nextBtn.addEventListener("click", () => {
        showSlide(activeIndex + 1);
        startAuto();
      });
    }

    heroSlider.addEventListener("keydown", (e) => {
      if (e.key === "ArrowLeft") {
        showSlide(activeIndex - 1);
        startAuto();
      } else if (e.key === "ArrowRight") {
        showSlide(activeIndex + 1);
        startAuto();
      }
    });

    document.addEventListener("visibilitychange", () => {
      if (document.hidden) stopAuto();
      else startAuto();
    });

    showSlide(0);
    startAuto();
  }

  /* ------------------------------------------------------------------------
     3. Reveal Animations (Respects prefers-reduced-motion)
     ------------------------------------------------------------------------ */
  const revealEls = Array.from(document.querySelectorAll("[data-reveal]"));
  if (revealEls.length) {
    if (prefersReducedMotion || !("IntersectionObserver" in window)) {
      revealEls.forEach((el) => el.classList.add("is-visible"));
    } else {
      const revealObserver = new IntersectionObserver(
        (entries, obs) => {
          entries.forEach((entry) => {
            if (entry.isIntersecting) {
              entry.target.classList.add("is-visible");
              obs.unobserve(entry.target);
            }
          });
        },
        { rootMargin: "0px 0px -8% 0px", threshold: 0.04 }
      );
      revealEls.forEach((el) => revealObserver.observe(el));
    }
  }

  /* ------------------------------------------------------------------------
     4. Mobile Drawer (Accessible Focus Trap & Zero Double Scrollbar)
     ------------------------------------------------------------------------ */
  const drawer = document.getElementById("mobile-drawer");
  const drawerOpenBtn = document.querySelector("[data-drawer-open]");
  const drawerCloseBtn = document.querySelector("[data-drawer-close]");
  let lastFocusedBeforeDrawer = null;

  function getFocusable(container) {
    return Array.from(
      container.querySelectorAll(
        'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'
      )
    );
  }

  function openDrawer() {
    if (!drawer || !drawerOpenBtn) return;
    lastFocusedBeforeDrawer = document.activeElement;
    drawer.hidden = false;
    window.requestAnimationFrame(() => {
      drawer.classList.add("is-open");
    });
    drawerOpenBtn.setAttribute("aria-expanded", "true");
    document.body.classList.add("is-locked");
    if (drawerCloseBtn) drawerCloseBtn.focus();
  }

  function closeDrawer() {
    if (!drawer || !drawerOpenBtn) return;
    drawer.classList.remove("is-open");
    drawerOpenBtn.setAttribute("aria-expanded", "false");
    document.body.classList.remove("is-locked");
    window.setTimeout(() => {
      if (!drawer.classList.contains("is-open")) {
        drawer.hidden = true;
      }
    }, 360);
    if (lastFocusedBeforeDrawer && typeof lastFocusedBeforeDrawer.focus === "function") {
      lastFocusedBeforeDrawer.focus();
    }
  }

  if (drawer && drawerOpenBtn) {
    drawerOpenBtn.addEventListener("click", () => {
      const expanded = drawerOpenBtn.getAttribute("aria-expanded") === "true";
      if (expanded) closeDrawer();
      else openDrawer();
    });
    if (drawerCloseBtn) {
      drawerCloseBtn.addEventListener("click", closeDrawer);
    }
    drawer.addEventListener("click", (e) => {
      if (e.target.closest("a")) closeDrawer();
    });
    document.addEventListener("keydown", (e) => {
      if (!drawer.classList.contains("is-open")) return;
      if (e.key === "Escape") {
        e.preventDefault();
        closeDrawer();
      } else if (e.key === "Tab") {
        const focusables = getFocusable(drawer);
        if (!focusables.length) return;
        const first = focusables[0];
        const last = focusables[focusables.length - 1];
        if (e.shiftKey && document.activeElement === first) {
          e.preventDefault();
          last.focus();
        } else if (!e.shiftKey && document.activeElement === last) {
          e.preventDefault();
          first.focus();
        }
      }
    });
  }

  /* ------------------------------------------------------------------------
     5. Layer 3: Post-Hero Collapsible 3-Action Sticky Bar
     ------------------------------------------------------------------------ */
  const stickyBar = document.querySelector("[data-sticky-cta]");
  const stickyToggle = document.querySelector("[data-sticky-toggle]");
  const heroSentinel = document.querySelector("[data-hero-sentinel]");

  if (stickyBar) {
    const STORAGE_KEY = "genesis_sticky_collapsed";
    function setStickyCollapsed(collapsed) {
      stickyBar.classList.toggle("is-collapsed", collapsed);
      if (stickyToggle) {
        stickyToggle.setAttribute("aria-expanded", collapsed ? "false" : "true");
        stickyToggle.setAttribute(
          "aria-label",
          collapsed ? "相談メニューを展開する" : "相談メニューを折りたたむ"
        );
        const icon = stickyToggle.querySelector(".sticky-cta__toggle-icon");
        if (icon) icon.textContent = collapsed ? "+" : "−";
      }
      try {
        sessionStorage.setItem(STORAGE_KEY, collapsed ? "1" : "0");
      } catch (_) {}
    }

    const isDesktop = () => window.matchMedia("(min-width: 721px)").matches;
    try {
      const savedPref = sessionStorage.getItem(STORAGE_KEY);
      if (savedPref === "1") {
        setStickyCollapsed(true);
      } else if (savedPref === "0") {
        setStickyCollapsed(false);
      } else if (isDesktop()) {
        // Desktop header already shows persistent CTAs; start collapsed as a discreet corner pill
        setStickyCollapsed(true);
      }
    } catch (_) {
      if (isDesktop()) setStickyCollapsed(true);
    }

    if (stickyToggle) {
      stickyToggle.addEventListener("click", () => {
        setStickyCollapsed(!stickyBar.classList.contains("is-collapsed"));
      });
    }

    if (heroSentinel && "IntersectionObserver" in window) {
      const heroObs = new IntersectionObserver(
        (entries) => {
          const entry = entries[0];
          // Show sticky bar ONLY once the user has scrolled past the hero
          const pastHero = !entry.isIntersecting && entry.boundingClientRect.bottom <= 0;
          stickyBar.classList.toggle("is-visible", pastHero);
        },
        { threshold: 0 }
      );
      heroObs.observe(heroSentinel);
    } else {
      const threshold = document.body.classList.contains("has-hero") ? 560 : 240;
      const onScrollSticky = () => {
        stickyBar.classList.toggle("is-visible", window.scrollY > threshold);
      };
      onScrollSticky();
      window.addEventListener("scroll", onScrollSticky, { passive: true });
    }
  }

  /* ------------------------------------------------------------------------
     6. Slim 1-Row Accessible Cookie Bar (<= 48px, localStorage persisted)
     ------------------------------------------------------------------------ */
  const cookieBar = document.querySelector("[data-cookie-bar]");
  if (cookieBar) {
    const COOKIE_KEY = "genesis_cookie_consent_v1";
    let saved = null;
    try {
      saved = localStorage.getItem(COOKIE_KEY);
    } catch (_) {}

    function syncCookieOffset() {
      if (cookieBar.hidden) {
        document.body.classList.remove("has-cookie-bar");
        root.style.setProperty("--cookie-offset", "0px");
      } else {
        document.body.classList.add("has-cookie-bar");
        const h = Math.min(48, Math.ceil(cookieBar.getBoundingClientRect().height || 44));
        root.style.setProperty("--cookie-offset", `${h}px`);
      }
    }

    function closeCookie(choice) {
      try {
        localStorage.setItem(COOKIE_KEY, choice);
      } catch (_) {}
      cookieBar.hidden = true;
      syncCookieOffset();
    }

    if (!saved) {
      cookieBar.hidden = false;
      syncCookieOffset();
      window.addEventListener("resize", syncCookieOffset, { passive: true });
    } else {
      document.body.classList.remove("has-cookie-bar");
      root.style.setProperty("--cookie-offset", "0px");
    }

    const acceptBtn = cookieBar.querySelector("[data-cookie-accept]");
    const dismissBtn = cookieBar.querySelector("[data-cookie-dismiss]");
    if (acceptBtn) acceptBtn.addEventListener("click", () => closeCookie("accepted"));
    if (dismissBtn) dismissBtn.addEventListener("click", () => closeCookie("dismissed"));
  }

  /* ------------------------------------------------------------------------
     7. Accessible Tabs (with Hash Sync for /contact/#catalog|#inquiry|#line)
     ------------------------------------------------------------------------ */
  document.querySelectorAll("[data-tabs]").forEach((tabRoot) => {
    const buttons = Array.from(tabRoot.querySelectorAll("[data-tab]"));
    const panels = Array.from(tabRoot.querySelectorAll("[data-tab-panel]"));
    if (!buttons.length || !panels.length) return;

    function activateTab(tabId, updateHash) {
      const valid = buttons.some((b) => b.getAttribute("data-tab") === tabId);
      const targetId = valid ? tabId : buttons[0].getAttribute("data-tab");

      buttons.forEach((btn) => {
        const isCurrent = btn.getAttribute("data-tab") === targetId;
        btn.classList.toggle("is-active", isCurrent);
        btn.setAttribute("aria-selected", isCurrent ? "true" : "false");
        btn.setAttribute("tabindex", isCurrent ? "0" : "-1");
      });

      panels.forEach((panel) => {
        const isCurrent = panel.getAttribute("data-tab-panel") === targetId;
        panel.hidden = !isCurrent;
      });

      if (updateHash && targetId) {
        try {
          history.replaceState(null, "", `#${targetId}`);
        } catch (_) {}
      }
    }

    buttons.forEach((btn, idx) => {
      btn.addEventListener("click", () => {
        activateTab(btn.getAttribute("data-tab"), true);
      });
      btn.addEventListener("keydown", (e) => {
        if (e.key === "ArrowRight" || e.key === "ArrowLeft") {
          e.preventDefault();
          const dir = e.key === "ArrowRight" ? 1 : -1;
          const nextBtn = buttons[(idx + dir + buttons.length) % buttons.length];
          nextBtn.focus();
          activateTab(nextBtn.getAttribute("data-tab"), true);
        }
      });
    });

    function syncFromHash() {
      const hash = window.location.hash.replace(/^#/, "");
      if (hash && buttons.some((b) => b.getAttribute("data-tab") === hash)) {
        activateTab(hash, false);
      }
    }

    const initialHash = window.location.hash.replace(/^#/, "");
    if (initialHash && buttons.some((b) => b.getAttribute("data-tab") === initialHash)) {
      activateTab(initialHash, false);
    } else {
      activateTab(buttons[0].getAttribute("data-tab"), false);
    }
    window.addEventListener("hashchange", syncFromHash);
  });

  /* ------------------------------------------------------------------------
     8. Voices Theme Filter Tabs ([data-voice-filter])
     ------------------------------------------------------------------------ */
  const voiceFilterRoot = document.querySelector("[data-voice-filter]");
  if (voiceFilterRoot) {
    const btns = Array.from(voiceFilterRoot.querySelectorAll("[data-filter-value]"));
    const cards = Array.from(document.querySelectorAll("[data-voice-card]"));
    const countEl = document.querySelector("[data-voice-count]");

    function applyVoiceFilter(val) {
      let visibleCount = 0;
      cards.forEach((card) => {
        const themes = (card.getAttribute("data-themes") || "").split(/[|,、]/).map((s) => s.trim());
        const show = val === "all" || themes.includes(val);
        card.hidden = !show;
        if (show) visibleCount += 1;
      });
      btns.forEach((b) => {
        const active = b.getAttribute("data-filter-value") === val;
        b.classList.toggle("is-active", active);
        b.setAttribute("aria-selected", active ? "true" : "false");
      });
      if (countEl) {
        countEl.textContent = `${visibleCount} / ${cards.length} 件を表示中`;
      }
    }

    btns.forEach((btn) => {
      btn.addEventListener("click", () => applyVoiceFilter(btn.getAttribute("data-filter-value") || "all"));
    });
    applyVoiceFilter("all");
  }

  /* ------------------------------------------------------------------------
     9. Accessible Accordions ([data-accordion])
     ------------------------------------------------------------------------ */
  document.querySelectorAll("[data-accordion]").forEach((acc) => {
    const triggers = Array.from(acc.querySelectorAll(".accordion-trigger"));
    triggers.forEach((trigger) => {
      trigger.addEventListener("click", () => {
        const panelId = trigger.getAttribute("aria-controls");
        const panel = panelId ? document.getElementById(panelId) : trigger.nextElementSibling;
        if (!panel) return;
        const nextState = trigger.getAttribute("aria-expanded") !== "true";
        trigger.setAttribute("aria-expanded", nextState ? "true" : "false");
        panel.hidden = !nextState;
      });
    });
  });

  /* ------------------------------------------------------------------------
     10. Brand Kit Utilities (Click-to-Copy Swatch & 15-Point Checklist)
     ------------------------------------------------------------------------ */
  let toastEl = null;
  let toastTimer = null;
  function showToast(message) {
    if (!toastEl) {
      toastEl = document.createElement("div");
      toastEl.className = "toast";
      toastEl.setAttribute("role", "status");
      toastEl.setAttribute("aria-live", "polite");
      document.body.appendChild(toastEl);
    }
    toastEl.textContent = message;
    toastEl.classList.add("is-visible");
    window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(() => {
      toastEl.classList.remove("is-visible");
    }, 2200);
  }

  function copyTextSync(value) {
    const ta = document.createElement("textarea");
    ta.value = value;
    ta.setAttribute("readonly", "");
    ta.style.position = "fixed";
    ta.style.top = "-9999px";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    let ok = false;
    try {
      ok = document.execCommand("copy");
    } catch (_) {}
    document.body.removeChild(ta);
    return ok;
  }

  document.querySelectorAll("[data-copy-text]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const value = btn.getAttribute("data-copy-text") || "";
      if (!value) return;
      if (window.isSecureContext && navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(value).catch(() => copyTextSync(value));
      } else {
        copyTextSync(value);
      }
      showToast(`${value} をコピーしました`);
    });
  });

  const checklistRoot = document.querySelector("[data-checklist]");
  if (checklistRoot) {
    const checkboxes = Array.from(checklistRoot.querySelectorAll('input[type="checkbox"]'));
    const statusEl = document.querySelector("[data-checklist-status]");
    const resetBtn = document.querySelector("[data-checklist-reset]");

    function updateChecklist() {
      let checked = 0;
      checkboxes.forEach((cb) => {
        const row = cb.closest(".checklist__item");
        if (row) row.classList.toggle("is-checked", cb.checked);
        if (cb.checked) checked += 1;
      });
      if (statusEl) {
        statusEl.textContent = `${checked} / ${checkboxes.length} 項目を確認済み`;
      }
    }

    checkboxes.forEach((cb) => cb.addEventListener("change", updateChecklist));
    if (resetBtn) {
      resetBtn.addEventListener("click", () => {
        checkboxes.forEach((cb) => {
          cb.checked = false;
        });
        updateChecklist();
      });
    }
    updateChecklist();
  }

  /* ------------------------------------------------------------------------
     11. Concept Book Active Chapter Spy & Print Trigger
     ------------------------------------------------------------------------ */
  document.querySelectorAll("[data-print-book]").forEach((btn) => {
    btn.addEventListener("click", () => window.print());
  });

  const bookNav = document.querySelector("[data-book-nav]");
  if (bookNav && "IntersectionObserver" in window) {
    const links = Array.from(bookNav.querySelectorAll('a[href^="#"]'));
    const targets = links
      .map((a) => document.querySelector(a.getAttribute("href")))
      .filter(Boolean);
    if (targets.length) {
      const spy = new IntersectionObserver(
        (entries) => {
          entries.forEach((entry) => {
            if (entry.isIntersecting) {
              const id = `#${entry.target.id}`;
              links.forEach((a) => a.classList.toggle("is-active", a.getAttribute("href") === id));
            }
          });
        },
        { rootMargin: "-25% 0px -60% 0px", threshold: 0 }
      );
      targets.forEach((el) => spy.observe(el));
    }
  }
})();
