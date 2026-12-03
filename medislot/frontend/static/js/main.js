/**
 * MediSlot - Core JavaScript Utilities
 */

function escapeHtml(value) {
  return String(value ?? '').replace(/[&<>"']/g, char => ({
    '&': '&amp;',
    '<': '&lt;',
    '>': '&gt;',
    '"': '&quot;',
    "'": '&#39;',
  })[char]);
}

// ── API Helper ────────────────────────────────────────────────
const API = {
  csrfToken: null,
  async request(method, url, data = null, options = {}) {
    if (!this.csrfToken && method !== 'GET') {
      const me = await API.get('/api/auth/me');
      if (me && me.data.csrf_token) this.csrfToken = me.data.csrf_token;
    }
    const config = {
      method,
      headers: {
        'Content-Type': 'application/json',
        ...(this.csrfToken ? { 'X-CSRF-Token': this.csrfToken } : {}),
        ...options.headers
      },
      credentials: 'include',
    };
    if (data && method !== 'GET') config.body = JSON.stringify(data);

    try {
      const res = await fetch(url, config);
      const json = await res.json();
      if (json && json.csrf_token) API.csrfToken = json.csrf_token;
      if (!res.ok && res.status === 401) {
        window.location.href = `/login?next=${encodeURIComponent(window.location.pathname)}`;
        return null;
      }
      return { ok: res.ok, status: res.status, data: json };
    } catch (err) {
      console.error('API Error:', err);
      return { ok: false, status: 0, data: { error: 'Network error. Please try again.' } };
    }
  },
  get: (url) => API.request('GET', url),
  post: (url, data) => API.request('POST', url, data),
  put: (url, data) => API.request('PUT', url, data),
  delete: (url) => API.request('DELETE', url),
};

// ── Toast Notifications ───────────────────────────────────────
const Toast = {
  container: null,
  init() {
    if (!this.container) {
      this.container = document.createElement('div');
      this.container.id = 'toast-container';
      document.body.appendChild(this.container);
    }
  },
  show(title, message = '', type = 'info', duration = 4000) {
    this.init();
    const icons = { success: '✅', error: '❌', warning: '⚠️', info: 'ℹ️' };
    const toast = document.createElement('div');
    toast.className = `toast ${Object.hasOwn(icons, type) ? type : 'info'}`;
    const icon = document.createElement('span');
    icon.className = 'toast-icon';
    icon.textContent = icons[type] || icons.info;
    const content = document.createElement('div');
    const titleElement = document.createElement('div');
    titleElement.className = 'toast-title';
    titleElement.textContent = title;
    content.appendChild(titleElement);
    if (message) {
      const messageElement = document.createElement('div');
      messageElement.className = 'toast-msg';
      messageElement.textContent = message;
      content.appendChild(messageElement);
    }
    toast.append(icon, content);
    this.container.appendChild(toast);
    setTimeout(() => {
      toast.style.opacity = '0';
      toast.style.transform = 'translateX(100%)';
      toast.style.transition = 'all 0.3s ease';
      setTimeout(() => toast.remove(), 300);
    }, duration);
  },
  success: (title, msg) => Toast.show(title, msg, 'success'),
  error: (title, msg) => Toast.show(title, msg, 'error'),
  warning: (title, msg) => Toast.show(title, msg, 'warning'),
  info: (title, msg) => Toast.show(title, msg, 'info'),
};

// ── Loading State ─────────────────────────────────────────────
const Loading = {
  show(msg = 'Loading...') {
    let el = document.getElementById('global-loading');
    if (!el) {
      el = document.createElement('div');
      el.id = 'global-loading';
      el.className = 'loading-overlay';
      const content = document.createElement('div');
      content.className = 'text-center';
      content.innerHTML = '<div class="spinner spinner-lg mb-4"></div><p class="text-muted"></p>';
      content.querySelector('p').textContent = msg;
      el.appendChild(content);
      document.body.appendChild(el);
    }
    el.style.display = 'flex';
  },
  hide() {
    const el = document.getElementById('global-loading');
    if (el) el.style.display = 'none';
  },
};

// ── Auth State ────────────────────────────────────────────────
const Auth = {
  user: null,
  async check() {
    const res = await API.get('/api/auth/me');
    if (res && res.ok && res.data.authenticated) {
      this.user = res.data.user;
      return true;
    }
    return false;
  },
  async logout() {
    await API.post('/api/auth/logout');
    this.user = null;
    window.location.href = '/';
  },
  isLoggedIn: () => Auth.user !== null,
};

