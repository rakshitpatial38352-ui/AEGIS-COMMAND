/* Mission History & Agent Assignment Performance Ledger */

(function () {
  async function loadAgentFilter() {
    try {
      const res = await window.apiFetch('/api/agents');
      const agents = res.data || [];
      document.getElementById('histAgentFilter').innerHTML =
        '<option value="">All Operatives</option>' +
        agents.map((a) => `<option value="${a.agent_id}">${window.escapeHtml(a.codename)} (${window.escapeHtml(a.real_identity)})</option>`).join('');
    } catch (err) {
      window.showToast(err.message, 'error');
    }
  }

  async function loadHistory() {
    const params = new URLSearchParams();
    const search = document.getElementById('histSearchInput').value.trim();
    const outcome = document.getElementById('histOutcomeFilter').value;
    const agentId = document.getElementById('histAgentFilter').value;

    if (search) params.set('search', search);
    if (outcome) params.set('outcome', outcome);
    if (agentId) params.set('agent_id', agentId);

    try {
      const res = await window.apiFetch('/api/history?' + params.toString());
      const { completed_missions, agent_history } = res.data;
      renderCompletedMissions(completed_missions || []);
      renderAgentHistory(agent_history || []);
    } catch (err) {
      window.showToast(err.message, 'error');
    }
  }

  function renderCompletedMissions(missions) {
    const tbody = document.getElementById('completedMissionsBody');
    if (!missions.length) {
      tbody.innerHTML = '<tr><td colspan="6" class="text-center text-secondary py-4">No concluded missions match your filter.</td></tr>';
      return;
    }
    tbody.innerHTML = missions
      .map(
        (m) => `
      <tr>
        <td class="font-mono-code text-info fw-bold">${window.escapeHtml(m.mission_code)}</td>
        <td>
          <div class="fw-semibold text-white">${window.escapeHtml(m.mission_name)}</div>
          <div class="small text-secondary">${window.escapeHtml(m.location)}</div>
        </td>
        <td class="font-mono-code small text-light">${window.escapeHtml(m.completion_date || m.end_date || '—')}</td>
        <td>${window.statusBadge(m.status)}</td>
        <td>
          <div class="small text-light">${m.agents_involved ? window.escapeHtml(m.agents_involved) : '<span class="text-muted">None</span>'}</div>
          <div class="small text-secondary">${m.agent_count} operative(s)</div>
        </td>
        <td class="font-mono-code text-info fw-semibold">${m.avg_rating ? m.avg_rating + ' / 10' : '—'}</td>
      </tr>
    `
      )
      .join('');
  }

  function renderAgentHistory(rows) {
    const tbody = document.getElementById('agentHistoryBody');
    if (!rows.length) {
      tbody.innerHTML = '<tr><td colspan="7" class="text-center text-secondary py-4">No assignment records match your filter.</td></tr>';
      return;
    }
    tbody.innerHTML = rows
      .map(
        (r) => `
      <tr>
        <td>
          <div class="font-mono-code text-info fw-bold">${window.escapeHtml(r.codename)}</div>
          <div class="small text-secondary">${window.escapeHtml(r.real_identity)}</div>
        </td>
        <td>
          <div class="fw-semibold text-white">${window.escapeHtml(r.mission_name)}</div>
          <div class="small font-mono-code text-secondary">${window.escapeHtml(r.mission_code)}</div>
        </td>
        <td class="small text-light">${window.escapeHtml(r.role_in_mission)}</td>
        <td class="small text-secondary">
          <div>In: ${window.escapeHtml(r.assigned_date)}</div>
          <div>Out: ${window.escapeHtml(r.completion_date || 'Active')}</div>
        </td>
        <td>${window.statusBadge(r.mission_outcome)}</td>
        <td class="font-mono-code text-info">${r.performance_rating ? r.performance_rating + '/10' : '—'}</td>
        <td class="small text-secondary" style="max-width: 280px;">${window.escapeHtml(r.performance_notes || '—')}</td>
      </tr>
    `
      )
      .join('');
  }

  document.addEventListener('DOMContentLoaded', () => {
    loadAgentFilter();
    loadHistory();
    document.getElementById('histSearchInput').addEventListener('input', loadHistory);
    document.getElementById('histOutcomeFilter').addEventListener('change', loadHistory);
    document.getElementById('histAgentFilter').addEventListener('change', loadHistory);
  });
})();
