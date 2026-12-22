const state = {
  metadata: null,
  selectedStartCity: "Delhi",
  selectedInterests: new Set(["Heritage", "Culture", "Nature"]),
  currentPlan: null,
  leafletMap: null,
  mapLayer: null,
  user: null,
  csrfToken: null,
  pendingAuthAction: null,
  isGenerating: false,
  comboboxActiveIndex: -1,
};

const el = (id) => document.getElementById(id);

const LEGACY_STORAGE_KEYS = ["saved_trips", "savedTrips", "ai_travel_trips", "trips"];

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function svgIcon(name) {
  const icons = {
    check: '<svg class="chip-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="20 6 9 17 4 12"/></svg>',
    arrowRight: '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg>',
    calendar: '<svg class="icon icon-xs" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="4" width="18" height="18" rx="2" ry="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg>',
    users: '<svg class="icon icon-xs" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>',
    sun: '<svg class="icon icon-xs" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="5"/><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/></svg>',
    utensils: '<svg class="icon icon-xs" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 2v7c0 1.1.9 2 2 2h4a2 2 0 0 0 2-2V2"/><path d="M7 2v20"/><path d="M21 15V2v0a5 5 0 0 0-5 5v6c0 1.1.9 2 2 2h3Zm0 0v7"/></svg>',
  };
  return icons[name] || "";
}

async function apiFetch(url, options = {}) {
  const headers = { ...(options.headers || {}) };
  if (options.body && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }
  const method = (options.method || "GET").toUpperCase();
  if (state.csrfToken && ["POST", "PUT", "PATCH", "DELETE"].includes(method)) {
    headers["X-CSRF-Token"] = state.csrfToken;
  }
  return fetch(url, { ...options, headers, credentials: "same-origin" });
}

// --------------------------------------------------------------------------
// Initialization & Theme
// --------------------------------------------------------------------------

function initTheme() {
  const saved = localStorage.getItem("theme");
  const prefersDark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
  const theme = saved || (prefersDark ? "dark" : "light");
  applyTheme(theme);
}

function applyTheme(theme) {
  document.documentElement.setAttribute("data-theme", theme);
  localStorage.setItem("theme", theme);
  const isDark = theme === "dark";
  el("theme-icon-moon").classList.toggle("hidden", isDark);
  el("theme-icon-sun").classList.toggle("hidden", !isDark);
}

async function init() {
  initTheme();
  bindEvents();

  const [metaRes, authRes] = await Promise.all([
    apiFetch("/api/metadata"),
    apiFetch("/api/auth/me"),
  ]);

  if (metaRes.ok) {
    state.metadata = await metaRes.json();
    setupFormMetadata();
  }

  if (authRes.ok) {
    const authData = await authRes.json();
    setAuthState(authData.user, authData.csrf_token);
  }

  updateBudgetWarning();
  updateStepperButtons();
  updateSaveButtonState();
}

function setupFormMetadata() {
  const cities = state.metadata.starting_cities || [];
  if (cities.length && !cities.includes(state.selectedStartCity)) {
    state.selectedStartCity = cities[0];
  }
  el("start-city-search").value = state.selectedStartCity;
  renderCityOptions(cities);

  const destSelect = el("preferred-dest");
  state.metadata.destinations.forEach((dest) => {
    const opt = document.createElement("option");
    opt.value = dest;
    opt.textContent = dest;
    destSelect.appendChild(opt);
  });

  renderInterestChips();
}

// --------------------------------------------------------------------------
// Searchable Starting City Combobox
// --------------------------------------------------------------------------

function renderCityOptions(filteredCities) {
  const listbox = el("start-city-listbox");
  if (!filteredCities.length) {
    listbox.innerHTML = `<li class="combobox-empty">No matching cities</li>`;
    return;
  }
  listbox.innerHTML = filteredCities
    .map((city, idx) => {
      const isSelected = city === state.selectedStartCity;
      const isActive = idx === state.comboboxActiveIndex;
      return `<li class="combobox-option ${isSelected ? "selected" : ""} ${isActive ? "active" : ""}" role="option" aria-selected="${isSelected}" data-city="${escapeHtml(city)}">${escapeHtml(city)}</li>`;
    })
    .join("");
}

function openCombobox(filterText = "") {
  const cities = state.metadata?.starting_cities || [];
  const q = filterText.trim().toLowerCase();
  const filtered = q ? cities.filter((c) => c.toLowerCase().includes(q)) : cities;
  state.comboboxActiveIndex = filtered.length ? 0 : -1;
  renderCityOptions(filtered);
  el("start-city-listbox").classList.remove("hidden");
  el("start-city-search").setAttribute("aria-expanded", "true");
}

function closeCombobox() {
  el("start-city-listbox").classList.add("hidden");
  el("start-city-search").setAttribute("aria-expanded", "false");
  state.comboboxActiveIndex = -1;
}

function selectStartCity(city) {
  state.selectedStartCity = city;
  el("start-city-search").value = city;
  clearFieldError("err-start-city");
  closeCombobox();
}

// --------------------------------------------------------------------------
// Interest Chips (Min 1, Max 3)
// --------------------------------------------------------------------------

function renderInterestChips() {
  const grid = el("interests-grid");
  grid.innerHTML = "";
  (state.metadata?.interests || []).forEach((interest) => {
    const selected = state.selectedInterests.has(interest);
    const chip = document.createElement("button");
    chip.type = "button";
    chip.className = `chip ${selected ? "selected" : ""}`;
    chip.setAttribute("aria-pressed", String(selected));
    chip.innerHTML = `${selected ? svgIcon("check") : ""}<span>${escapeHtml(interest)}</span>`;
    chip.addEventListener("click", () => toggleInterest(interest));
    grid.appendChild(chip);
  });
}

