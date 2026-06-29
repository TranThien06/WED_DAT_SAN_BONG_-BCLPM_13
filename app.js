/**
 * -------------------------------------------------------------
 * SPORTFIELD - PREMIUM FOOTBALL PITCH BOOKING FULL-STACK INTERACTION
 * -------------------------------------------------------------
 */

// GLOBAL APP STATE
let currentUser = null;
let currentToken = null;

let currentFilterType = "all";
let currentMaxPrice = 1500000;
let currentSearchArea = "all";
let currentSearchDate = "";
let currentSearchTime = "";

let bookingStadium = null;
let bookingFields = [];
let bookingServices = [];
let bookingSlots = [];
let selectedSlot = null;
let selectedServices = {}; // {service_id: quantity}

let activeDashboardTab = "bookings";
let activeRating = 5;

// INITIALIZE APP
document.addEventListener("DOMContentLoaded", () => {
  checkSession();
  setupDefaultDates();
  setupEventListeners();
  loadLocations();
  loadStadiums();
  loadMatchmakingPosts();
});

// SESSION HANDLING
function checkSession() {
  const userStr = localStorage.getItem("user");
  const token = localStorage.getItem("token");
  
  if (userStr && token) {
    currentUser = JSON.parse(userStr);
    currentToken = token;
    
    // Update Header UI
    document.getElementById("btnLoginBtn").style.display = "none";
    const userProfile = document.getElementById("userProfile");
    userProfile.style.display = "flex";
    document.getElementById("headerUserName").textContent = currentUser.full_name;
    document.getElementById("headerUserAvatar").src = currentUser.avatar || "https://images.unsplash.com/photo-1535713875002-d1d0cf377fde?auto=format&fit=crop&w=150&q=80";
  } else {
    currentUser = null;
    currentToken = null;
    document.getElementById("btnLoginBtn").style.display = "block";
    document.getElementById("userProfile").style.display = "none";
  }
}

function getAuthHeaders() {
  return currentToken ? { "Authorization": currentToken } : {};
}

// SETUP DEFAULT DATE
function setupDefaultDates() {
  const today = new Date();
  const yyyy = today.getFullYear();
  const mm = String(today.getMonth() + 1).padStart(2, '0');
  const dd = String(today.getDate()).padStart(2, '0');
  const formattedToday = `${yyyy}-${mm}-${dd}`;
  
  const searchDateInput = document.getElementById("searchDate");
  const bookingDateInput = document.getElementById("bookingDate");
  
  if (searchDateInput) {
    searchDateInput.value = formattedToday;
    searchDateInput.min = formattedToday;
  }
  if (bookingDateInput) {
    bookingDateInput.value = formattedToday;
    bookingDateInput.min = formattedToday;
  }
  currentSearchDate = formattedToday;
}

// FORMATTERS
function formatCurrency(amount) {
  return new Intl.NumberFormat('vi-VN', { style: 'currency', currency: 'VND' }).format(amount);
}

function formatCurrencyShort(amount) {
  if (amount >= 1000000) {
    return (amount / 1000000).toFixed(1) + " triệu ₫";
  }
  return (amount / 1000) + "k ₫";
}

function formatDateVietnamese(dateString) {
  if (!dateString) return "";
  const parts = dateString.split("-");
  return parts.length === 3 ? `${parts[2]}/${parts[1]}/${parts[0]}` : dateString;
}

// EVENT LISTENERS
function setupEventListeners() {
  // Scrolled Header Effect
  window.addEventListener("scroll", () => {
    const header = document.querySelector(".header");
    if (window.scrollY > 50) header.classList.add("scrolled");
    else header.classList.remove("scrolled");
  });

  // Mobile nav toggling
  const menuToggle = document.getElementById("menuToggle");
  const navMenu = document.getElementById("navMenu");
  if (menuToggle && navMenu) {
    menuToggle.addEventListener("click", () => {
      navMenu.classList.toggle("active");
    });
  }

  // --- Auth Modal controls ---
  const btnLoginBtn = document.getElementById("btnLoginBtn");
  const authModal = document.getElementById("authModal");
  const authClose = document.getElementById("authClose");
  const tabLogin = document.getElementById("tabLogin");
  const tabRegister = document.getElementById("tabRegister");
  const loginForm = document.getElementById("loginForm");
  const registerForm = document.getElementById("registerForm");

  if (btnLoginBtn && authModal) {
    btnLoginBtn.addEventListener("click", () => {
      authModal.classList.add("active");
      tabLogin.click();
    });
    authClose.addEventListener("click", () => authModal.classList.remove("active"));
  }

  tabLogin.addEventListener("click", () => {
    tabLogin.classList.add("active");
    tabRegister.classList.remove("active");
    loginForm.classList.add("active");
    registerForm.classList.remove("active");
  });

  tabRegister.addEventListener("click", () => {
    tabRegister.classList.add("active");
    tabLogin.classList.remove("active");
    registerForm.classList.add("active");
    loginForm.classList.remove("active");
  });

  loginForm.addEventListener("submit", handleLogin);
  registerForm.addEventListener("submit", handleRegister);
  document.getElementById("btnLogout").addEventListener("click", handleLogout);

  // --- Search Form Hero ---
  const searchForm = document.getElementById("searchForm");
  if (searchForm) {
    searchForm.addEventListener("submit", (e) => {
      e.preventDefault();
      currentSearchArea = document.getElementById("searchArea").value;
      currentSearchDate = document.getElementById("searchDate").value;
      currentSearchTime = document.getElementById("searchTime").value;
      
      document.getElementById("pitchListingSection").scrollIntoView({ behavior: "smooth" });
      loadStadiums();
    });
  }

  // --- Pitch Filter Tabs ---
  const filterBtns = document.querySelectorAll(".filter-btn");
  filterBtns.forEach(btn => {
    btn.addEventListener("click", () => {
      filterBtns.forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      currentFilterType = btn.getAttribute("data-filter");
      loadStadiums();
    });
  });

  // --- Price Range Slider ---
  const priceSlider = document.getElementById("priceSlider");
  const priceValDisplay = document.getElementById("priceValDisplay");
  if (priceSlider && priceValDisplay) {
    priceSlider.addEventListener("input", (e) => {
      const val = parseInt(e.target.value);
      currentMaxPrice = val;
      priceValDisplay.textContent = formatCurrencyShort(val);
      loadStadiums();
    });
  }

  // --- Booking Date change in modal ---
  const bookingDateInput = document.getElementById("bookingDate");
  if (bookingDateInput) {
    bookingDateInput.addEventListener("change", (e) => {
      if (bookingStadium) {
        fetchSlotsAvailability(bookingStadium.stadium_id, e.target.value);
      }
    });
  }

  // Booking Modal forms
  const modalForm = document.getElementById("modalForm");
  if (modalForm) {
    modalForm.addEventListener("submit", handleBookingSubmit);
  }
  document.getElementById("modalClose").addEventListener("click", () => {
    document.getElementById("bookingModal").classList.remove("active");
    document.body.style.overflow = "";
  });

  // --- User Profile Dropdown Toggle ---
  const userProfile = document.getElementById("userProfile");
  const userDropdown = document.getElementById("userDropdown");
  if (userProfile && userDropdown) {
    userProfile.addEventListener("click", (e) => {
      e.stopPropagation();
      userDropdown.classList.toggle("show");
    });
    // Stop propagation inside dropdown so clicking links triggers correctly
    userDropdown.addEventListener("click", (e) => {
      e.stopPropagation();
    });
    // Close dropdown when clicking anywhere else
    document.addEventListener("click", () => {
      userDropdown.classList.remove("show");
    });
  }

  // --- Dashboard Actions ---
  document.getElementById("btnShowDashboard").addEventListener("click", () => {
    if (userDropdown) userDropdown.classList.remove("show");
    if (currentUser) {
      openDashboard();
    }
  });
  const navLinkDashboard = document.getElementById("navLinkDashboard");
  if (navLinkDashboard) {
    navLinkDashboard.addEventListener("click", (e) => {
      e.preventDefault();
      if (currentUser) {
        openDashboard();
      } else {
        showToast("Yêu cầu đăng nhập", "Vui lòng đăng nhập để xem lịch sử đặt sân của bạn.", "warning");
        document.getElementById("btnLoginBtn").click();
      }
    });
  }
  document.getElementById("dashboardClose").addEventListener("click", () => {
    document.getElementById("dashboardModal").classList.remove("active");
  });

  // --- Reviews actions ---
  document.getElementById("reviewClose").addEventListener("click", () => {
    document.getElementById("reviewModal").classList.remove("active");
  });
  document.getElementById("reviewForm").addEventListener("submit", handleReviewSubmit);
  setupStarRatingInput();

  // --- Matchmaking actions ---
  document.getElementById("btnOpenMatchModal").addEventListener("click", openMatchPostModal);
  document.getElementById("matchPostClose").addEventListener("click", () => {
    document.getElementById("matchPostModal").classList.remove("active");
  });
  document.getElementById("matchPostForm").addEventListener("submit", handleMatchPostSubmit);
  document.getElementById("matchStadiumSelect").addEventListener("change", (e) => {
    loadFieldsForMatchPost(e.target.value);
  });
}

