(() => {
  const STORAGE_KEY = "horizon_faq_chat_history_v1";

  // DOM Elements
  const chatMessagesEl = document.getElementById("chatMessages");
  const chatFormEl = document.getElementById("chatForm");
  const userInputEl = document.getElementById("userInput");
  const sendBtnEl = document.getElementById("sendBtn");
  const clearChatBtn = document.getElementById("clearChatBtn");
  const faqCountBadgeEl = document.getElementById("faqCountBadge");

  // Sidebar & Mobile Drawer
  const sidebarEl = document.getElementById("sidebar");
  const sidebarBackdropEl = document.getElementById("sidebarBackdrop");
  const openSidebarBtn = document.getElementById("openSidebarBtn");
  const closeSidebarBtn = document.getElementById("closeSidebarBtn");

  // FAQ Manager Modal Elements
  const faqModalEl = document.getElementById("faqModal");
  const openFaqManagerBtn = document.getElementById("openFaqManagerBtn");
  const mobileManageBtn = document.getElementById("mobileManageBtn");
  const closeFaqModalBtn = document.getElementById("closeFaqModalBtn");
  const faqFormEl = document.getElementById("faqForm");
  const editFaqIdEl = document.getElementById("editFaqId");
  const faqCategoryEl = document.getElementById("faqCategory");
  const faqQuestionEl = document.getElementById("faqQuestion");
  const faqAnswerEl = document.getElementById("faqAnswer");
  const saveFaqBtnEl = document.getElementById("saveFaqBtn");
  const cancelEditBtnEl = document.getElementById("cancelEditBtn");
  const faqFormFeedbackEl = document.getElementById("faqFormFeedback");
  const faqSearchInputEl = document.getElementById("faqSearchInput");
  const faqCategoryFilterEl = document.getElementById("faqCategoryFilter");
  const faqListContainerEl = document.getElementById("faqListContainer");

  let chatHistory = [];
  let cachedFaqs = [];

  function formatTime(date = new Date()) {
    return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  }

  function escapeHtml(str) {
    const div = document.createElement("div");
    div.textContent = str;
    return div.innerHTML;
  }

  function createWelcomeMessage() {
    return {
      sender: "bot",
      text: "Hello! 👋 Welcome to Horizon University's AI FAQ Assistant. Ask me anything about admissions, courses, tuition fees, exams, attendance, placements, scholarships, or hostel facilities.",
      time: formatTime(),
      meta: null,
    };
  }

  function saveHistory() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(chatHistory));
    } catch {
      // Ignore storage quota issues
    }
  }

  function loadHistory() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (raw) {
        const parsed = JSON.parse(raw);
        if (Array.isArray(parsed) && parsed.length > 0) {
          chatHistory = parsed;
          return;
        }
      }
    } catch {
      // Ignore malformed storage
    }
    chatHistory = [createWelcomeMessage()];
  }

  function renderMessageElement(entry) {
    const row = document.createElement("div");
    row.className = `message-row ${entry.sender}`;

    const bubble = document.createElement("div");
    bubble.className = "message-bubble";
    bubble.innerHTML = `<p>${escapeHtml(entry.text)}</p>`;

    if (entry.sender === "bot" && entry.meta) {
      const meta = entry.meta;

      if (meta.matched) {
        const details = document.createElement("div");
        details.className = "match-details";

        const badges = document.createElement("div");
        badges.className = "match-badges";
        const scoreClass = meta.similarity_percent >= 50 ? "" : "low";
        badges.innerHTML = `
          <span class="badge badge-score ${scoreClass}">Similarity: ${meta.similarity_percent}%</span>
          ${meta.category ? `<span class="badge badge-category">${escapeHtml(meta.category)}</span>` : ""}
        `;

        const matchedQ = document.createElement("div");
        matchedQ.className = "matched-question-text";
        matchedQ.innerHTML = `<strong>Matched FAQ:</strong> ${escapeHtml(meta.matched_question)}`;

        details.appendChild(badges);
        details.appendChild(matchedQ);
        bubble.appendChild(details);
      } else if (Array.isArray(meta.suggestions) && meta.suggestions.length > 0) {
        const suggWrap = document.createElement("div");
        suggWrap.className = "inline-suggestions";

        const title = document.createElement("div");
        title.className = "inline-suggestions-title";
        title.textContent = "Did you mean one of these?";
        suggWrap.appendChild(title);

        meta.suggestions.forEach((item) => {
          const btn = document.createElement("button");
          btn.type = "button";
          btn.className = "inline-suggestion-btn";
          btn.textContent = item.question;
          btn.addEventListener("click", () => submitQuestion(item.question));
          suggWrap.appendChild(btn);
        });

        bubble.appendChild(suggWrap);
      }
    }

    const timeEl = document.createElement("div");
    timeEl.className = "message-meta";
    timeEl.textContent = `${entry.sender === "user" ? "You" : "HorizonBot"} • ${entry.time}`;

    row.appendChild(bubble);
    row.appendChild(timeEl);
    return row;
  }

  function renderAllMessages() {
    chatMessagesEl.innerHTML = "";
    chatHistory.forEach((entry) => {
      chatMessagesEl.appendChild(renderMessageElement(entry));
    });
    scrollToBottom();
  }

  function appendMessage(entry) {
    chatHistory.push(entry);
    saveHistory();
    chatMessagesEl.appendChild(renderMessageElement(entry));
    scrollToBottom();
  }

  function showTypingIndicator() {
    const row = document.createElement("div");
    row.className = "message-row bot";
    row.id = "typingIndicatorRow";
    row.innerHTML = `
      <div class="message-bubble">
        <div class="typing-indicator" aria-label="Bot is typing">
          <span></span><span></span><span></span>
        </div>
      </div>
    `;
    chatMessagesEl.appendChild(row);
    scrollToBottom();
  }

  function removeTypingIndicator() {
    const existing = document.getElementById("typingIndicatorRow");
    if (existing) existing.remove();
  }

  function scrollToBottom() {
    chatMessagesEl.scrollTop = chatMessagesEl.scrollHeight;
  }

  async function submitQuestion(rawQuestion) {
    const question = rawQuestion.trim();
    if (!question) return;

    closeSidebar();

    appendMessage({
      sender: "user",
      text: question,
      time: formatTime(),
      meta: null,
    });

    userInputEl.value = "";
    userInputEl.disabled = true;
    sendBtnEl.disabled = true;
    showTypingIndicator();

    try {
      const response = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question }),
      });

      const data = await response.json();
      removeTypingIndicator();

      if (!response.ok) {
        appendMessage({
          sender: "bot",
          text: data.error || "Something went wrong while processing your question.",
          time: formatTime(),
          meta: null,
        });
        return;
      }

      appendMessage({
        sender: "bot",
        text: data.answer,
        time: formatTime(),
        meta: {
          matched: data.matched,
          similarity_percent: data.similarity_percent,
          matched_question: data.matched_question,
          category: data.category,
          suggestions: data.suggestions || [],
        },
      });
    } catch {
      removeTypingIndicator();
      appendMessage({
        sender: "bot",
        text: "Unable to reach the server. Please verify the Flask app is running and try again.",
        time: formatTime(),
        meta: null,
      });
    } finally {
      userInputEl.disabled = false;
      sendBtnEl.disabled = false;
      userInputEl.focus();
    }
  }

  // Sidebar Mobile Controls
  function openSidebar() {
    sidebarEl.classList.add("open");
    sidebarBackdropEl.classList.add("visible");
  }

  function closeSidebar() {
    sidebarEl.classList.remove("open");
    sidebarBackdropEl.classList.remove("visible");
  }

  // Health & FAQ Count Refresh
  async function refreshHealth() {
    try {
      const res = await fetch("/api/health");
      if (res.ok) {
        const data = await res.json();
        faqCountBadgeEl.textContent = data.faq_count;
      }
    } catch {
      // Non-blocking
    }
  }

  // FAQ Management Modal
  function openFaqModal() {
    closeSidebar();
    faqModalEl.hidden = false;
    loadFaqs();
  }

  function closeFaqModal() {
    faqModalEl.hidden = true;
    resetFaqForm();
  }

  function resetFaqForm() {
    editFaqIdEl.value = "";
    faqCategoryEl.value = "General";
    faqQuestionEl.value = "";
    faqAnswerEl.value = "";
    saveFaqBtnEl.textContent = "+ Add FAQ";
    cancelEditBtnEl.hidden = true;
    faqFormFeedbackEl.textContent = "";
    faqFormFeedbackEl.classList.remove("error");
  }

  function showFormFeedback(message, isError = false) {
    faqFormFeedbackEl.textContent = message;
    faqFormFeedbackEl.classList.toggle("error", isError);
  }

  async function loadFaqs() {
    const q = faqSearchInputEl.value.trim();
    const category = faqCategoryFilterEl.value;
    const params = new URLSearchParams();
    if (q) params.set("q", q);
    if (category && category !== "all") params.set("category", category);

    try {
      const res = await fetch(`/api/faqs?${params.toString()}`);
      const data = await res.json();
      cachedFaqs = data.faqs || [];

      // Populate category dropdown while preserving current selection
      const currentCat = faqCategoryFilterEl.value;
      faqCategoryFilterEl.innerHTML = '<option value="all">All Categories</option>';
      (data.categories || []).forEach((cat) => {
        const opt = document.createElement("option");
        opt.value = cat;
        opt.textContent = cat;
        faqCategoryFilterEl.appendChild(opt);
      });
      if ([...faqCategoryFilterEl.options].some((o) => o.value === currentCat)) {
        faqCategoryFilterEl.value = currentCat;
      }

      renderFaqList(cachedFaqs);
      refreshHealth();
    } catch {
      faqListContainerEl.innerHTML = '<p class="faq-item-answer">Failed to load FAQs.</p>';
    }
  }

  function renderFaqList(faqs) {
    if (!faqs.length) {
      faqListContainerEl.innerHTML = '<p class="faq-item-answer">No FAQs match your filter.</p>';
      return;
    }

    faqListContainerEl.innerHTML = "";
    faqs.forEach((faq) => {
      const card = document.createElement("div");
      card.className = "faq-item-card";
      card.innerHTML = `
        <div class="faq-item-header">
          <div>
            <span class="badge badge-category">${escapeHtml(faq.category || "General")}</span>
            <div class="faq-item-title">${escapeHtml(faq.question)}</div>
          </div>
          <div class="faq-item-actions">
            <button type="button" class="btn btn-ghost btn-sm edit-faq-btn">Edit</button>
            <button type="button" class="btn btn-danger-ghost btn-sm delete-faq-btn">Delete</button>
          </div>
        </div>
        <p class="faq-item-answer">${escapeHtml(faq.answer)}</p>
      `;

      card.querySelector(".edit-faq-btn").addEventListener("click", () => {
        editFaqIdEl.value = faq.id;
        faqCategoryEl.value = faq.category || "General";
        faqQuestionEl.value = faq.question;
        faqAnswerEl.value = faq.answer;
        saveFaqBtnEl.textContent = "Save Changes";
        cancelEditBtnEl.hidden = false;
        showFormFeedback(`Editing FAQ #${faq.id}`);
        faqQuestionEl.focus();
      });

      card.querySelector(".delete-faq-btn").addEventListener("click", async () => {
        if (!confirm(`Delete FAQ "${faq.question}"?`)) return;
        try {
          const res = await fetch(`/api/faqs/${faq.id}`, { method: "DELETE" });
          if (res.ok) {
            showFormFeedback("FAQ deleted.");
            if (editFaqIdEl.value === String(faq.id)) resetFaqForm();
            await loadFaqs();
          } else {
            const err = await res.json();
            showFormFeedback(err.error || "Failed to delete FAQ.", true);
          }
        } catch {
          showFormFeedback("Network error while deleting FAQ.", true);
        }
      });

      faqListContainerEl.appendChild(card);
    });
  }

  // Event Listeners
  chatFormEl.addEventListener("submit", (event) => {
    event.preventDefault();
    submitQuestion(userInputEl.value);
  });

  clearChatBtn.addEventListener("click", () => {
    chatHistory = [createWelcomeMessage()];
    saveHistory();
    renderAllMessages();
    userInputEl.focus();
  });

  document.querySelectorAll(".suggestion-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      const q = chip.getAttribute("data-question") || chip.textContent;
      submitQuestion(q);
    });
  });

  openSidebarBtn.addEventListener("click", openSidebar);
  closeSidebarBtn.addEventListener("click", closeSidebar);
  sidebarBackdropEl.addEventListener("click", closeSidebar);

  openFaqManagerBtn.addEventListener("click", openFaqModal);
  mobileManageBtn.addEventListener("click", openFaqModal);
  closeFaqModalBtn.addEventListener("click", closeFaqModal);
  cancelEditBtnEl.addEventListener("click", resetFaqForm);

  faqModalEl.addEventListener("click", (event) => {
    if (event.target === faqModalEl) closeFaqModal();
  });

  faqFormEl.addEventListener("submit", async (event) => {
    event.preventDefault();
    const editId = editFaqIdEl.value.trim();
    const payload = {
      category: faqCategoryEl.value.trim() || "General",
      question: faqQuestionEl.value.trim(),
      answer: faqAnswerEl.value.trim(),
    };

    if (!payload.question || !payload.answer) {
      showFormFeedback("Please fill in both question and answer.", true);
      return;
    }

    const url = editId ? `/api/faqs/${editId}` : "/api/faqs";
    const method = editId ? "PUT" : "POST";

    try {
      const res = await fetch(url, {
        method,
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (!res.ok) {
        showFormFeedback(data.error || "Could not save FAQ.", true);
        return;
      }
      resetFaqForm();
      showFormFeedback(editId ? "FAQ updated successfully." : "FAQ added successfully.");
      await loadFaqs();
    } catch {
      showFormFeedback("Network error while saving FAQ.", true);
    }
  });

  let searchDebounce = null;
  faqSearchInputEl.addEventListener("input", () => {
    clearTimeout(searchDebounce);
    searchDebounce = setTimeout(loadFaqs, 200);
  });
  faqCategoryFilterEl.addEventListener("change", loadFaqs);

  // Initialize
  loadHistory();
  renderAllMessages();
  refreshHealth();
})();