function toggleInterest(interest) {
  if (state.selectedInterests.has(interest)) {
    state.selectedInterests.delete(interest);
    clearFieldError("err-interests");
  } else {
    if (state.selectedInterests.size >= 3) {
      showFieldError("err-interests", "You can select up to 3 interests.");
      return;
    }
    state.selectedInterests.add(interest);
    clearFieldError("err-interests");
  }
  renderInterestChips();
}

// --------------------------------------------------------------------------
// Budget, Steppers & Inline Validation
// --------------------------------------------------------------------------

function parseBudgetValue() {
  const raw = el("budget").value.replace(/,/g, "").trim();
  if (!raw || !/^\d+$/.test(raw)) return NaN;
  return Number(raw);
}

function formatBudgetInput() {
  const val = parseBudgetValue();
  if (!Number.isNaN(val)) {
    el("budget").value = val.toLocaleString("en-IN");
  }
}

function updateBudgetWarning() {
  const budget = parseBudgetValue();
  const days = Number(el("days").value) || 0;
  const travellers = Number(el("travellers").value) || 0;
  const warnEl = el("budget-warning");

  if (!Number.isNaN(budget) && budget >= 1000 && days >= 1 && travellers >= 1) {
    const perPersonPerDay = budget / (days * travellers);
    if (perPersonPerDay < 1500) {
      warnEl.textContent = `Budget may be tight for ${days} day(s) and ${travellers} traveller(s) (~₹${Math.round(perPersonPerDay).toLocaleString("en-IN")}/person/day).`;
      warnEl.classList.remove("hidden");
      return;
    }
  }
  warnEl.classList.add("hidden");
}

function updateStepperButtons() {
  const days = Number(el("days").value);
  const travellers = Number(el("travellers").value);
  el("days-dec").disabled = days <= 1;
  el("days-inc").disabled = days >= 14;
  el("travellers-dec").disabled = travellers <= 1;
  el("travellers-inc").disabled = travellers >= 20;
}

function showFieldError(id, msg) {
  const node = el(id);
  if (!node) return;
  node.textContent = msg;
  node.classList.remove("hidden");
}

function clearFieldError(id) {
  const node = el(id);
  if (!node) return;
  node.textContent = "";
  node.classList.add("hidden");
}

function validateTripForm() {
  let valid = true;
  clearFieldError("err-start-city");
  clearFieldError("err-budget");
  clearFieldError("err-days");
  clearFieldError("err-travellers");
  clearFieldError("err-interests");

  const cities = state.metadata?.starting_cities || [];
  const typedCity = el("start-city-search").value.trim();
  const matchedCity = cities.find((c) => c.toLowerCase() === typedCity.toLowerCase());
  if (!matchedCity) {
    showFieldError("err-start-city", "Please choose a starting city from the list.");
    valid = false;
  } else {
    state.selectedStartCity = matchedCity;
    el("start-city-search").value = matchedCity;
  }

  const budget = parseBudgetValue();
  if (Number.isNaN(budget) || budget < 1000) {
    showFieldError("err-budget", "Enter a valid budget of at least ₹1,000.");
    valid = false;
  }

  const days = Number(el("days").value);
  if (!Number.isInteger(days) || days < 1 || days > 14) {
    showFieldError("err-days", "Days must be between 1 and 14.");
    valid = false;
  }

  const travellers = Number(el("travellers").value);
  if (!Number.isInteger(travellers) || travellers < 1 || travellers > 20) {
    showFieldError("err-travellers", "Travellers must be between 1 and 20.");
    valid = false;
  }

  if (state.selectedInterests.size < 1 || state.selectedInterests.size > 3) {
    showFieldError("err-interests", "Select between 1 and 3 interests.");
    valid = false;
  }

  return valid;
}

// --------------------------------------------------------------------------
// Event Binding
// --------------------------------------------------------------------------