// SETUP STAR RATING INPUT
function setupStarRatingInput() {
  const stars = document.querySelectorAll("#ratingStarsInput .star-btn");
  stars.forEach(star => {
    star.addEventListener("click", (e) => {
      activeRating = parseInt(e.target.getAttribute("data-value"));
      stars.forEach(s => {
        const val = parseInt(s.getAttribute("data-value"));
        if (val <= activeRating) {
          s.classList.add("active");
        } else {
          s.classList.remove("active");
        }
      });
    });
  });
}

// TOAST SYSTEM
function showToast(title, message, type = "success") {
  const container = document.getElementById("toastContainer");
  if (!container) return;

  const toast = document.createElement("div");
  toast.className = `toast`;
  toast.style.borderLeftColor = type === "danger" ? "var(--color-danger)" : (type === "warning" ? "var(--color-warning)" : "var(--color-primary)");

  const icon = type === "danger" ? 
    `<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><circle cx="12" cy="12" r="10"></circle><line x1="15" y1="9" x2="9" y2="15"></line><line x1="9" y1="9" x2="15" y2="15"></line></svg>` : 
    `<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="20 6 9 17 4 12"></polyline></svg>`;

  toast.innerHTML = `
    <div class="toast-icon" style="background: ${type === 'danger' ? 'rgba(239, 68, 68, 0.1)' : 'rgba(16, 185, 129, 0.1)'}; color: ${type === 'danger' ? 'var(--color-danger)' : 'var(--color-primary)'}">
      ${icon}
    </div>
    <div class="toast-content">
      <div class="toast-title">${title}</div>
      <div class="toast-message">${message}</div>
    </div>
  `;

  container.appendChild(toast);
  setTimeout(() => toast.classList.add("show"), 50);
  setTimeout(() => {
    toast.classList.remove("show");
    setTimeout(() => toast.remove(), 400);
  }, 4000);
}

// API CLIENT REQUESTS
async function apiRequest(url, method = "GET", body = null, requireAuth = false) {
  const headers = { "Content-Type": "application/json" };
  if (requireAuth) {
    Object.assign(headers, getAuthHeaders());
  }
  
  const apiBase = "http://127.0.0.1:8000";
  const requestUrl = url.startsWith("/api") ? `${apiBase}${url}` : url;
  
  const options = { method, headers };
  if (body) {
    options.body = JSON.stringify(body);
  }
  
  try {
    const response = await fetch(requestUrl, options);
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.detail || "Đã xảy ra lỗi hệ thống");
    }
    return data;
  } catch (error) {
    showToast("Lỗi", error.message, "danger");
    throw error;
  }
}

// LOAD METADATA
async function loadLocations() {
  try {
    const locations = await apiRequest("/api/locations");
    const select = document.getElementById("searchArea");
    // Preserve "Tất cả"
    select.innerHTML = `<option value="all">Tất cả khu vực</option>`;
    locations.forEach(loc => {
      select.innerHTML += `<option value="${loc.district}">${loc.district}</option>`;
    });
    // Set default search values if matches
    if (currentSearchArea !== "all") {
      select.value = currentSearchArea;
    }
  } catch (e) {}
}

// AUTH HANDLERS
async function handleLogin(e) {
  e.preventDefault();
  const email = document.getElementById("loginEmail").value;
  const password = document.getElementById("loginPassword").value;
  
  try {
    const res = await apiRequest("/api/auth/login", "POST", { email, password });
    localStorage.setItem("user", JSON.stringify(res.user));
    localStorage.setItem("token", res.token);
    checkSession();
    document.getElementById("authModal").classList.remove("active");
    showToast("Thành công", res.message, "success");
    loadStadiums();
  } catch (e) {}
}

async function handleRegister(e) {
  e.preventDefault();
  const full_name = document.getElementById("regFullName").value;
  const email = document.getElementById("regEmail").value;
  const phone = document.getElementById("regPhone").value;
  const password = document.getElementById("regPassword").value;
  const role = document.getElementById("regRole").value;
  
  if (password.length < 6) {
    showToast("Yêu cầu mật khẩu", "Mật khẩu phải chứa ít nhất 6 ký tự.", "warning");
    return;
  }
  
  try {
    const res = await apiRequest("/api/auth/register", "POST", { full_name, email, phone, password, role });
    showToast("Thành công", "Đăng ký thành công! Hãy đăng nhập.", "success");
    // Switch to login tab
    document.getElementById("tabLogin").click();
    document.getElementById("loginEmail").value = email;
  } catch (e) {}
}

function handleLogout() {
  localStorage.removeItem("user");
  localStorage.removeItem("token");
  checkSession();
  showToast("Đã đăng xuất", "Hẹn gặp lại bạn!", "success");
  if (document.getElementById("dashboardModal").classList.contains("active")) {
    document.getElementById("dashboardModal").classList.remove("active");
  }
  loadStadiums();
}

// SEARCH & RENDER STADIUMS
async function loadStadiums() {
  const grid = document.getElementById("pitchGrid");
  if (!grid) return;
  
  grid.innerHTML = `<div style="grid-column: 1/-1; text-align: center; padding: 40px; color: var(--color-primary)">Đang tìm kiếm sân bóng...</div>`;
  
  try {
    const url = `/api/stadiums?area=${currentSearchArea}&type=${currentFilterType}&max_price=${currentMaxPrice}`;
    const stadiums = await apiRequest(url);
    
    grid.innerHTML = "";
    if (stadiums.length === 0) {
      grid.innerHTML = `
        <div class="no-results">
          <svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><circle cx="12" cy="12" r="10"></circle><line x1="8" y1="12" x2="16" y2="12"></line></svg>
          <h3>Không tìm thấy sân bóng nào</h3>
          <p>Vui lòng điều chỉnh lại bộ lọc hoặc thay đổi khu vực tìm kiếm của bạn.</p>
        </div>
      `;
      return;
    }
    
    stadiums.forEach(stadium => {
      const card = document.createElement("div");
      card.className = "pitch-card";
      
      const featuresHTML = stadium.features.slice(0, 3).map(feat => `
        <span class="feature-tag">
          <svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="20 6 9 17 4 12"></polyline></svg>
          ${feat}
        </span>
      `).join("");
      
      const typeBadges = stadium.types.map(t => `Sân ${t}`).join(" | ");

      card.innerHTML = `
        <div class="pitch-card-img-wrapper">
          <img class="pitch-card-img" src="${stadium.image}" alt="${stadium.name}" loading="lazy">
          <div class="pitch-card-img-overlay"></div>
          <span class="pitch-badge">${typeBadges}</span>
          <span class="pitch-area-badge">${stadium.area}</span>
        </div>
        <div class="pitch-card-content">
          <div class="pitch-header">
            <h3 class="pitch-title">${stadium.name}</h3>
            <div class="pitch-rating">
              <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="currentColor" style="color: #f59e0b">
                <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"></polygon>
              </svg>
              ${stadium.rating} <span>(${stadium.reviews})</span>
            </div>
          </div>
          <p style="font-size: 0.85rem; color: var(--color-text-muted); margin-bottom: 12px; line-height: 1.4;">${stadium.description}</p>
          <div class="pitch-features">
            ${featuresHTML}
          </div>
          
          <div class="pitch-footer">
            <div class="pitch-price-info">
              <span class="pitch-price-label">Giá cơ bản từ</span>
              <div class="pitch-price">${formatCurrency(stadium.price)}<span>/h</span></div>
            </div>
            <button class="btn btn-primary btn-book" onclick="openBookingFlow(${stadium.id})">Đặt Ngay</button>
          </div>
        </div>
      `;
      grid.appendChild(card);
    });
  } catch (e) {}
}

