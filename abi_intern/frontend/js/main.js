/* ==========================================================================
   POWER HOUSE — Main Frontend Controller (Connected to FastAPI Backend)
   ========================================================================== */

(() => {
  'use strict';

  const API = window.PowerHouseAPI;
  const $ = (selector, scope = document) => scope.querySelector(selector);
  const $$ = (selector, scope = document) => Array.from(scope.querySelectorAll(selector));

  function isValidEmail(email) {
    return /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(String(email).trim());
  }

  function isValidPhone(phone) {
    const digits = String(phone).replace(/\D/g, '');
    return digits.length >= 7 && digits.length <= 15;
  }

  function initPreloader() {
    const preloader = $('#preloader');
    const yearEl = $('#current-year');
    if (yearEl) yearEl.textContent = new Date().getFullYear();
    if (!preloader) return;
    const hideLoader = () => preloader.classList.add('hidden');
    window.addEventListener('load', () => setTimeout(hideLoader, 300));
    setTimeout(hideLoader, 1800);
  }

  function applyImageFallback(img) {
    const fallbackSvg =
      'data:image/svg+xml;charset=UTF-8,' +
      encodeURIComponent(
        `<svg xmlns="http://www.w3.org/2000/svg" width="800" height="500" viewBox="0 0 800 500">
          <defs>
            <linearGradient id="g" x1="0" x2="1" y1="0" y2="1">
              <stop offset="0%" stop-color="#191922"/>
              <stop offset="100%" stop-color="#2b090e"/>
            </linearGradient>
          </defs>
          <rect width="800" height="500" fill="url(#g)"/>
          <text x="50%" y="50%" fill="#e50914" font-family="Arial, sans-serif" font-weight="bold" font-size="28" text-anchor="middle" dominant-baseline="middle">POWER HOUSE FITNESS</text>
        </svg>`
      );
    img.addEventListener('error', () => {
      if (img.dataset.fallbackApplied) return;
      img.dataset.fallbackApplied = 'true';
      img.src = fallbackSvg;
    });
  }

  function initImageFallbacks() {
    $$('img').forEach(applyImageFallback);
  }

  function initNavigation() {
    const header = $('#header');
    const mobileToggle = $('#mobile-menu-toggle');
    const mobileDrawer = $('#mobile-drawer');
    const backToTop = $('#back-to-top');
    const navLinks = $$('.nav-link');
    const sections = $$('main section[id]');

    function setMobileOpen(open) {
      if (!mobileToggle || !mobileDrawer) return;
      mobileToggle.classList.toggle('open', open);
      mobileDrawer.classList.toggle('open', open);
      mobileToggle.setAttribute('aria-expanded', String(open));
      mobileDrawer.setAttribute('aria-hidden', String(!open));
    }

    mobileToggle?.addEventListener('click', () => {
      setMobileOpen(!mobileDrawer.classList.contains('open'));
    });

    $$('.mobile-nav-link').forEach((link) => {
      link.addEventListener('click', () => setMobileOpen(false));
    });

    function onScroll() {
      const y = window.scrollY;
      header?.classList.toggle('scrolled', y > 30);
      backToTop?.classList.toggle('visible', y > 520);

      let currentId = 'home';
      sections.forEach((sec) => {
        if (y >= sec.offsetTop - 135) currentId = sec.id;
      });
      navLinks.forEach((link) => {
        const href = link.getAttribute('href') || '';
        link.classList.toggle('active', href === `#${currentId}`);
      });
    }

    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();

    backToTop?.addEventListener('click', () => {
      window.scrollTo({ top: 0, behavior: 'smooth' });
    });
  }

  function animateCounter(el, targetValue) {
    const target = Number(targetValue ?? el.dataset.target ?? 0);
    const duration = 1200;
    const startTime = performance.now();
    function step(now) {
      const progress = Math.min((now - startTime) / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 3);
      el.textContent = Math.floor(eased * target).toLocaleString();
      if (progress < 1) requestAnimationFrame(step);
      else el.textContent = target.toLocaleString();
    }
    requestAnimationFrame(step);
  }

  function initAnimations() {
    const reveals = $$('.reveal');
    const counters = $$('.counter');

    if ('IntersectionObserver' in window) {
      const revealObserver = new IntersectionObserver(
        (entries, obs) => {
          entries.forEach((entry) => {
            if (entry.isIntersecting) {
              entry.target.classList.add('visible');
              obs.unobserve(entry.target);
            }
          });
        },
        { threshold: 0.1 }
      );
      reveals.forEach((el) => revealObserver.observe(el));

      const counterObserver = new IntersectionObserver(
        (entries, obs) => {
          entries.forEach((entry) => {
            if (entry.isIntersecting) {
              animateCounter(entry.target);
              obs.unobserve(entry.target);
            }
          });
        },
        { threshold: 0.35 }
      );
      counters.forEach((el) => counterObserver.observe(el));
    } else {
      reveals.forEach((el) => el.classList.add('visible'));
    }
  }

  /* --------------------------------------------------------------------------
     PROGRAMS DATA & MODALS
     -------------------------------------------------------------------------- */
  const PROGRAMS_DATA = {
    'weight-training': {
      title: 'Weight Training',
      badge: 'Strength Foundation',
      img: 'https://images.unsplash.com/photo-1581009146145-b5ef050c2e1e?auto=format&fit=crop&w=900&q=80',
      summary: 'Master free weights, barbells, dumbbells, and guided machines to build resilient muscle and posture.',
      highlights: ['45–60 min structured push/pull or full-body sessions', 'Progressive weight tracking', 'Coached machine & free-weight setup']
    },
    'strength-training': {
      title: 'Strength Training',
      badge: 'Max Force & Power',
      img: 'https://images.unsplash.com/photo-1526506118085-60ce8714f8c5?auto=format&fit=crop&w=900&q=80',
      summary: 'Barbell compound training centered on squat, bench press, deadlift, and overhead press mechanics.',
      highlights: ['Calibrated racks & Olympic platforms', 'Low-rep strength blocks', 'Measurable strength milestones']
    },
    'bodybuilding': {
      title: 'Bodybuilding',
      badge: 'Hypertrophy & Symmetry',
      img: 'https://images.unsplash.com/photo-1583454110551-21f2fa2afe61?auto=format&fit=crop&w=900&q=80',
      summary: 'Targeted muscle-group splits emphasizing time under tension and balanced physique proportions.',
      highlights: ['Push-Pull-Legs & Upper/Lower splits', 'Isolation cable towers & plate-loaded stations', 'Macro guidance via Nutrition Hub']
    },
    'cardio-training': {
      title: 'Cardio Training',
      badge: 'Heart & Endurance',
      img: 'https://images.unsplash.com/photo-1538805060514-97d9cc17730c?auto=format&fit=crop&w=900&q=80',
      summary: 'Structured aerobic and anaerobic conditioning across curved treadmills, rowers, bikes, and stair climbers.',
      highlights: ['Zone 2 fat-oxidation & VO2 max intervals', 'Joint-friendly low-impact options', 'Real-time heart rate tracking']
    },
    'hiit': {
      title: 'HIIT',
      badge: 'Metabolic Burn',
      img: 'https://images.unsplash.com/photo-1599058917212-d750089bc07e?auto=format&fit=crop&w=900&q=80',
      summary: 'Fast-paced work-to-rest intervals designed to elevate metabolism and torch calories.',
      highlights: ['35–45 min high-energy circuits', 'Battle ropes, kettlebells & sprint ergs', 'Scalable intensity for every level']
    },
    'crossfit': {
      title: 'CrossFit',
      badge: 'Functional Conditioning',
      img: 'https://images.unsplash.com/photo-1517963879433-6ad2b056d712?auto=format&fit=crop&w=900&q=80',
      summary: 'Varied daily WODs combining Olympic lifts, gymnastics rigs, sleds, and endurance.',
      highlights: ['Coach-led warm-up, skill block & WOD', 'Every workout is scalable', 'Supportive athletic community']
    },
    'yoga': {
      title: 'Yoga',
      badge: 'Mobility & Mind',
      img: 'https://images.unsplash.com/photo-1544367567-0f2fcb009e0b?auto=format&fit=crop&w=900&q=80',
      summary: 'Athletic vinyasa flows and deep stretching crafted to unlock hips, shoulders, and recovery.',
      highlights: ['Improves squat depth & posture', 'Guided breathwork for recovery', 'Calm acoustic studio']
    },
    'zumba': {
      title: 'Zumba',
      badge: 'Dance Cardio',
      img: 'https://images.unsplash.com/photo-1518611012118-696072aa579a?auto=format&fit=crop&w=900&q=80',
      summary: 'Upbeat group dance workouts that make burning calories energetic and fun.',
      highlights: ['Beginner-friendly choreography', 'High-calorie rhythmic cardio', 'Evening & weekend sessions']
    },
    'personal-training': {
      title: 'Personal Training',
      badge: '1-on-1 Coaching',
      img: 'https://images.unsplash.com/photo-1571019613454-1cb2f99b2d8b?auto=format&fit=crop&w=900&q=80',
      summary: 'Dedicated private coaching customized to your anatomy, schedule, and transformation goals.',
      highlights: ['Custom periodized programming', 'Real-time form cueing', 'Private turf bay & check-ins']
    },
    'functional-training': {
      title: 'Functional Training',
      badge: 'Real-World Power',
      img: 'https://images.unsplash.com/photo-1541534741688-6078c6bfb5c5?auto=format&fit=crop&w=900&q=80',
      summary: 'Multi-planar movement patterns using kettlebells, TRX, sleds, and medicine balls.',
      highlights: ['Core stability & rotational power', 'Injury-resilience conditioning', 'Turf lane & functional rig']
    },
    'weight-loss': {
      title: 'Weight Loss',
      badge: 'Fat Loss Track',
      img: 'https://images.unsplash.com/photo-1518310383802-640c2de311b2?auto=format&fit=crop&w=900&q=80',
      summary: 'Structured fat-loss blueprint combining resistance circuits and sustainable nutrition habits.',
      highlights: ['Preserves lean muscle while cutting fat', 'Integrated BMI & calorie guidance', 'Coach & BENZ AI support']
    },
    'muscle-building': {
      title: 'Muscle Building',
      badge: 'Lean Mass',
      img: 'https://images.unsplash.com/photo-1532384748853-8f54a8f476e2?auto=format&fit=crop&w=900&q=80',
      summary: 'Progressive overload splits paired with high-protein nutrition strategies.',
      highlights: ['4-day or 5-day hypertrophy structure', 'Protein & surplus calculators', 'Tracked in Member Dashboard']
    },
    'beginner-training': {
      title: 'Beginner Training',
      badge: 'Foundation',
      img: 'https://images.unsplash.com/photo-1574680096145-d05b474e2155?auto=format&fit=crop&w=900&q=80',
      summary: 'Supportive onboarding track teaching safe lifting posture and gym confidence.',
      highlights: ['3-day full-body starter plan', 'Friendly floor coaching', '24/7 BENZ AI guidance']
    },
    'advanced-training': {
      title: 'Advanced Training',
      badge: 'Pro Peaking',
      img: 'https://images.unsplash.com/photo-1549060279-7e168fcee0c2?auto=format&fit=crop&w=900&q=80',
      summary: 'Periodized peak-performance blocks with heavy eccentric and athletic power work.',
      highlights: ['PR peaking & deload strategy', 'Competition racks & specialty bars', 'Performance tracking']
    }
  };

  function openModal(modalEl) {
    if (!modalEl) return;
    modalEl.classList.add('open');
    modalEl.setAttribute('aria-hidden', 'false');
    document.body.style.overflow = 'hidden';
  }

  function closeAllModals() {
    $$('.modal.open').forEach((m) => {
      m.classList.remove('open');
      m.setAttribute('aria-hidden', 'true');
    });
    document.body.style.overflow = '';
  }

  function initModalsAndGallery() {
    $$('[data-close-modal="true"]').forEach((el) => {
      el.addEventListener('click', closeAllModals);
    });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') closeAllModals();
    });

    const galleryModal = $('#gallery-modal');
    const galleryImg = $('#gallery-modal-img');
    const galleryTitle = $('#gallery-modal-title');
    const galleryDesc = $('#gallery-modal-desc');

    $$('.facility-card').forEach((card) => {
      card.addEventListener('click', () => {
        const img = $('img', card);
        if (!galleryModal || !img) return;
        galleryImg.src = img.src;
        galleryImg.alt = img.alt;
        galleryTitle.textContent = card.dataset.title || '';
        galleryDesc.textContent = card.dataset.desc || '';
        openModal(galleryModal);
      });
    });
  }

  function scrollToSection(hash) {
    const target = $(hash);
    if (target) target.scrollIntoView({ behavior: 'smooth' });
  }

  function activateBookingTab(formKey) {
    const tabBtn = $(`.booking-tab[data-form="${formKey}"]`);
    if (tabBtn) tabBtn.click();
  }

  function initPrograms() {
    const filterButtons = $$('#programs .filter-btn');
    const cards = $$('.program-card');

    filterButtons.forEach((btn) => {
      btn.addEventListener('click', () => {
        filterButtons.forEach((b) => b.classList.remove('active'));
        btn.classList.add('active');
        const filter = btn.dataset.filter;
        cards.forEach((card) => {
          const match = filter === 'all' || card.dataset.category === filter;
          card.classList.toggle('hidden-card', !match);
        });
      });
    });

    const modal = $('#program-modal');
    const modalContent = $('#program-modal-content');

    $$('.learn-more-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        const data = PROGRAMS_DATA[btn.dataset.programId];
        if (!data || !modal || !modalContent) return;

        modalContent.innerHTML = `
          <img class="modal-program-img" src="${data.img}" alt="${API.escapeHtml(data.title)}" />
          <span class="program-badge" style="position:static;display:inline-block;margin-bottom:10px;">${API.escapeHtml(data.badge)}</span>
          <h2 id="modal-program-title" class="section-title" style="font-size:2.1rem;margin-bottom:8px;">${API.escapeHtml(data.title)}</h2>
          <p style="color:var(--text-muted);margin-bottom:12px;">${API.escapeHtml(data.summary)}</p>
          <ul class="modal-program-highlights">
            ${data.highlights.map((item) => `<li><strong style="color:var(--red-bright);">&#10003;</strong> ${API.escapeHtml(item)}</li>`).join('')}
          </ul>
          <div class="modal-actions">
            <button type="button" class="btn btn-primary modal-book-trial">Book Free Trial</button>
            <button type="button" class="btn btn-outline modal-ask-benz">Ask BENZ About ${API.escapeHtml(data.title)}</button>
          </div>
        `;
        openModal(modal);

        $('.modal-book-trial', modalContent)?.addEventListener('click', () => {
          closeAllModals();
          activateBookingTab('trial');
          scrollToSection('#contact');
        });
        $('.modal-ask-benz', modalContent)?.addEventListener('click', () => {
          closeAllModals();
          window.BenzAssistant?.openAndAsk(`Tell me more about ${data.title} and how I should start.`);
        });
      });
    });
  }

  /* --------------------------------------------------------------------------
     BACKEND-HYDRATED SECTIONS: STATS, TRAINERS, CLASSES, MEMBERSHIPS, WORKOUTS
     -------------------------------------------------------------------------- */
  async function loadPublicStats() {
    try {
      const stats = await API.get('/api/dashboard/public-stats');
      const mEl = $('#stat-members');
      const tEl = $('#stat-trainers');
      const wEl = $('#stat-workouts');
      if (mEl && stats.total_members) {
        mEl.dataset.target = String(stats.total_members);
        animateCounter(mEl, stats.total_members);
      }
      if (tEl && stats.total_trainers) {
        tEl.dataset.target = String(stats.total_trainers);
        animateCounter(tEl, stats.total_trainers);
      }
      if (wEl && stats.total_workouts) {
        wEl.dataset.target = String(stats.total_workouts);
        animateCounter(wEl, stats.total_workouts);
      }
    } catch {
      // Backend offline fallback preserves initial numbers gracefully
    }
  }

  async function loadTrainers() {
    const grid = $('#trainers-grid');
    const ptCoachSelect = $('#pt-coach');
    if (!grid) return;

    try {
      const trainers = await API.get('/api/trainers');
      if (!trainers.length) {
        grid.innerHTML = '<div class="empty-state">No trainers found in the database yet.</div>';
        return;
      }

      grid.innerHTML = trainers
        .map(
          (t) => `
          <article class="trainer-card">
            <div class="trainer-img-box">
              <img src="${API.escapeHtml(t.image_url || 'https://images.unsplash.com/photo-1567013127542-490d757e51fc?auto=format&fit=crop&w=700&q=80')}" alt="Trainer ${API.escapeHtml(t.name)}" loading="lazy" />
              <span class="trainer-exp">${API.escapeHtml(t.experience_years)}+ Yrs Exp</span>
            </div>
            <div class="trainer-info">
              <h3>${API.escapeHtml(t.name)}</h3>
              <p class="trainer-role">${API.escapeHtml(t.specialization)}</p>
              <p class="trainer-bio">${API.escapeHtml(t.bio)}</p>
              <button type="button" class="btn btn-primary btn-full book-trainer-btn" data-trainer="${API.escapeHtml(t.name)}">Book Session</button>
            </div>
          </article>
        `
        )
        .join('');

      $$('img', grid).forEach(applyImageFallback);

      if (ptCoachSelect) {
        ptCoachSelect.innerHTML =
          '<option value="">Choose a Coach...</option>' +
          trainers
            .map((t) => `<option value="${API.escapeHtml(t.name)}">${API.escapeHtml(t.name)} — ${API.escapeHtml(t.specialization)}</option>`)
            .join('');
      }

      $$('.book-trainer-btn', grid).forEach((btn) => {
        btn.addEventListener('click', () => {
          activateBookingTab('trainer');
          if (ptCoachSelect) ptCoachSelect.value = btn.dataset.trainer || '';
          scrollToSection('#contact');
        });
      });
    } catch (err) {
      grid.innerHTML = `<div class="empty-state">Unable to load live trainers (${API.escapeHtml(err.message)}).</div>`;
    }
  }

  async function loadClasses() {
    const grid = $('#classes-grid');
    const searchInput = $('#classes-search');
    const filterBtns = $$('.class-filter-btn');
    if (!grid) return;

    let allClasses = [];
    let currentCategory = 'all';

    function renderClasses() {
      const q = (searchInput?.value || '').trim().toLowerCase();
      const filtered = allClasses.filter((c) => {
        const catOk = currentCategory === 'all' || c.category.toLowerCase().includes(currentCategory.toLowerCase());
        const qOk = !q || c.title.toLowerCase().includes(q) || (c.trainer_name || '').toLowerCase().includes(q) || c.category.toLowerCase().includes(q);
        return catOk && qOk;
      });

      if (!filtered.length) {
        grid.innerHTML = '<div class="empty-state">No classes match your current filter. Try another category or search term.</div>';
        return;
      }

      grid.innerHTML = filtered
        .map((c) => {
          const isFull = c.available_seats <= 0;
          return `
          <article class="class-card">
            <div class="class-card-top">
              <span class="slot-pill">${API.escapeHtml(c.category)}</span>
              <span class="seats-badge ${isFull ? 'full' : ''}">${isFull ? 'Class Full' : `${c.available_seats} / ${c.capacity} Seats Left`}</span>
            </div>
            <h3>${API.escapeHtml(c.title)}</h3>
            <p style="font-size:0.86rem;color:var(--text-muted);">${API.escapeHtml(c.description || '')}</p>
            <ul class="class-meta-list">
              <li><strong>Trainer:</strong> ${API.escapeHtml(c.trainer_name || 'Assigned Coach')}</li>
              <li><strong>Date:</strong> ${API.escapeHtml(c.class_date)}</li>
              <li><strong>Time:</strong> ${API.escapeHtml(c.class_time)} (${c.duration_minutes} min)</li>
              <li><strong>Intensity:</strong> ${API.escapeHtml(c.intensity)}</li>
            </ul>
            <button type="button" class="btn ${isFull ? 'btn-outline' : 'btn-primary'} btn-full book-class-btn" data-class-id="${c.id}" ${isFull ? 'disabled' : ''}>
              ${isFull ? 'Full' : 'Book Now'}
            </button>
          </article>
        `;
        })
        .join('');

      $$('.book-class-btn', grid).forEach((btn) => {
        btn.addEventListener('click', async () => {
          if (!API.getToken()) {
            API.showToast('Please log in or register to book a class seat.', 'info');
            setTimeout(() => {
              window.location.href = 'login.html';
            }, 650);
            return;
          }
          const classId = Number(btn.dataset.classId);
          API.setButtonLoading(btn, true, 'Booking...');
          try {
            await API.post('/api/bookings', { class_id: classId });
            API.showToast('Class seat confirmed! View it in your Member Dashboard.', 'success');
            await fetchAndRender();
          } catch (err) {
            API.showToast(err.message, 'error');
          } finally {
            API.setButtonLoading(btn, false);
          }
        });
      });
    }

    async function fetchAndRender() {
      try {
        allClasses = await API.get('/api/classes');
        renderClasses();
      } catch (err) {
        grid.innerHTML = `<div class="empty-state">Unable to load classes (${API.escapeHtml(err.message)}).</div>`;
      }
    }

    filterBtns.forEach((btn) => {
      btn.addEventListener('click', () => {
        filterBtns.forEach((b) => b.classList.remove('active'));
        btn.classList.add('active');
        currentCategory = btn.dataset.category || 'all';
        renderClasses();
      });
    });

    searchInput?.addEventListener('input', renderClasses);
    await fetchAndRender();
  }

  async function loadMembershipPlans() {
    const grid = $('#pricing-grid');
    const billingBtns = $$('.billing-btn');
    if (!grid) return;

    let plans = [];
    let activeCycle = 'monthly';

    function renderPlans() {
      if (!plans.length) {
        grid.innerHTML = '<div class="empty-state">No membership plans configured yet.</div>';
        return;
      }

      grid.innerHTML = plans
        .map((p) => {
          const price = activeCycle === 'yearly' ? p.yearly_price : p.monthly_price;
          const period = activeCycle === 'yearly' ? '/ year' : '/ month';
          return `
          <article class="pricing-card ${p.is_featured ? 'featured' : ''}">
            ${p.is_featured ? '<div class="popular-ribbon">MOST POPULAR</div>' : ''}
            <div class="pricing-head">
              <span class="plan-label">${API.escapeHtml(p.tier.toUpperCase())}</span>
              <h3>${API.escapeHtml(p.name)}</h3>
              <p class="plan-desc">${API.escapeHtml(p.description)}</p>
            </div>
            <div class="pricing-price">
              <span class="currency">$</span>
              <span class="amount">${Number(price).toFixed(0)}</span>
              <span class="period">${period}</span>
            </div>
            <p class="sample-rate-note">Simulated checkout &bull; Stored in SQLite</p>
            <ul class="plan-features">
              ${(p.features || []).map((f) => `<li>&#10003; ${API.escapeHtml(f)}</li>`).join('')}
            </ul>
            <button type="button" class="btn ${p.is_featured ? 'btn-primary' : 'btn-outline'} btn-full select-plan-btn" data-plan-id="${p.id}" data-plan-name="${API.escapeHtml(p.name)}" data-price="${price}">
              Join Plan
            </button>
          </article>
        `;
        })
        .join('');

      $$('.select-plan-btn', grid).forEach((btn) => {
        btn.addEventListener('click', async () => {
          const planId = Number(btn.dataset.planId);
          const planName = btn.dataset.planName;
          const price = btn.dataset.price;

          if (!API.getToken()) {
            sessionStorage.setItem('pending_plan_id', String(planId));
            sessionStorage.setItem('pending_plan_cycle', activeCycle);
            API.showToast(`Selected ${planName}. Please sign in or register to activate your plan.`, 'info');
            setTimeout(() => {
              window.location.href = `register.html?plan_id=${planId}&cycle=${activeCycle}`;
            }, 650);
            return;
          }

          const confirmed = await API.confirmAction({
            title: `Simulated Checkout — ${planName}`,
            message: `Confirm simulated ${activeCycle} membership activation for $${price} (${planName} Plan)? No real payment card is collected.`,
            confirmText: 'Activate Plan (Simulated)',
          });
          if (!confirmed) return;

          API.setButtonLoading(btn, true, 'Activating...');
          try {
            await API.post('/api/memberships/select', { plan_id: planId, billing_cycle: activeCycle });
            API.showToast(`${planName} membership activated! Redirecting to dashboard...`, 'success');
            setTimeout(() => {
              window.location.href = 'dashboard.html';
            }, 700);
          } catch (err) {
            API.showToast(err.message, 'error');
          } finally {
            API.setButtonLoading(btn, false);
          }
        });
      });
    }

    billingBtns.forEach((btn) => {
      btn.addEventListener('click', () => {
        billingBtns.forEach((b) => b.classList.remove('active'));
        btn.classList.add('active');
        activeCycle = btn.dataset.cycle === 'yearly' ? 'yearly' : 'monthly';
        renderPlans();
      });
    });

    try {
      plans = await API.get('/api/memberships');
      renderPlans();
    } catch (err) {
      grid.innerHTML = `<div class="empty-state">Unable to load membership plans (${API.escapeHtml(err.message)}).</div>`;
    }
  }

  async function loadWorkoutRecommendations() {
    const grid = $('#workouts-grid');
    const goalBtns = $$('.workout-filter-btn');
    if (!grid) return;

    let allWorkouts = [];
    let activeGoal = 'all';

    function renderWorkouts() {
      const list = activeGoal === 'all'
        ? allWorkouts
        : allWorkouts.filter((w) => w.goal.toLowerCase().includes(activeGoal.toLowerCase()) || w.level.toLowerCase().includes(activeGoal.toLowerCase()));

      if (!list.length) {
        grid.innerHTML = '<div class="empty-state">No workout recommendations found for that filter.</div>';
        return;
      }

      grid.innerHTML = list
        .map(
          (w) => `
          <article class="workout-card">
            <div class="class-card-top">
              <span class="slot-pill">${API.escapeHtml(w.level)}</span>
              <span style="font-size:0.78rem;color:var(--text-muted);">${w.days_per_week} days/wk &bull; ${w.duration_weeks} wks</span>
            </div>
            <h3>${API.escapeHtml(w.title)}</h3>
            <p style="font-size:0.86rem;color:var(--text-muted);">${API.escapeHtml(w.description)}</p>
            <ul class="workout-exercises">
              ${(w.exercises || []).map((ex) => `<li>&#9656; ${API.escapeHtml(ex)}</li>`).join('')}
            </ul>
            <button type="button" class="btn btn-outline btn-sm ask-benz-workout-btn" data-title="${API.escapeHtml(w.title)}">
              Ask BENZ About This Plan
            </button>
          </article>
        `
        )
        .join('');

      $$('.ask-benz-workout-btn', grid).forEach((btn) => {
        btn.addEventListener('click', () => {
          window.BenzAssistant?.openAndAsk(`Explain how to get the best results from the ${btn.dataset.title} workout plan.`);
        });
      });
    }

    goalBtns.forEach((btn) => {
      btn.addEventListener('click', () => {
        goalBtns.forEach((b) => b.classList.remove('active'));
        btn.classList.add('active');
        activeGoal = btn.dataset.goal || 'all';
        renderWorkouts();
      });
    });

    try {
      allWorkouts = await API.get('/api/workouts');
      renderWorkouts();
    } catch (err) {
      grid.innerHTML = `<div class="empty-state">Unable to load workout recommendations (${API.escapeHtml(err.message)}).</div>`;
    }
  }

  /* --------------------------------------------------------------------------
     5 FITNESS CALCULATORS (+ SAVE BMI TO SQLITE WHEN LOGGED IN)
     -------------------------------------------------------------------------- */
  function initCalculators() {
    const calcTabs = $$('.calc-tab');
    const calcPanels = $$('.calc-panel');

    calcTabs.forEach((tab) => {
      tab.addEventListener('click', () => {
        calcTabs.forEach((t) => t.classList.remove('active'));
        calcPanels.forEach((p) => p.classList.remove('active'));
        tab.classList.add('active');
        $(`#calc-${tab.dataset.calc}`)?.classList.add('active');
      });
    });

    function bindAskBenzResultButton(container, promptText) {
      $('.ask-benz-calc-btn', container)?.addEventListener('click', () => {
        window.BenzAssistant?.openAndAsk(promptText);
      });
    }

    $('#form-bmi')?.addEventListener('submit', async (e) => {
      e.preventDefault();
      const height = parseFloat($('#bmi-height').value);
      const weight = parseFloat($('#bmi-weight').value);
      const err = $('#bmi-error');
      const res = $('#bmi-result');
      err.textContent = '';

      if (!height || height < 100 || height > 250 || !weight || weight < 25 || weight > 300) {
        err.textContent = 'Please enter a valid height (100–250 cm) and weight (25–300 kg).';
        return;
      }

      const heightM = height / 100;
      const bmi = weight / (heightM * heightM);
      const bmiRounded = bmi.toFixed(1);
      let category = 'Normal Weight';
      if (bmi < 18.5) category = 'Underweight';
      else if (bmi >= 25 && bmi < 30) category = 'Overweight';
      else if (bmi >= 30) category = 'Obese Range';

      const minHealthy = (18.5 * heightM * heightM).toFixed(1);
      const maxHealthy = (24.9 * heightM * heightM).toFixed(1);
      const markerPos = Math.min(Math.max(((bmi - 14) / (38 - 14)) * 100, 3), 97);

      res.innerHTML = `
        <div>
          <div class="result-main-val">${bmiRounded} <span style="font-size:1.1rem;color:var(--text-muted);">kg/m&sup2;</span></div>
          <span class="result-badge">${category}</span>
          <div class="bmi-bar"><div class="bmi-marker" style="left:${markerPos}%;"></div></div>
          <div class="result-breakdown">
            <div>Estimated Healthy Weight Range: <strong>${minHealthy} kg – ${maxHealthy} kg</strong></div>
          </div>
          <div style="display:flex;flex-wrap:wrap;gap:8px;margin-top:14px;">
            <button type="button" class="btn btn-outline btn-sm ask-benz-calc-btn">Ask BENZ to Explain</button>
            <button type="button" class="btn btn-primary btn-sm save-bmi-db-btn">Save BMI to Dashboard</button>
          </div>
        </div>
      `;
      bindAskBenzResultButton(res, `My BMI is ${bmiRounded} (${category}). What workout and nutrition plan fits best?`);

      $('.save-bmi-db-btn', res)?.addEventListener('click', async (ev) => {
        const btn = ev.currentTarget;
        if (!API.getToken()) {
          API.showToast('Please log in to save BMI history to your Member Dashboard.', 'info');
          return;
        }
        API.setButtonLoading(btn, true, 'Saving...');
        try {
          await API.post('/api/dashboard/bmi', { height_cm: height, weight_kg: weight });
          API.showToast('BMI record saved to your Member Dashboard!', 'success');
        } catch (saveErr) {
          API.showToast(saveErr.message, 'error');
        } finally {
          API.setButtonLoading(btn, false);
        }
      });
    });

    $('#form-bmr')?.addEventListener('submit', (e) => {
      e.preventDefault();
      const gender = $('#bmr-gender').value;
      const age = parseInt($('#bmr-age').value, 10);
      const height = parseFloat($('#bmr-height').value);
      const weight = parseFloat($('#bmr-weight').value);
      const err = $('#bmr-error');
      const res = $('#bmr-result');
      err.textContent = '';

      if (!age || age < 14 || age > 100 || !height || height < 100 || height > 250 || !weight || weight < 25 || weight > 300) {
        err.textContent = 'Enter valid age (14–100), height (100–250 cm), and weight (25–300 kg).';
        return;
      }

      const bmr = Math.round(10 * weight + 6.25 * height - 5 * age + (gender === 'male' ? 5 : -161));
      res.innerHTML = `
        <div>
          <div class="result-main-val">${bmr.toLocaleString()} <span style="font-size:1.1rem;color:var(--text-muted);">kcal/day</span></div>
          <span class="result-badge">Basal Metabolic Rate</span>
          <div class="result-breakdown">
            <div>Sedentary Maintenance (~1.2x): <strong>${Math.round(bmr * 1.2).toLocaleString()} kcal</strong></div>
            <div>Moderate Training (~1.55x): <strong>${Math.round(bmr * 1.55).toLocaleString()} kcal</strong></div>
          </div>
          <button type="button" class="btn btn-outline btn-sm result-ask-benz ask-benz-calc-btn">Ask BENZ About My BMR</button>
        </div>
      `;
      bindAskBenzResultButton(res, `My estimated BMR is ${bmr} kcal/day. How should I plan my daily calories?`);
    });

    $('#form-calories')?.addEventListener('submit', (e) => {
      e.preventDefault();
      const gender = $('#cal-gender').value;
      const age = parseInt($('#cal-age').value, 10);
      const height = parseFloat($('#cal-height').value);
      const weight = parseFloat($('#cal-weight').value);
      const activity = parseFloat($('#cal-activity').value);
      const goal = $('#cal-goal').value;
      const err = $('#cal-error');
      const res = $('#cal-result');
      err.textContent = '';

      if (!age || age < 14 || age > 100 || !height || height < 100 || height > 250 || !weight || weight < 25 || weight > 300) {
        err.textContent = 'Enter valid age (14–100), height (100–250 cm), and weight (25–300 kg).';
        return;
      }

      const bmr = 10 * weight + 6.25 * height - 5 * age + (gender === 'male' ? 5 : -161);
      const maintenance = Math.round(bmr * activity);
      let targetCalories = maintenance;
      let goalLabel = 'Maintenance Calories';
      if (goal === 'loss') {
        targetCalories = Math.max(1200, maintenance - 500);
        goalLabel = 'Weight Loss Target (-500 kcal)';
      } else if (goal === 'gain') {
        targetCalories = maintenance + 300;
        goalLabel = 'Lean Muscle Gain (+300 kcal)';
      }
      const proteinG = Math.round(weight * 1.8);
      const fatG = Math.round((targetCalories * 0.25) / 9);
      const carbG = Math.max(50, Math.round((targetCalories - proteinG * 4 - fatG * 9) / 4));

      res.innerHTML = `
        <div>
          <div class="result-main-val">${targetCalories.toLocaleString()} <span style="font-size:1.1rem;color:var(--text-muted);">kcal/day</span></div>
          <span class="result-badge">${goalLabel}</span>
          <div class="result-breakdown">
            <div>Maintenance (TDEE): <strong>${maintenance.toLocaleString()} kcal</strong></div>
            <div>Macro Estimate: <strong>${proteinG}g Protein</strong> &bull; <strong>${carbG}g Carbs</strong> &bull; <strong>${fatG}g Fats</strong></div>
          </div>
          <button type="button" class="btn btn-outline btn-sm result-ask-benz ask-benz-calc-btn">Ask BENZ for a Meal Plan</button>
        </div>
      `;
      bindAskBenzResultButton(res, `My daily calorie target is ${targetCalories} kcal with ${proteinG}g protein. Suggest a meal plan.`);
    });

    $('#form-ideal')?.addEventListener('submit', (e) => {
      e.preventDefault();
      const gender = $('#ideal-gender').value;
      const height = parseFloat($('#ideal-height').value);
      const err = $('#ideal-error');
      const res = $('#ideal-result');
      err.textContent = '';

      if (!height || height < 120 || height > 240) {
        err.textContent = 'Please enter a valid height between 120 cm and 240 cm.';
        return;
      }
      const devineKg = (gender === 'male' ? 50 : 45.5) + 2.3 * (height / 2.54 - 60);
      const heightM = height / 100;
      const bmiLow = (18.5 * heightM * heightM).toFixed(1);
      const bmiHigh = (24.9 * heightM * heightM).toFixed(1);

      res.innerHTML = `
        <div>
          <div class="result-main-val">${Math.max(35, devineKg).toFixed(1)} <span style="font-size:1.1rem;color:var(--text-muted);">kg (Devine Est.)</span></div>
          <span class="result-badge">Healthy BMI Range: ${bmiLow} – ${bmiHigh} kg</span>
          <button type="button" class="btn btn-outline btn-sm result-ask-benz ask-benz-calc-btn">Ask BENZ About Healthy Weight</button>
        </div>
      `;
      bindAskBenzResultButton(res, `My estimated healthy weight range is ${bmiLow}–${bmiHigh} kg. What training should I prioritize?`);
    });

    $('#form-water')?.addEventListener('submit', (e) => {
      e.preventDefault();
      const weight = parseFloat($('#water-weight').value);
      const workoutMin = parseFloat($('#water-workout').value);
      const climateBonus = parseFloat($('#water-climate').value) || 0;
      const err = $('#water-error');
      const res = $('#water-result');
      err.textContent = '';

      if (!weight || weight < 25 || weight > 300 || isNaN(workoutMin) || workoutMin < 0 || workoutMin > 360) {
        err.textContent = 'Enter a valid weight (25–300 kg) and workout duration (0–360 min).';
        return;
      }

      const totalLiters = weight * 0.035 + (workoutMin / 30) * 0.35 + climateBonus;
      const glasses = Math.round((totalLiters * 1000) / 250);
      res.innerHTML = `
        <div>
          <div class="result-main-val">${totalLiters.toFixed(2)} <span style="font-size:1.1rem;color:var(--text-muted);">Liters / day</span></div>
          <span class="result-badge">Approx. ${glasses} Glasses (250 ml each)</span>
          <button type="button" class="btn btn-outline btn-sm result-ask-benz ask-benz-calc-btn">Ask BENZ Hydration Tips</button>
        </div>
      `;
      bindAskBenzResultButton(res, `My daily water intake estimate is ${totalLiters.toFixed(2)} liters. Share practical hydration tips.`);
    });
  }

  /* --------------------------------------------------------------------------
     NUTRITION, FAQ & BACKEND-CONNECTED CONTACT / INQUIRY FORMS
     -------------------------------------------------------------------------- */
  function initNutritionAndFaq() {
    const nutriTabs = $$('.nutri-tab');
    const nutriPanels = $$('.nutri-panel');
    nutriTabs.forEach((tab) => {
      tab.addEventListener('click', () => {
        nutriTabs.forEach((t) => t.classList.remove('active'));
        nutriPanels.forEach((p) => p.classList.remove('active'));
        tab.classList.add('active');
        $(`#nutri-${tab.dataset.nutri}`)?.classList.add('active');
      });
    });

    const dietPills = $$('.diet-pill');
    const nutriCards = $$('.nutri-card');
    dietPills.forEach((pill) => {
      pill.addEventListener('click', () => {
        dietPills.forEach((p) => p.classList.remove('active'));
        pill.classList.add('active');
        const diet = pill.dataset.diet;
        nutriCards.forEach((card) => {
          card.classList.toggle('hidden-card', !(diet === 'all' || card.dataset.dietType === diet));
        });
      });
    });

    $$('.faq-question').forEach((btn) => {
      btn.addEventListener('click', () => {
        const item = btn.closest('.faq-item');
        const isActive = item.classList.contains('active');
        $$('.faq-item').forEach((i) => {
          i.classList.remove('active');
          $('.faq-question', i)?.setAttribute('aria-expanded', 'false');
        });
        if (!isActive) {
          item.classList.add('active');
          btn.setAttribute('aria-expanded', 'true');
        }
      });
    });
  }

  function initForms() {
    const bookingTabs = $$('.booking-tab');
    const bookingForms = $$('.booking-form');

    bookingTabs.forEach((tab) => {
      tab.addEventListener('click', () => {
        bookingTabs.forEach((t) => t.classList.remove('active'));
        bookingForms.forEach((f) => f.classList.remove('active'));
        tab.classList.add('active');
        $(`#form-${tab.dataset.form}`)?.classList.add('active');
      });
    });

    async function submitContactToBackend(formEl, payloadBuilder, successMsg) {
      const feedback = $('.form-feedback', formEl);
      const btn = formEl.querySelector('button[type="submit"]');
      feedback.className = 'form-feedback';
      feedback.textContent = '';

      const { error, payload } = payloadBuilder();
      if (error) {
        feedback.classList.add('error');
        feedback.textContent = error;
        return;
      }

      API.setButtonLoading(btn, true, 'Submitting...');
      try {
        await API.post('/api/contact', payload);
        feedback.classList.add('success');
        feedback.textContent = successMsg;
        API.showToast(successMsg, 'success');
        formEl.reset();
      } catch (err) {
        feedback.classList.add('error');
        feedback.textContent = err.message;
        API.showToast(err.message, 'error');
      } finally {
        API.setButtonLoading(btn, false);
      }
    }

    $('#form-general')?.addEventListener('submit', (e) => {
      e.preventDefault();
      submitContactToBackend(
        e.currentTarget,
        () => {
          const name = $('#con-name').value.trim();
          const email = $('#con-email').value.trim();
          const subject = $('#con-subject').value.trim();
          const message = $('#con-msg').value.trim();
          if (name.length < 2) return { error: 'Please enter your name.' };
          if (!isValidEmail(email)) return { error: 'Please enter a valid email address.' };
          if (subject.length < 2) return { error: 'Please enter a subject.' };
          if (message.length < 5) return { error: 'Please enter a message (at least 5 characters).' };
          return { payload: { name, email, subject, message, inquiry_type: 'general' } };
        },
        'Message saved! Our front desk team will review it in the Admin Inbox.'
      );
    });

    $('#form-membership')?.addEventListener('submit', (e) => {
      e.preventDefault();
      submitContactToBackend(
        e.currentTarget,
        () => {
          const name = $('#mem-name').value.trim();
          const email = $('#mem-email').value.trim();
          const phone = $('#mem-phone').value.trim();
          const plan = $('#mem-plan').value;
          const goal = $('#mem-goal').value.trim() || 'General Fitness';
          if (name.length < 2) return { error: 'Please enter your full name.' };
          if (!isValidEmail(email)) return { error: 'Please enter a valid email address.' };
          if (!isValidPhone(phone)) return { error: 'Please enter a valid phone number.' };
          if (!plan) return { error: 'Please select a membership plan.' };
          return {
            payload: {
              name,
              email,
              phone,
              subject: `Membership Enquiry: ${plan}`,
              message: `Plan: ${plan}. Primary Goal: ${goal}`,
              inquiry_type: 'membership_enquiry'
            }
          };
        },
        'Membership enquiry submitted and saved to our database!'
      );
    });

    $('#form-trainer')?.addEventListener('submit', (e) => {
      e.preventDefault();
      submitContactToBackend(
        e.currentTarget,
        () => {
          const name = $('#pt-name').value.trim();
          const phone = $('#pt-phone').value.trim();
          const coach = $('#pt-coach').value;
          const date = $('#pt-date').value;
          const time = $('#pt-time').value;
          const email = $('#pt-email').value.trim();
          if (name.length < 2) return { error: 'Please enter your full name.' };
          if (!isValidPhone(phone)) return { error: 'Please enter a valid phone number.' };
          if (!coach) return { error: 'Please select a personal trainer.' };
          if (!date) return { error: 'Please choose a preferred date.' };
          if (!isValidEmail(email)) return { error: 'Please enter a valid email address.' };
          return {
            payload: {
              name,
              email,
              phone,
              subject: `Personal Trainer Request: ${coach}`,
              message: `Requested coach ${coach} on ${date} at ${time}.`,
              inquiry_type: 'trainer_request'
            }
          };
        },
        'Personal trainer session request saved!'
      );
    });

    $('#form-trial')?.addEventListener('submit', (e) => {
      e.preventDefault();
      submitContactToBackend(
        e.currentTarget,
        () => {
          const name = $('#trial-name').value.trim();
          const email = $('#trial-email').value.trim();
          const phone = $('#trial-phone').value.trim();
          const date = $('#trial-date').value;
          const prog = $('#trial-program').value;
          if (name.length < 2) return { error: 'Please enter your full name.' };
          if (!isValidEmail(email)) return { error: 'Please enter a valid email address.' };
          if (!isValidPhone(phone)) return { error: 'Please enter a valid phone number.' };
          if (!date) return { error: 'Please select your trial visit date.' };
          return {
            payload: {
              name,
              email,
              phone,
              subject: `Free 1-Day Trial Pass: ${date}`,
              message: `Visitor wants to try ${prog} on ${date}.`,
              inquiry_type: 'free_trial'
            }
          };
        },
        'Free 1-Day Trial Pass reserved in our system!'
      );
    });

    $('#newsletter-form')?.addEventListener('submit', (e) => {
      e.preventDefault();
      submitContactToBackend(
        e.currentTarget,
        () => {
          const email = $('#newsletter-email').value.trim();
          if (!isValidEmail(email)) return { error: 'Please enter a valid email address.' };
          return {
            payload: {
              name: 'Newsletter Subscriber',
              email,
              subject: 'POWER HOUSE Newsletter Subscription',
              message: 'Subscribed to weekly training & nutrition brief.',
              inquiry_type: 'newsletter'
            }
          };
        },
        'Subscribed! Thank you for joining the POWER HOUSE brief.'
      );
    });

    const copyBtn = $('#copy-address-btn');
    copyBtn?.addEventListener('click', () => {
      const addr = '742 Apex Performance Blvd, Metro District, Suite 100';
      navigator.clipboard?.writeText(addr).catch(() => {});
      API.showToast('Gym address copied to clipboard.', 'info');
    });
  }

  document.addEventListener('DOMContentLoaded', () => {
    initPreloader();
    initImageFallbacks();
    initNavigation();
    initAnimations();
    initPrograms();
    initModalsAndGallery();
    initCalculators();
    initNutritionAndFaq();
    initForms();

    loadPublicStats();
    loadTrainers();
    loadClasses();
    loadMembershipPlans();
    loadWorkoutRecommendations();
  });
})();