function bindEvents() {
  el("btn-theme-toggle").addEventListener("click", () => {
    const current = document.documentElement.getAttribute("data-theme") || "light";
    applyTheme(current === "dark" ? "light" : "dark");
  });

  // Combobox events
  const cityInput = el("start-city-search");
  cityInput.addEventListener("focus", () => openCombobox(""));
  cityInput.addEventListener("input", () => openCombobox(cityInput.value));
  cityInput.addEventListener("keydown", (e) => {
    const items = Array.from(el("start-city-listbox").querySelectorAll(".combobox-option"));
    if (e.key === "ArrowDown") {
      e.preventDefault();
      if (el("start-city-listbox").classList.contains("hidden")) openCombobox(cityInput.value);
      state.comboboxActiveIndex = Math.min(items.length - 1, state.comboboxActiveIndex + 1);
      items.forEach((item, idx) => item.classList.toggle("active", idx === state.comboboxActiveIndex));
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      state.comboboxActiveIndex = Math.max(0, state.comboboxActiveIndex - 1);
      items.forEach((item, idx) => item.classList.toggle("active", idx === state.comboboxActiveIndex));
    } else if (e.key === "Enter" && !el("start-city-listbox").classList.contains("hidden")) {
      if (items[state.comboboxActiveIndex]) {
        e.preventDefault();
        selectStartCity(items[state.comboboxActiveIndex].dataset.city);
      }
    } else if (e.key === "Escape") {
      closeCombobox();
    }
  });

  el("start-city-toggle").addEventListener("click", () => {
    const isHidden = el("start-city-listbox").classList.contains("hidden");
    if (isHidden) {
      cityInput.focus();
      openCombobox("");
    } else {
      closeCombobox();
    }
  });

  el("start-city-listbox").addEventListener("click", (e) => {
    const opt = e.target.closest(".combobox-option");
    if (opt) selectStartCity(opt.dataset.city);
  });

  document.addEventListener("click", (e) => {
    if (!e.target.closest("#start-city-combobox")) {
      closeCombobox();
    }
    if (!e.target.closest("#account-menu-wrap")) {
      el("account-dropdown").classList.add("hidden");
      el("btn-account-menu").setAttribute("aria-expanded", "false");
    }
  });

  // Budget formatting & live warning
  el("budget").addEventListener("input", () => {
    clearFieldError("err-budget");
    updateBudgetWarning();
  });
  el("budget").addEventListener("blur", formatBudgetInput);

  // Days & Travellers steppers
  const adjustStepper = (inputId, delta, min, max) => {
    const input = el(inputId);
    const next = Math.max(min, Math.min(max, (Number(input.value) || min) + delta));
    input.value = next;
    updateStepperButtons();
    updateBudgetWarning();
  };

  el("days-dec").addEventListener("click", () => adjustStepper("days", -1, 1, 14));
  el("days-inc").addEventListener("click", () => adjustStepper("days", 1, 1, 14));
  el("travellers-dec").addEventListener("click", () => adjustStepper("travellers", -1, 1, 20));
  el("travellers-inc").addEventListener("click", () => adjustStepper("travellers", 1, 1, 20));

  el("days").addEventListener("input", () => { updateStepperButtons(); updateBudgetWarning(); });
  el("travellers").addEventListener("input", () => { updateStepperButtons(); updateBudgetWarning(); });

  // Form submit
  el("trip-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    await generatePlan();
  });

  el("btn-retry-plan").addEventListener("click", () => generatePlan());

  // Tabs
  document.querySelectorAll(".tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      document.querySelectorAll(".tab").forEach((t) => {
        t.classList.remove("active");
        t.setAttribute("aria-selected", "false");
      });
      document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
      tab.classList.add("active");
      tab.setAttribute("aria-selected", "true");
      el(`tab-${tab.dataset.tab}`).classList.add("active");
      if (tab.dataset.tab === "routes" && state.leafletMap) {
        setTimeout(() => state.leafletMap.invalidateSize(), 60);
      }
    });
  });

  // Map / Graph toggle
  el("btn-view-map").addEventListener("click", () => {
    el("leaflet-map").classList.remove("hidden");
    el("route-graph").classList.add("hidden");
    el("btn-view-map").className = "btn btn-sm btn-primary";
    el("btn-view-graph").className = "btn btn-sm btn-ghost";
    if (state.leafletMap) setTimeout(() => state.leafletMap.invalidateSize(), 60);
  });

  el("btn-view-graph").addEventListener("click", () => {
    el("leaflet-map").classList.add("hidden");
    el("route-graph").classList.remove("hidden");
    el("btn-view-graph").className = "btn btn-sm btn-primary";
    el("btn-view-map").className = "btn btn-sm btn-ghost";
  });

  el("geocode-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const city = el("geocode-input").value.trim();
    if (!city || !state.leafletMap) return;
    const res = await apiFetch(`/api/geocode?city=${encodeURIComponent(city)}`);
    if (!res.ok) return;
    const geo = await res.json();
    state.leafletMap.setView([geo.lat, geo.lng], 9);
    L.marker([geo.lat, geo.lng])
      .addTo(state.mapLayer)
      .bindPopup(`<strong>${escapeHtml(geo.city)}</strong><br/>${geo.lat.toFixed(4)}, ${geo.lng.toFixed(4)}<br/><small>Source: ${escapeHtml(geo.source)}</small>`)
      .openPopup();
  });

  // Chat
  el("chat-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const input = el("chat-input");
    const msg = input.value.trim();
    if (!msg) return;
    input.value = "";
    await sendChatMessage(msg);
  });

  el("quick-replies").addEventListener("click", async (e) => {
    const chip = e.target.closest(".quick-chip");
    if (!chip || !state.currentPlan) return;
    await sendChatMessage(chip.dataset.q);
  });

  // Save & Saved Trips
  el("btn-save-trip").addEventListener("click", handleSaveTripClick);
  el("btn-saved-drawer").addEventListener("click", handleSavedDrawerClick);
  el("btn-close-saved").addEventListener("click", () => el("saved-modal").classList.add("hidden"));
  el("btn-close-save-title").addEventListener("click", () => el("save-title-modal").classList.add("hidden"));
  el("btn-cancel-save-title").addEventListener("click", () => el("save-title-modal").classList.add("hidden"));

  el("save-title-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!state.currentPlan) return;
    const title = el("save-trip-title-input").value.trim();
    const res = await apiFetch("/api/trips", {
      method: "POST",
      body: JSON.stringify({ title, trip: state.currentPlan }),
    });
    if (res.status === 401) {
      el("save-title-modal").classList.add("hidden");
      openAuthModal("login", "Log in to save this trip.", "save");
      return;
    }
    if (res.ok) {
      el("save-title-modal").classList.add("hidden");
      await refreshSavedCount();
      appendChatMsg(`Saved "${title || state.currentPlan.destination}" to your Saved Trips.`, "bot");
    }
  });

  // Auth modals & forms
  el("btn-open-login").addEventListener("click", () => openAuthModal("login"));
  el("btn-open-signup").addEventListener("click", () => openAuthModal("signup"));
  el("btn-close-auth").addEventListener("click", () => el("auth-modal").classList.add("hidden"));

  el("btn-switch-signup").addEventListener("click", () => switchAuthView("signup"));
  el("btn-switch-login").addEventListener("click", () => switchAuthView("login"));
  el("btn-switch-forgot").addEventListener("click", () => switchAuthView("forgot"));
  el("btn-switch-reset-token").addEventListener("click", () => switchAuthView("reset"));
  el("btn-back-login-1").addEventListener("click", () => switchAuthView("login"));
  el("btn-back-login-2").addEventListener("click", () => switchAuthView("login"));

  el("signup-password").addEventListener("input", updatePasswordStrength);
  el("login-form").addEventListener("submit", handleLoginSubmit);
  el("signup-form").addEventListener("submit", handleSignupSubmit);
  el("forgot-form").addEventListener("submit", handleForgotSubmit);
  el("reset-form").addEventListener("submit", handleResetSubmit);

  // Account menu & settings
  el("btn-account-menu").addEventListener("click", () => {
    const dd = el("account-dropdown");
    const isHidden = dd.classList.contains("hidden");
    dd.classList.toggle("hidden", !isHidden);
    el("btn-account-menu").setAttribute("aria-expanded", String(isHidden));
  });

  el("btn-logout").addEventListener("click", handleLogout);
  el("btn-account-settings").addEventListener("click", () => {
    el("account-dropdown").classList.add("hidden");
    el("settings-name").textContent = state.user?.name || "";
    el("settings-email").textContent = state.user?.email || "";
    el("delete-account-password").value = "";
    clearFieldError("delete-account-error");
    el("settings-modal").classList.remove("hidden");
  });
  el("btn-close-settings").addEventListener("click", () => el("settings-modal").classList.add("hidden"));
  el("delete-account-form").addEventListener("submit", handleDeleteAccount);

  // Migration modal
  el("btn-migrate-skip").addEventListener("click", () => {
    clearLegacyStorage();
    el("migrate-modal").classList.add("hidden");
  });
  el("btn-migrate-confirm").addEventListener("click", importLegacyTrips);
}