// BOOKING FLOW
async function openBookingFlow(stadiumId) {
  if (!currentUser) {
    showToast("Cần đăng nhập", "Vui lòng đăng nhập để thực hiện đặt sân.", "warning");
    document.getElementById("btnLoginBtn").click();
    return;
  }
  
  try {
    const details = await apiRequest(`/api/stadiums/${stadiumId}`);
    bookingStadium = details.stadium;
    bookingFields = details.fields;
    bookingServices = details.services;
    
    // Modal header updates
    document.getElementById("modalPitchName").textContent = bookingStadium.stadium_name;
    document.getElementById("modalPitchInfo").textContent = bookingStadium.address;
    document.getElementById("modalPitchImg").src = bookingStadium.thumbnail;
    
    // Set field type sizes badge representation
    const sizes = [...new Set(bookingFields.map(f => f.player_count))];
    document.getElementById("modalPitchTypeBadge").textContent = sizes.map(s => `Sân ${s}`).join(", ");
    
    // Default hourly price text representation
    let baseHourPrice = 600000;
    if (bookingFields.length > 0) {
      const firstFieldType = bookingFields[0].player_count;
      if (firstFieldType === 5) baseHourPrice = 450000;
      else if (firstFieldType === 11) baseHourPrice = 1100000;
    }
    document.getElementById("modalPitchPriceText").textContent = `Tiêu chuẩn từ ${formatCurrency(baseHourPrice)} / trận (90 phút)`;

    // Render utilities checkboxes
    const servicesContainer = document.getElementById("modalServicesContainer");
    servicesContainer.innerHTML = "";
    selectedServices = {};
    
    if (bookingServices.length === 0) {
      servicesContainer.innerHTML = `<p style="font-size: 0.82rem; color: var(--color-text-muted)">Không có dịch vụ đi kèm nào khả dụng.</p>`;
    } else {
      bookingServices.forEach(srv => {
        const row = document.createElement("div");
        row.className = "service-check-row";
        row.innerHTML = `
          <div class="service-check-info">
            <input type="checkbox" id="srv_${srv.service_id}" data-id="${srv.service_id}" class="srv-checkbox">
            <label for="srv_${srv.service_id}">${srv.service_name}</label>
            <span class="service-check-price">+${formatCurrency(srv.price)}</span>
          </div>
          <div class="service-check-qty" style="display: none;" id="qtyContainer_${srv.service_id}">
            <button type="button" class="qty-btn dec-qty" data-id="${srv.service_id}">-</button>
            <span class="qty-val" id="qtyVal_${srv.service_id}">1</span>
            <button type="button" class="qty-btn inc-qty" data-id="${srv.service_id}">+</button>
          </div>
        `;
        servicesContainer.appendChild(row);
      });
      
      // Add events to checkboxes
      document.querySelectorAll(".srv-checkbox").forEach(chk => {
        chk.addEventListener("change", (e) => {
          const sid = e.target.getAttribute("data-id");
          const qtyDiv = document.getElementById(`qtyContainer_${sid}`);
          if (e.target.checked) {
            qtyDiv.style.display = "flex";
            selectedServices[sid] = 1;
          } else {
            qtyDiv.style.display = "none";
            delete selectedServices[sid];
          }
          updateBillSummary();
        });
      });
      
      // Qty button click events
      document.querySelectorAll(".qty-btn").forEach(btn => {
        btn.addEventListener("click", (e) => {
          const sid = e.target.getAttribute("data-id");
          let currentQty = selectedServices[sid] || 1;
          if (e.target.classList.contains("inc-qty")) {
            currentQty++;
          } else if (e.target.classList.contains("dec-qty") && currentQty > 1) {
            currentQty--;
          }
          selectedServices[sid] = currentQty;
          document.getElementById(`qtyVal_${sid}`).textContent = currentQty;
          updateBillSummary();
        });
      });
    }

    // Default dates
    const dateInput = document.getElementById("bookingDate");
    const today = new Date().toISOString().split('T')[0];
    dateInput.value = today;
    dateInput.min = today;
    
    // Auto fill user data
    document.getElementById("customerName").value = currentUser.full_name;
    document.getElementById("customerPhone").value = currentUser.phone || "";
    document.getElementById("bookingNotes").value = "";
    
    selectedSlot = null;

    // Load available slots
    await fetchSlotsAvailability(bookingStadium.stadium_id, today);
    
    // Display booking modal
    const modal = document.getElementById("bookingModal");
    modal.classList.add("active");
    document.body.style.overflow = "hidden";
  } catch (e) {}
}

async function fetchSlotsAvailability(stadiumId, dateString) {
  const container = document.getElementById("slotsContainer");
  if (!container) return;
  
  container.innerHTML = `<p style="color: var(--color-primary); font-size: 0.9rem;">Đang tải danh sách khung giờ trống...</p>`;
  selectedSlot = null;
  updateBillSummary();
  
  try {
    const slots = await apiRequest(`/api/stadiums/${stadiumId}/slots?date=${dateString}`);
    bookingSlots = slots;
    container.innerHTML = "";
    
    if (slots.length === 0) {
      container.innerHTML = `<p style="color: var(--color-danger); font-size: 0.9rem;">Hôm nay sân không hoạt động.</p>`;
      return;
    }
    
    slots.forEach(slot => {
      const btn = document.createElement("button");
      btn.type = "button";
      
      if (slot.isBooked) {
        btn.className = "slot-btn booked";
        btn.disabled = true;
        btn.innerHTML = `
          <span class="slot-time">${slot.start} - ${slot.end}</span>
          <span class="slot-status-text">Hết sân</span>
        `;
      } else {
        btn.className = "slot-btn";
        
        let priceModText = "Giá tiêu chuẩn";
        if (slot.priceMod !== 1.0) {
          const percent = Math.round((slot.priceMod - 1.0) * 100);
          priceModText = percent > 0 ? `Phụ thu +${percent}%` : `Giảm giá ${Math.abs(percent)}%`;
        }
        
        btn.innerHTML = `
          <span class="slot-time">${slot.start} - ${slot.end}</span>
          <span class="slot-price-mod">${priceModText}</span>
        `;
        
        btn.addEventListener("click", () => {
          document.querySelectorAll(".slots-grid .slot-btn").forEach(b => b.classList.remove("selected"));
          btn.classList.add("selected");
          selectedSlot = slot;
          updateBillSummary();
        });
      }
      container.appendChild(btn);
    });
  } catch (e) {}
}

function updateBillSummary() {
  const summarySelectedSlots = document.getElementById("summarySelectedSlots");
  const summaryBasePrice = document.getElementById("summaryBasePrice");
  const summarySurcharge = document.getElementById("summarySurcharge");
  const summaryServicesPrice = document.getElementById("summaryServicesPrice");
  const summaryTotalAmount = document.getElementById("summaryTotalAmount");
  const summaryDepositAmount = document.getElementById("summaryDepositAmount");

  if (!selectedSlot) {
    summarySelectedSlots.textContent = "Chưa chọn khung giờ";
    summaryBasePrice.textContent = "0 ₫";
    summarySurcharge.textContent = "0 ₫";
    summaryServicesPrice.textContent = "0 ₫";
    summaryTotalAmount.textContent = "0 ₫";
    summaryDepositAmount.textContent = "0 ₫";
    return;
  }

  summarySelectedSlots.textContent = `${selectedSlot.start} - ${selectedSlot.end} (${selectedSlot.name})`;
  
  // Base price in database is roughly 675k/90min for sân 7, 525k/90min for sân 5, etc.
  // We'll calculate mock base price.
  let basePriceVal = 600000.0;
  if (bookingFields.length > 0) {
    // Choose first field type standard pricing representation
    const firstFieldType = bookingFields[0].player_count;
    if (firstFieldType === 5) basePriceVal = 450000.0;
    else if (firstFieldType === 11) basePriceVal = 1100000.0;
  }
  
  const slotMod = selectedSlot.priceMod;
  const actualCost = basePriceVal * slotMod;
  const surchargeVal = actualCost - basePriceVal;
  
  // Calculate services cost
  let servicesTotal = 0;
  for (const [sid, qty] of Object.entries(selectedServices)) {
    const srv = bookingServices.find(s => s.service_id === parseInt(sid));
    if (srv) {
      servicesTotal += srv.price * qty;
    }
  }

  const grandTotal = actualCost + servicesTotal;
  const deposit = grandTotal * 0.3;

  summaryBasePrice.textContent = formatCurrency(basePriceVal);
  summarySurcharge.textContent = (surchargeVal >= 0 ? "+" : "") + formatCurrency(surchargeVal);
  summaryServicesPrice.textContent = formatCurrency(servicesTotal);
  summaryTotalAmount.textContent = formatCurrency(grandTotal);
  summaryDepositAmount.textContent = formatCurrency(deposit);
}

