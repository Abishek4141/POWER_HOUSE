/* ==========================================================================
   POWER HOUSE — Authentication, Navbar Sync & Route Guards
   ========================================================================== */

(() => {
  'use strict';

  const API = window.PowerHouseAPI;

  function initPasswordToggles() {
    document.querySelectorAll('.toggle-password-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        const targetId = btn.dataset.target;
        const input = document.getElementById(targetId);
        if (!input) return;
        const isPass = input.type === 'password';
        input.type = isPass ? 'text' : 'password';
        btn.textContent = isPass ? 'HIDE' : 'SHOW';
      });
    });
  }

  async function syncNavbarAuth() {
    const authContainer = document.getElementById('nav-auth-slot');
    const mobileAuthContainer = document.getElementById('mobile-auth-slot');
    const token = API.getToken();

    let user = API.getCachedUser();
    if (token) {
      try {
        user = await API.get('/api/auth/me');
        API.setSession(token, user);
      } catch {
        user = null;
      }
    }

    if (authContainer) {
      if (user) {
        const dashHref = user.role === 'admin' ? 'admin.html' : 'dashboard.html';
        const dashLabel = user.role === 'admin' ? 'Admin Panel' : 'Dashboard';
        authContainer.innerHTML = `
          <a href="${dashHref}" class="nav-user-pill">${API.escapeHtml(user.full_name.split(' ')[0])} &bull; ${dashLabel}</a>
          <button type="button" class="btn btn-outline btn-sm nav-logout-btn">Logout</button>
        `;
      } else {
        authContainer.innerHTML = `
          <a href="login.html" class="btn btn-outline btn-sm">Login / Register</a>
          <a href="index.html#membership" class="btn btn-primary btn-sm nav-join-btn">Join Now</a>
        `;
      }
    }

    if (mobileAuthContainer) {
      if (user) {
        const dashHref = user.role === 'admin' ? 'admin.html' : 'dashboard.html';
        const dashLabel = user.role === 'admin' ? 'Admin Panel' : 'Member Dashboard';
        mobileAuthContainer.innerHTML = `
          <a href="${dashHref}" class="btn btn-primary btn-full" style="margin-bottom:8px;">${dashLabel}</a>
          <button type="button" class="btn btn-outline btn-full nav-logout-btn">Logout</button>
        `;
      } else {
        mobileAuthContainer.innerHTML = `
          <a href="login.html" class="btn btn-outline btn-full" style="margin-bottom:8px;">Login / Register</a>
          <a href="index.html#membership" class="btn btn-primary btn-full">Join Now</a>
        `;
      }
    }

    document.querySelectorAll('.nav-logout-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        API.clearSession();
        API.showToast('You have been logged out.', 'info');
        setTimeout(() => {
          window.location.href = 'index.html';
        }, 450);
      });
    });

    return user;
  }

  function handlePostAuthRedirect(user) {
    const params = new URLSearchParams(window.location.search);
    const pendingPlanId = params.get('plan_id') || sessionStorage.getItem('pending_plan_id');
    const pendingCycle = params.get('cycle') || sessionStorage.getItem('pending_plan_cycle') || 'monthly';

    if (pendingPlanId && user.role !== 'admin') {
      sessionStorage.removeItem('pending_plan_id');
      sessionStorage.removeItem('pending_plan_cycle');
      window.location.href = `dashboard.html?checkout_plan=${encodeURIComponent(pendingPlanId)}&cycle=${encodeURIComponent(pendingCycle)}`;
      return;
    }

    if (user.role === 'admin') {
      window.location.href = 'admin.html';
    } else {
      window.location.href = 'dashboard.html';
    }
  }

  function initLoginForm() {
    const form = document.getElementById('login-form');
    if (!form) return;

    const feedback = document.getElementById('login-feedback');
    const submitBtn = form.querySelector('button[type="submit"]');

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      feedback.className = 'form-feedback';
      feedback.textContent = '';

      const email = document.getElementById('login-email').value.trim();
      const password = document.getElementById('login-password').value;

      if (!email || !password) {
        feedback.classList.add('error');
        feedback.textContent = 'Please enter both email and password.';
        return;
      }

      API.setButtonLoading(submitBtn, true, 'Signing In...');
      try {
        const res = await API.post('/api/auth/login', { email, password });
        API.setSession(res.access_token, res.user);
        API.showToast(`Welcome back, ${res.user.full_name}!`, 'success');
        setTimeout(() => handlePostAuthRedirect(res.user), 500);
      } catch (err) {
        feedback.classList.add('error');
        feedback.textContent = err.message;
        API.showToast(err.message, 'error');
      } finally {
        API.setButtonLoading(submitBtn, false);
      }
    });
  }

  function initRegisterForm() {
    const form = document.getElementById('register-form');
    if (!form) return;

    const feedback = document.getElementById('register-feedback');
    const submitBtn = form.querySelector('button[type="submit"]');

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      feedback.className = 'form-feedback';
      feedback.textContent = '';

      const full_name = document.getElementById('reg-name').value.trim();
      const email = document.getElementById('reg-email').value.trim();
      const phone = document.getElementById('reg-phone').value.trim();
      const fitness_goal = document.getElementById('reg-goal').value;
      const fitness_level = document.getElementById('reg-level').value;
      const password = document.getElementById('reg-password').value;
      const confirm = document.getElementById('reg-confirm').value;

      if (full_name.length < 2) {
        feedback.classList.add('error');
        feedback.textContent = 'Please enter your full name.';
        return;
      }
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email)) {
        feedback.classList.add('error');
        feedback.textContent = 'Please enter a valid email address.';
        return;
      }
      if (password.length < 6) {
        feedback.classList.add('error');
        feedback.textContent = 'Password must be at least 6 characters.';
        return;
      }
      if (password !== confirm) {
        feedback.classList.add('error');
        feedback.textContent = 'Passwords do not match.';
        return;
      }

      API.setButtonLoading(submitBtn, true, 'Creating Account...');
      try {
        const res = await API.post('/api/auth/register', {
          full_name,
          email,
          phone: phone || null,
          fitness_goal,
          fitness_level,
          password,
        });
        API.setSession(res.access_token, res.user);
        API.showToast('Account created! Welcome to POWER HOUSE.', 'success');
        setTimeout(() => handlePostAuthRedirect(res.user), 500);
      } catch (err) {
        feedback.classList.add('error');
        feedback.textContent = err.message;
        API.showToast(err.message, 'error');
      } finally {
        API.setButtonLoading(submitBtn, false);
      }
    });
  }

  async function requireAuth(requiredRole = null) {
    const token = API.getToken();
    if (!token) {
      window.location.href = 'login.html';
      return null;
    }
    try {
      const user = await API.get('/api/auth/me');
      API.setSession(token, user);
      if (requiredRole && user.role !== requiredRole) {
        API.showToast('Access denied. Redirecting...', 'error');
        setTimeout(() => {
          window.location.href = user.role === 'admin' ? 'admin.html' : 'dashboard.html';
        }, 700);
        return null;
      }
      return user;
    } catch {
      API.clearSession();
      window.location.href = 'login.html';
      return null;
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    initPasswordToggles();
    initLoginForm();
    initRegisterForm();
    syncNavbarAuth();
  });

  window.PowerHouseAuth = {
    syncNavbarAuth,
    requireAuth,
  };
})();