// --------------------------------------------------------------------------
// Plan Generation
// --------------------------------------------------------------------------

async function generatePlan() {
  if (state.isGenerating) return;
  if (!validateTripForm()) return;

  const btn = el("btn-generate");
  const spinner = el("generate-spinner");
  const icon = el("generate-icon");
  const label = el("generate-label");
  const errBanner = el("plan-error-banner");

  errBanner.classList.add("hidden");
  state.isGenerating = true;
  btn.disabled = true;
  spinner.classList.remove("hidden");
  icon.classList.add("hidden");
  label.textContent = "Generating itinerary...";

  try {
    const payload = {
      start_city: state.selectedStartCity,
      preferred_destination: el("preferred-dest").value,
      budget: parseBudgetValue(),
      days: Number(el("days").value),
      travellers: Number(el("travellers").value),
      interests: Array.from(state.selectedInterests),
    };

    const res = await apiFetch("/api/plan", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) {
      el("plan-error-text").textContent = data.error || "Could not generate trip plan.";
      errBanner.classList.remove("hidden");
      return;
    }
    renderPlan(data);
  } catch (err) {
    el("plan-error-text").textContent = "Network error while generating your itinerary. Please try again.";
    errBanner.classList.remove("hidden");
  } finally {
    state.isGenerating = false;
    btn.disabled = false;
    spinner.classList.add("hidden");
    icon.classList.remove("hidden");
    label.textContent = "Generate Smart Itinerary";
  }
}

// --------------------------------------------------------------------------
// Rendering Results & Chat
// --------------------------------------------------------------------------

function updateSaveButtonState() {
  const btn = el("btn-save-trip");
  const wrap = el("save-trip-wrap");
  if (state.currentPlan) {
    btn.disabled = false;
    btn.className = "btn btn-sm btn-primary";
    wrap.removeAttribute("data-tooltip");
  } else {
    btn.disabled = true;
    btn.className = "btn btn-sm btn-save-disabled";
    wrap.setAttribute("data-tooltip", "Generate a plan first");
  }
}

function activateChatArea(plan) {
  el("chat-placeholder").classList.add("hidden");
  el("chat-active-area").classList.remove("hidden");
  const badge = el("chat-status-badge");
  badge.textContent = "Ready";
  badge.className = "status-badge status-ready";

  const box = el("chat-messages");
  if (box.children.length === 0) {
    appendChatMsg(
      `Your ${plan.days}-day plan for ${plan.destination} is ready. Ask about your route, budget, Day 2, or tap a topic below.`,
      "bot"
    );
  }
}

function appendChatMsg(text, sender) {
  const box = el("chat-messages");
  const div = document.createElement("div");
  div.className = `msg ${sender}`;
  div.textContent = text;
  box.appendChild(div);
  box.scrollTop = box.scrollHeight;
  return div;
}

function showTypingIndicator() {
  const box = el("chat-messages");
  const div = document.createElement("div");
  div.className = "msg bot typing";
  div.innerHTML = `<span class="typing-dot"></span><span class="typing-dot"></span><span class="typing-dot"></span>`;
  box.appendChild(div);
  box.scrollTop = box.scrollHeight;
  return div;
}

async function sendChatMessage(msg) {
  appendChatMsg(msg, "user");
  const typingNode = showTypingIndicator();
  try {
    const res = await apiFetch("/api/chat", {
      method: "POST",
      body: JSON.stringify({ message: msg, trip_context: state.currentPlan }),
    });
    const data = await res.json();
    typingNode.remove();
    appendChatMsg(data.reply || "Sorry, I could not answer that right now.", "bot");
  } catch (err) {
    typingNode.remove();
    appendChatMsg("Unable to reach the assistant right now. Please try again.", "bot");
  }
}