async function handleBookingSubmit(e) {
  e.preventDefault();
  
  if (!selectedSlot) {
    showToast("Yêu cầu", "Bạn phải chọn một khung giờ còn trống để tiếp tục.", "danger");
    return;
  }
  
  const name = document.getElementById("customerName").value.trim();
  const phone = document.getElementById("customerPhone").value.trim();
  const date = document.getElementById("bookingDate").value;
  const note = document.getElementById("bookingNotes").value.trim();
  const methodElement = document.querySelector("input[name='paymentMethod']:checked");
  const payment_method = methodElement ? methodElement.value : "CASH";

  // Build service payload
  const servicesPayload = [];
  for (const [sid, qty] of Object.entries(selectedServices)) {
    servicesPayload.push({ service_id: parseInt(sid), quantity: qty });
  }
  
  const body = {
    stadium_id: bookingStadium.stadium_id,
    booking_date: date,
    slot_id: selectedSlot.id,
    payment_method: payment_method,
    note: note,
    services: servicesPayload
  };

  try {
    const res = await apiRequest("/api/bookings", "POST", body, true);
    
    // Close modal
    document.getElementById("bookingModal").classList.remove("active");
    document.body.style.overflow = "";
    
    // Show Toast
    showToast(
      "Đặt sân thành công! 🎉",
      `Mã booking: <strong>${res.booking_code}</strong>. Tổng cộng: ${formatCurrency(res.total_amount)}. Vui lòng chuẩn bị cọc ${formatCurrency(res.deposit_amount)}`,
      "success"
    );
    loadStadiums();
  } catch (err) {}
}

// DASHBOARD MODULES
function openDashboard() {
  const modal = document.getElementById("dashboardModal");
  modal.classList.add("active");
  
  document.getElementById("dashUserName").textContent = currentUser.full_name;
  document.getElementById("dashUserAvatar").src = currentUser.avatar;
  document.getElementById("dashUserRole").textContent = currentUser.role;
  
  // Render role specific sidebar links
  const sidebarNav = document.getElementById("dashNav");
  sidebarNav.innerHTML = "";
  
  if (currentUser.role === "CUSTOMER") {
    sidebarNav.innerHTML = `
      <button class="dash-nav-link active" onclick="switchDashboardTab('bookings', this)">Lịch sử đặt sân</button>
      <button class="dash-nav-link" onclick="switchDashboardTab('my_matches', this)">Cáp kèo của tôi</button>
      <button class="dash-nav-link" onclick="switchDashboardTab('profile', this)">Cập nhật thông tin</button>
    `;
    switchDashboardTab("bookings");
  } else if (currentUser.role === "MANAGER") {
    sidebarNav.innerHTML = `
      <button class="dash-nav-link active" onclick="switchDashboardTab('m_bookings', this)">Đơn đặt sân</button>
      <button class="dash-nav-link" onclick="switchDashboardTab('m_pitches', this)">Quản lý sân bóng</button>
      <button class="dash-nav-link" onclick="switchDashboardTab('m_reports', this)">Doanh thu & Thống kê</button>
      <button class="dash-nav-link" onclick="switchDashboardTab('profile', this)">Cập nhật thông tin</button>
    `;
    switchDashboardTab("m_bookings");
  } else if (currentUser.role === "ADMIN") {
    sidebarNav.innerHTML = `
      <button class="dash-nav-link active" onclick="switchDashboardTab('a_users', this)">Quản lý tài khoản</button>
      <button class="dash-nav-link" onclick="switchDashboardTab('profile', this)">Cập nhật thông tin</button>
    `;
    switchDashboardTab("a_users");
  }
}

function switchDashboardTab(tabName, element = null) {
  activeDashboardTab = tabName;
  if (element) {
    document.querySelectorAll(".dash-nav-link").forEach(b => b.classList.remove("active"));
    element.classList.add("active");
  }
  
  const content = document.getElementById("dashContent");
  content.innerHTML = `<div style="text-align: center; color: var(--color-primary)">Đang tải nội dung...</div>`;
  
  switch(tabName) {
    case "bookings":
      renderCustomerBookings(content);
      break;
    case "my_matches":
      renderCustomerMatches(content);
      break;
    case "profile":
      renderProfileForm(content);
      break;
    case "m_bookings":
      renderManagerBookings(content);
      break;
    case "m_pitches":
      renderManagerStadiums(content);
      break;
    case "m_reports":
      renderManagerReports(content);
      break;
    case "a_users":
      renderAdminUsers(content);
      break;
  }
}

// CUSTOMER SUBPANELS
async function renderCustomerBookings(container) {
  try {
    const list = await apiRequest("/api/customer/bookings", "GET", null, true);
    container.innerHTML = `
      <div class="dashboard-title-section">
        <h2>Lịch Sử Đặt Sân Của Bạn</h2>
      </div>
    `;
    
    if (list.length === 0) {
      container.innerHTML += `<p style="color: var(--color-text-muted)">Bạn chưa đặt trận đấu nào trên SportField.</p>`;
      return;
    }
    
    const wrapper = document.createElement("div");
    wrapper.className = "dash-table-wrapper";
    
    let rowsHTML = "";
    list.forEach(b => {
      const bCode = `SF-${b.booking_id.toString().padStart(5, '0')}`;
      const statusBadge = getStatusBadgeHTML(b.status);
      const payBadge = getPaymentBadgeHTML(b.payment_status);
      
      const isPending = b.status === "PENDING" || b.status === "CONFIRMED";
      const cancelBtn = isPending ? `<button class="btn btn-outline" style="padding: 4px 8px; font-size: 0.8rem; height: auto;" onclick="cancelBooking(${b.booking_id})">Hủy đặt</button>` : "";
      
      const isCompleted = b.status === "COMPLETED";
      const hasReviewed = b.is_reviewed > 0;
      const reviewBtn = (isCompleted && !hasReviewed) ? `<button class="btn btn-primary" style="padding: 4px 8px; font-size: 0.8rem; height: auto; margin-left: 8px;" onclick="openReviewModal(${b.stadium_id})">Đánh giá</button>` : (hasReviewed ? "<span style='font-size:0.8rem;color:var(--color-primary);'>Đã đánh giá</span>" : "");

      const srvText = b.services.map(s => `${s.service_name} (${s.quantity})`).join(", ") || "Không dùng";

      rowsHTML += `
        <tr>
          <td><strong>${bCode}</strong></td>
          <td>
            <div style="font-weight: 700; color: var(--color-text-main)">${b.stadium_name}</div>
            <div style="font-size: 0.8rem">${b.field_name}</div>
          </td>
          <td>
            <div>${formatDateVietnamese(b.booking_date)}</div>
            <div style="font-weight: 600">${b.start_time} - ${b.end_time}</div>
          </td>
          <td>
            <div>Tổng: ${formatCurrency(b.total_amount)}</div>
            <div style="font-size: 0.78rem; color: var(--color-warning);">Cọc: ${formatCurrency(b.deposit_amount)}</div>
          </td>
          <td><div style="font-size: 0.8rem; line-height: 1.3;">${srvText}</div></td>
          <td>${statusBadge}<br>${payBadge}</td>
          <td>
            ${cancelBtn}
            ${reviewBtn}
          </td>
        </tr>
      `;
    });
    
    wrapper.innerHTML = `
      <table class="dash-table">
        <thead>
          <tr>
            <th>Mã đơn</th>
            <th>Sân bóng</th>
            <th>Thời gian</th>
            <th>Thanh toán</th>
            <th>Dịch vụ kèm</th>
            <th>Trạng thái</th>
            <th>Thao tác</th>
          </tr>
        </thead>
        <tbody>
          ${rowsHTML}
        </tbody>
      </table>
    `;
    container.appendChild(wrapper);
  } catch (e) {}
}

