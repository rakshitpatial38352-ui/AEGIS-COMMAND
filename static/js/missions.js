/* Mission CRUD, Multi-Agent Assignment, and Outcome Recording */

(function () {
  let missionsCache = [];
  let allAgents = [];

  async function loadMissions() {
    const search = document.getElementById('missionSearchInput').value.trim();
    const status = document.getElementById('missionStatusFilter').value;
    const priority = document.getElementById('missionPriorityFilter').value;

    const params = new URLSearchParams();
    if (search) params.set('search', search);
    if (status) params.set('status', status);
    if (priority) params.set('priority', priority);

    try {
      const res = await window.apiFetch('/api/missions?' + params.toString());
      missionsCache = res.data || [];
      renderMissionsTable(missionsCache);
    } catch (err) {
      window.showToast(err.message, 'error');
    }
  }

  async function loadAllAgents() {
    try {
      const res = await window.apiFetch('/api/agents');
      allAgents = res.data || [];
    } catch (err) {
      window.showToast(err.message, 'error');
    }
  }

  function renderMissionsTable(missions) {
    const tbody = document.getElementById('missionsTableBody');
    if (!missions.length) {
      tbody.innerHTML = '<tr><td colspan="7" class="text-center text-secondary py-4">No missions found.</td></tr>';
      return;
    }

    tbody.innerHTML = missions
      .map(
        (m) => `
      <tr>
        <td class="font-mono-code fw-bold text-info">${window.escapeHtml(m.mission_code)}</td>
        <td>
          <div class="fw-semibold text-white">${window.escapeHtml(m.mission_name)}</div>
          <div class="small text-secondary"><i class="fa-solid fa-location-dot me-1 text-danger"></i>${window.escapeHtml(m.location)}</div>
        </td>
        <td class="small text-secondary">
          <div>Start: <span class="text-light">${window.escapeHtml(m.start_date)}</span></div>
          <div>End: <span class="text-light">${m.end_date ? window.escapeHtml(m.end_date) : 'Open'}</span></div>
        </td>
        <td>${window.priorityBadge(m.priority)}</td>
        <td>${window.statusBadge(m.status)}</td>
        <td style="max-width: 230px;">
          <div class="small text-light text-truncate" title="${window.escapeHtml(m.assigned_codenames || 'None')}">
            ${m.assigned_codenames ? window.escapeHtml(m.assigned_codenames) : '<span class="text-muted">Unassigned</span>'}
          </div>
          <span class="badge bg-info bg-opacity-10 text-info border border-info border-opacity-25 mt-1">${m.assigned_count} operatives</span>
        </td>
        <td class="text-end text-nowrap">
          <button class="btn btn-sm btn-ghost me-1" title="View Objectives & Briefing" onclick="viewMissionDetail(${m.mission_id})"><i class="fa-solid fa-eye text-info"></i></button>
          <button class="btn btn-sm btn-ghost me-1" title="Assign Agents" onclick="openAssignAgents(${m.mission_id})"><i class="fa-solid fa-user-plus text-primary"></i></button>
          <button class="btn btn-sm btn-ghost me-1" title="Update Status & Outcomes" onclick="openOutcomeModal(${m.mission_id})"><i class="fa-solid fa-flag-checkered text-success"></i></button>
          <button class="btn btn-sm btn-ghost me-1" title="Edit Mission" onclick="openEditMission(${m.mission_id})"><i class="fa-solid fa-pen-to-square text-warning"></i></button>
          <button class="btn btn-sm btn-ghost" title="Delete Mission" onclick="deleteMissionRecord(${m.mission_id}, '${window.escapeHtml(m.mission_code)}')"><i class="fa-solid fa-trash-can text-danger"></i></button>
        </td>
      </tr>
    `
      )
      .join('');
  }

  window.openEditMission = function (missionId) {
    const m = missionsCache.find((x) => x.mission_id === missionId);
    if (!m) return;
    document.getElementById('missionModalTitle').innerHTML = '<i class="fa-solid fa-pen-to-square text-info me-2"></i>Edit Mission Dossier';
    document.getElementById('missionIdInput').value = m.mission_id;
    document.getElementById('missionCode').value = m.mission_code;
    document.getElementById('missionName').value = m.mission_name;
    document.getElementById('missionLocation').value = m.location;
    document.getElementById('missionPriority').value = m.priority;
    document.getElementById('missionStatus').value = m.status;
    document.getElementById('missionStartDate').value = m.start_date;
    document.getElementById('missionEndDate').value = m.end_date || '';
    document.getElementById('missionObjectives').value = m.objectives;
    bootstrap.Modal.getOrCreateInstance(document.getElementById('missionFormModal')).show();
  };

  window.deleteMissionRecord = function (missionId, code) {
    window.confirmDelete({
      title: 'Purge Mission Dossier',
      message: `Delete operation ${code}? All linked assignments and intelligence reports for this mission will also be deleted.`,
      onConfirm: async () => {
        try {
          const res = await window.apiFetch(`/api/missions/${missionId}`, { method: 'DELETE' });
          window.showToast(res.message, 'success');
          loadMissions();
        } catch (err) {
          window.showToast(err.message, 'error');
        }
      },
    });
  };

  window.viewMissionDetail = async function (missionId) {
    try {
      const res = await window.apiFetch(`/api/missions/${missionId}`);
      const m = res.data;
      document.getElementById('detailMissionTitle').textContent = `${m.mission_code} // ${m.mission_name}`;
      document.getElementById('detailMissionMeta').textContent = `${m.location} • ${m.start_date} to ${m.end_date || 'Ongoing'}`;

      const assignmentsHtml = m.assignments.length
        ? `<div class="table-responsive"><table class="table table-intel"><thead><tr><th>Codename</th><th>Role</th><th>Assigned</th><th>Outcome</th><th>Rating</th><th>Action</th></tr></thead><tbody>` +
          m.assignments
            .map(
              (a) => `
            <tr>
              <td><span class="font-mono-code text-info fw-semibold">${window.escapeHtml(a.codename)}</span><div class="small text-secondary">${window.escapeHtml(a.real_identity)}</div></td>
              <td class="text-white small">${window.escapeHtml(a.role_in_mission)}</td>
              <td class="small text-secondary">${window.escapeHtml(a.assigned_date)}</td>
              <td>${window.statusBadge(a.mission_outcome)}</td>
              <td class="font-mono-code">${a.performance_rating ? a.performance_rating + '/10' : '—'}</td>
              <td><button class="btn btn-sm btn-ghost text-danger" title="Unassign" onclick="unassignAgent(${m.mission_id}, ${a.agent_id})"><i class="fa-solid fa-user-minus"></i></button></td>
            </tr>`
            )
            .join('') +
          '</tbody></table></div>'
        : '<div class="text-secondary small">No operatives currently assigned.</div>';

      const reportsHtml = m.reports.length
        ? m.reports
            .map(
              (r) => `
          <div class="p-2 mb-2 rounded-2" style="background: rgba(5,11,24,0.7); border: 1px solid rgba(148,168,204,0.16);">
            <div class="d-flex justify-content-between align-items-center">
              <span class="fw-semibold text-white small">${window.escapeHtml(r.report_title)}</span>
              ${window.confidentialityBadge(r.confidentiality_level)}
            </div>
            <div class="small text-secondary">Informant: ${window.escapeHtml(r.informant_name)} (${window.escapeHtml(r.informant_reliability)}) &bull; ${window.escapeHtml(r.report_date)}</div>
          </div>`
            )
            .join('')
        : '<div class="text-secondary small">No intelligence reports linked to this operation yet.</div>';

      document.getElementById('missionDetailBody').innerHTML = `
        <div class="d-flex flex-wrap gap-2 mb-3">
          ${window.priorityBadge(m.priority)}
          ${window.statusBadge(m.status)}
        </div>
        <div class="p-3 rounded-3 mb-4" style="background: rgba(5,11,24,0.72); border: 1px solid rgba(0,212,255,0.18);">
          <div class="small text-uppercase text-info fw-bold mb-1">Mission Objectives</div>
          <p class="mb-0 text-light">${window.escapeHtml(m.objectives)}</p>
        </div>
        <h6 class="text-uppercase small text-secondary fw-bold mb-2">Assigned Strike Operatives (${m.assignments.length})</h6>
        <div class="mb-4">${assignmentsHtml}</div>
        <h6 class="text-uppercase small text-secondary fw-bold mb-2">Linked Intelligence Reports (${m.reports.length})</h6>
        <div>${reportsHtml}</div>
      `;
      bootstrap.Modal.getOrCreateInstance(document.getElementById('missionDetailModal')).show();
    } catch (err) {
      window.showToast(err.message, 'error');
    }
  };

  window.unassignAgent = async function (missionId, agentId) {
    try {
      const res = await window.apiFetch(`/api/missions/${missionId}/assignments/${agentId}`, { method: 'DELETE' });
      window.showToast(res.message, 'success');
      window.viewMissionDetail(missionId);
      loadMissions();
    } catch (err) {
      window.showToast(err.message, 'error');
    }
  };

  window.openAssignAgents = async function (missionId) {
    if (!allAgents.length) await loadAllAgents();
    try {
      const res = await window.apiFetch(`/api/missions/${missionId}`);
      const m = res.data;
      const existingMap = {};
      (m.assignments || []).forEach((a) => {
        existingMap[a.agent_id] = a.role_in_mission;
      });

      document.getElementById('assignMissionId').value = missionId;
      document.getElementById('assignMissionLabel').textContent = m.mission_code;

      const list = document.getElementById('assignAgentsChecklist');
      list.innerHTML = allAgents
        .map((ag) => {
          const checked = Object.prototype.hasOwnProperty.call(existingMap, ag.agent_id);
          const roleVal = checked ? existingMap[ag.agent_id] : 'Field Operative';
          return `
            <div class="agent-checklist-item d-flex flex-wrap align-items-center justify-content-between gap-2">
              <div class="form-check m-0">
                <input class="form-check-input assign-agent-cb" type="checkbox" value="${ag.agent_id}" id="assignCb_${ag.agent_id}" ${checked ? 'checked' : ''}>
                <label class="form-check-label ms-1" for="assignCb_${ag.agent_id}">
                  <span class="font-mono-code text-info fw-bold">${window.escapeHtml(ag.codename)}</span>
                  <span class="text-secondary small ms-2">${window.escapeHtml(ag.real_identity)}</span>
                  <span class="ms-2">${window.statusBadge(ag.status)}</span>
                </label>
              </div>
              <input type="text" class="form-control form-control-sm assign-agent-role" data-agent-id="${ag.agent_id}"
                     value="${window.escapeHtml(roleVal)}" placeholder="Role in mission" style="max-width: 240px;">
            </div>
          `;
        })
        .join('');

      bootstrap.Modal.getOrCreateInstance(document.getElementById('assignAgentsModal')).show();
    } catch (err) {
      window.showToast(err.message, 'error');
    }
  };

  window.openOutcomeModal = async function (missionId) {
    try {
      const res = await window.apiFetch(`/api/missions/${missionId}`);
      const m = res.data;
      document.getElementById('outcomeMissionId').value = missionId;
      document.getElementById('outcomeStatusSelect').value = m.status;
      document.getElementById('outcomeCompletionDate').value = m.end_date || new Date().toISOString().slice(0, 10);
      document.getElementById('outcomeDefaultSelect').value = m.status === 'Completed' ? 'Success' : m.status === 'Aborted' ? 'Aborted' : 'Success';

      const container = document.getElementById('outcomeAgentsContainer');
      if (!m.assignments.length) {
        container.innerHTML = '<div class="text-secondary small">No agents assigned to this mission.</div>';
      } else {
        container.innerHTML = m.assignments
          .map(
            (a) => `
          <div class="p-3 rounded-3 outcome-agent-row" data-agent-id="${a.agent_id}" style="background: rgba(5,11,24,0.72); border: 1px solid rgba(148,168,204,0.16);">
            <div class="d-flex justify-content-between align-items-center mb-2">
              <div>
                <span class="font-mono-code text-info fw-bold">${window.escapeHtml(a.codename)}</span>
                <span class="small text-secondary ms-2">${window.escapeHtml(a.role_in_mission)}</span>
              </div>
            </div>
            <div class="row g-2">
              <div class="col-md-4">
                <select class="form-select form-select-sm ao-outcome">
                  ${['Pending', 'Success', 'Partial Success', 'Failed', 'Aborted']
                    .map((opt) => `<option value="${opt}" ${a.mission_outcome === opt ? 'selected' : ''}>${opt}</option>`)
                    .join('')}
                </select>
              </div>
              <div class="col-md-3">
                <input type="number" min="1" max="10" class="form-control form-control-sm ao-rating"
                       placeholder="Rating (1-10)" value="${a.performance_rating || ''}">
              </div>
              <div class="col-md-5">
                <input type="text" class="form-control form-control-sm ao-notes"
                       placeholder="Performance notes..." value="${window.escapeHtml(a.performance_notes || '')}">
              </div>
            </div>
          </div>
        `
          )
          .join('');
      }
      bootstrap.Modal.getOrCreateInstance(document.getElementById('outcomeModal')).show();
    } catch (err) {
      window.showToast(err.message, 'error');
    }
  };

  document.addEventListener('DOMContentLoaded', () => {
    loadMissions();
    loadAllAgents();

    document.getElementById('missionSearchInput').addEventListener('input', loadMissions);
    document.getElementById('missionStatusFilter').addEventListener('change', loadMissions);
    document.getElementById('missionPriorityFilter').addEventListener('change', loadMissions);

    document.getElementById('openAddMissionBtn').addEventListener('click', () => {
      document.getElementById('missionForm').reset();
      document.getElementById('missionIdInput').value = '';
      document.getElementById('missionStartDate').value = new Date().toISOString().slice(0, 10);
      document.getElementById('missionModalTitle').innerHTML = '<i class="fa-solid fa-crosshairs text-info me-2"></i>Create Mission Dossier';
      bootstrap.Modal.getOrCreateInstance(document.getElementById('missionFormModal')).show();
    });

    document.getElementById('missionForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      const id = document.getElementById('missionIdInput').value;
      const payload = {
        mission_code: document.getElementById('missionCode').value.trim(),
        mission_name: document.getElementById('missionName').value.trim(),
        location: document.getElementById('missionLocation').value.trim(),
        priority: document.getElementById('missionPriority').value,
        status: document.getElementById('missionStatus').value,
        start_date: document.getElementById('missionStartDate').value,
        end_date: document.getElementById('missionEndDate').value || null,
        objectives: document.getElementById('missionObjectives').value.trim(),
      };
      if (!payload.mission_code || !payload.mission_name || !payload.location || !payload.start_date || !payload.objectives) {
        window.showToast('Please fill in all required mission fields.', 'error');
        return;
      }

      try {
        const res = await window.apiFetch(id ? `/api/missions/${id}` : '/api/missions', {
          method: id ? 'PUT' : 'POST',
          body: JSON.stringify(payload),
        });
        window.showToast(res.message, 'success');
        bootstrap.Modal.getOrCreateInstance(document.getElementById('missionFormModal')).hide();
        loadMissions();
      } catch (err) {
        window.showToast(err.message, 'error');
      }
    });

    document.getElementById('assignAgentsForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      const missionId = document.getElementById('assignMissionId').value;
      const checked = Array.from(document.querySelectorAll('.assign-agent-cb:checked'));
      if (!checked.length) {
        window.showToast('Select at least one operative to assign.', 'error');
        return;
      }

      const assignments = checked.map((cb) => {
        const roleInput = document.querySelector(`.assign-agent-role[data-agent-id="${cb.value}"]`);
        return {
          agent_id: Number(cb.value),
          role_in_mission: (roleInput ? roleInput.value.trim() : '') || 'Field Operative',
        };
      });

      try {
        const res = await window.apiFetch(`/api/missions/${missionId}/assignments`, {
          method: 'POST',
          body: JSON.stringify({ assignments }),
        });
        window.showToast(res.message, 'success');
        bootstrap.Modal.getOrCreateInstance(document.getElementById('assignAgentsModal')).hide();
        loadMissions();
      } catch (err) {
        window.showToast(err.message, 'error');
      }
    });

    document.getElementById('outcomeForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      const missionId = document.getElementById('outcomeMissionId').value;
      const rows = Array.from(document.querySelectorAll('.outcome-agent-row'));
      const agentOutcomes = rows.map((row) => ({
        agent_id: Number(row.dataset.agentId),
        mission_outcome: row.querySelector('.ao-outcome').value,
        performance_rating: row.querySelector('.ao-rating').value || null,
        performance_notes: row.querySelector('.ao-notes').value.trim(),
      }));

      const payload = {
        status: document.getElementById('outcomeStatusSelect').value,
        mission_outcome: document.getElementById('outcomeDefaultSelect').value,
        completion_date: document.getElementById('outcomeCompletionDate').value || null,
        agent_outcomes: agentOutcomes,
      };

      try {
        const res = await window.apiFetch(`/api/missions/${missionId}/outcomes`, {
          method: 'PUT',
          body: JSON.stringify(payload),
        });
        window.showToast(res.message, 'success');
        bootstrap.Modal.getOrCreateInstance(document.getElementById('outcomeModal')).hide();
        loadMissions();
      } catch (err) {
        window.showToast(err.message, 'error');
      }
    });
  });
})();