function renderPlan(plan) {
  state.currentPlan = plan;
  el("empty-state").classList.add("hidden");
  el("results-view").classList.remove("hidden");
  updateSaveButtonState();
  activateChatArea(plan);

  const info = plan.destination_info;
  el("hero-region").textContent = `${info.region} • ${plan.pace}`;
  el("hero-title").innerHTML = `<span>${escapeHtml(plan.start_city)}</span> ${svgIcon("arrowRight")} <span>${escapeHtml(plan.destination)}</span>`;
  el("hero-tagline").textContent = info.tagline;
  el("hero-meta").innerHTML = `
    <span class="meta-pill">${svgIcon("calendar")} ${plan.days} Days</span>
    <span class="meta-pill">${svgIcon("users")} ${plan.travellers} Travellers</span>
    <span class="meta-pill">${svgIcon("sun")} ${escapeHtml(info.climate)}</span>
    <span class="meta-pill">${svgIcon("calendar")} Best: ${escapeHtml(info.best_season)}</span>
    <span class="meta-pill">${svgIcon("utensils")} Try: ${escapeHtml(info.local_dishes.join(", "))}</span>
  `;
  el("hero-tip").innerHTML = `<strong>Local Tip</strong><br/>${escapeHtml(info.tips)}`;

  renderItinerary(plan.itinerary);
  renderRoutes(plan);
  renderBudget(plan.budget);
  renderRecommendations(plan.recommendations);
}

function renderItinerary(itinerary) {
  el("itinerary-list").innerHTML = itinerary
    .map(
      (day) => `
      <div class="day-card">
        <div class="day-header">
          <div>
            <span class="day-badge">Day ${day.day}</span>
            <strong style="margin-left:8px;">${escapeHtml(day.theme)}</strong>
          </div>
          <span class="small muted">₹${Number(day.estimated_activity_cost).toLocaleString("en-IN")}/person</span>
        </div>
        ${day.activities
          .map(
            (act) => `
          <div class="activity-item">
            <div class="activity-top">
              <span><span class="slot-tag">[${escapeHtml(act.slot)}]</span>${escapeHtml(act.title)}</span>
              <span>${act.cost_per_person ? `₹${Number(act.cost_per_person).toLocaleString("en-IN")}` : "Free"}</span>
            </div>
            <div class="activity-desc">${escapeHtml(act.details)} • ${escapeHtml(act.category)}</div>
          </div>
        `
          )
          .join("")}
      </div>
    `
    )
    .join("");
}

function renderRoutes(plan) {
  const bfs = plan.bfs;
  const dfs = plan.dfs;
  const cheap = plan.cheapest;

  el("bfs-card").innerHTML = `
    <h3>${escapeHtml(bfs.algorithm)}</h3>
    <p class="small muted">Nodes explored (${bfs.nodes_explored}): ${escapeHtml(bfs.visited_order.join(" → "))}</p>
    ${
      bfs.route
        ? `<p style="margin-top:8px;"><strong>Path:</strong> ${escapeHtml(bfs.route.path.join(" → "))} (${bfs.route.total_distance_km} km, ${bfs.route.total_hours}h, ₹${bfs.route.cost_per_person.toLocaleString("en-IN")}/person)</p>` +
          bfs.route.legs
            .map((l) => `<div class="route-leg">${escapeHtml(l.from)} → ${escapeHtml(l.to)}: ${escapeHtml(l.mode)} (${l.hours}h, ₹${l.cost})</div>`)
            .join("")
        : "<p>No direct route found.</p>"
    }
  `;

  el("dfs-card").innerHTML = `
    <h3>${escapeHtml(dfs.algorithm)}</h3>
    <p class="small muted">Exploration trace (${dfs.nodes_explored} visits): ${escapeHtml(dfs.visited_order.slice(0, 10).join(" → "))}${dfs.visited_order.length > 10 ? "..." : ""}</p>
    ${(dfs.routes || [])
      .map(
        (r, i) => `
        <div class="route-leg">
          <strong>Option ${i + 1}:</strong> ${escapeHtml(r.path.join(" → "))}<br/>
          <span class="muted">${r.stops} stop(s) • ${r.total_distance_km} km • ₹${r.cost_per_person.toLocaleString("en-IN")}/person</span>
        </div>
      `
      )
      .join("")}
  `;

  el("cheapest-card").innerHTML = `
    <h3>${escapeHtml(cheap.algorithm)}</h3>
    ${
      cheap.route
        ? `<div class="route-leg"><strong>Lowest Fare Path:</strong> ${escapeHtml(cheap.route.path.join(" → "))}<br/><span class="muted">₹${cheap.route.cost_per_person.toLocaleString("en-IN")}/person • ${cheap.route.total_hours}h</span></div>`
        : "<p>Unavailable</p>"
    }
  `;

  drawGraph(plan.graph, bfs.route ? bfs.route.path : [], bfs.visited_order || []);
  renderLeafletMap(plan);
}

