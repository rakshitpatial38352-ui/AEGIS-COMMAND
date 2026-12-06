/* Intelligence Reports & Informants CRUD */

(function () {
  let reportsCache = [];
  let missionsList = [];

  async function loadMissionOptions() {
    try {
      const res = await window.apiFetch('/api/missions');
      missionsList = res.data || [];
      const filterEl = document.getElementById('reportMissionFilter');
      const formEl = document.getElementById('reportMissionSelect');

      filterEl.innerHTML =
        '<option value="">All Missions</option>' +
        missionsList.map((m) => `<option value="${m.mission_id}">${window.escapeHtml(m.mission_code)} — ${window.escapeHtml(m.mission_name)}</option>`).join('');

      formEl.innerHTML = missionsList
        .map((m) => `<option value="${m.mission_id}">${window.escapeHtml(m.mission_code)} — ${window.escapeHtml(m.mission_name)}</option>`)
        .join('');
    } catch (err) {
      window.showToast(err.message, 'error');
    }
  }

  async function loadReports() {
    const params = new URLSearchParams();
    const search = document.getElementById('reportSearchInput').value.trim();
    const missionId = document.getElementById('reportMissionFilter').value;
    const conf = document.getElementById('reportConfFilter').value;

    if (search) params.set('search', search);
    if (missionId) params.set('mission_id', missionId);
    if (conf) params.set('confidentiality', conf);

    try {
      const res = await window.apiFetch('/api/reports?' + params.toString());
      reportsCache = res.data || [];
      renderReportsTable(reportsCache);
    } catch (err) {
      window.showToast(err.message, 'error');
    }
  }

  function renderReportsTable(reports) {
    const tbody = document.getElementById('reportsTableBody');
    if (!reports.length) {
      tbody.innerHTML = '<tr><td colspan="6" class="text-center text-secondary py-4">No intelligence reports found.</td></tr>';
      return;
    }

    tbody.innerHTML = reports
      .map(
        (r) => `
      <tr>
        <td class="font-mono-code small text-secondary text-nowrap">${window.escapeHtml(r.report_date)}</td>
        <td>
          <div class="fw-semibold text-white">${window.escapeHtml(r.report_title)}</div>
          <div class="small text-secondary text-truncate" style="max-width: 280px;">${window.escapeHtml(r.report_description)}</div>
        </td>
        <td>
          <div class="font-mono-code text-info small fw-semibold">${window.escapeHtml(r.mission_code)}</div>
          <div class="small text-secondary">${window.escapeHtml(r.mission_name)}</div>
        </td>
        <td>
          <div class="text-white small fw-semibold">${window.escapeHtml(r.informant_name)}</div>
          <div class="small text-secondary">${window.escapeHtml(r.informant_contact)} &bull; <span class="text-info">${window.escapeHtml(r.informant_reliability)}</span></div>
        </td>
        <td>${window.confidentialityBadge(r.confidentiality_level)}</td>
        <td class="text-end text-nowrap">
          <button class="btn btn-sm btn-ghost me-1" title="Read Brief" onclick="viewReportDetail(${r.report_id})"><i class="fa-solid fa-eye text-info"></i></button>
          <button class="btn btn-sm btn-ghost me-1" title="Edit" onclick="openEditReport(${r.report_id})"><i class="fa-solid fa-pen-to-square text-warning"></i></button>
          <button class="btn btn-sm btn-ghost" title="Delete" onclick="deleteReportRecord(${r.report_id}, '${window.escapeHtml(r.report_title)}')"><i class="fa-solid fa-trash-can text-danger"></i></button>
        </td>
      </tr>
    `
      )
      .join('');
  }

  window.viewReportDetail = function (id) {
    const r = reportsCache.find((x) => x.report_id === id);
    if (!r) return;
    document.getElementById('viewReportTitle').textContent = r.report_title;
    document.getElementById('viewReportMission').textContent = `${r.mission_code} — ${r.mission_name} (${r.mission_location})`;
    document.getElementById('viewReportBody').innerHTML = `
      <div class="d-flex flex-wrap gap-2 mb-3">
        ${window.confidentialityBadge(r.confidentiality_level)}
        <span class="badge-intel badge-ongoing">Filed: ${window.escapeHtml(r.report_date)}</span>
        <span class="badge-intel badge-active">Reliability: ${window.escapeHtml(r.informant_reliability)}</span>
      </div>
      <div class="p-3 rounded-3 mb-3" style="background: rgba(5,11,24,0.72); border: 1px solid rgba(148,168,204,0.16);">
        <div class="small text-uppercase text-secondary fw-bold mb-1">Informant Source</div>
        <div class="text-white fw-semibold">${window.escapeHtml(r.informant_name)}</div>
        <div class="small text-info font-mono-code">${window.escapeHtml(r.informant_contact)}</div>
      </div>
      <div class="p-3 rounded-3" style="background: rgba(5,11,24,0.72); border: 1px solid rgba(0,212,255,0.2);">
        <div class="small text-uppercase text-info fw-bold mb-1">Decrypted Intelligence Content</div>
        <p class="mb-0 text-light" style="white-space: pre-wrap;">${window.escapeHtml(r.report_description)}</p>
      </div>
    `;
    bootstrap.Modal.getOrCreateInstance(document.getElementById('viewReportModal')).show();
  };

  window.openEditReport = function (id) {
    const r = reportsCache.find((x) => x.report_id === id);
    if (!r) return;
    document.getElementById('reportModalTitle').innerHTML = '<i class="fa-solid fa-pen-to-square text-info me-2"></i>Edit Intelligence Report';
    document.getElementById('reportIdInput').value = r.report_id;
    document.getElementById('reportTitle').value = r.report_title;
    document.getElementById('reportDate').value = r.report_date;
    document.getElementById('reportMissionSelect').value = r.mission_id;
    document.getElementById('reportConfLevel').value = r.confidentiality_level;
    document.getElementById('informantName').value = r.informant_name;
    document.getElementById('informantContact').value = r.informant_contact;
    document.getElementById('informantReliability').value = r.informant_reliability;
    document.getElementById('reportDescription').value = r.report_description;
    bootstrap.Modal.getOrCreateInstance(document.getElementById('reportFormModal')).show();
  };

  window.deleteReportRecord = function (id, title) {
    window.confirmDelete({
      title: 'Purge Intelligence Report',
      message: `Delete intelligence report "${title}" permanently?`,
      onConfirm: async () => {
        try {
          const res = await window.apiFetch(`/api/reports/${id}`, { method: 'DELETE' });
          window.showToast(res.message, 'success');
          loadReports();
        } catch (err) {
          window.showToast(err.message, 'error');
        }
      },
    });
  };

  document.addEventListener('DOMContentLoaded', () => {
    loadMissionOptions();
    loadReports();

    document.getElementById('reportSearchInput').addEventListener('input', loadReports);
    document.getElementById('reportMissionFilter').addEventListener('change', loadReports);
    document.getElementById('reportConfFilter').addEventListener('change', loadReports);

    document.getElementById('openAddReportBtn').addEventListener('click', () => {
      document.getElementById('reportForm').reset();
      document.getElementById('reportIdInput').value = '';
      document.getElementById('reportDate').value = new Date().toISOString().slice(0, 10);
      document.getElementById('reportModalTitle').innerHTML = '<i class="fa-solid fa-file-shield text-info me-2"></i>File Intelligence Report';
      bootstrap.Modal.getOrCreateInstance(document.getElementById('reportFormModal')).show();
    });

    document.getElementById('reportForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      const id = document.getElementById('reportIdInput').value;
      const payload = {
        report_title: document.getElementById('reportTitle').value.trim(),
        report_date: document.getElementById('reportDate').value,
        mission_id: document.getElementById('reportMissionSelect').value,
        confidentiality_level: document.getElementById('reportConfLevel').value,
        informant_name: document.getElementById('informantName').value.trim(),
        informant_contact: document.getElementById('informantContact').value.trim(),
        informant_reliability: document.getElementById('informantReliability').value,
        report_description: document.getElementById('reportDescription').value.trim(),
      };
      if (!payload.report_title || !payload.report_date || !payload.mission_id || !payload.informant_name || !payload.informant_contact || !payload.report_description) {
        window.showToast('Please complete all required report and informant fields.', 'error');
        return;
      }
      try {
        const res = await window.apiFetch(id ? `/api/reports/${id}` : '/api/reports', {
          method: id ? 'PUT' : 'POST',
          body: JSON.stringify(payload),
        });
        window.showToast(res.message, 'success');
        bootstrap.Modal.getOrCreateInstance(document.getElementById('reportFormModal')).hide();
        loadReports();
      } catch (err) {
        window.showToast(err.message, 'error');
      }
    });
  });
})();
