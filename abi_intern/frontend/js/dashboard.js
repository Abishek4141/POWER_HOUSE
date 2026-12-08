/* ==========================================================================
   POWER HOUSE — Member Dashboard & Admin Dashboard Controller
   ========================================================================== */

(() => {
  'use strict';

  const API = window.PowerHouseAPI;
  const AUTH = window.PowerHouseAuth;
  const $ = (selector, scope = document) => scope.querySelector(selector);
  const $$ = (selector, scope = document) => Array.from(scope.querySelectorAll(selector));

  function formatDate(isoStr) {
    if (!isoStr) return '—';
    const d = new Date(isoStr);
    return Number.isNaN(d.getTime()) ? isoStr : d.toLocaleDateString();
  }

  function initTabs() {
    const tabs = $$('.dash-tab');
    const panels = $$('.dash-panel');
    tabs.forEach((tab) => {
      tab.addEventListener('click', () => {
        tabs.forEach((t) => t.classList.remove('active'));
        panels.forEach((p) => p.classList.remove('active'));
        tab.classList.add('active');
        $(`#panel-${tab.dataset.tab}`)?.classList.add('active');
      });
    });
  }

  /* ==========================================================================
     MEMBER DASHBOARD
     ========================================================================== */
  async function initMemberDashboard() {
    const root = $('#member-dashboard-root');
    if (!root) return;

    const user = await AUTH.requireAuth();
    if (!user) return;
    if (user.role === 'admin') {
      window.location.href = 'admin.html';
      return;
    }

    initTabs();

    // Handle pending checkout query param from Membership flow
    const params = new URLSearchParams(window.location.search);
    const checkoutPlan = params.get('checkout_plan');
    const checkoutCycle = params.get('cycle') || 'monthly';
    if (checkoutPlan) {
      try {
        await API.post('/api/memberships/select', {
          plan_id: Number(checkoutPlan),
          billing_cycle: checkoutCycle === 'yearly' ? 'yearly' : 'monthly',
        });
        API.showToast('Membership plan activated via simulated checkout!', 'success');
        window.history.replaceState({}, '', 'dashboard.html');
      } catch (err) {
        API.showToast(err.message, 'error');
      }
    }

    async function refreshMemberData() {
      try {
        const data = await API.get('/api/dashboard/me');
        const m = data.member;
        const sub = data.active_subscription;

        $('#dash-welcome-name').textContent = m.full_name;
        $('#kpi-membership').textContent = sub ? sub.plan_name : 'Inactive';
        $('#kpi-expiry').textContent = sub ? `Expires ${formatDate(sub.expiry_date)}` : 'Select a plan below';
        $('#kpi-bookings').textContent = String(data.bookings.filter((b) => b.booking_status === 'confirmed').length);
        $('#kpi-workouts').textContent = String(data.workout_history.length);
        const latestBmi = data.bmi_records[0];
        $('#kpi-bmi').textContent = latestBmi ? `${latestBmi.bmi_value}` : '—';
        $('#kpi-bmi-cat').textContent = latestBmi ? latestBmi.category : 'No BMI recorded';

        // Membership details box
        const memBox = $('#membership-status-box');
        if (sub) {
          memBox.innerHTML = `
            <p><strong>Plan:</strong> ${API.escapeHtml(sub.plan_name)} (${API.escapeHtml(sub.billing_cycle)})</p>
            <p><strong>Status:</strong> <span class="status-pill status-active">${API.escapeHtml(sub.status)}</span></p>
            <p><strong>Amount (Simulated):</strong> $${Number(sub.amount_paid).toFixed(2)}</p>
            <p><strong>Reference:</strong> ${API.escapeHtml(sub.payment_reference)}</p>
            <p><strong>Valid Until:</strong> ${formatDate(sub.expiry_date)}</p>
          `;
        } else {
          memBox.innerHTML = '<div class="empty-state">No active membership plan yet. Choose a plan below to activate.</div>';
        }

        // Fill profile form
        $('#prof-name').value = m.full_name || '';
        $('#prof-phone').value = m.phone || '';
        $('#prof-age').value = m.age || '';
        $('#prof-gender').value = m.gender || '';
        $('#prof-goal').value = m.fitness_goal || 'General Fitness';
        $('#prof-level').value = m.fitness_level || 'Beginner';

        // Recommended workout plan
        const recBox = $('#recommended-plan-box');
        const rec = data.recommended_workout_plan;
        if (rec) {
          recBox.innerHTML = `
            <span class="slot-pill">${API.escapeHtml(rec.level)} &bull; ${API.escapeHtml(rec.goal)}</span>
            <h3 style="margin-top:10px;">${API.escapeHtml(rec.title)}</h3>
            <p style="color:var(--text-muted);font-size:0.9rem;margin-bottom:12px;">${API.escapeHtml(rec.description)}</p>
            <ul class="workout-exercises">
              ${(rec.exercises || []).map((ex) => `<li>&#9656; ${API.escapeHtml(ex)}</li>`).join('')}
            </ul>
          `;
        }

        // Booked classes table
        const bookingsBody = $('#my-bookings-body');
        if (!data.bookings.length) {
          bookingsBody.innerHTML = '<tr><td colspan="5" style="text-align:center;color:var(--text-muted);">No class bookings yet.</td></tr>';
        } else {
          bookingsBody.innerHTML = data.bookings
            .map(
              (b) => `
              <tr>
                <td><strong>${API.escapeHtml(b.class_title)}</strong></td>
                <td>${API.escapeHtml(b.trainer_name || 'Coach')}</td>
                <td>${API.escapeHtml(b.class_date)} &bull; ${API.escapeHtml(b.class_time)}</td>
                <td><span class="status-pill status-${API.escapeHtml(b.booking_status)}">${API.escapeHtml(b.booking_status)}</span></td>
                <td><button type="button" class="btn-danger-sm cancel-booking-btn" data-id="${b.id}">Cancel</button></td>
              </tr>`
            )
            .join('');

          $$('.cancel-booking-btn', bookingsBody).forEach((btn) => {
            btn.addEventListener('click', async () => {
              const ok = await API.confirmAction({
                title: 'Cancel Class Booking',
                message: 'Are you sure you want to cancel your seat in this class?',
                confirmText: 'Yes, Cancel Seat',
              });
              if (!ok) return;
              try {
                await API.del(`/api/bookings/${btn.dataset.id}`);
                API.showToast('Booking cancelled.', 'info');
                refreshMemberData();
                loadAvailableClasses();
              } catch (err) {
                API.showToast(err.message, 'error');
              }
            });
          });
        }

        // Workout history table
        const historyBody = $('#workout-history-body');
        if (!data.workout_history.length) {
          historyBody.innerHTML = '<tr><td colspan="4" style="text-align:center;color:var(--text-muted);">No workouts logged yet.</td></tr>';
        } else {
          historyBody.innerHTML = data.workout_history
            .map(
              (w) => `
              <tr>
                <td><strong>${API.escapeHtml(w.workout_title)}</strong></td>
                <td>${w.duration_minutes} min</td>
                <td>${w.calories_burned || 0} kcal</td>
                <td>${formatDate(w.completed_at)}</td>
              </tr>`
            )
            .join('');
        }

        // BMI history table
        const bmiBody = $('#bmi-history-body');
        if (!data.bmi_records.length) {
          bmiBody.innerHTML = '<tr><td colspan="5" style="text-align:center;color:var(--text-muted);">No BMI measurements recorded yet.</td></tr>';
        } else {
          bmiBody.innerHTML = data.bmi_records
            .map(
              (r) => `
              <tr>
                <td>${r.height_cm} cm</td>
                <td>${r.weight_kg} kg</td>
                <td><strong>${r.bmi_value}</strong></td>
                <td><span class="slot-pill">${API.escapeHtml(r.category)}</span></td>
                <td>${formatDate(r.recorded_at)}</td>
              </tr>`
            )
            .join('');
        }
      } catch (err) {
        API.showToast(err.message, 'error');
      }
    }

    async function loadAvailableClasses() {
      const select = $('#dash-class-select');
      if (!select) return;
      try {
        const classes = await API.get('/api/classes');
        select.innerHTML =
          '<option value="">Select a gym class...</option>' +
          classes
            .map(
              (c) =>
                `<option value="${c.id}" ${c.available_seats <= 0 ? 'disabled' : ''}>${API.escapeHtml(c.title)} (${c.class_date} ${c.class_time}) — ${c.available_seats} seats</option>`
            )
            .join('');
      } catch {
        // ignore
      }
    }

    async function loadPlanSwitcher() {
      const select = $('#dash-plan-select');
      if (!select) return;
      try {
        const plans = await API.get('/api/memberships');
        select.innerHTML = plans
          .map((p) => `<option value="${p.id}">${API.escapeHtml(p.name)} — $${p.monthly_price}/mo or $${p.yearly_price}/yr</option>`)
          .join('');
      } catch {
        // ignore
      }
    }

    // Profile update
    $('#dash-profile-form')?.addEventListener('submit', async (e) => {
      e.preventDefault();
      const btn = e.currentTarget.querySelector('button[type="submit"]');
      API.setButtonLoading(btn, true, 'Saving...');
      try {
        await API.put('/api/dashboard/profile', {
          full_name: $('#prof-name').value.trim(),
          phone: $('#prof-phone').value.trim() || null,
          age: $('#prof-age').value ? Number($('#prof-age').value) : null,
          gender: $('#prof-gender').value || null,
          fitness_goal: $('#prof-goal').value,
          fitness_level: $('#prof-level').value,
        });
        API.showToast('Profile & goals updated!', 'success');
        refreshMemberData();
      } catch (err) {
        API.showToast(err.message, 'error');
      } finally {
        API.setButtonLoading(btn, false);
      }
    });

    // Simulated plan switch
    $('#dash-plan-form')?.addEventListener('submit', async (e) => {
      e.preventDefault();
      const planId = Number($('#dash-plan-select').value);
      const cycle = $('#dash-plan-cycle').value;
      const btn = e.currentTarget.querySelector('button[type="submit"]');
      API.setButtonLoading(btn, true, 'Activating...');
      try {
        await API.post('/api/memberships/select', { plan_id: planId, billing_cycle: cycle });
        API.showToast('Membership updated (Simulated Checkout)!', 'success');
        refreshMemberData();
      } catch (err) {
        API.showToast(err.message, 'error');
      } finally {
        API.setButtonLoading(btn, false);
      }
    });

    // Quick book class
    $('#dash-book-class-form')?.addEventListener('submit', async (e) => {
      e.preventDefault();
      const classId = Number($('#dash-class-select').value);
      if (!classId) {
        API.showToast('Please select a class first.', 'error');
        return;
      }
      const btn = e.currentTarget.querySelector('button[type="submit"]');
      API.setButtonLoading(btn, true, 'Booking...');
      try {
        await API.post('/api/bookings', { class_id: classId });
        API.showToast('Class seat confirmed!', 'success');
        refreshMemberData();
        loadAvailableClasses();
      } catch (err) {
        API.showToast(err.message, 'error');
      } finally {
        API.setButtonLoading(btn, false);
      }
    });

    // Log workout
    $('#dash-workout-log-form')?.addEventListener('submit', async (e) => {
      e.preventDefault();
      const title = $('#log-workout-title').value.trim();
      const mins = Number($('#log-workout-mins').value);
      const cals = Number($('#log-workout-cals').value) || 300;
      if (!title || mins < 5) {
        API.showToast('Enter a workout title and duration (min 5 minutes).', 'error');
        return;
      }
      const btn = e.currentTarget.querySelector('button[type="submit"]');
      API.setButtonLoading(btn, true, 'Logging...');
      try {
        await API.post('/api/dashboard/workouts/log', {
          workout_title: title,
          duration_minutes: mins,
          calories_burned: cals,
        });
        API.showToast('Workout logged to your history!', 'success');
        e.currentTarget.reset();
        refreshMemberData();
      } catch (err) {
        API.showToast(err.message, 'error');
      } finally {
        API.setButtonLoading(btn, false);
      }
    });

    // Log BMI
    $('#dash-bmi-form')?.addEventListener('submit', async (e) => {
      e.preventDefault();
      const height_cm = parseFloat($('#dash-bmi-height').value);
      const weight_kg = parseFloat($('#dash-bmi-weight').value);
      if (!height_cm || height_cm < 80 || !weight_kg || weight_kg < 25) {
        API.showToast('Enter valid height (cm) and weight (kg).', 'error');
        return;
      }
      const btn = e.currentTarget.querySelector('button[type="submit"]');
      API.setButtonLoading(btn, true, 'Saving...');
      try {
        const rec = await API.post('/api/dashboard/bmi', { height_cm, weight_kg });
        API.showToast(`BMI ${rec.bmi_value} (${rec.category}) saved!`, 'success');
        e.currentTarget.reset();
        refreshMemberData();
      } catch (err) {
        API.showToast(err.message, 'error');
      } finally {
        API.setButtonLoading(btn, false);
      }
    });

    await Promise.all([refreshMemberData(), loadAvailableClasses(), loadPlanSwitcher()]);
  }

  /* ==========================================================================
     ADMIN DASHBOARD
     ========================================================================== */
  async function initAdminDashboard() {
    const root = $('#admin-dashboard-root');
    if (!root) return;

    const user = await AUTH.requireAuth('admin');
    if (!user) return;

    initTabs();

    async function loadOverview() {
      const ov = await API.get('/api/dashboard/admin/overview');
      $('#adm-total-members').textContent = String(ov.total_members);
      $('#adm-active-subs').textContent = String(ov.active_subscriptions);
      $('#adm-revenue').textContent = `$${Number(ov.simulated_revenue_total).toFixed(0)}`;
      $('#adm-trainers').textContent = String(ov.total_trainers);
      $('#adm-classes').textContent = String(ov.total_classes);
      $('#adm-bookings').textContent = String(ov.confirmed_bookings);
      $('#adm-messages').textContent = String(ov.contact_messages_count);
    }

    async function loadTrainersAdmin() {
      const trainers = await API.get('/api/trainers');
      const tbody = $('#adm-trainers-body');
      const classTrainerSelect = $('#adm-class-trainer');

      if (classTrainerSelect) {
        classTrainerSelect.innerHTML = trainers
          .map((t) => `<option value="${t.id}">${API.escapeHtml(t.name)}</option>`)
          .join('');
      }

      tbody.innerHTML = trainers.length
        ? trainers
            .map(
              (t) => `
            <tr>
              <td>#${t.id}</td>
              <td><strong>${API.escapeHtml(t.name)}</strong></td>
              <td>${API.escapeHtml(t.specialization)}</td>
              <td>${t.experience_years} yrs</td>
              <td>${API.escapeHtml(t.email)}</td>
              <td>
                <button type="button" class="btn btn-outline btn-sm edit-trainer-btn" data-id="${t.id}">Edit</button>
                <button type="button" class="btn-danger-sm del-trainer-btn" data-id="${t.id}" data-name="${API.escapeHtml(t.name)}">Delete</button>
              </td>
            </tr>`
            )
            .join('')
        : '<tr><td colspan="6" style="text-align:center;">No trainers yet.</td></tr>';

      $$('.edit-trainer-btn', tbody).forEach((btn) => {
        btn.addEventListener('click', () => {
          const t = trainers.find((x) => x.id === Number(btn.dataset.id));
          if (!t) return;
          $('#adm-trainer-id').value = t.id;
          $('#adm-trainer-name').value = t.name;
          $('#adm-trainer-spec').value = t.specialization;
          $('#adm-trainer-exp').value = t.experience_years;
          $('#adm-trainer-email').value = t.email;
          $('#adm-trainer-bio').value = t.bio;
          $('#adm-trainer-submit').textContent = 'Update Trainer';
          $('#adm-trainer-cancel').style.display = 'inline-flex';
        });
      });

      $$('.del-trainer-btn', tbody).forEach((btn) => {
        btn.addEventListener('click', async () => {
          const ok = await API.confirmAction({
            title: 'Delete Trainer',
            message: `Delete trainer "${btn.dataset.name}" and any classes assigned to them?`,
            confirmText: 'Delete Trainer',
          });
          if (!ok) return;
          try {
            await API.del(`/api/trainers/${btn.dataset.id}`);
            API.showToast('Trainer deleted.', 'info');
            await refreshAllAdmin();
          } catch (err) {
            API.showToast(err.message, 'error');
          }
        });
      });
    }

    async function loadClassesAdmin() {
      const classes = await API.get('/api/classes');
      const tbody = $('#adm-classes-body');
      tbody.innerHTML = classes.length
        ? classes
            .map(
              (c) => `
            <tr>
              <td>#${c.id}</td>
              <td><strong>${API.escapeHtml(c.title)}</strong> (${API.escapeHtml(c.category)})</td>
              <td>${API.escapeHtml(c.trainer_name || '')}</td>
              <td>${API.escapeHtml(c.class_date)} ${API.escapeHtml(c.class_time)}</td>
              <td>${c.enrolled_count} / ${c.capacity}</td>
              <td>
                <button type="button" class="btn btn-outline btn-sm edit-class-btn" data-id="${c.id}">Edit</button>
                <button type="button" class="btn-danger-sm del-class-btn" data-id="${c.id}" data-title="${API.escapeHtml(c.title)}">Delete</button>
              </td>
            </tr>`
            )
            .join('')
        : '<tr><td colspan="6" style="text-align:center;">No classes scheduled.</td></tr>';

      $$('.edit-class-btn', tbody).forEach((btn) => {
        btn.addEventListener('click', () => {
          const c = classes.find((x) => x.id === Number(btn.dataset.id));
          if (!c) return;
          $('#adm-class-id').value = c.id;
          $('#adm-class-title').value = c.title;
          $('#adm-class-cat').value = c.category;
          $('#adm-class-trainer').value = c.trainer_id;
          $('#adm-class-date').value = c.class_date;
          $('#adm-class-time').value = c.class_time;
          $('#adm-class-cap').value = c.capacity;
          $('#adm-class-submit').textContent = 'Update Class';
          $('#adm-class-cancel').style.display = 'inline-flex';
        });
      });

      $$('.del-class-btn', tbody).forEach((btn) => {
        btn.addEventListener('click', async () => {
          const ok = await API.confirmAction({
            title: 'Delete Class',
            message: `Delete gym class "${btn.dataset.title}"?`,
            confirmText: 'Delete Class',
          });
          if (!ok) return;
          try {
            await API.del(`/api/classes/${btn.dataset.id}`);
            API.showToast('Class deleted.', 'info');
            await refreshAllAdmin();
          } catch (err) {
            API.showToast(err.message, 'error');
          }
        });
      });
    }

    async function loadPlansAdmin() {
      const plans = await API.get('/api/memberships');
      const tbody = $('#adm-plans-body');
      tbody.innerHTML = plans
        .map(
          (p) => `
          <tr>
            <td>#${p.id}</td>
            <td><strong>${API.escapeHtml(p.name)}</strong> (${API.escapeHtml(p.tier)})</td>
            <td>$${p.monthly_price}</td>
            <td>$${p.yearly_price}</td>
            <td>
              <button type="button" class="btn btn-outline btn-sm edit-plan-btn" data-id="${p.id}">Edit</button>
              <button type="button" class="btn-danger-sm del-plan-btn" data-id="${p.id}" data-name="${API.escapeHtml(p.name)}">Delete</button>
            </td>
          </tr>`
        )
        .join('');

      $$('.edit-plan-btn', tbody).forEach((btn) => {
        btn.addEventListener('click', () => {
          const p = plans.find((x) => x.id === Number(btn.dataset.id));
          if (!p) return;
          $('#adm-plan-id').value = p.id;
          $('#adm-plan-name').value = p.name;
          $('#adm-plan-tier').value = p.tier;
          $('#adm-plan-monthly').value = p.monthly_price;
          $('#adm-plan-yearly').value = p.yearly_price;
          $('#adm-plan-desc').value = p.description;
          $('#adm-plan-submit').textContent = 'Update Plan';
          $('#adm-plan-cancel').style.display = 'inline-flex';
        });
      });

      $$('.del-plan-btn', tbody).forEach((btn) => {
        btn.addEventListener('click', async () => {
          const ok = await API.confirmAction({
            title: 'Delete Membership Plan',
            message: `Delete plan "${btn.dataset.name}"?`,
            confirmText: 'Delete Plan',
          });
          if (!ok) return;
          try {
            await API.del(`/api/memberships/${btn.dataset.id}`);
            API.showToast('Membership plan deleted.', 'info');
            await refreshAllAdmin();
          } catch (err) {
            API.showToast(err.message, 'error');
          }
        });
      });
    }

    async function loadMembersAdmin() {
      const members = await API.get('/api/members');
      const tbody = $('#adm-members-body');
      tbody.innerHTML = members.length
        ? members
            .map(
              (m) => `
            <tr>
              <td>#${m.id}</td>
              <td><strong>${API.escapeHtml(m.full_name)}</strong></td>
              <td>${API.escapeHtml(m.email)}</td>
              <td>${API.escapeHtml(m.fitness_goal || 'General')}</td>
              <td><span class="status-pill status-${API.escapeHtml(m.membership_status)}">${API.escapeHtml(m.membership_status)}</span></td>
              <td><button type="button" class="btn-danger-sm del-member-btn" data-id="${m.id}" data-name="${API.escapeHtml(m.full_name)}">Delete</button></td>
            </tr>`
            )
            .join('')
        : '<tr><td colspan="6" style="text-align:center;">No members found.</td></tr>';

      $$('.del-member-btn', tbody).forEach((btn) => {
        btn.addEventListener('click', async () => {
          const ok = await API.confirmAction({
            title: 'Delete Member',
            message: `Remove member "${btn.dataset.name}"?`,
            confirmText: 'Delete Member',
          });
          if (!ok) return;
          try {
            await API.del(`/api/members/${btn.dataset.id}`);
            API.showToast('Member deleted.', 'info');
            await refreshAllAdmin();
          } catch (err) {
            API.showToast(err.message, 'error');
          }
        });
      });
    }

    async function loadBookingsAndMessages() {
      const bookings = await API.get('/api/bookings');
      const bBody = $('#adm-bookings-body');
      bBody.innerHTML = bookings.length
        ? bookings
            .map(
              (b) => `
            <tr>
              <td>#${b.id}</td>
              <td>${API.escapeHtml(b.member_name || `Member #${b.member_id}`)}</td>
              <td>${API.escapeHtml(b.class_title || `Class #${b.class_id}`)}</td>
              <td>${API.escapeHtml(b.class_date || '')} ${API.escapeHtml(b.class_time || '')}</td>
              <td><span class="status-pill status-${API.escapeHtml(b.booking_status)}">${API.escapeHtml(b.booking_status)}</span></td>
              <td><button type="button" class="btn-danger-sm del-booking-btn" data-id="${b.id}">Remove</button></td>
            </tr>`
            )
            .join('')
        : '<tr><td colspan="6" style="text-align:center;">No bookings yet.</td></tr>';

      $$('.del-booking-btn', bBody).forEach((btn) => {
        btn.addEventListener('click', async () => {
          const ok = await API.confirmAction({
            title: 'Remove Booking',
            message: `Cancel booking #${btn.dataset.id}?`,
            confirmText: 'Remove',
          });
          if (!ok) return;
          try {
            await API.del(`/api/bookings/${btn.dataset.id}`);
            API.showToast('Booking removed.', 'info');
            await refreshAllAdmin();
          } catch (err) {
            API.showToast(err.message, 'error');
          }
        });
      });

      const messages = await API.get('/api/contact');
      const mBody = $('#adm-messages-body');
      mBody.innerHTML = messages.length
        ? messages
            .map(
              (msg) => `
            <tr>
              <td><strong>${API.escapeHtml(msg.name)}</strong><br><small style="color:var(--text-muted);">${API.escapeHtml(msg.email)}</small></td>
              <td><span class="slot-pill">${API.escapeHtml(msg.inquiry_type)}</span></td>
              <td>${API.escapeHtml(msg.subject)}</td>
              <td>${API.escapeHtml(msg.message)}</td>
              <td>${formatDate(msg.created_at)}</td>
            </tr>`
            )
            .join('')
        : '<tr><td colspan="5" style="text-align:center;">No contact messages received yet.</td></tr>';
    }

    async function refreshAllAdmin() {
      await Promise.all([
        loadOverview(),
        loadTrainersAdmin(),
        loadClassesAdmin(),
        loadPlansAdmin(),
        loadMembersAdmin(),
        loadBookingsAndMessages(),
      ]);
    }

    // Trainer form create/update
    $('#adm-trainer-cancel')?.addEventListener('click', () => {
      $('#adm-trainer-form').reset();
      $('#adm-trainer-id').value = '';
      $('#adm-trainer-submit').textContent = 'Add Trainer';
      $('#adm-trainer-cancel').style.display = 'none';
    });

    $('#adm-trainer-form')?.addEventListener('submit', async (e) => {
      e.preventDefault();
      const id = $('#adm-trainer-id').value;
      const payload = {
        name: $('#adm-trainer-name').value.trim(),
        specialization: $('#adm-trainer-spec').value.trim(),
        experience_years: Number($('#adm-trainer-exp').value),
        email: $('#adm-trainer-email').value.trim(),
        bio: $('#adm-trainer-bio').value.trim(),
      };
      try {
        if (id) await API.put(`/api/trainers/${id}`, payload);
        else await API.post('/api/trainers', payload);
        API.showToast(id ? 'Trainer updated!' : 'Trainer added!', 'success');
        $('#adm-trainer-cancel').click();
        await refreshAllAdmin();
      } catch (err) {
        API.showToast(err.message, 'error');
      }
    });

    // Class form create/update
    $('#adm-class-cancel')?.addEventListener('click', () => {
      $('#adm-class-form').reset();
      $('#adm-class-id').value = '';
      $('#adm-class-submit').textContent = 'Add Class';
      $('#adm-class-cancel').style.display = 'none';
    });

    $('#adm-class-form')?.addEventListener('submit', async (e) => {
      e.preventDefault();
      const id = $('#adm-class-id').value;
      const payload = {
        title: $('#adm-class-title').value.trim(),
        category: $('#adm-class-cat').value.trim(),
        trainer_id: Number($('#adm-class-trainer').value),
        class_date: $('#adm-class-date').value,
        class_time: $('#adm-class-time').value.trim(),
        capacity: Number($('#adm-class-cap').value),
      };
      try {
        if (id) await API.put(`/api/classes/${id}`, payload);
        else await API.post('/api/classes', payload);
        API.showToast(id ? 'Class updated!' : 'Class created!', 'success');
        $('#adm-class-cancel').click();
        await refreshAllAdmin();
      } catch (err) {
        API.showToast(err.message, 'error');
      }
    });

    // Plan form create/update
    $('#adm-plan-cancel')?.addEventListener('click', () => {
      $('#adm-plan-form').reset();
      $('#adm-plan-id').value = '';
      $('#adm-plan-submit').textContent = 'Add Plan';
      $('#adm-plan-cancel').style.display = 'none';
    });

    $('#adm-plan-form')?.addEventListener('submit', async (e) => {
      e.preventDefault();
      const id = $('#adm-plan-id').value;
      const payload = {
        name: $('#adm-plan-name').value.trim(),
        tier: $('#adm-plan-tier').value.trim(),
        monthly_price: Number($('#adm-plan-monthly').value),
        yearly_price: Number($('#adm-plan-yearly').value),
        description: $('#adm-plan-desc').value.trim(),
        features: ['Full Gym Access', 'BENZ AI Support'],
      };
      try {
        if (id) await API.put(`/api/memberships/${id}`, payload);
        else await API.post('/api/memberships', payload);
        API.showToast(id ? 'Membership plan updated!' : 'Membership plan created!', 'success');
        $('#adm-plan-cancel').click();
        await refreshAllAdmin();
      } catch (err) {
        API.showToast(err.message, 'error');
      }
    });

    await refreshAllAdmin();
  }

  document.addEventListener('DOMContentLoaded', () => {
    initMemberDashboard();
    initAdminDashboard();
  });
})();