function renderLeafletMap(plan) {
  if (typeof L === "undefined") return;
  if (!state.leafletMap) {
    state.leafletMap = L.map("leaflet-map").setView([22.5, 78.9], 5);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
      maxZoom: 18,
    }).addTo(state.leafletMap);
    state.mapLayer = L.layerGroup().addTo(state.leafletMap);
  }

  state.mapLayer.clearLayers();
  const nodeMap = Object.fromEntries(
    (plan.graph.nodes || []).filter((n) => n.lat && n.lng).map((n) => [n.id, n])
  );

  (plan.graph.edges || []).forEach((e) => {
    const a = nodeMap[e.from];
    const b = nodeMap[e.to];
    if (a && b) {
      L.polyline([[a.lat, a.lng], [b.lat, b.lng]], {
        color: "#6B6258",
        weight: 1.5,
        opacity: 0.35,
        dashArray: "4 4",
      }).addTo(state.mapLayer);
    }
  });

  const routePoints = (plan.route_coords || []).map((c) => [c.lat, c.lng]);
  if (routePoints.length >= 2) {
    const line = L.polyline(routePoints, {
      color: "#0F766E",
      weight: 4,
      opacity: 0.95,
    }).addTo(state.mapLayer);
    state.leafletMap.fitBounds(line.getBounds(), { padding: [45, 45] });
  }

  const activeSet = new Set((plan.bfs_route && plan.bfs_route.path) || []);
  Object.values(nodeMap).forEach((n) => {
    const isRoute = activeSet.has(n.id);
    const marker = L.circleMarker([n.lat, n.lng], {
      radius: isRoute ? 8 : 5,
      color: isRoute ? "#0B5B55" : "#6B6258",
      fillColor: isRoute ? "#0F766E" : "#9E9589",
      fillOpacity: 0.95,
      weight: 2,
    }).addTo(state.mapLayer);
    marker.bindPopup(`<strong>${escapeHtml(n.id)}</strong>${isRoute ? "<br/>On active BFS route" : ""}`);
  });
}

function drawGraph(graph, activePath, visitedOrder) {
  const svg = el("route-graph");
  const isDark = document.documentElement.getAttribute("data-theme") === "dark";
  const nodeMap = Object.fromEntries(graph.nodes.map((n) => [n.id, n]));
  const pathPairs = new Set();
  for (let i = 0; i < activePath.length - 1; i++) {
    pathPairs.add(`${activePath[i]}|${activePath[i + 1]}`);
    pathPairs.add(`${activePath[i + 1]}|${activePath[i]}`);
  }
  const activeNodes = new Set(activePath);
  const visitedSet = new Set(visitedOrder);

  const edgeMuted = isDark ? "#4A453E" : "#D3C9BA";
  const nodeMuted = isDark ? "#6E675E" : "#9E9589";
  const textColor = isDark ? "#F4F1EA" : "#1F2933";
  const textMuted = isDark ? "#B8AFA4" : "#6B6258";
  const strokeRing = isDark ? "#1C1B19" : "#FAF7F2";

  let html = "";
  graph.edges.forEach((e) => {
    const a = nodeMap[e.from];
    const b = nodeMap[e.to];
    if (!a || !b) return;
    const isPath = pathPairs.has(`${e.from}|${e.to}`);
    html += `<line x1="${a.x}" y1="${a.y}" x2="${b.x}" y2="${b.y}" stroke="${isPath ? "#0F766E" : edgeMuted}" stroke-width="${isPath ? 3.5 : 1.5}" stroke-opacity="${isPath ? 1 : 0.8}" />`;
  });

  graph.nodes.forEach((n) => {
    const isPath = activeNodes.has(n.id);
    const isVisited = visitedSet.has(n.id);
    const fill = isPath ? "#0F766E" : isVisited ? "#5EEAD4" : nodeMuted;
    const r = isPath ? 9 : 6;
    html += `<circle cx="${n.x}" cy="${n.y}" r="${r}" fill="${fill}" stroke="${strokeRing}" stroke-width="2" />`;
    html += `<text x="${n.x + 11}" y="${n.y + 4}" fill="${isPath ? textColor : textMuted}" font-size="11" font-weight="${isPath ? "700" : "500"}">${escapeHtml(n.id)}</text>`;
  });

  svg.innerHTML = html;
}