async function cancelBooking(bid) {
  if (confirm("Bạn có chắc chắn muốn hủy lịch đặt sân bóng này? Toàn bộ tiện ích đặt kèm sẽ được khôi phục kho.")) {
    try {
      const res = await apiRequest(`/api/bookings/${bid}/cancel`, "PUT", null, true);
      showToast("Đã hủy đơn", res.message, "success");
      switchDashboardTab("bookings");
    } catch (e) {}
  }
}

function getStatusBadgeHTML(status) {
  if (status === "PENDING") return `<span class="status-badge pending">Chờ Duyệt</span>`;
  if (status === "CONFIRMED") return `<span class="status-badge confirmed">Đã Giữ Sân</span>`;
  if (status === "COMPLETED") return `<span class="status-badge completed">Thành Công</span>`;
  return `<span class="status-badge cancelled">Đã Hủy</span>`;
}

function getPaymentBadgeHTML(pstatus) {
  if (pstatus === "PENDING") return `<span style="font-size: 0.72rem; color: var(--color-warning); font-weight: 700;">Chưa thu cọc</span>`;
  if (pstatus === "SUCCESS") return `<span style="font-size: 0.72rem; color: var(--color-primary); font-weight: 700;">Đã thanh toán</span>`;
  return `<span style="font-size: 0.72rem; color: var(--color-danger); font-weight: 700;">Đã hoàn trả</span>`;
}

// PROFILE TAB
function renderProfileForm(container) {
  container.innerHTML = `
    <div class="dashboard-title-section">
      <h2>Cập Nhật Hồ Sơ Cá Nhân</h2>
    </div>
    <form id="profileForm" class="auth-form active" style="max-width: 480px; background: var(--bg-card); padding: 24px; border-radius: 12px; border: 1px solid var(--border-light)">
      <div class="form-group" style="margin-bottom:16px">
        <label class="form-label" for="profName">Họ và Tên</label>
        <input class="form-input" type="text" id="profName" value="${currentUser.full_name}" required>
      </div>
      <div class="form-group" style="margin-bottom:16px">
        <label class="form-label" for="profPhone">Số Điện Thoại</label>
        <input class="form-input" type="tel" id="profPhone" value="${currentUser.phone || ''}" required>
      </div>
      <div class="form-group" style="margin-bottom:20px">
        <label class="form-label" for="profAvatar">Đường dẫn ảnh đại diện (avatar URL)</label>
        <input class="form-input" type="text" id="profAvatar" value="${currentUser.avatar || ''}">
      </div>
      <button type="submit" class="btn btn-primary" style="width: 100%; height: 45px;">Lưu Thay Đổi</button>
    </form>
  `;
  
  document.getElementById("profileForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const full_name = document.getElementById("profName").value;
    const phone = document.getElementById("profPhone").value;
    const avatar = document.getElementById("profAvatar").value;
    
    try {
      const res = await apiRequest("/api/auth/me", "PUT", { full_name, phone, avatar }, true);
      showToast("Đã cập nhật", res.message, "success");
      
      // Update session storage
      currentUser.full_name = full_name;
      currentUser.phone = phone;
      currentUser.avatar = avatar || "https://images.unsplash.com/photo-1535713875002-d1d0cf377fde?auto=format&fit=crop&w=150&q=80";
      localStorage.setItem("user", JSON.stringify(currentUser));
      checkSession();
      openDashboard(); // Reload layout
    } catch (err) {}
  });
}

// REVIEWS
function openReviewModal(stadiumId) {
  document.getElementById("reviewStadiumId").value = stadiumId;
  document.getElementById("reviewComment").value = "";
  
  // Reset stars
  activeRating = 5;
  document.querySelectorAll("#ratingStarsInput .star-btn").forEach(s => s.classList.add("active"));
  
  document.getElementById("reviewModal").classList.add("active");
}

async function handleReviewSubmit(e) {
  e.preventDefault();
  const stadium_id = parseInt(document.getElementById("reviewStadiumId").value);
  const rating = activeRating;
  const comment = document.getElementById("reviewComment").value;
  
  try {
    const res = await apiRequest("/api/reviews", "POST", { stadium_id, rating, comment }, true);
    showToast("Đã đánh giá", res.message, "success");
    document.getElementById("reviewModal").classList.remove("active");
    switchDashboardTab("bookings");
    loadStadiums();
  } catch (err) {}
}

// MATCHMAKING FRONTEND & CUSTOMER
async function renderCustomerMatches(container) {
  // Simple rendering of custom match list or add team details
  container.innerHTML = `
    <div class="dashboard-title-section">
      <h2>Danh Sách Lịch Sử Cáp Kèo</h2>
      <button class="btn btn-primary" onclick="document.getElementById('dashboardModal').classList.remove('active'); document.getElementById('matchmakingSection').scrollIntoView({behavior: 'smooth'})">Tìm đối ngay trên trang chủ</button>
    </div>
    <p style="color: var(--color-text-muted); font-size: 0.9rem">Bạn có thể quản lý, chỉnh sửa hoặc đăng tin cáp kèo bóng trực tiếp tại trang chủ bằng tài khoản Khách Hàng của mình.</p>
  `;
}

async function loadMatchmakingPosts() {
  const grid = document.getElementById("matchGrid");
  if (!grid) return;
  grid.innerHTML = `<div style="grid-column:1/-1; text-align:center; color: var(--color-primary)">Đang tải tin ghép đối thủ...</div>`;
  
  try {
    const posts = await apiRequest("/api/find_matches");
    grid.innerHTML = "";
    
    if (posts.length === 0) {
      grid.innerHTML = `<div style="grid-column: 1/-1; text-align: center; color: var(--color-text-muted); padding: 30px;">Chưa có đội bóng nào đăng tin tìm đối thủ. Hãy là người đầu tiên!</div>`;
      return;
    }
    
    posts.forEach(post => {
      const card = document.createElement("div");
      card.className = "match-card";
      
      const isOwner = currentUser && currentUser.user_id === post.customer_id;
      const closeBtn = isOwner ? `<button class="btn btn-outline" style="padding:4px 8px; font-size:0.75rem; height:auto; border-color:var(--color-danger); color:var(--color-danger)" onclick="closeMatchPost(${post.post_id})">Đóng tin</button>` : "";
      const contactBtn = !isOwner ? `<a href="tel:${post.phone}" class="btn btn-primary" style="padding:4px 8px; font-size:0.75rem; height:auto; text-decoration:none; display:inline-block">Liên hệ đối: ${post.phone}</a>` : "";

      card.innerHTML = `
        <div class="match-card-header">
          <img class="match-team-logo" src="${post.avatar}" alt="Avatar">
          <div>
            <div class="match-team-name">${post.team_name}</div>
            <div class="match-poster-name">Đăng bởi: ${post.full_name}</div>
          </div>
        </div>
        <div class="match-card-body">
          "${post.content}"
          <div class="match-details-list">
            <div class="match-detail-item">
              <span class="match-detail-label">Sân bóng:</span>
              <span class="match-detail-val">${post.stadium_name} - ${post.type_name}</span>
            </div>
            <div class="match-detail-item">
              <span class="match-detail-label">Thời gian:</span>
              <span class="match-detail-val">${formatDateVietnamese(post.match_date)} (${post.start_time}-${post.end_time})</span>
            </div>
          </div>
        </div>
        <div class="match-card-footer">
          <span class="match-players-count">
            <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" style="margin-right:2px"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"></path><circle cx="9" cy="7" r="4"></circle><path d="M23 21v-2a4 4 0 0 0-3-3.87"></path><path d="M16 3.13a4 4 0 0 1 0 7.75"></path></svg>
            Thiếu ${post.required_players} người
          </span>
          <div>
            ${closeBtn}
            ${contactBtn}
          </div>
        </div>
      `;
      grid.appendChild(card);
    });
  } catch(e) {}
}