// ── Format Utilities ──────────────────────────────────────────
const Format = {
  time(str) {
    if (!str) return '';
    const [h, m] = str.split(':').map(Number);
    const p = h < 12 ? 'AM' : 'PM';
    return `${String(h % 12 || 12).padStart(2, '0')}:${String(m).padStart(2, '0')} ${p}`;
  },
  date(str, opts = {}) {
    if (!str) return '';
    const d = new Date(str);
    return d.toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric', ...opts });
  },
  currency(amount) {
    return new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', minimumFractionDigits: 0 }).format(amount);
  },
  rating(r) {
    const full = Math.floor(r);
    const half = r % 1 >= 0.5;
    let html = '';
    for (let i = 0; i < full; i++) html += '★';
    if (half) html += '☆';
    for (let i = full + (half ? 1 : 0); i < 5; i++) html += '☆';
    return `<span class="stars">${html}</span>`;
  },
  statusBadge(status) {
    const labels = {
      confirmed: 'Confirmed', pending: 'Pending', cancelled: 'Cancelled',
      completed: 'Completed', rescheduled: 'Rescheduled', no_show: 'No Show',
      waiting: 'Waiting', in_consultation: 'In Consultation',
      paid: 'Paid', failed: 'Failed',
    };
    const knownStatus = Object.hasOwn(labels, status);
    return `<span class="badge ${knownStatus ? `status-${status}` : 'badge-gray'}">${knownStatus ? labels[status] : escapeHtml(status)}</span>`;
  },
  relativeTime(str) {
    if (!str) return '';
    const diff = (new Date() - new Date(str)) / 1000;
    if (diff < 60) return 'just now';
    if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
    if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
    return Format.date(str);
  },
};

// ── Hospital Card Template ────────────────────────────────────
function hospitalCard(h) {
  const rating = h.overall_rating ? h.overall_rating.toFixed(1) : '—';
  const hospitalUrl = encodeURIComponent(h.slug);
  return `
    <div class="card card-hover hospital-card" onclick="window.location='/hospital/${hospitalUrl}'">
      <div class="card-img" style="height:160px;background:linear-gradient(135deg,#E0F2FE,#CCFBF1);display:flex;align-items:center;justify-content:center;font-size:3rem;">
        ${h.logo ? `<img src="${escapeHtml(h.logo)}" alt="${escapeHtml(h.name)}" style="width:100%;height:100%;object-fit:cover;">` : '🏥'}
      </div>
      <div class="card-body">
        <div class="flex items-start justify-between gap-2 mb-2">
          <h3 style="font-size:1rem;line-height:1.3;">${escapeHtml(h.name)}</h3>
          ${h.is_demo ? '<span class="demo-badge">DEMO</span>' : ''}
        </div>
        <p class="text-sm text-muted mb-2">📍 ${escapeHtml(h.city)}, ${escapeHtml(h.state)}</p>
        <div class="flex items-center gap-3 mb-3">
          <span class="rating-badge">⭐ ${rating}</span>
          <span class="text-xs text-muted">${h.total_reviews || 0} reviews</span>
          ${h.is_verified ? '<span class="verified-badge">✓ Verified</span>' : ''}
        </div>
        ${h.facilities ? `<p class="text-xs text-muted">${escapeHtml(h.facilities.split(',').slice(0,3).join(' · '))}</p>` : ''}
      </div>
    </div>
  `;
}

