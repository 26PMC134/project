/**
 * iCaseHub Admin Live Stock Updater & Real-Time Sync Engine
 * Supports:
 * - Instant stepper adjustments (-5, -1, +1, +5, +10)
 * - Direct inline number input with Enter / Save button
 * - Live background polling (every 5 seconds) syncing inventory changes
 * - Real-time KPI counter synchronization without page refreshes
 */

(function () {
  'use strict';

  let pollInterval = null;
  let isPollingActive = true;
  const POLL_INTERVAL_MS = 5000;

  function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
      const cookies = document.cookie.split(';');
      for (let i = 0; i < cookies.length; i++) {
        const cookie = cookies[i].trim();
        if (cookie.substring(0, name.length + 1) === (name + '=')) {
          cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
          break;
        }
      }
    }
    return cookieValue;
  }

  function getCsrfToken() {
    return (
      getCookie('csrftoken') ||
      (document.querySelector('input[name=csrfmiddlewaretoken]')
        ? document.querySelector('input[name=csrfmiddlewaretoken]').value
        : '')
    );
  }

  function showToast(message, isSuccess = true) {
    let container = document.getElementById('admin-toast-container');
    if (!container) {
      container = document.createElement('div');
      container.id = 'admin-toast-container';
      document.body.appendChild(container);
    }

    const toast = document.createElement('div');
    toast.className = `admin-toast ${isSuccess ? 'toast-success' : 'toast-error'}`;
    toast.innerHTML = `<span>${isSuccess ? '✓' : '⚠️'}</span> <span>${message}</span>`;
    container.appendChild(toast);

    setTimeout(() => {
      toast.style.transition = 'opacity 0.3s, transform 0.3s';
      toast.style.opacity = '0';
      toast.style.transform = 'translateY(10px)';
      setTimeout(() => toast.remove(), 300);
    }, 2800);
  }

  function updateKpiCounters(kpis) {
    if (!kpis) return;
    const map = [
      { id: 'kpi-val-1', val: kpis.total_products },
      { id: 'kpi-val-2', val: kpis.total_stock },
      { id: 'kpi-val-3', val: kpis.low_stock_count },
      { id: 'kpi-val-4', val: kpis.out_of_stock_count },
    ];

    map.forEach((item) => {
      const el = document.getElementById(item.id);
      if (el && String(el.textContent).trim() !== String(item.val).trim()) {
        el.textContent = item.val;
        el.classList.add('flash-metric');
        setTimeout(() => el.classList.remove('flash-metric'), 600);
      }
    });
  }

  function updateClock() {
    const clockEl = document.getElementById('live-sync-clock');
    if (clockEl) {
      const now = new Date();
      clockEl.textContent = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
    }
  }

  function applyStockUpdate(wrapper, data, isLivePoll = false) {
    const currentStock = parseInt(wrapper.getAttribute('data-current-stock'), 10);
    const newStock = parseInt(data.stock, 10);

    const hasChanged = isNaN(currentStock) || currentStock !== newStock;

    wrapper.setAttribute('data-current-stock', newStock);

    // Update pill
    const pill = wrapper.querySelector('.stock-pill');
    if (pill) {
      pill.className = `stock-pill ${data.stock_class}`;
      pill.innerHTML = `<span>${data.stock_icon}</span> <span>${data.stock_text}</span>`;
    }

    // Update input (only if user is not currently typing in it)
    const input = wrapper.querySelector('.live-stock-input');
    if (input && document.activeElement !== input) {
      input.value = newStock;
    }

    // Update Django's list_editable field in the row if present
    const tr = wrapper.closest('tr');
    if (tr) {
      const editableInput = tr.querySelector('input[name$="-stock"]');
      if (editableInput && document.activeElement !== editableInput) {
        editableInput.value = newStock;
      }

      if (isLivePoll && hasChanged) {
        tr.classList.remove('live-flash-change');
        void tr.offsetWidth; // force reflow
        tr.classList.add('live-flash-change');
      }
    }

    if (!isLivePoll) {
      wrapper.classList.add('flash-success');
      setTimeout(() => wrapper.classList.remove('flash-success'), 800);
    }

    if (data.kpis) {
      updateKpiCounters(data.kpis);
    }
  }

  // --- API: Send Stock Change (Delta or Exact) ---
  async function sendStockUpdate(wrapper, payload) {
    const productId = wrapper.getAttribute('data-product-id');
    if (!productId) return;

    wrapper.classList.add('is-updating');
    const csrfToken = getCsrfToken();

    try {
      const response = await fetch(`/admin/store/product/${productId}/quick-stock/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
          'X-Requested-With': 'XMLHttpRequest',
        },
        body: JSON.stringify(payload),
      });

      const data = await response.json();

      if (response.ok && data.success) {
        applyStockUpdate(wrapper, data, false);
        showToast(`Stock updated to ${data.stock} units (Product #${productId})`, true);
      } else {
        showToast(data.error || 'Failed to update stock', false);
      }
    } catch (err) {
      console.error('Stock update network error:', err);
      showToast('Network error while saving stock', false);
    } finally {
      wrapper.classList.remove('is-updating');
    }
  }

  // --- API: Poll Live Feed for Visible Products ---
  async function pollLiveFeed() {
    if (!isPollingActive || document.hidden) return;

    const widgets = document.querySelectorAll('.live-stock-widget');
    if (!widgets.length) return;

    const ids = [];
    widgets.forEach((w) => {
      const id = w.getAttribute('data-product-id');
      if (id) ids.push(id);
    });

    try {
      const response = await fetch(`/admin/store/product/live-stock-feed/?ids=${ids.join(',')}`, {
        headers: {
          'X-Requested-With': 'XMLHttpRequest',
        },
      });

      if (!response.ok) return;

      const data = await response.json();
      if (!data.success || !Array.isArray(data.products)) return;

      let changedCount = 0;

      data.products.forEach((prod) => {
        const wrapper = document.querySelector(`.live-stock-widget[data-product-id="${prod.id}"]`);
        if (!wrapper) return;

        const currentStock = parseInt(wrapper.getAttribute('data-current-stock'), 10);
        if (currentStock !== prod.stock) {
          applyStockUpdate(wrapper, prod, true);
          changedCount++;
        }
      });

      if (data.kpis) {
        updateKpiCounters(data.kpis);
      }

      updateClock();

      if (changedCount > 0) {
        showToast(`Live Sync: ${changedCount} product stock level(s) updated`, true);
      }
    } catch (err) {
      console.warn('Live sync poll notice:', err);
    }
  }

  // --- Bind Interactive Controls ---
  function initLiveStockControls() {
    // 1. Stepper buttons
    document.querySelectorAll('.live-stock-widget .stock-btn').forEach((btn) => {
      if (btn.dataset.bound) return;
      btn.dataset.bound = 'true';

      btn.addEventListener('click', (e) => {
        e.preventDefault();
        e.stopPropagation();

        const wrapper = btn.closest('.live-stock-widget');
        const delta = parseInt(btn.getAttribute('data-delta'), 10);
        if (wrapper && !isNaN(delta)) {
          sendStockUpdate(wrapper, { delta: delta });
        }
      });
    });

    // 2. Direct stock inputs & save buttons
    document.querySelectorAll('.live-stock-widget').forEach((wrapper) => {
      const input = wrapper.querySelector('.live-stock-input');
      const saveBtn = wrapper.querySelector('.live-save-btn');

      if (!input || input.dataset.bound) return;
      input.dataset.bound = 'true';

      const triggerSave = () => {
        const val = parseInt(input.value, 10);
        if (!isNaN(val) && val >= 0) {
          const current = parseInt(wrapper.getAttribute('data-current-stock'), 10);
          if (val !== current) {
            sendStockUpdate(wrapper, { stock: val });
          }
        } else {
          showToast('Please enter a valid stock number', false);
          input.value = wrapper.getAttribute('data-current-stock') || 0;
        }
      };

      input.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') {
          e.preventDefault();
          triggerSave();
          input.blur();
        }
      });

      if (saveBtn) {
        saveBtn.addEventListener('click', (e) => {
          e.preventDefault();
          e.stopPropagation();
          triggerSave();
        });
      }
    });

    // 3. Live Sync Header Controls
    const refreshBtn = document.getElementById('live-refresh-btn');
    if (refreshBtn && !refreshBtn.dataset.bound) {
      refreshBtn.dataset.bound = 'true';
      refreshBtn.addEventListener('click', (e) => {
        e.preventDefault();
        pollLiveFeed();
        showToast('Live stock synchronized', true);
      });
    }

    const toggleBtn = document.getElementById('live-toggle-btn');
    const beacon = document.getElementById('live-sync-beacon');
    const modeText = document.getElementById('live-sync-mode');

    if (toggleBtn && !toggleBtn.dataset.bound) {
      toggleBtn.dataset.bound = 'true';
      toggleBtn.addEventListener('click', (e) => {
        e.preventDefault();
        isPollingActive = !isPollingActive;

        if (isPollingActive) {
          toggleBtn.textContent = '⏸ Pause Sync';
          toggleBtn.classList.remove('is-paused');
          if (beacon) beacon.classList.remove('is-paused');
          if (modeText) modeText.textContent = 'Active (every 5s)';
          showToast('Live sync resumed', true);
          pollLiveFeed();
        } else {
          toggleBtn.textContent = '▶ Resume Sync';
          toggleBtn.classList.add('is-paused');
          if (beacon) beacon.classList.add('is-paused');
          if (modeText) modeText.textContent = 'Paused';
          showToast('Live sync paused', false);
        }
      });
    }

    // Start background polling
    if (!pollInterval) {
      updateClock();
      pollInterval = setInterval(pollLiveFeed, POLL_INTERVAL_MS);
    }
  }

  // Handle tab visibility to pause when inactive
  document.addEventListener('visibilitychange', () => {
    if (!document.hidden && isPollingActive) {
      pollLiveFeed();
    }
  });

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initLiveStockControls);
  } else {
    initLiveStockControls();
  }
})();