async function closeMatchPost(pid) {
  if (confirm("Bạn muốn đóng tin tìm kèo/giao hữu này? Tin sẽ biến mất khỏi bảng công khai.")) {
    try {
      const res = await apiRequest(`/api/find_matches/${pid}/close`, "PUT", null, true);
      showToast("Đã đóng tin", res.message, "success");
      loadMatchmakingPosts();
    } catch(e) {}
  }
}

async function openMatchPostModal() {
  if (!currentUser) {
    showToast("Đăng nhập", "Vui lòng đăng nhập để đăng tin cáp kèo.", "warning");
    document.getElementById("btnLoginBtn").click();
    return;
  }
  
  try {
    const stadiums = await apiRequest("/api/stadiums");
    const select = document.getElementById("matchStadiumSelect");
    select.innerHTML = `<option value="">-- Chọn Cụm Sân --</option>`;
    stadiums.forEach(s => {
      select.innerHTML += `<option value="${s.id}">${s.name}</option>`;
    });
    
    // Default date and standard fields list empty
    document.getElementById("matchFieldSelect").innerHTML = `<option value="">-- Trước tiên hãy chọn cụm sân --</option>`;
    
    const today = new Date().toISOString().split('T')[0];
    document.getElementById("matchDateInput").value = today;
    document.getElementById("matchDateInput").min = today;
    
    // Load default timeslots
    const slots = await apiRequest("/api/time_slots");
    const slotSelect = document.getElementById("matchSlotSelect");
    slotSelect.innerHTML = "";
    slots.forEach(s => {
      slotSelect.innerHTML += `<option value="${s.slot_id}">${s.start_time} - ${s.end_time}</option>`;
    });
    
    document.getElementById("matchPostModal").classList.add("active");
  } catch(e) {}
}

async function loadFieldsForMatchPost(stadiumId) {
  const select = document.getElementById("matchFieldSelect");
  if (!stadiumId) {
    select.innerHTML = `<option value="">-- Trước tiên hãy chọn cụm sân --</option>`;
    return;
  }
  try {
    const details = await apiRequest(`/api/stadiums/${stadiumId}`);
    select.innerHTML = "";
    details.fields.forEach(f => {
      select.innerHTML += `<option value="${f.field_id}">${f.field_name} (${f.type_name})</option>`;
    });
  } catch(e) {}
}

async function handleMatchPostSubmit(e) {
  e.preventDefault();
  const field_id = parseInt(document.getElementById("matchFieldSelect").value);
  const match_date = document.getElementById("matchDateInput").value;
  const slot_id = parseInt(document.getElementById("matchSlotSelect").value);
  const team_name = document.getElementById("matchTeamName").value.trim();
  const required_players = parseInt(document.getElementById("matchPlayers").value);
  const content = document.getElementById("matchContent").value.trim();
  
  if (!field_id) {
    showToast("Yêu cầu", "Hãy chọn một sân thi đấu cụ thể.", "danger");
    return;
  }
  
  const body = { field_id, match_date, slot_id, team_name, required_players, content };
  
  try {
    const res = await apiRequest("/api/find_matches", "POST", body, true);
    showToast("Đã đăng tin", res.message, "success");
    document.getElementById("matchPostModal").classList.remove("active");
    loadMatchmakingPosts();
  } catch (err) {}
}

// MANAGER SUBPANELS
async function renderManagerBookings(container) {
  try {
    const list = await apiRequest("/api/manager/bookings", "GET", null, true);
    container.innerHTML = `
      <div class="dashboard-title-section">
        <h2>Danh Sách Đơn Đặt Sân Của Khách Hàng</h2>
      </div>
    `;
    
    if (list.length === 0) {
      container.innerHTML += `<p style="color: var(--color-text-muted)">Không có lượt đặt sân nào cho cụm sân của bạn.</p>`;
      return;
    }
    
    const wrapper = document.createElement("div");
    wrapper.className = "dash-table-wrapper";
    
    let rowsHTML = "";
    list.forEach(b => {
      const bCode = `SF-${b.booking_id.toString().padStart(5, '0')}`;
      const statusBadge = getStatusBadgeHTML(b.status);
      const isPending = b.status === "PENDING";
      const isConfirmed = b.status === "CONFIRMED";
      
      let actionsHTML = "";
      if (isPending) {
        actionsHTML = `
          <button class="btn btn-primary" style="padding:4px 8px; font-size:0.75rem; height:auto" onclick="updateMBooking(${b.booking_id}, 'CONFIRMED')">Giữ Sân</button>
          <button class="btn btn-outline" style="padding:4px 8px; font-size:0.75rem; height:auto; color:var(--color-danger); border-color:var(--color-danger); margin-left:4px;" onclick="updateMBooking(${b.booking_id}, 'CANCELLED')">Hủy Lịch</button>
        `;
      } else if (isConfirmed) {
        actionsHTML = `
          <button class="btn btn-primary" style="padding:4px 8px; font-size:0.75rem; height:auto; background:#10b981; border-color:#10b981" onclick="updateMBooking(${b.booking_id}, 'COMPLETED')">Hoàn Thành</button>
          <button class="btn btn-outline" style="padding:4px 8px; font-size:0.75rem; height:auto; color:var(--color-danger); border-color:var(--color-danger); margin-left:4px;" onclick="updateMBooking(${b.booking_id}, 'CANCELLED')">Hủy Lịch</button>
        `;
      } else {
        actionsHTML = `<span style="font-size:0.8rem;color:var(--color-text-muted)">Không thể thao tác</span>`;
      }
      
      const srvText = b.services.map(s => `${s.service_name} (${s.quantity})`).join(", ") || "Không dùng";

      rowsHTML += `
        <tr>
          <td><strong>${bCode}</strong></td>
          <td>
            <div style="font-weight: 700; color: var(--color-text-main)">${b.customer_name}</div>
            <div style="font-size: 0.8rem">${b.customer_phone}</div>
          </td>
          <td>
            <div style="font-weight: 700; color: var(--color-text-main)">${b.stadium_name}</div>
            <div style="font-size: 0.8rem">${b.field_name}</div>
          </td>
          <td>
            <div>${formatDateVietnamese(b.booking_date)}</div>
            <div style="font-weight: 600">${b.start_time} - ${b.end_time}</div>
          </td>
          <td>${formatCurrency(b.total_amount)}</td>
          <td><div style="font-size: 0.8rem; line-height: 1.3">${srvText}</div></td>
          <td>${statusBadge}</td>
          <td>${actionsHTML}</td>
        </tr>
      `;
    });
    
    wrapper.innerHTML = `
      <table class="dash-table">
        <thead>
          <tr>
            <th>Mã đơn</th>
            <th>Khách hàng</th>
            <th>Sân đấu</th>
            <th>Thời gian</th>
            <th>Tổng tiền</th>
            <th>Dịch vụ</th>
            <th>Trạng thái</th>
            <th>Thao tác quản lý</th>
          </tr>
        </thead>
        <tbody>
          ${rowsHTML}
        </tbody>
      </table>
    `;
    container.appendChild(wrapper);
  } catch (e) {}
}

async function updateMBooking(bid, newStatus) {
  try {
    const res = await apiRequest(`/api/manager/bookings/${bid}`, "PUT", { status: newStatus }, true);
    showToast("Thành công", res.message, "success");
    switchDashboardTab("m_bookings");
  } catch (e) {}
}