// ── Doctor Card Template ──────────────────────────────────────
function doctorCard(d) {
  const name = d.full_name || `Dr. ${d.first_name} ${d.last_name}`;
  const rating = d.overall_rating ? d.overall_rating.toFixed(1) : '—';
  const hospital = d.hospitals && d.hospitals[0] ? d.hospitals[0].hospital_name : '';
  const doctorId = Number(d.id);
  return `
    <div class="card card-hover doctor-card" onclick="window.location='/doctor/${doctorId}'">
      <div class="card-body">
        <div class="flex gap-3 mb-3">
          <div class="doctor-avatar">${d.profile_photo ? `<img src="${escapeHtml(d.profile_photo)}" alt="${escapeHtml(name)}">` : '👨‍⚕️'}</div>
          <div class="flex-1 min-w-0">
            <div class="flex items-start justify-between gap-1">
              <h4 class="truncate" style="font-size:0.95rem;">${escapeHtml(name)}</h4>
              ${d.is_demo ? '<span class="demo-badge">DEMO</span>' : ''}
            </div>
            <p class="text-sm text-primary font-semibold">${escapeHtml(d.speciality)}</p>
            ${hospital ? `<p class="text-xs text-muted mt-1 truncate">🏥 ${escapeHtml(hospital)}</p>` : ''}
          </div>
        </div>
        <div class="flex items-center justify-between mb-3">
          <div class="flex items-center gap-1 text-sm"><span style="color:#EAB308">⭐</span> <strong>${rating}</strong> <span class="text-muted">(${d.total_reviews})</span></div>
          <span class="text-sm font-semibold text-teal">${Format.currency(d.consultation_fee)}</span>
        </div>
        <div class="flex items-center justify-between">
          <div class="text-xs text-muted">🎓 ${escapeHtml(d.experience_years)} yrs exp</div>
          ${d.is_accepting_appointments ? '<span class="badge badge-green">Available</span>' : '<span class="badge badge-red">Unavailable</span>'}
        </div>
        ${d.qualifications && d.qualifications.length ? `<p class="text-xs text-muted mt-2">${escapeHtml(d.qualifications.map(q=>q.degree).join(', '))}</p>` : ''}
      </div>
      <div class="card-footer">
        <button class="btn btn-primary w-full btn-sm" onclick="event.stopPropagation();bookDoctor(${doctorId})">Book Appointment</button>
      </div>
    </div>
  `;
}

function bookDoctor(doctorId) {
  window.location = `/book?doctor_id=${doctorId}`;
}

// ── Speciality Card Template ──────────────────────────────────
function specialityCard(s) {
  const specialityUrl = encodeURIComponent(s.slug);
  return `
    <div class="spec-card" onclick="window.location='/specialities/${specialityUrl}'">
      <span class="spec-icon">${escapeHtml(s.icon)}</span>
      <div class="spec-name">${escapeHtml(s.name)}</div>
      <div class="spec-desc">${escapeHtml(s.description)}</div>
    </div>
  `;
}

// ── Star Rating Widget ────────────────────────────────────────
function starRating(containerId, onChange) {
  const container = document.getElementById(containerId);
  if (!container) return;
  let current = 0;
  container.innerHTML = [1,2,3,4,5].map(n => `<span data-star="${n}" style="cursor:pointer;font-size:1.5rem;color:#D1D5DB;">★</span>`).join('');
  const stars = container.querySelectorAll('[data-star]');
  stars.forEach(s => {
    s.addEventListener('mouseover', () => highlightStars(+s.dataset.star));
    s.addEventListener('mouseout', () => highlightStars(current));
    s.addEventListener('click', () => {
      current = +s.dataset.star;
      highlightStars(current);
      if (onChange) onChange(current);
    });
  });
  function highlightStars(n) {
    stars.forEach(s => s.style.color = +s.dataset.star <= n ? '#EAB308' : '#D1D5DB');
  }
}

// ── Navbar Active Link ────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  const path = window.location.pathname;
  document.querySelectorAll('.navbar-nav a').forEach(a => {
    if (a.getAttribute('href') === path || (a.getAttribute('href') !== '/' && path.startsWith(a.getAttribute('href')))) {
      a.classList.add('active');
    }
  });

  // Hamburger menu
  const ham = document.querySelector('.hamburger');
  const mobileMenu = document.querySelector('.mobile-menu');
  if (ham && mobileMenu) {
    ham.addEventListener('click', () => mobileMenu.classList.toggle('open'));
  }

  // Logout
  document.querySelectorAll('[data-action="logout"]').forEach(el => {
    el.addEventListener('click', async (e) => {
      e.preventDefault();
      await API.post('/api/auth/logout');
      window.location.href = '/';
    });
  });

  // Update nav for logged-in user
  updateNavAuth();
});

