/* Dashboard telemetry, KPIs, Chart.js visualizations & live activity feeds */

(function () {
  let missionChart = null;
  let agentChart = null;

  async function loadDashboard() {
    try {
      const res = await window.apiFetch('/api/dashboard');
      const { kpis, charts, recent_missions, latest_reports } = res.data;

      document.getElementById('kpiActiveAgents').textContent = kpis.active_agents ?? 0;
      document.getElementById('kpiTotalMissions').textContent = kpis.total_missions ?? 0;
      document.getElementById('kpiOngoingMissions').textContent = kpis.ongoing_missions ?? 0;
      document.getElementById('kpiCompletedMissions').textContent = kpis.completed_missions ?? 0;
      document.getElementById('kpiAvailableEquipment').textContent = kpis.available_equipment ?? 0;
      document.getElementById('kpiActiveTeams').textContent = kpis.active_teams ?? 0;

      renderMissionChart(charts.mission_monthly || []);
      renderAgentChart(charts.agent_status || []);
      renderRecentMissions(recent_missions || []);
      renderLatestReports(latest_reports || []);
    } catch (err) {
      window.showToast(err.message, 'error');
    }
  }

  function renderMissionChart(monthly) {
    const ctx = document.getElementById('missionActivityChart');
    if (!ctx) return;

    const labels = monthly.map((m) => m.month_label);
    const totals = monthly.map((m) => Number(m.total || 0));
    const completed = monthly.map((m) => Number(m.completed || 0));
    const ongoing = monthly.map((m) => Number(m.ongoing || 0));

    if (missionChart) missionChart.destroy();
    missionChart = new Chart(ctx, {
      type: 'bar',
      data: {
        labels,
        datasets: [
          {
            label: 'Total Operations',
            data: totals,
            backgroundColor: 'rgba(0, 212, 255, 0.25)',
            borderColor: '#00d4ff',
            borderWidth: 1.5,
            borderRadius: 6,
          },
          {
            label: 'Completed',
            data: completed,
            backgroundColor: 'rgba(16, 185, 129, 0.35)',
            borderColor: '#10b981',
            borderWidth: 1.5,
            borderRadius: 6,
          },
          {
            label: 'Ongoing',
            data: ongoing,
            backgroundColor: 'rgba(255, 46, 84, 0.35)',
            borderColor: '#ff2e54',
            borderWidth: 1.5,
            borderRadius: 6,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { labels: { color: '#cbd5e1', font: { size: 12 } } },
        },
        scales: {
          x: {
            ticks: { color: '#94a8cc' },
            grid: { color: 'rgba(255,255,255,0.05)' },
          },
          y: {
            beginAtZero: true,
            ticks: { stepSize: 1, color: '#94a8cc' },
            grid: { color: 'rgba(255,255,255,0.05)' },
          },
        },
      },
    });
  }

  function renderAgentChart(agentStats) {
    const ctx = document.getElementById('agentStatsChart');
    if (!ctx) return;

    const colorMap = {
      'On Mission': '#00d4ff',
      Active: '#10b981',
      Standby: '#f59e0b',
      Retired: '#64748b',
      MIA: '#ff2e54',
    };
    const labels = agentStats.map((s) => s.status);
    const values = agentStats.map((s) => Number(s.count || 0));
    const colors = labels.map((l) => colorMap[l] || '#3b82f6');

    if (agentChart) agentChart.destroy();
    agentChart = new Chart(ctx, {
      type: 'doughnut',
      data: {
        labels,
        datasets: [
          {
            data: values,
            backgroundColor: colors.map((c) => c + 'cc'),
            borderColor: '#060d1c',
            borderWidth: 3,
            hoverOffset: 8,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: '64%',
        plugins: {
          legend: {
            position: 'bottom',
            labels: { color: '#cbd5e1', padding: 14, usePointStyle: true },
          },
        },
      },
    });
  }

  function renderRecentMissions(missions) {
    const tbody = document.getElementById('recentMissionsBody');
    if (!missions.length) {
      tbody.innerHTML = '<tr><td colspan="6" class="text-center text-secondary py-4">No missions recorded yet.</td></tr>';
      return;
    }
    tbody.innerHTML = missions
      .map(
        (m) => `
      <tr>
        <td class="font-mono-code text-info small fw-semibold">${window.escapeHtml(m.mission_code)}</td>
        <td>
          <div class="fw-semibold text-white">${window.escapeHtml(m.mission_name)}</div>
          <div class="small text-secondary">${window.escapeHtml(m.start_date)}</div>
        </td>
        <td class="text-secondary small">${window.escapeHtml(m.location)}</td>
        <td>${window.priorityBadge(m.priority)}</td>
        <td>${window.statusBadge(m.status)}</td>
        <td><span class="badge bg-primary bg-opacity-25 text-info border border-info border-opacity-25">${m.agent_count} agents</span></td>
      </tr>
    `
      )
      .join('');
  }

  function renderLatestReports(reports) {
    const container = document.getElementById('latestReportsList');
    if (!reports.length) {
      container.innerHTML = '<div class="text-center text-secondary py-4">No intelligence reports filed yet.</div>';
      return;
    }
    container.innerHTML = reports
      .map(
        (r) => `
      <div class="p-3 mb-2 rounded-3" style="background: rgba(5, 11, 24, 0.72); border: 1px solid rgba(148, 168, 204, 0.14);">
        <div class="d-flex justify-content-between align-items-start gap-2 mb-1">
          <div class="fw-semibold text-white small">${window.escapeHtml(r.report_title)}</div>
          ${window.confidentialityBadge(r.confidentiality_level)}
        </div>
        <div class="d-flex flex-wrap gap-2 align-items-center small text-secondary">
          <span class="font-mono-code text-info">${window.escapeHtml(r.mission_code)}</span>
          <span>&bull;</span>
          <span><i class="fa-solid fa-user-ninja me-1"></i>${window.escapeHtml(r.informant_name)}</span>
          <span>&bull;</span>
          <span>${window.escapeHtml(r.report_date)}</span>
        </div>
      </div>
    `
      )
      .join('');
  }

  document.addEventListener('DOMContentLoaded', () => {
    loadDashboard();
    const refreshBtn = document.getElementById('refreshDashboardBtn');
    if (refreshBtn) {
      refreshBtn.addEventListener('click', () => {
        loadDashboard();
        window.showToast('Telemetry synchronized with MySQL database.', 'success');
      });
    }
  });
})();