// MANAGER STADIUMS & FIELDS & SERVICES
async function renderManagerStadiums(container) {
  try {
    const list = await apiRequest("/api/manager/stadiums", "GET", null, true);
    container.innerHTML = `
      <div class="dashboard-title-section">
        <h2>Hệ Thống Cụm Sân Bóng Của Bạn</h2>
        <button class="btn btn-primary" onclick="openAddStadiumForm()">Thêm Cụm Sân Bóng Mới</button>
      </div>
      <div id="managerStadiumsList"></div>
    `;
    
    const listDiv = document.getElementById("managerStadiumsList");
    if (list.length === 0) {
      listDiv.innerHTML = `<p style="color: var(--color-text-muted)">Bạn chưa sở hữu cụm sân nào. Hãy tạo cụm đầu tiên!</p>`;
      return;
    }
    
    list.forEach(std => {
      const stdCard = document.createElement("div");
      stdCard.style.cssText = "background: var(--bg-card); border: 1px solid var(--border-light); border-radius: 12px; padding: 24px; margin-bottom: 24px;";
      
      const fieldsListHTML = std.fields.map(f => `
        <div style="display:flex; justify-content:space-between; padding:8px 0; border-bottom:1px solid rgba(255,255,255,0.02)">
          <span style="font-weight:600; color:var(--color-text-main)">${f.field_name}</span>
          <span style="color:var(--color-primary)">${f.type_name}</span>
        </div>
      `).join("") || `<p style="font-size:0.85rem;color:var(--color-text-muted)">Chưa có sân đấu nhỏ nào. Hãy thêm để khách hàng có thể đặt lịch!</p>`;
      
      const servicesListHTML = std.services.map(s => `
        <div style="display:flex; justify-content:space-between; padding:8px 0; border-bottom:1px solid rgba(255,255,255,0.02)">
          <span>${s.service_name}</span>
          <span style="font-weight:700;color:var(--color-primary)">${formatCurrency(s.price)} <span style="font-size:0.75rem;color:var(--color-text-muted)">(Kho: ${s.stock_quantity})</span></span>
        </div>
      `).join("") || `<p style="font-size:0.85rem;color:var(--color-text-muted)">Chưa có dịch vụ tiện ích nào.</p>`;

      stdCard.innerHTML = `
        <div style="display:flex; gap:20px; flex-wrap:wrap; margin-bottom:20px;">
          <img src="${std.thumbnail}" style="width:120px; height:90px; border-radius:8px; object-fit:cover; border:1px solid var(--border-light)">
          <div style="flex-grow:1">
            <h3 style="margin-bottom:6px; color:var(--color-text-main); font-size:1.3rem;">${std.stadium_name}</h3>
            <p style="font-size:0.85rem; color:var(--color-text-muted); margin-bottom:6px">${std.address}</p>
            <p style="font-size:0.85rem; line-height:1.4">${std.description}</p>
          </div>
        </div>
        <div style="display:grid; grid-template-columns:1fr 1fr; gap:24px; border-top:1px solid var(--border-light); padding-top:16px;">
          <div>
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
              <h4 style="color:var(--color-text-main)">Sân đấu nhỏ (${std.fields.length})</h4>
              <button class="btn btn-outline" style="padding:4px 8px; font-size:0.78rem; height:auto" onclick="openAddFieldForm(${std.stadium_id})">+ Thêm sân đấu</button>
            </div>
            ${fieldsListHTML}
          </div>
          <div>
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
              <h4 style="color:var(--color-text-main)">Dịch vụ tiện ích (${std.services.length})</h4>
              <button class="btn btn-outline" style="padding:4px 8px; font-size:0.78rem; height:auto" onclick="openAddServiceForm(${std.stadium_id})">+ Thêm dịch vụ</button>
            </div>
            ${servicesListHTML}
          </div>
        </div>
      `;
      listDiv.appendChild(stdCard);
    });
  } catch (e) {}
}

function openAddStadiumForm() {
  const content = document.getElementById("dashContent");
  content.innerHTML = `
    <div class="dashboard-title-section">
      <h2>Thêm Mới Cụm Sân Bóng Kinh Doanh</h2>
      <button class="btn btn-outline" onclick="switchDashboardTab('m_pitches')">Quay lại</button>
    </div>
    <form id="addStadiumForm" style="max-width:550px; background:var(--bg-card); border:1px solid var(--border-light); border-radius:12px; padding:24px;">
      <div class="form-group" style="margin-bottom:12px">
        <label class="form-label">Tên Cụm Sân Bóng</label>
        <input class="form-input" id="mStdName" placeholder="Ví dụ: Sân Bóng Đại Học Bách Khoa" required>
      </div>
      <div style="display:grid; grid-template-columns:1fr 1fr; gap:12px; margin-bottom:12px">
        <div class="form-group">
          <label class="form-label">Quận/Huyện</label>
          <input class="form-input" id="mStdDistrict" placeholder="Ví dụ: Hai Bà Trưng" required>
        </div>
        <div class="form-group">
          <label class="form-label">Phường/Xã</label>
          <input class="form-input" id="mStdWard" placeholder="Ví dụ: Bách Khoa" required>
        </div>
      </div>
      <div class="form-group" style="margin-bottom:12px">
        <label class="form-label">Địa Chỉ Chi Tiết</label>
        <input class="form-input" id="mStdAddress" placeholder="Ví dụ: Số 1 Đại Cồ Việt, Bách Khoa" required>
      </div>
      <div class="form-group" style="margin-bottom:12px">
        <label class="form-label">Đường dẫn ảnh nền (Thumbnail URL)</label>
        <input class="form-input" id="mStdThumb" value="https://images.unsplash.com/photo-1529900748604-07564a03e7a6?auto=format&fit=crop&w=800&q=80">
      </div>
      <div class="form-group" style="margin-bottom:20px">
        <label class="form-label">Mô tả cụm sân</label>
        <textarea class="form-input" id="mStdDesc" rows="3" placeholder="Giới thiệu về chất lượng mặt cỏ, dịch vụ, bãi đỗ xe..."></textarea>
      </div>
      <button type="submit" class="btn btn-primary" style="width:100%; height:45px;">Tạo cụm sân</button>
    </form>
  `;
  
  document.getElementById("addStadiumForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const stadium_name = document.getElementById("mStdName").value.trim();
    const province = "Hà Nội";
    const district = document.getElementById("mStdDistrict").value.trim();
    const ward = document.getElementById("mStdWard").value.trim();
    const address = document.getElementById("mStdAddress").value.trim();
    const description = document.getElementById("mStdDesc").value.trim();
    const thumbnail = document.getElementById("mStdThumb").value;
    
    try {
      const res = await apiRequest("/api/manager/stadiums", "POST", {
        stadium_name, province, district, ward, address, description, thumbnail
      }, true);
      showToast("Thành công", res.message, "success");
      switchDashboardTab("m_pitches");
    } catch(err) {}
  });
}

function openAddFieldForm(stadiumId) {
  const content = document.getElementById("dashContent");
  content.innerHTML = `
    <div class="dashboard-title-section">
      <h2>Thêm Sân Đấu Nhỏ Mới</h2>
      <button class="btn btn-outline" onclick="switchDashboardTab('m_pitches')">Quay lại</button>
    </div>
    <form id="addFieldForm" style="max-width:450px; background:var(--bg-card); border:1px solid var(--border-light); border-radius:12px; padding:24px;">
      <div class="form-group" style="margin-bottom:12px">
        <label class="form-label">Tên Sân Đấu</label>
        <input class="form-input" id="mFieldName" placeholder="Ví dụ: Sân A1" required>
      </div>
      <div class="form-group" style="margin-bottom:20px">
        <label class="form-label">Kích Cỡ Sân</label>
        <select class="form-input" id="mFieldType" required>
          <option value="1">Sân 5 người</option>
          <option value="2">Sân 7 người (Phổ biến)</option>
          <option value="3">Sân 11 người (Tiêu chuẩn)</option>
        </select>
      </div>
      <button type="submit" class="btn btn-primary" style="width:100%; height:45px;">Thêm sân đấu và cấu hình giá</button>
    </form>
  `;
  
  document.getElementById("addFieldForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const field_name = document.getElementById("mFieldName").value.trim();
    const type_id = parseInt(document.getElementById("mFieldType").value);
    
    try {
      const res = await apiRequest("/api/manager/fields", "POST", { stadium_id: stadiumId, field_name, type_id }, true);
      showToast("Thành công", res.message, "success");
      switchDashboardTab("m_pitches");
    } catch(err) {}
  });
}

