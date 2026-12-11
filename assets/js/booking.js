/* ==========================================================================
   GENESIS — Low-Friction Consultation Calendar & Form Validation
   Blocks Tuesdays, Wednesdays, Japanese National Holidays (2026-2028) & New Year
   Slots: 10:00 / 13:30 / 15:30 + Static Demo Confirmation Modal
   Ready to wire to Formrun / TimeRex / custom endpoint via data-endpoint
   ========================================================================== */
(function () {
  "use strict";

  // Verified Japanese National Holidays + Year-End Studio Closure (2026–2028)
  const JP_HOLIDAYS = new Set([
    // 2026
    "2026-01-01", "2026-01-02", "2026-01-03", "2026-01-04", "2026-01-12",
    "2026-02-11", "2026-02-23", "2026-03-20", "2026-04-29", "2026-05-03",
    "2026-05-04", "2026-05-05", "2026-05-06", "2026-07-20", "2026-08-11",
    "2026-09-21", "2026-09-22", "2026-09-23", "2026-10-12", "2026-11-03",
    "2026-11-23", "2026-12-29", "2026-12-30", "2026-12-31",
    // 2027
    "2027-01-01", "2027-01-02", "2027-01-03", "2027-01-04", "2027-01-11",
    "2027-02-11", "2027-02-23", "2027-03-21", "2027-03-22", "2027-04-29",
    "2027-05-03", "2027-05-04", "2027-05-05", "2027-07-19", "2027-08-11",
    "2027-09-20", "2027-09-23", "2027-10-11", "2027-11-03", "2027-11-23",
    "2027-12-29", "2027-12-30", "2027-12-31",
    // 2028
    "2028-01-01", "2028-01-02", "2028-01-03", "2028-01-04", "2028-01-10",
    "2028-02-11", "2028-02-23", "2028-03-20", "2028-04-29", "2028-05-03",
    "2028-05-04", "2028-05-05", "2028-07-17", "2028-08-11", "2028-09-18",
    "2028-09-22", "2028-10-09", "2028-11-03", "2028-11-23",
    "2028-12-29", "2028-12-30", "2028-12-31",
  ]);

  const TIME_SLOTS = ["10:00", "13:30", "15:30"];
  const WEEKDAYS_JP = ["日", "月", "火", "水", "木", "金", "土"];

  function formatDateISO(date) {
    const y = date.getFullYear();
    const m = String(date.getMonth() + 1).padStart(2, "0");
    const d = String(date.getDate()).padStart(2, "0");
    return `${y}-${m}-${d}`;
  }

  function formatDateJP(iso) {
    const parts = iso.split("-").map(Number);
    const dt = new Date(parts[0], parts[1] - 1, parts[2]);
    return `${parts[0]}年${parts[1]}月${parts[2]}日（${WEEKDAYS_JP[dt.getDay()]}）`;
  }

  function isClosedDate(date, minDate) {
    if (date < minDate) return { closed: true, reason: "" };
    const dow = date.getDay();
    if (dow === 2 || dow === 3) return { closed: true, reason: "定休" };
    const iso = formatDateISO(date);
    if (JP_HOLIDAYS.has(iso)) return { closed: true, reason: "祝休" };
    return { closed: false, reason: "" };
  }

  /* ------------------------------------------------------------------------
     Shared Confirmation Modal
     ------------------------------------------------------------------------ */
  let modalBackdrop = null;
  let lastFocusBeforeModal = null;

  function ensureModal() {
    if (modalBackdrop) return modalBackdrop;
    modalBackdrop = document.createElement("div");
    modalBackdrop.className = "modal-backdrop";
    modalBackdrop.setAttribute("role", "dialog");
    modalBackdrop.setAttribute("aria-modal", "true");
    modalBackdrop.setAttribute("aria-labelledby", "genesis-modal-title");
    modalBackdrop.hidden = true;
    modalBackdrop.innerHTML = `
      <div class="modal-dialog">
        <button type="button" class="modal-dialog__close" aria-label="閉じる" data-modal-close>×</button>
        <p class="eyebrow" data-modal-eyebrow>CONFIRMATION</p>
        <h3 id="genesis-modal-title" style="margin-top:10px;font-size:1.35rem" data-modal-title></h3>
        <div style="margin-top:16px;font-size:0.9rem;color:var(--color-muted)" data-modal-body></div>
        <dl class="dl-table" style="margin-top:18px" data-modal-summary></dl>
        <div style="margin-top:22px;display:flex;flex-wrap:wrap;gap:12px" data-modal-actions></div>
        <p style="margin-top:18px;font-size:0.72rem;color:var(--color-muted);border-top:var(--hairline);padding-top:12px">
          ※本画面はリニューアル版静的プレビューの確認モーダルです。本番公開時はFormrun・TimeRexまたは貴社受付エンドポイントへ接続して即時送信されます。
        </p>
      </div>
    `;
    document.body.appendChild(modalBackdrop);

    modalBackdrop.addEventListener("click", (e) => {
      if (e.target === modalBackdrop || e.target.closest("[data-modal-close]")) {
        closeModal();
      }
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && modalBackdrop.classList.contains("is-open")) {
        closeModal();
      }
    });
    return modalBackdrop;
  }

  function openModal({ eyebrow, title, bodyHtml, rows, primaryAction }) {
    const mb = ensureModal();
    lastFocusBeforeModal = document.activeElement;
    mb.querySelector("[data-modal-eyebrow]").textContent = eyebrow || "CONFIRMATION";
    mb.querySelector("[data-modal-title]").textContent = title;
    mb.querySelector("[data-modal-body]").innerHTML = bodyHtml;

    const dl = mb.querySelector("[data-modal-summary]");
    dl.innerHTML = (rows || [])
      .map(
        ([k, v]) =>
          `<div class="dl-table__row"><dt>${escapeHtml(k)}</dt><dd>${escapeHtml(v)}</dd></div>`
      )
      .join("");

    const actions = mb.querySelector("[data-modal-actions]");
    actions.innerHTML = "";
    if (primaryAction) {
      const a = document.createElement("a");
      a.className = "btn btn--primary";
      a.href = primaryAction.href;
      a.textContent = primaryAction.label;
      actions.appendChild(a);
    }
    const close = document.createElement("button");
    close.type = "button";
    close.className = primaryAction ? "btn" : "btn btn--primary";
    close.textContent = "閉じる";
    close.setAttribute("data-modal-close", "");
    actions.appendChild(close);

    mb.hidden = false;
    window.requestAnimationFrame(() => mb.classList.add("is-open"));
    document.body.classList.add("is-locked");
    mb.querySelector("[data-modal-close]").focus();
  }

  function closeModal() {
    if (!modalBackdrop) return;
    modalBackdrop.classList.remove("is-open");
    document.body.classList.remove("is-locked");
    window.setTimeout(() => {
      if (!modalBackdrop.classList.contains("is-open")) {
        modalBackdrop.hidden = true;
      }
    }, 300);
    if (lastFocusBeforeModal && typeof lastFocusBeforeModal.focus === "function") {
      lastFocusBeforeModal.focus();
    }
  }

  function escapeHtml(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  /* ------------------------------------------------------------------------
     1. Interactive Booking Calendar ([data-booking-app])
     ------------------------------------------------------------------------ */
  const bookingApp = document.querySelector("[data-booking-app]");
  if (bookingApp) {
    const calContainer = bookingApp.querySelector("[data-booking-calendar]");
    const slotsContainer = bookingApp.querySelector("[data-booking-slots]");
    const summaryEl = bookingApp.querySelector("[data-booking-summary]");
    const form = bookingApp.querySelector("[data-booking-form]");
    const dateInput = form ? form.querySelector('input[name="booking_date"]') : null;
    const timeInput = form ? form.querySelector('input[name="booking_time"]') : null;

    const now = new Date();
    const leadDays = Math.max(1, parseInt(bookingApp.getAttribute("data-min-lead-days") || "3", 10) || 3);
    const minDate = new Date(now.getFullYear(), now.getMonth(), now.getDate() + leadDays);
    const maxMonthOffset = 3;
    let monthOffset = 0;
    let selectedDateISO = "";
    let selectedTime = "";

    // Pre-select event / case from query params if supplied
    const params = new URLSearchParams(window.location.search);
    if (form) {
      const eventParam = params.get("event");
      const caseParam = params.get("case");
      const topicSelect = form.querySelector('select[name="topic"], select[name="event_type"]');
      if (eventParam && topicSelect) {
        const slugFallback = {
          "event-ob": "OB様宅訪問会",
          "event-consult": "家づくり無料個別相談会",
          "event-land": "土地探し個別相談会",
          "event-online": "オンライン個別相談会",
        };
        const mapped = slugFallback[eventParam] || "";
        const match = Array.from(topicSelect.options).find(
          (opt) =>
            opt.dataset.eventId === eventParam ||
            opt.value === eventParam ||
            opt.textContent.includes(eventParam) ||
            (mapped && (opt.value.includes(mapped) || opt.textContent.includes(mapped)))
        );
        if (match) topicSelect.value = match.value;
      }
      const noteEl = form.querySelector('textarea[name="message"], textarea[name="notes"]');
      if (caseParam && noteEl && !noteEl.value) {
        noteEl.value = `施工事例（${caseParam.toUpperCase()}）に近いご予算・プランについて相談希望`;
      }
    }

    function updateSummary() {
      if (dateInput) dateInput.value = selectedDateISO;
      if (timeInput) timeInput.value = selectedTime;
      if (!summaryEl) return;
      if (selectedDateISO && selectedTime) {
        summaryEl.innerHTML = `<span>選択中のご希望日時</span><strong class="tnum">${escapeHtml(
          formatDateJP(selectedDateISO)
        )} ${escapeHtml(selectedTime)}〜</strong>`;
      } else if (selectedDateISO) {
        summaryEl.innerHTML = `<span>選択中の日付</span><strong class="tnum">${escapeHtml(
          formatDateJP(selectedDateISO)
        )}（時間帯をお選びください）</strong>`;
      } else {
        summaryEl.innerHTML = `<span>ご希望日時</span><span>カレンダーから空き日程をお選びください</span>`;
      }
    }

    function renderSlots() {
      if (!slotsContainer) return;
      slotsContainer.innerHTML = TIME_SLOTS.map((slot) => {
        const active = selectedTime === slot ? " is-selected" : "";
        const disabled = !selectedDateISO ? " disabled" : "";
        return `<button type="button" class="slot-btn${active}" data-slot="${slot}"${disabled} aria-pressed="${
          selectedTime === slot ? "true" : "false"
        }">${slot}〜</button>`;
      }).join("");
    }

    function renderCalendar() {
      if (!calContainer) return;
      const viewDate = new Date(minDate.getFullYear(), minDate.getMonth() + monthOffset, 1);
      const year = viewDate.getFullYear();
      const month = viewDate.getMonth();
      const firstDow = viewDate.getDay();
      const daysInMonth = new Date(year, month + 1, 0).getDate();

      let daysHtml = "";
      for (let i = 0; i < firstDow; i++) {
        daysHtml += `<span aria-hidden="true"></span>`;
      }

      for (let d = 1; d <= daysInMonth; d++) {
        const dt = new Date(year, month, d);
        const iso = formatDateISO(dt);
        const status = isClosedDate(dt, minDate);
        const isSel = selectedDateISO === iso;
        if (status.closed) {
          daysHtml += `<button type="button" class="calendar-day" disabled aria-label="${year}年${
            month + 1
          }月${d}日 受付対象外"><span>${d}</span>${
            status.reason ? `<span class="calendar-day__sub">${status.reason}</span>` : ""
          }</button>`;
        } else {
          daysHtml += `<button type="button" class="calendar-day${
            isSel ? " is-selected" : ""
          }" data-date="${iso}" aria-pressed="${isSel ? "true" : "false"}" aria-label="${year}年${
            month + 1
          }月${d}日 予約可能"><span>${d}</span><span class="calendar-day__sub">○</span></button>`;
        }
      }

      calContainer.innerHTML = `
        <div class="booking-calendar__head">
          <button type="button" class="booking-calendar__nav" data-cal-prev aria-label="前の月"${
            monthOffset <= 0 ? " disabled" : ""
          }>‹</button>
          <div class="booking-calendar__month tnum">${year}年 ${month + 1}月</div>
          <button type="button" class="booking-calendar__nav" data-cal-next aria-label="次の月"${
            monthOffset >= maxMonthOffset ? " disabled" : ""
          }>›</button>
        </div>
        <div class="calendar-weekdays" aria-hidden="true">
          ${WEEKDAYS_JP.map((w) => `<span>${w}</span>`).join("")}
        </div>
        <div class="calendar-grid">${daysHtml}</div>
        <div class="calendar-legend">
          <span>○：ご予約可能</span>
          <span>火・水・祝日は定休日（予約不可）</span>
        </div>
      `;
    }

    if (calContainer) {
      calContainer.addEventListener("click", (e) => {
        if (e.target.closest("[data-cal-prev]")) {
          monthOffset = Math.max(0, monthOffset - 1);
          renderCalendar();
          return;
        }
        if (e.target.closest("[data-cal-next]")) {
          monthOffset = Math.min(maxMonthOffset, monthOffset + 1);
          renderCalendar();
          return;
        }
        const dayBtn = e.target.closest("[data-date]");
        if (dayBtn) {
          selectedDateISO = dayBtn.getAttribute("data-date") || "";
          if (!selectedTime) selectedTime = TIME_SLOTS[0];
          renderCalendar();
          renderSlots();
          updateSummary();
        }
      });
    }

    if (slotsContainer) {
      slotsContainer.addEventListener("click", (e) => {
        const slotBtn = e.target.closest("[data-slot]");
        if (!slotBtn || slotBtn.disabled) return;
        selectedTime = slotBtn.getAttribute("data-slot") || "";
        renderSlots();
        updateSummary();
      });
    }

    renderCalendar();
    renderSlots();
    updateSummary();
  }

  /* ------------------------------------------------------------------------
     2. Delivery Method Toggle (Catalog: Print Mail vs Instant Digital PDF)
     ------------------------------------------------------------------------ */
  document.querySelectorAll('input[name="delivery_method"]').forEach((radio) => {
    const form = radio.closest("form");
    if (!form) return;
    const mailFields = form.querySelectorAll("[data-mail-only]");

    function syncDelivery() {
      const checked = form.querySelector('input[name="delivery_method"]:checked');
      const isMail = !checked || checked.value === "mail";
      mailFields.forEach((box) => {
        box.hidden = !isMail;
        box.querySelectorAll("input, select, textarea").forEach((inp) => {
          if (inp.hasAttribute("data-mail-required")) {
            inp.required = isMail;
          }
        });
      });
    }

    radio.addEventListener("change", syncDelivery);
    syncDelivery();
  });

  /* ------------------------------------------------------------------------
     3. Client-Side Validation & Realistic Confirmation Modal
     ------------------------------------------------------------------------ */
  function clearFieldError(input) {
    input.removeAttribute("aria-invalid");
    const field = input.closest(".form-field");
    const err = field ? field.querySelector(".form-error") : null;
    if (err) err.textContent = "";
  }

  function setFieldError(input, message) {
    input.setAttribute("aria-invalid", "true");
    const field = input.closest(".form-field");
    const err = field ? field.querySelector(".form-error") : null;
    if (err) err.textContent = message;
  }

  function validateForm(form) {
    let firstInvalid = null;
    const inputs = Array.from(form.querySelectorAll("input, select, textarea"));

    inputs.forEach((inp) => {
      if (inp.disabled) return;
      const hiddenParent = inp.closest("[hidden]");
      if (hiddenParent) return;

      clearFieldError(inp);
      const val = (inp.value || "").trim();

      if (inp.required) {
        if (inp.type === "checkbox" && !inp.checked) {
          setFieldError(inp, "確認のうえチェックを入れてください。");
          if (!firstInvalid) firstInvalid = inp;
          return;
        }
        if (inp.type === "hidden" && !val) {
          const errBox = form.querySelector(`[data-error-for="${inp.name}"]`);
          if (errBox) errBox.textContent = "カレンダーからご希望の日時を選択してください。";
          if (!firstInvalid) firstInvalid = errBox || inp;
          return;
        }
        if (!val) {
          setFieldError(inp, "必須項目をご入力ください。");
          if (!firstInvalid) firstInvalid = inp;
          return;
        }
      }

      if (inp.type === "email" && val && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(val)) {
        setFieldError(inp, "正しいメールアドレス形式で入力してください。");
        if (!firstInvalid) firstInvalid = inp;
      }
    });

    if (firstInvalid) {
      if (typeof firstInvalid.focus === "function") firstInvalid.focus();
      firstInvalid.scrollIntoView({ behavior: "smooth", block: "center" });
      return false;
    }
    return true;
  }

  document.querySelectorAll("[data-booking-form], [data-demo-form]").forEach((form) => {
    form.setAttribute("novalidate", "");
    form.addEventListener("input", (e) => {
      if (e.target.matches("input, select, textarea")) clearFieldError(e.target);
    });

    form.addEventListener("submit", (e) => {
      e.preventDefault();
      // Clear custom error placeholders
      form.querySelectorAll("[data-error-for]").forEach((el) => {
        el.textContent = "";
      });

      if (!validateForm(form)) return;

      const fd = new FormData(form);
      const mode = form.getAttribute("data-demo-form") || "booking";
      const name = fd.get("name") || "お客様";
      const email = fd.get("email") || "";

      if (mode === "catalog") {
        const delivery = fd.get("delivery_method") === "pdf" ? "今すぐ閲覧できるPDF版（デジタルコンセプトブック）" : "ご自宅へ郵送（コンセプトブック・実例集）";
        const bookHref = form.getAttribute("data-book-href") || "../concept-book/index.html";
        openModal({
          eyebrow: "CATALOG REQUEST RECEIVED",
          title: "資料請求を受け付けました",
          bodyHtml: `<p>${escapeHtml(name)}様、ご請求ありがとうございます。ご入力いただいたメールアドレス宛に確認メールをお送りいたしました。</p>`,
          rows: [
            ["お名前", String(name)],
            ["メールアドレス", String(email)],
            ["ご希望のお受け取り方法", delivery],
          ],
          primaryAction:
            fd.get("delivery_method") === "pdf"
              ? { label: "デジタルコンセプトブックを今すぐ開く", href: bookHref }
              : null,
        });
      } else if (mode === "inquiry") {
        openModal({
          eyebrow: "INQUIRY RECEIVED",
          title: "お問い合わせを受け付けました",
          bodyHtml: `<p>${escapeHtml(name)}様、お問い合わせありがとうございます。担当者より2営業日以内（火・水・祝日除く）にご返信いたします。</p>`,
          rows: [
            ["お名前", String(name)],
            ["メールアドレス", String(email)],
            ["ご相談内容", String(fd.get("message") || "—").slice(0, 120)],
          ],
        });
      } else {
        const bDate = String(fd.get("booking_date") || "");
        const bTime = String(fd.get("booking_time") || "");
        const topic = String(fd.get("topic") || fd.get("event_type") || "家づくり個別相談会");
        const style = String(fd.get("style") || fd.get("format") || "吉祥寺スタジオ（対面）");
        openModal({
          eyebrow: "RESERVATION CONFIRMED",
          title: "ご予約リクエストを受け付けました",
          bodyHtml: `<p>${escapeHtml(name)}様、ご予約ありがとうございます。吉祥寺スタジオ担当より確定のご連絡（オンラインの場合はZoom URL）をメールでお送りします。</p>`,
          rows: [
            ["ご希望のメニュー", topic],
            ["ご希望日時", bDate ? `${formatDateJP(bDate)} ${bTime}〜` : "日程調整希望"],
            ["参加形式", style],
            ["お名前", String(name)],
            ["メールアドレス", String(email)],
          ],
        });
      }

      form.reset();
      // Trigger re-sync of delivery fields if present
      const firstRadio = form.querySelector('input[name="delivery_method"]');
      if (firstRadio) firstRadio.dispatchEvent(new Event("change"));
    });
  });
})();