function renderBudget(budget) {
  const b = budget.breakdown;
  const total = Math.max(1, b.total);
  const items = [
    { label: "Travel (Round-Trip)", val: b.travel },
    { label: "Accommodation", val: b.accommodation },
    { label: "Food & Dining", val: b.food },
    { label: "Activities & Sightseeing", val: b.activities },
  ];

  el("budget-summary-card").innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;">
      <div>
        <h3>Estimated Total: ₹${b.total.toLocaleString("en-IN")}</h3>
        <p class="small muted">Your Budget: ₹${budget.user_budget.toLocaleString("en-IN")} • ₹${b.per_person.toLocaleString("en-IN")}/person</p>
      </div>
      <span class="status-badge ${budget.within_budget ? "status-ready" : ""}" style="${budget.within_budget ? "" : "background:var(--danger-bg);color:var(--danger-text);border-color:var(--danger-border);"}">
        ${escapeHtml(budget.status_message)}
      </span>
    </div>
    <div class="budget-bars">
      ${items
        .map(
          (it) => `
        <div>
          <div class="bar-row-label"><span>${escapeHtml(it.label)}</span><strong>₹${it.val.toLocaleString("en-IN")}</strong></div>
          <div class="bar-track"><div class="bar-fill" style="width:${Math.round((it.val / total) * 100)}%"></div></div>
        </div>
      `
        )
        .join("")}
    </div>
  `;

  el("tier-comparisons").innerHTML = Object.values(budget.tier_comparisons)
    .map(
      (t) => `
      <div class="panel tier-card ${t.tier === budget.selected_tier ? "selected" : ""}">
        <h4 style="text-transform:capitalize;">${escapeHtml(t.tier)} Tier ${t.tier === budget.selected_tier ? "(Selected)" : ""}</h4>
        <p style="font-size:1.25rem;font-weight:700;margin:6px 0;">₹${t.total.toLocaleString("en-IN")}</p>
        <p class="small muted">Stay ₹${t.accommodation.toLocaleString("en-IN")} • Food ₹${t.food.toLocaleString("en-IN")}</p>
        <p class="small" style="margin-top:6px;color:${t.within_budget ? "var(--success-text)" : "var(--danger-text)"}">
          ${t.within_budget ? "Fits within budget" : "Exceeds budget"}
        </p>
      </div>
    `
    )
    .join("");
}

function renderRecommendations(recs) {
  el("recommendations-list").innerHTML = recs
    .map(
      (r, idx) => `
      <div class="panel">
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <h3>#${idx + 1} ${escapeHtml(r.name)}</h3>
          <span class="status-badge status-ready">${r.score}/100 Match</span>
        </div>
        <p class="small muted">${escapeHtml(r.region)} • ${escapeHtml(r.budget_tier)} • ${escapeHtml(r.prolog_engine)}</p>
        <p class="small" style="margin-top:6px;">Matched Interests: <strong>${escapeHtml(r.matched_interests.join(", ") || "General")}</strong></p>
        <ul class="rule-list">
          ${r.fired_rules.map((rule) => `<li>${escapeHtml(rule)}</li>`).join("")}
        </ul>
      </div>
    `
    )
    .join("");
}

// --------------------------------------------------------------------------
// Authentication & Private Saved Trips
// --------------------------------------------------------------------------

function setAuthState(user, csrfToken) {
  state.user = user || null;
  state.csrfToken = csrfToken || null;

  const isAuth = Boolean(state.user);
  el("auth-guest-actions").classList.toggle("hidden", isAuth);
  el("account-menu-wrap").classList.toggle("hidden", !isAuth);

  if (isAuth) {
    const display = state.user.name || state.user.email;
    el("account-display-name").textContent = display;
    el("account-dropdown-name").textContent = display;
    el("account-dropdown-email").textContent = state.user.email;
    refreshSavedCount();
    checkLegacyLocalStorageTrips();
  } else {
    el("saved-count").textContent = "0";
  }
}

function openAuthModal(view = "login", contextNote = "", pendingAction = null) {
  state.pendingAuthAction = pendingAction;
  const noteEl = el("auth-context-note");
  if (contextNote) {
    noteEl.textContent = contextNote;
    noteEl.classList.remove("hidden");
  } else {
    noteEl.classList.add("hidden");
  }
  switchAuthView(view);
  el("auth-modal").classList.remove("hidden");
}

function switchAuthView(view) {
  clearFieldError("auth-error");
  el("auth-success").classList.add("hidden");

  el("login-form").classList.toggle("hidden", view !== "login");
  el("signup-form").classList.toggle("hidden", view !== "signup");
  el("forgot-form").classList.toggle("hidden", view !== "forgot");
  el("reset-form").classList.toggle("hidden", view !== "reset");

  const titles = {
    login: "Log in",
    signup: "Create an account",
    forgot: "Reset password",
    reset: "Set new password",
  };
  el("auth-modal-title").textContent = titles[view] || "Account";
}

function updatePasswordStrength() {
  const pw = el("signup-password").value;
  const bar = el("strength-bar");
  const label = el("strength-label");
  let score = 0;
  if (pw.length >= 8) score++;
  if (/[A-Z]/.test(pw) && /[a-z]/.test(pw)) score++;
  if (/\d/.test(pw)) score++;
  if (/[^A-Za-z0-9]/.test(pw) || pw.length >= 12) score++;

  const levels = [
    { width: "0%", text: "At least 8 characters", color: "var(--muted)" },
    { width: "25%", text: "Weak — add numbers or mixed case", color: "var(--danger-text)" },
    { width: "50%", text: "Fair — could be stronger", color: "var(--warn-text)" },
    { width: "75%", text: "Good password", color: "var(--accent)" },
    { width: "100%", text: "Strong password", color: "var(--accent)" },
  ];
  const lvl = pw.length === 0 ? levels[0] : levels[Math.max(1, score)];
  bar.style.width = lvl.width;
  bar.style.backgroundColor = lvl.color;
  label.textContent = lvl.text;
}

async function handleLoginSubmit(e) {
  e.preventDefault();
  clearFieldError("auth-error");
  const email = el("login-email").value.trim();
  const password = el("login-password").value;

  const res = await apiFetch("/api/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
  const data = await res.json();
  if (!res.ok) {
    showFieldError("auth-error", data.error || "Invalid email or password.");
    return;
  }

  el("login-password").value = "";
  el("auth-modal").classList.add("hidden");
  setAuthState(data.user, data.csrf_token);
  resumePendingAuthAction();
}

async function handleSignupSubmit(e) {
  e.preventDefault();
  clearFieldError("auth-error");
  const name = el("signup-name").value.trim();
  const email = el("signup-email").value.trim();
  const password = el("signup-password").value;

  if (password.length < 8) {
    showFieldError("auth-error", "Password must be at least 8 characters long.");
    return;
  }

  const res = await apiFetch("/api/auth/signup", {
    method: "POST",
    body: JSON.stringify({ name, email, password }),
  });
  const data = await res.json();
  if (!res.ok) {
    showFieldError("auth-error", data.error || "Unable to create account.");
    return;
  }

  el("signup-password").value = "";
  el("auth-modal").classList.add("hidden");
  setAuthState(data.user, data.csrf_token);
  resumePendingAuthAction();
}

async function handleForgotSubmit(e) {
  e.preventDefault();
  clearFieldError("auth-error");
  const email = el("forgot-email").value.trim();
  const res = await apiFetch("/api/auth/forgot-password", {
    method: "POST",
    body: JSON.stringify({ email }),
  });
  const data = await res.json();
  el("auth-success").textContent = data.message || "If an account exists, reset instructions were issued.";
  el("auth-success").classList.remove("hidden");
}

async function handleResetSubmit(e) {
  e.preventDefault();
  clearFieldError("auth-error");
  const token = el("reset-token").value.trim();
  const password = el("reset-password").value;
  const res = await apiFetch("/api/auth/reset-password", {
    method: "POST",
    body: JSON.stringify({ token, password }),
  });
  const data = await res.json();
  if (!res.ok) {
    showFieldError("auth-error", data.error || "Could not reset password.");
    return;
  }
  switchAuthView("login");
  el("auth-success").textContent = data.message || "Password updated. You can now log in.";
  el("auth-success").classList.remove("hidden");
}

async function handleLogout() {
  await apiFetch("/api/auth/logout", { method: "POST" });
  el("account-dropdown").classList.add("hidden");
  el("saved-modal").classList.add("hidden");
  setAuthState(null, null);
}

async function handleDeleteAccount(e) {
  e.preventDefault();
  clearFieldError("delete-account-error");
  const password = el("delete-account-password").value;
  const res = await apiFetch("/api/auth/delete-account", {
    method: "POST",
    body: JSON.stringify({ password }),
  });
  const data = await res.json();
  if (!res.ok) {
    showFieldError("delete-account-error", data.error || "Could not delete account.");
    return;
  }
  el("settings-modal").classList.add("hidden");
  setAuthState(null, null);
}

function resumePendingAuthAction() {
  const action = state.pendingAuthAction;
  state.pendingAuthAction = null;
  if (action === "save" && state.currentPlan) {
    handleSaveTripClick();
  } else if (action === "saved") {
    openSavedModal();
  }
}

// --------------------------------------------------------------------------
// Saved Trips & LocalStorage Migration
// --------------------------------------------------------------------------

function handleSaveTripClick() {
  if (!state.currentPlan) return;
  if (!state.user) {
    openAuthModal("login", "Log in to save this trip to your private account.", "save");
    return;
  }
  const defaultTitle = `${state.currentPlan.days}-Day ${state.currentPlan.destination} from ${state.currentPlan.start_city}`;
  el("save-trip-title-input").value = defaultTitle;
  el("save-title-modal").classList.remove("hidden");
  el("save-trip-title-input").focus();
}

function handleSavedDrawerClick() {
  if (!state.user) {
    openAuthModal("login", "Log in to access your saved trips.", "saved");
    return;
  }
  openSavedModal();
}

async function refreshSavedCount() {
  if (!state.user) {
    el("saved-count").textContent = "0";
    return;
  }
  const res = await apiFetch("/api/trips");
  if (!res.ok) return;
  const data = await res.json();
  el("saved-count").textContent = (data.trips || []).length;
}

async function openSavedModal() {
  el("saved-modal").classList.remove("hidden");
  const list = el("saved-trips-list");
  list.innerHTML = `<p class="small muted">Loading saved trips...</p>`;

  const res = await apiFetch("/api/trips");
  if (res.status === 401) {
    el("saved-modal").classList.add("hidden");
    openAuthModal("login", "Please log in to view your saved trips.", "saved");
    return;
  }
  const data = await res.json();

  if (!data.trips || data.trips.length === 0) {
    list.innerHTML = `<p class="muted">No saved trips yet. Generate an itinerary and click "Save Trip".</p>`;
    return;
  }

  list.innerHTML = data.trips
    .map(
      (t) => `
      <div class="saved-item">
        <div>
          <strong>${escapeHtml(t.title)}</strong>
          <div class="small muted">${escapeHtml(t.start_city)} → ${escapeHtml(t.destination)} • ${t.days}d • ₹${Number(t.total_cost).toLocaleString("en-IN")} • ${escapeHtml(t.saved_at)}</div>
        </div>
        <div class="saved-item-actions">
          <button class="btn btn-sm btn-ghost" type="button" onclick="loadSavedTrip('${escapeHtml(t.id)}')">Load</button>
          <button class="btn btn-sm btn-danger" type="button" onclick="deleteSavedTrip('${escapeHtml(t.id)}')">Delete</button>
        </div>
      </div>
    `
    )
    .join("");
}

window.loadSavedTrip = async (id) => {
  const res = await apiFetch(`/api/trips/${encodeURIComponent(id)}`);
  if (!res.ok) return;
  const record = await res.json();
  renderPlan(record.trip);
  el("saved-modal").classList.add("hidden");
};

window.deleteSavedTrip = async (id) => {
  const res = await apiFetch(`/api/trips/${encodeURIComponent(id)}`, { method: "DELETE" });
  if (res.ok) {
    await refreshSavedCount();
    await openSavedModal();
  }
};

function findLegacyLocalStorageTrips() {
  const found = [];
  for (const key of LEGACY_STORAGE_KEYS) {
    try {
      const raw = localStorage.getItem(key);
      if (!raw) continue;
      const parsed = JSON.parse(raw);
      if (Array.isArray(parsed)) {
        parsed.forEach((item) => {
          if (item && typeof item === "object") found.push(item);
        });
      }
    } catch (_) {
      // Ignore malformed legacy entries
    }
  }
  return found;
}

function clearLegacyStorage() {
  for (const key of LEGACY_STORAGE_KEYS) {
    localStorage.removeItem(key);
  }
}

function checkLegacyLocalStorageTrips() {
  const legacy = findLegacyLocalStorageTrips();
  if (legacy.length > 0) {
    el("migrate-count").textContent = String(legacy.length);
    el("migrate-modal").classList.remove("hidden");
  }
}

async function importLegacyTrips() {
  const legacy = findLegacyLocalStorageTrips();
  if (legacy.length > 0) {
    await apiFetch("/api/trips/import", {
      method: "POST",
      body: JSON.stringify({ trips: legacy }),
    });
  }
  clearLegacyStorage();
  el("migrate-modal").classList.add("hidden");
  await refreshSavedCount();
}

init();