function openAddServiceForm(stadiumId) {
  const content = document.getElementById("dashContent");
  content.innerHTML = `
    <div class="dashboard-title-section">
      <h2>Thêm Mới Dịch Vụ Cung Cấp Tại Sân</h2>
      <button class="btn btn-outline" onclick="switchDashboardTab('m_pitches')">Quay lại</button>
    </div>
    <form id="addServiceForm" style="max-width:450px; background:var(--bg-card); border:1px solid var(--border-light); border-radius:12px; padding:24px;">
      <div class="form-group" style="margin-bottom:12px">
        <label class="form-label">Tên Dịch Vụ / Tiện Ích</label>
        <input class="form-input" id="mSrvName" placeholder="Ví dụ: Thuê áo đấu số" required>
      </div>
      <div class="form-group" style="margin-bottom:12px">
        <label class="form-label">Đơn Giá (VND)</label>
        <input class="form-input" type="number" id="mSrvPrice" placeholder="Ví dụ: 20000" required>
      </div>
      <div class="form-group" style="margin-bottom:20px">
        <label class="form-label">Số lượng khả dụng trong kho</label>
        <input class="form-input" type="number" id="mSrvStock" placeholder="Ví dụ: 30" required>
      </div>
      <button type="submit" class="btn btn-primary" style="width:100%; height:45px;">Thêm dịch vụ tiện ích</button>
    </form>
  `;
  
  document.getElementById("addServiceForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const service_name = document.getElementById("mSrvName").value.trim();
    const price = parseFloat(document.getElementById("mSrvPrice").value);
    const stock_quantity = parseInt(document.getElementById("mSrvStock").value);
    
    try {
      const res = await apiRequest("/api/manager/services", "POST", { stadium_id: stadiumId, service_name, price, stock_quantity }, true);
      showToast("Thành công", res.message, "success");
      switchDashboardTab("m_pitches");
    } catch(err) {}
  });
}

// MANAGER REPORTS
async function renderManagerReports(container) {
  try {
    const data = await apiRequest("/api/manager/reports", "GET", null, true);
    
    const countPending = data.status_counts.PENDING || 0;
    const countConfirmed = data.status_counts.CONFIRMED || 0;
    const countCompleted = data.status_counts.COMPLETED || 0;
    
    container.innerHTML = `
      <div class="dashboard-title-section">
        <h2>Báo Cáo Doanh Thu & Công Suất Sân Bóng</h2>
      </div>
      
      <div class="dash-grid-stats">
        <div class="dash-stat-card">
          <span class="dash-stat-label">Doanh thu hoàn thành</span>
          <span class="dash-stat-val" style="color: #10b981">${formatCurrency(data.revenue)}</span>
        </div>
        <div class="dash-stat-card">
          <span class="dash-stat-label">Sân đang cọc giữ chỗ</span>
          <span class="dash-stat-val" style="color: #3b82f6">${countConfirmed} đơn</span>
        </div>
        <div class="dash-stat-card">
          <span class="dash-stat-label">Lịch chờ phê duyệt</span>
          <span class="dash-stat-val" style="color: #f59e0b">${countPending} đơn</span>
        </div>
      </div>
      
      <h3 style="color: var(--color-text-main); margin-bottom: 12px">Biểu Đồ Doanh Thu Theo Tháng (VND)</h3>
      <div class="svg-chart-container" id="revenueChartContainer"></div>
      
      <h3 style="color: var(--color-text-main); margin-bottom: 12px; margin-top:30px">Công Suất Đặt Lịch Theo Từng Sân Đấu</h3>
      <div class="dash-table-wrapper">
        <table class="dash-table">
          <thead>
            <tr>
              <th>Tên sân đấu nhỏ</th>
              <th>Số lượt đặt sân thành công</th>
            </tr>
          </thead>
          <tbody>
            ${data.field_usage.map(f => `
              <tr>
                <td><strong>${f.field_name}</strong></td>
                <td>${f.booking_count} lượt đặt</td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>
    `;
    
    drawRevenueChart(data.monthly_revenue);
  } catch(e) {}
}

function drawRevenueChart(monthlyData) {
  const container = document.getElementById("revenueChartContainer");
  if (!container) return;
  
  if (!monthlyData || monthlyData.length === 0) {
    container.innerHTML = `<p style="text-align:center; padding-top:80px; color:var(--color-text-muted)">Không có dữ liệu doanh thu tháng để vẽ biểu đồ.</p>`;
    return;
  }
  
  const w = container.clientWidth - 32;
  const h = 200;
  
  // Find max value
  const maxVal = Math.max(...monthlyData.map(d => d.total), 1000000);
  
  // Generate bars
  const barWidth = Math.floor(w / (monthlyData.length * 2));
  const spacing = barWidth;
  
  let svgContent = `<svg width="100%" height="100%" viewBox="0 0 ${w} ${h}">`;
  
  monthlyData.forEach((d, idx) => {
    const valHeight = Math.floor((d.total / maxVal) * (h - 60));
    const x = idx * (barWidth + spacing) + spacing;
    const y = h - 40 - valHeight;
    
    // Draw Bar
    svgContent += `
      <rect x="${x}" y="${y}" width="${barWidth}" height="${valHeight}" rx="4" fill="url(#chartGrad)" />
      <text x="${x + barWidth/2}" y="${y - 8}" fill="#10b981" font-size="10" font-weight="700" text-anchor="middle">${formatCurrencyShort(d.total)}</text>
      <text x="${x + barWidth/2}" y="${h - 15}" fill="var(--color-text-muted)" font-size="11" font-weight="600" text-anchor="middle">${d.month}</text>
    `;
  });
  
  // Gradients
  svgContent += `
    <defs>
      <linearGradient id="chartGrad" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#10b981" />
        <stop offset="100%" stop-color="#047857" stop-opacity="0.2" />
      </linearGradient>
    </defs>
  </svg>`;
  
  container.innerHTML = svgContent;
}

// ADMIN DASHBOARD
async function renderAdminUsers(container) {
  try {
    const users = await apiRequest("/api/admin/users", "GET", null, true);
    container.innerHTML = `
      <div class="dashboard-title-section">
        <h2>Quản Lý Tài Khoản Thành Viên</h2>
      </div>
      <div class="dash-table-wrapper">
        <table class="dash-table">
          <thead>
            <tr>
              <th>ID</th>
              <th>Thành viên</th>
              <th>Email</th>
              <th>Số điện thoại</th>
              <th>Vai trò</th>
              <th>Trạng thái</th>
              <th>Hành động</th>
            </tr>
          </thead>
          <tbody>
            ${users.map(u => {
              const statusLabel = u.status === "ACTIVE" ? "<span style='color:#10b981;font-weight:700'>Hoạt Động</span>" : "<span style='color:var(--color-danger);font-weight:700'>Bị Khóa</span>";
              const actionLabel = u.status === "ACTIVE" ? "Khóa" : "Kích hoạt";
              const actionClass = u.status === "ACTIVE" ? "btn btn-outline" : "btn btn-primary";
              const actionStyle = u.status === "ACTIVE" ? "color:var(--color-danger); border-color:var(--color-danger);" : "background:#10b981; border-color:#10b981;";
              
              const isSelf = currentUser && currentUser.user_id === u.user_id;
              const actionBtn = isSelf ? "" : `<button class="${actionClass}" style="padding:4px 8px; font-size:0.75rem; height:auto; ${actionStyle}" onclick="toggleUserStatus(${u.user_id})">${actionLabel}</button>`;

              return `
                <tr>
                  <td>${u.user_id}</td>
                  <td><strong>${u.full_name}</strong></td>
                  <td>${u.email}</td>
                  <td>${u.phone}</td>
                  <td><span class="user-role-badge">${u.role}</span></td>
                  <td>${statusLabel}</td>
                  <td>${actionBtn}</td>
                </tr>
              `;
            }).join("")}
          </tbody>
        </table>
      </div>
    `;
  } catch(e) {}
}

async function toggleUserStatus(uid) {
  if (confirm("Xác nhận thay đổi trạng thái hoạt động (Khóa / Mở Khóa) tài khoản này?")) {
    try {
      const res = await apiRequest(`/api/admin/users/${uid}/status`, "PUT", {}, true);
      showToast("Thành công", res.message, "success");
      switchDashboardTab("a_users");
    } catch(e) {}
  }
}
