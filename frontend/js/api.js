/* ==========================================================================
   POWER HOUSE — Centralized Fetch API Client & UI Helpers
   ========================================================================== */

(() => {
  'use strict';

  function resolveApiBaseUrl() {
    if (window.POWERHOUSE_API_URL) {
      return window.POWERHOUSE_API_URL.replace(/\/$/, '');
    }
    const { protocol, hostname, port } = window.location;
    if ((protocol === 'http:' || protocol === 'https:') && port === '8000') {
      return '';
    }
    if (protocol === 'http:' || protocol === 'https:') {
      return `http://${hostname || '127.0.0.1'}:8000`;
    }
    return 'http://127.0.0.1:8000';
  }

  const API_BASE_URL = resolveApiBaseUrl();
  const TOKEN_KEY = 'powerhouse_access_token';
  const USER_KEY = 'powerhouse_user_cache';

  function getToken() {
    return localStorage.getItem(TOKEN_KEY);
  }

  function setSession(token, user) {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    if (user) localStorage.setItem(USER_KEY, JSON.stringify(user));
  }

  function clearSession() {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
  }

  function getCachedUser() {
    try {
      const raw = localStorage.getItem(USER_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  }

  function escapeHtml(value) {
    const div = document.createElement('div');
    div.textContent = value == null ? '' : String(value);
    return div.innerHTML;
  }

  function ensureToastContainer() {
    let container = document.getElementById('toast-container');
    if (!container) {
      container = document.createElement('div');
      container.id = 'toast-container';
      container.className = 'toast-container';
      container.setAttribute('aria-live', 'polite');
      document.body.appendChild(container);
    }
    return container;
  }

  function showToast(message, type = 'info', duration = 4200) {
    const container = ensureToastContainer();
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.innerHTML = `
      <span>${escapeHtml(message)}</span>
      <button type="button" class="toast-close" aria-label="Dismiss notification">&times;</button>
    `;
    const closeBtn = toast.querySelector('.toast-close');
    const remove = () => {
      if (toast.parentNode) toast.remove();
    };
    closeBtn.addEventListener('click', remove);
    container.appendChild(toast);
    setTimeout(remove, duration);
  }

  function setButtonLoading(button, isLoading, loadingLabel = 'Please wait...') {
    if (!button) return;
    if (isLoading) {
      button.dataset.origHtml = button.innerHTML;
      button.disabled = true;
      button.innerHTML = `<span class="spinner-inline" aria-hidden="true"></span> ${escapeHtml(loadingLabel)}`;
    } else {
      button.disabled = false;
      if (button.dataset.origHtml) {
        button.innerHTML = button.dataset.origHtml;
      }
    }
  }

  function confirmAction({ title = 'Confirm Action', message = 'Are you sure?', confirmText = 'Confirm' }) {
    return new Promise((resolve) => {
      const modal = document.createElement('div');
      modal.className = 'modal open';
      modal.setAttribute('role', 'dialog');
      modal.setAttribute('aria-modal', 'true');
      modal.innerHTML = `
        <div class="modal-backdrop"></div>
        <div class="modal-card confirm-modal-card">
          <h3>${escapeHtml(title)}</h3>
          <p>${escapeHtml(message)}</p>
          <div class="confirm-actions">
            <button type="button" class="btn btn-outline confirm-cancel">Cancel</button>
            <button type="button" class="btn btn-primary confirm-ok">${escapeHtml(confirmText)}</button>
          </div>
        </div>
      `;
      document.body.appendChild(modal);

      const cleanup = (result) => {
        modal.remove();
        resolve(result);
      };

      modal.querySelector('.modal-backdrop').addEventListener('click', () => cleanup(false));
      modal.querySelector('.confirm-cancel').addEventListener('click', () => cleanup(false));
      modal.querySelector('.confirm-ok').addEventListener('click', () => cleanup(true));
    });
  }

  async function request(path, options = {}) {
    const url = `${API_BASE_URL}${path}`;
    const headers = { ...(options.headers || {}) };
    const token = getToken();

    if (!(options.body instanceof FormData) && !headers['Content-Type']) {
      headers['Content-Type'] = 'application/json';
    }
    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }

    let response;
    try {
      response = await fetch(url, {
        ...options,
        headers,
      });
    } catch {
      const networkError = new Error(
        'Cannot reach the POWER HOUSE backend server. Please ensure FastAPI is running on http://127.0.0.1:8000.'
      );
      networkError.isNetworkError = true;
      throw networkError;
    }

    let data = null;
    const contentType = response.headers.get('content-type') || '';
    if (contentType.includes('application/json')) {
      data = await response.json().catch(() => null);
    } else {
      const text = await response.text().catch(() => '');
      data = text ? { detail: text } : null;
    }

    if (!response.ok) {
      let msg = `Request failed (${response.status})`;
      if (data?.detail) {
        if (Array.isArray(data.detail)) {
          msg = data.detail.map((d) => `${d.loc?.slice(-1)[0] || 'field'}: ${d.msg}`).join('; ');
        } else {
          msg = String(data.detail);
        }
      }
      const err = new Error(msg);
      err.status = response.status;
      err.data = data;
      if (response.status === 401) {
        clearSession();
      }
      throw err;
    }

    return data;
  }

  window.PowerHouseAPI = {
    API_BASE_URL,
    getToken,
    setSession,
    clearSession,
    getCachedUser,
    escapeHtml,
    showToast,
    setButtonLoading,
    confirmAction,
    get: (path) => request(path, { method: 'GET' }),
    post: (path, body) => request(path, { method: 'POST', body: JSON.stringify(body) }),
    put: (path, body) => request(path, { method: 'PUT', body: JSON.stringify(body) }),
    del: (path) => request(path, { method: 'DELETE' }),
  };
})();