async function updateNavAuth() {
  const res = await API.get('/api/auth/me');
  if (!res || !res.data.authenticated) return;

  const user = res.data.user;
  const loginBtn = document.getElementById('nav-login-btn');
  const registerBtn = document.getElementById('nav-register-btn');
  const userMenu = document.getElementById('nav-user-menu');
  const userNameEl = document.getElementById('nav-user-name');

  if (loginBtn) loginBtn.style.display = 'none';
  if (registerBtn) registerBtn.style.display = 'none';
  if (userMenu) {
    userMenu.style.display = 'flex';
    if (userNameEl) userNameEl.textContent = user.first_name;
  }

  // Load unread notifications count
  if (user.role === 'patient') {
    const nRes = await API.get('/api/patient/notifications');
    if (nRes && nRes.ok && nRes.data.unread > 0) {
      const dot = document.querySelector('.notif-dot');
      if (dot) dot.style.display = 'block';
    }
  }
}

// ── Pagination Helper ─────────────────────────────────────────
function renderPagination(containerId, currentPage, totalPages, onPageChange) {
  const container = document.getElementById(containerId);
  if (!container || totalPages <= 1) { if (container) container.innerHTML = ''; return; }

  let pages = [];
  for (let i = 1; i <= totalPages; i++) {
    if (i === 1 || i === totalPages || Math.abs(i - currentPage) <= 2) pages.push(i);
    else if (Math.abs(i - currentPage) === 3) pages.push('...');
  }
  pages = [...new Set(pages)];

  container.innerHTML = `
    <div class="flex items-center justify-center gap-2 mt-6">
      <button class="btn btn-ghost btn-sm" ${currentPage === 1 ? 'disabled' : ''} onclick="(${onPageChange})(${currentPage - 1})">‹ Prev</button>
      ${pages.map(p => p === '...'
        ? `<span class="text-muted px-2">...</span>`
        : `<button class="btn btn-sm ${p === currentPage ? 'btn-primary' : 'btn-ghost'}" onclick="(${onPageChange})(${p})">${p}</button>`
      ).join('')}
      <button class="btn btn-ghost btn-sm" ${currentPage === totalPages ? 'disabled' : ''} onclick="(${onPageChange})(${currentPage + 1})">Next ›</button>
    </div>
  `;
}

// ── Date Utilities ────────────────────────────────────────────
function getTodayString() {
  return new Date().toISOString().split('T')[0];
}

function addDays(dateStr, days) {
  const d = new Date(dateStr);
  d.setDate(d.getDate() + days);
  return d.toISOString().split('T')[0];
}

// ── Confirm Dialog ────────────────────────────────────────────
function confirmDialog(title, message, onConfirm, onCancel) {
  const overlay = document.createElement('div');
  overlay.className = 'modal-overlay';
  overlay.innerHTML = `
    <div class="modal" style="max-width:400px;">
      <div class="modal-header"><h3></h3></div>
      <div class="modal-body"><p></p></div>
      <div class="modal-footer">
        <button class="btn btn-ghost" id="confirm-cancel">Cancel</button>
        <button class="btn btn-danger" id="confirm-ok">Confirm</button>
      </div>
    </div>
  `;
  overlay.querySelector('.modal-header h3').textContent = title;
  overlay.querySelector('.modal-body p').textContent = message;
  document.body.appendChild(overlay);
  overlay.querySelector('#confirm-ok').onclick = () => { overlay.remove(); onConfirm && onConfirm(); };
  overlay.querySelector('#confirm-cancel').onclick = () => { overlay.remove(); onCancel && onCancel(); };
  overlay.addEventListener('click', e => { if (e.target === overlay) { overlay.remove(); onCancel && onCancel(); } });
}

// ── Form Validation ───────────────────────────────────────────
function validateForm(formEl) {
  let valid = true;
  formEl.querySelectorAll('[required]').forEach(input => {
    const errorEl = formEl.querySelector(`[data-error="${input.name}"]`);
    if (!input.value.trim()) {
      input.classList.add('is-invalid');
      if (errorEl) { errorEl.textContent = 'This field is required'; errorEl.classList.add('show'); }
      valid = false;
    } else {
      input.classList.remove('is-invalid');
      if (errorEl) errorEl.classList.remove('show');
    }
  });
  return valid;
}

function clearFormErrors(formEl) {
  formEl.querySelectorAll('.is-invalid').forEach(el => el.classList.remove('is-invalid'));
  formEl.querySelectorAll('.form-error.show').forEach(el => el.classList.remove('show'));
}
