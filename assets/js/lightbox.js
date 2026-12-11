/* ==========================================================================
   GENESIS — Minimal Architectural Photo Lightbox
   Keyboard navigation (Esc / Left / Right), captions, swipe, focus restore
   ========================================================================== */
(function () {
  "use strict";

  const triggers = Array.from(document.querySelectorAll("[data-lightbox-trigger]"));
  if (!triggers.length) return;

  const overlay = document.createElement("div");
  overlay.className = "lightbox";
  overlay.setAttribute("role", "dialog");
  overlay.setAttribute("aria-modal", "true");
  overlay.setAttribute("aria-label", "建築写真の拡大表示");
  overlay.hidden = true;
  overlay.innerHTML = `
    <button type="button" class="lightbox__btn lightbox__close" aria-label="閉じる" data-lb-close>×</button>
    <button type="button" class="lightbox__btn lightbox__prev" aria-label="前の写真" data-lb-prev>‹</button>
    <button type="button" class="lightbox__btn lightbox__next" aria-label="次の写真" data-lb-next>›</button>
    <div class="lightbox__stage">
      <img class="lightbox__img" alt="" data-lb-img>
      <div class="lightbox__bar">
        <p class="lightbox__caption" style="margin:0" data-lb-caption></p>
        <span class="lightbox__counter tnum" data-lb-counter></span>
      </div>
    </div>
  `;
  document.body.appendChild(overlay);

  const imgEl = overlay.querySelector("[data-lb-img]");
  const captionEl = overlay.querySelector("[data-lb-caption]");
  const counterEl = overlay.querySelector("[data-lb-counter]");
  const closeBtn = overlay.querySelector("[data-lb-close]");
  const prevBtn = overlay.querySelector("[data-lb-prev]");
  const nextBtn = overlay.querySelector("[data-lb-next]");

  let groupItems = [];
  let currentIndex = 0;
  let lastFocused = null;
  let touchStartX = null;

  function pad2(n) {
    return String(n).padStart(2, "0");
  }

  function renderCurrent() {
    const item = groupItems[currentIndex];
    if (!item) return;
    const innerImg = item.querySelector("img");
    const src =
      item.getAttribute("data-lightbox-src") ||
      (innerImg ? innerImg.currentSrc || innerImg.getAttribute("src") : "");
    const caption =
      item.getAttribute("data-lightbox-caption") ||
      (innerImg ? innerImg.getAttribute("alt") : "") ||
      "";

    imgEl.src = src;
    imgEl.alt = caption;
    captionEl.textContent = caption;
    counterEl.textContent = `${pad2(currentIndex + 1)} / ${pad2(groupItems.length)}`;

    const single = groupItems.length <= 1;
    prevBtn.hidden = single;
    nextBtn.hidden = single;
  }

  function openLightbox(trigger) {
    const group = trigger.getAttribute("data-lightbox-group") || "default";
    groupItems = triggers.filter(
      (el) => (el.getAttribute("data-lightbox-group") || "default") === group
    );
    currentIndex = Math.max(0, groupItems.indexOf(trigger));
    lastFocused = document.activeElement;

    renderCurrent();
    overlay.hidden = false;
    window.requestAnimationFrame(() => overlay.classList.add("is-open"));
    document.body.classList.add("is-locked");
    closeBtn.focus();
  }

  function closeLightbox() {
    overlay.classList.remove("is-open");
    document.body.classList.remove("is-locked");
    window.setTimeout(() => {
      if (!overlay.classList.contains("is-open")) {
        overlay.hidden = true;
      }
    }, 320);
    if (lastFocused && typeof lastFocused.focus === "function") {
      lastFocused.focus();
    }
  }

  function step(delta) {
    if (groupItems.length <= 1) return;
    currentIndex = (currentIndex + delta + groupItems.length) % groupItems.length;
    renderCurrent();
  }

  triggers.forEach((trigger) => {
    trigger.addEventListener("click", (e) => {
      e.preventDefault();
      openLightbox(trigger);
    });
  });

  closeBtn.addEventListener("click", closeLightbox);
  prevBtn.addEventListener("click", () => step(-1));
  nextBtn.addEventListener("click", () => step(1));

  overlay.addEventListener("click", (e) => {
    if (e.target === overlay) closeLightbox();
  });

  overlay.addEventListener(
    "touchstart",
    (e) => {
      if (e.touches.length === 1) touchStartX = e.touches[0].clientX;
    },
    { passive: true }
  );

  overlay.addEventListener(
    "touchend",
    (e) => {
      if (touchStartX === null || !e.changedTouches.length) return;
      const dx = e.changedTouches[0].clientX - touchStartX;
      touchStartX = null;
      if (Math.abs(dx) > 48) step(dx > 0 ? -1 : 1);
    },
    { passive: true }
  );

  document.addEventListener("keydown", (e) => {
    if (!overlay.classList.contains("is-open")) return;
    if (e.key === "Escape") {
      e.preventDefault();
      closeLightbox();
    } else if (e.key === "ArrowLeft") {
      e.preventDefault();
      step(-1);
    } else if (e.key === "ArrowRight") {
      e.preventDefault();
      step(1);
    }
  });
})();
