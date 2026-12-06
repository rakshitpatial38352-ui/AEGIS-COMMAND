/* Shared frontend utilities, CSRF-safe API client, toast alerts, and confirmation modal */

(function () {
  const csrfMeta = document.querySelector('meta[name="csrf-token"]');
  const CSRF_TOKEN = csrfMeta ? csrfMeta.getAttribute('content') : '';

  window.escapeHtml = function (val) {
    if (val === null || val === undefined) return '';
    return String(val)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#039;');
  };

  window.showToast = function (message, type = 'info') {
    const container = document.getElementById('toastContainer');
    if (!container) return;

    const iconMap = {
      success: 'fa-circle-check text-success',
      error: 'fa-triangle-exclamation text-danger',
      info: 'fa-satellite-dish text-info',
    };

    const toast = document.createElement('div');
    toast.className = `intel-toast ${type === 'error' ? 'toast-error' : type === 'success' ? 'toast-success' : ''}`;
    toast.innerHTML = `
      <i class="fa-solid ${iconMap[type] || iconMap.info} fs-5"></i>
      <div class="flex-grow-1 small">${window.escapeHtml(message)}</div>
      <button type="button" class="btn-close btn-close-sm ms-2" aria-label="Close"></button>
    `;
    toast.querySelector('.btn-close').addEventListener('click', () => toast.remove());
    container.appendChild(toast);

    setTimeout(() => {
      toast.style.opacity = '0';
      toast.style.transform = 'translateX(20px)';
      toast.style.transition = 'all 0.25s ease';
      setTimeout(() => toast.remove(), 250);
    }, 4200);
  };

  window.apiFetch = async function (url, options = {}) {
    const method = (options.method || 'GET').toUpperCase();
    const headers = Object.assign({}, options.headers || {});
    if (['POST', 'PUT', 'PATCH', 'DELETE'].includes(method)) {
      headers['X-CSRFToken'] = CSRF_TOKEN;
      if (options.body && !(options.body instanceof FormData) && !headers['Content-Type']) {
        headers['Content-Type'] = 'application/json';
      }
    }

    const res = await fetch(url, {
      ...options,
      method,
      headers,
      credentials: 'same-origin',
    });

    if (res.status === 401) {
      window.location.href = '/login';
      throw new Error('Session expired. Redirecting to login...');
    }

    let payload = {};
    try {
      payload = await res.json();
    } catch {
      payload = { success: false, error: `Server returned status ${res.status}` };
    }

    if (!res.ok || payload.success === false) {
      throw new Error(payload.error || `Request failed (${res.status})`);
    }
    return payload;
  };

  let pendingConfirmHandler = null;
  window.confirmDelete = function ({ title = 'Confirm Deletion', message = 'Are you sure?', onConfirm }) {
    const modalEl = document.getElementById('confirmDeleteModal');
    if (!modalEl) return;
    document.getElementById('confirmDeleteTitle').textContent = title;
    document.getElementById('confirmDeleteMessage').textContent = message;
    pendingConfirmHandler = onConfirm;
    const modal = bootstrap.Modal.getOrCreateInstance(modalEl);
    modal.show();
  };

  document.addEventListener('DOMContentLoaded', () => {
    const confirmBtn = document.getElementById('confirmDeleteBtn');
    if (confirmBtn) {
      confirmBtn.addEventListener('click', async () => {
        if (!pendingConfirmHandler) return;
        confirmBtn.disabled = true;
        try {
          await pendingConfirmHandler();
          bootstrap.Modal.getOrCreateInstance(document.getElementById('confirmDeleteModal')).hide();
        } finally {
          confirmBtn.disabled = false;
          pendingConfirmHandler = null;
        }
      });
    }

    // Mobile sidebar toggle
    const sidebar = document.getElementById('appSidebar');
    const backdrop = document.getElementById('sidebarBackdrop');
    const toggleBtn = document.getElementById('sidebarToggleBtn');
    if (toggleBtn && sidebar && backdrop) {
      const closeSidebar = () => {
        sidebar.classList.remove('open');
        backdrop.classList.remove('open');
      };
      toggleBtn.addEventListener('click', () => {
        sidebar.classList.toggle('open');
        backdrop.classList.toggle('open');
      });
      backdrop.addEventListener('click', closeSidebar);
    }

    // Live UTC Zulu Clock
    const clockEl = document.getElementById('zuluClock');
    if (clockEl) {
      const tick = () => {
        const now = new Date();
        clockEl.textContent = now.toISOString().replace('T', ' ').slice(0, 19) + ' UTC';
      };
      tick();
      setInterval(tick, 1000);
    }
  });

  // Badge formatting helpers
  window.statusBadge = function (status) {
    const map = {
      Active: 'badge-active',
      Operational: 'badge-active',
      Available: 'badge-active',
      Completed: 'badge-active',
      Success: 'badge-active',
      'On Mission': 'badge-ongoing',
      Ongoing: 'badge-ongoing',
      Assigned: 'badge-ongoing',
      Planned: 'badge-planned',
      Standby: 'badge-standby',
      'Needs Maintenance': 'badge-standby',
      'In Maintenance': 'badge-standby',
      'Partial Success': 'badge-standby',
      Pending: 'badge-planned',
      Compromised: 'badge-danger',
      Aborted: 'badge-danger',
      Failed: 'badge-danger',
      Damaged: 'badge-danger',
      MIA: 'badge-danger',
      Retired: 'badge-muted',
      Decommissioned: 'badge-muted',
      Disbanded: 'badge-muted',
    };
    const cls = map[status] || 'badge-muted';
    return `<span class="badge-intel ${cls}">${window.escapeHtml(status)}</span>`;
  };

  window.priorityBadge = function (priority) {
    const map = {
      Critical: 'badge-danger',
      High: 'badge-standby',
      Medium: 'badge-ongoing',
      Low: 'badge-muted',
    };
    return `<span class="badge-intel ${map[priority] || 'badge-muted'}">${window.escapeHtml(priority)}</span>`;
  };

  window.confidentialityBadge = function (level) {
    const map = {
      'Eyes Only': 'badge-danger',
      'Top Secret': 'badge-standby',
      Secret: 'badge-ongoing',
      Confidential: 'badge-planned',
    };
    return `<span class="badge-intel ${map[level] || 'badge-muted'}"><i class="fa-solid fa-shield-halved"></i>${window.escapeHtml(level)}</span>`;
  };
})();
