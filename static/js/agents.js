/* Agent CRUD, Profile Dossier, and Skill Specialization Management */

(function () {
  let agentsCache = [];
  let skillsCatalog = [];

  async function loadAgents() {
    const search = document.getElementById('agentSearchInput').value.trim();
    const status = document.getElementById('agentStatusFilter').value;
    const clearance = document.getElementById('agentClearanceFilter').value;

    const params = new URLSearchParams();
    if (search) params.set('search', search);
    if (status) params.set('status', status);
    if (clearance) params.set('clearance', clearance);

    try {
      const res = await window.apiFetch('/api/agents?' + params.toString());
      agentsCache = res.data || [];
      renderAgentsTable(agentsCache);
    } catch (err) {
      window.showToast(err.message, 'error');
    }
  }

  async function loadSkillsCatalog() {
    try {
      const res = await window.apiFetch('/api/skills');
      skillsCatalog = res.data || [];
      const select = document.getElementById('skillSelect');
      if (select) {
        select.innerHTML = skillsCatalog
          .map((s) => `<option value="${s.skill_id}">${window.escapeHtml(s.skill_name)} (${window.escapeHtml(s.category)})</option>`)
          .join('');
      }
    } catch (err) {
      window.showToast(err.message, 'error');
    }
  }

  function renderAgentsTable(agents) {
    const tbody = document.getElementById('agentsTableBody');
    if (!agents.length) {
      tbody.innerHTML = '<tr><td colspan="7" class="text-center text-secondary py-4">No operatives match your criteria.</td></tr>';
      return;
    }

    tbody.innerHTML = agents
      .map(
        (a) => `
      <tr>
        <td>
          <div class="font-mono-code fw-bold text-info">${window.escapeHtml(a.codename)}</div>
          <div class="small text-secondary">Joined ${window.escapeHtml(a.joining_date)}</div>
        </td>
        <td>
          <div class="fw-semibold text-white">${window.escapeHtml(a.real_identity)}</div>
          <div class="small text-secondary">${window.escapeHtml(a.email)}</div>
        </td>
        <td>${window.confidentialityBadge(a.clearance_level)}</td>
        <td>${window.statusBadge(a.status)}</td>
        <td style="max-width: 240px;">
          <div class="small text-secondary text-truncate" title="${window.escapeHtml(a.skills_summary || 'None assigned')}">
            ${a.skills_summary ? window.escapeHtml(a.skills_summary) : '<span class="text-muted">No skills linked</span>'}
          </div>
          <span class="badge bg-info bg-opacity-10 text-info border border-info border-opacity-25 mt-1">${a.skill_count} skills</span>
        </td>
        <td>
          <span class="badge bg-primary bg-opacity-20 text-light">${a.total_missions || 0} total</span>
          ${Number(a.ongoing_missions) > 0 ? `<span class="badge bg-danger bg-opacity-25 text-danger ms-1">${a.ongoing_missions} active</span>` : ''}
        </td>
        <td class="text-end text-nowrap">
          <button class="btn btn-sm btn-ghost me-1" title="View Profile" onclick="viewAgentProfile(${a.agent_id})"><i class="fa-solid fa-eye text-info"></i></button>
          <button class="btn btn-sm btn-ghost me-1" title="Manage Skills" onclick="openAgentSkills(${a.agent_id})"><i class="fa-solid fa-bolt text-warning"></i></button>
          <button class="btn btn-sm btn-ghost me-1" title="Edit Agent" onclick="openEditAgent(${a.agent_id})"><i class="fa-solid fa-pen-to-square text-primary"></i></button>
          <button class="btn btn-sm btn-ghost" title="Delete Agent" onclick="deleteAgentRecord(${a.agent_id}, '${window.escapeHtml(a.codename)}')"><i class="fa-solid fa-trash-can text-danger"></i></button>
        </td>
      </tr>
    `
      )
      .join('');
  }

  window.openEditAgent = function (agentId) {
    const a = agentsCache.find((x) => x.agent_id === agentId);
    if (!a) return;
    document.getElementById('agentModalTitle').innerHTML = '<i class="fa-solid fa-pen-to-square text-info me-2"></i>Edit Operative Dossier';
    document.getElementById('agentIdInput').value = a.agent_id;
    document.getElementById('agentCodename').value = a.codename;
    document.getElementById('agentIdentity').value = a.real_identity;
    document.getElementById('agentEmail').value = a.email;
    document.getElementById('agentContact').value = a.contact_details;
    document.getElementById('agentClearance').value = a.clearance_level;
    document.getElementById('agentStatus').value = a.status;
    document.getElementById('agentJoiningDate').value = a.joining_date;
    bootstrap.Modal.getOrCreateInstance(document.getElementById('agentFormModal')).show();
  };

  window.deleteAgentRecord = function (agentId, codename) {
    window.confirmDelete({
      title: 'Purge Agent Dossier',
      message: `Permanently delete operative ${codename}? Associated mission assignments, skills, and team memberships will also be removed.`,
      onConfirm: async () => {
        try {
          const res = await window.apiFetch(`/api/agents/${agentId}`, { method: 'DELETE' });
          window.showToast(res.message, 'success');
          loadAgents();
        } catch (err) {
          window.showToast(err.message, 'error');
        }
      },
    });
  };

  window.viewAgentProfile = async function (agentId) {
    try {
      const res = await window.apiFetch(`/api/agents/${agentId}`);
      const p = res.data;
      document.getElementById('profileCodename').textContent = `${p.codename} // OPERATIVE DOSSIER`;
      document.getElementById('profileIdentity').textContent = `${p.real_identity} • ${p.email} • ${p.contact_details}`;

      const skillsHtml = p.skills.length
        ? p.skills
            .map(
              (s) => `
          <div class="d-flex justify-content-between align-items-center p-2 mb-2 rounded-2" style="background: rgba(5,11,24,0.7); border: 1px solid rgba(0,212,255,0.14);">
            <div>
              <div class="fw-semibold text-white small">${window.escapeHtml(s.skill_name)}</div>
              <div class="small text-secondary">${window.escapeHtml(s.specialization_notes || s.category)}</div>
            </div>
            <span class="badge-intel badge-ongoing">${window.escapeHtml(s.proficiency_level)}</span>
          </div>`
            )
            .join('')
        : '<div class="text-secondary small">No specialized skills assigned.</div>';

      const equipHtml = p.equipment.length
        ? p.equipment
            .map(
              (e) => `
          <div class="d-flex justify-content-between align-items-center p-2 mb-2 rounded-2" style="background: rgba(5,11,24,0.7); border: 1px solid rgba(148,168,204,0.14);">
            <div>
              <div class="fw-semibold text-white small">${window.escapeHtml(e.equipment_name)}</div>
              <div class="small font-mono-code text-info">${window.escapeHtml(e.serial_number)} &bull; ${window.escapeHtml(e.category)}</div>
            </div>
            ${window.statusBadge(e.condition_status)}
          </div>`
            )
            .join('')
        : '<div class="text-secondary small">No tactical equipment currently issued.</div>';

      const teamsHtml = p.teams.length
        ? p.teams
            .map(
              (t) => `<span class="badge-intel badge-planned me-2 mb-2"><i class="fa-solid fa-users-gear"></i>${window.escapeHtml(t.team_name)} (${window.escapeHtml(t.member_role)})</span>`
            )
            .join('')
        : '<div class="text-secondary small">Not assigned to any strike team.</div>';

      const missionsHtml = p.missions.length
        ? `<div class="table-responsive"><table class="table table-intel"><thead><tr><th>Code</th><th>Mission</th><th>Role</th><th>Status</th><th>Outcome</th><th>Rating</th></tr></thead><tbody>` +
          p.missions
            .map(
              (m) => `
            <tr>
              <td class="font-mono-code text-info small">${window.escapeHtml(m.mission_code)}</td>
              <td class="fw-semibold text-white">${window.escapeHtml(m.mission_name)}</td>
              <td class="small text-secondary">${window.escapeHtml(m.role_in_mission)}</td>
              <td>${window.statusBadge(m.mission_status)}</td>
              <td>${window.statusBadge(m.mission_outcome)}</td>
              <td class="font-mono-code">${m.performance_rating ? m.performance_rating + '/10' : '—'}</td>
            </tr>`
            )
            .join('') +
          '</tbody></table></div>'
        : '<div class="text-secondary small">No mission deployments on record.</div>';

      document.getElementById('agentProfileBody').innerHTML = `
        <div class="row g-3 mb-4">
          <div class="col-md-3"><div class="p-3 rounded-3 bg-dark bg-opacity-50 border border-secondary border-opacity-25"><div class="small text-secondary">Status</div><div class="mt-1">${window.statusBadge(p.status)}</div></div></div>
          <div class="col-md-3"><div class="p-3 rounded-3 bg-dark bg-opacity-50 border border-secondary border-opacity-25"><div class="small text-secondary">Clearance</div><div class="mt-1">${window.confidentialityBadge(p.clearance_level)}</div></div></div>
          <div class="col-md-3"><div class="p-3 rounded-3 bg-dark bg-opacity-50 border border-secondary border-opacity-25"><div class="small text-secondary">Inducted</div><div class="mt-1 fw-semibold text-white">${window.escapeHtml(p.joining_date)}</div></div></div>
          <div class="col-md-3"><div class="p-3 rounded-3 bg-dark bg-opacity-50 border border-secondary border-opacity-25"><div class="small text-secondary">Deployments</div><div class="mt-1 fw-semibold text-info">${p.missions.length} Missions</div></div></div>
        </div>
        <div class="mb-4"><h6 class="text-uppercase small text-secondary fw-bold mb-2">Strike Team Affiliations</h6>${teamsHtml}</div>
        <div class="row g-3 mb-4">
          <div class="col-md-6"><h6 class="text-uppercase small text-secondary fw-bold mb-2">Skills &amp; Specializations</h6>${skillsHtml}</div>
          <div class="col-md-6"><h6 class="text-uppercase small text-secondary fw-bold mb-2">Assigned Gadgets &amp; Gear</h6>${equipHtml}</div>
        </div>
        <div><h6 class="text-uppercase small text-secondary fw-bold mb-2">Mission Assignment History</h6>${missionsHtml}</div>
      `;
      bootstrap.Modal.getOrCreateInstance(document.getElementById('agentProfileModal')).show();
    } catch (err) {
      window.showToast(err.message, 'error');
    }
  };

  window.openAgentSkills = async function (agentId) {
    document.getElementById('skillsAgentId').value = agentId;
    await loadSkillsCatalog();
    await refreshAgentSkillsList(agentId);
    bootstrap.Modal.getOrCreateInstance(document.getElementById('agentSkillsModal')).show();
  };

  async function refreshAgentSkillsList(agentId) {
    try {
      const res = await window.apiFetch(`/api/agents/${agentId}`);
      const p = res.data;
      document.getElementById('skillsModalAgentName').textContent = p.codename;
      const list = document.getElementById('agentSkillsList');
      if (!p.skills.length) {
        list.innerHTML = '<div class="text-secondary small py-2">No skills assigned yet. Use the form above to add skills.</div>';
        return;
      }
      list.innerHTML = p.skills
        .map(
          (s) => `
        <div class="d-flex justify-content-between align-items-center p-2 mb-2 rounded-2" style="background: rgba(5,11,24,0.7); border: 1px solid rgba(148,168,204,0.16);">
          <div>
            <span class="fw-semibold text-white">${window.escapeHtml(s.skill_name)}</span>
            <span class="badge-intel badge-ongoing ms-2">${window.escapeHtml(s.proficiency_level)}</span>
            <div class="small text-secondary">${window.escapeHtml(s.specialization_notes || s.category)}</div>
          </div>
          <button type="button" class="btn btn-sm btn-ghost text-danger" onclick="removeSkillFromAgent(${p.agent_id}, ${s.skill_id})">
            <i class="fa-solid fa-xmark"></i>
          </button>
        </div>
      `
        )
        .join('');
    } catch (err) {
      window.showToast(err.message, 'error');
    }
  }

  window.removeSkillFromAgent = async function (agentId, skillId) {
    try {
      const res = await window.apiFetch(`/api/agents/${agentId}/skills/${skillId}`, { method: 'DELETE' });
      window.showToast(res.message, 'success');
      await refreshAgentSkillsList(agentId);
      loadAgents();
    } catch (err) {
      window.showToast(err.message, 'error');
    }
  };

  document.addEventListener('DOMContentLoaded', () => {
    loadAgents();
    loadSkillsCatalog();

    document.getElementById('agentSearchInput').addEventListener('input', loadAgents);
    document.getElementById('agentStatusFilter').addEventListener('change', loadAgents);
    document.getElementById('agentClearanceFilter').addEventListener('change', loadAgents);

    document.getElementById('openAddAgentBtn').addEventListener('click', () => {
      document.getElementById('agentForm').reset();
      document.getElementById('agentIdInput').value = '';
      document.getElementById('agentJoiningDate').value = new Date().toISOString().slice(0, 10);
      document.getElementById('agentModalTitle').innerHTML = '<i class="fa-solid fa-user-plus text-info me-2"></i>Recruit New Agent';
      bootstrap.Modal.getOrCreateInstance(document.getElementById('agentFormModal')).show();
    });

    document.getElementById('agentForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      const id = document.getElementById('agentIdInput').value;
      const payload = {
        codename: document.getElementById('agentCodename').value.trim(),
        real_identity: document.getElementById('agentIdentity').value.trim(),
        email: document.getElementById('agentEmail').value.trim(),
        contact_details: document.getElementById('agentContact').value.trim(),
        clearance_level: document.getElementById('agentClearance').value,
        status: document.getElementById('agentStatus').value,
        joining_date: document.getElementById('agentJoiningDate').value,
      };
      if (!payload.codename || !payload.real_identity || !payload.email || !payload.contact_details || !payload.joining_date) {
        window.showToast('Please complete all required agent fields.', 'error');
        return;
      }

      try {
        const res = await window.apiFetch(id ? `/api/agents/${id}` : '/api/agents', {
          method: id ? 'PUT' : 'POST',
          body: JSON.stringify(payload),
        });
        window.showToast(res.message, 'success');
        bootstrap.Modal.getOrCreateInstance(document.getElementById('agentFormModal')).hide();
        loadAgents();
      } catch (err) {
        window.showToast(err.message, 'error');
      }
    });

    document.getElementById('assignSkillForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      const agentId = document.getElementById('skillsAgentId').value;
      const payload = {
        skill_id: document.getElementById('skillSelect').value,
        proficiency_level: document.getElementById('skillProficiency').value,
        specialization_notes: document.getElementById('skillNotes').value.trim(),
      };
      try {
        const res = await window.apiFetch(`/api/agents/${agentId}/skills`, {
          method: 'POST',
          body: JSON.stringify(payload),
        });
        window.showToast(res.message, 'success');
        document.getElementById('skillNotes').value = '';
        await refreshAgentSkillsList(agentId);
        loadAgents();
      } catch (err) {
        window.showToast(err.message, 'error');
      }
    });

    document.getElementById('openNewSkillBtn').addEventListener('click', () => {
      document.getElementById('newSkillForm').reset();
      bootstrap.Modal.getOrCreateInstance(document.getElementById('newSkillModal')).show();
    });

    document.getElementById('newSkillForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      const payload = {
        skill_name: document.getElementById('newSkillName').value.trim(),
        category: document.getElementById('newSkillCategory').value.trim(),
        description: document.getElementById('newSkillDesc').value.trim(),
      };
      if (!payload.skill_name || !payload.category || !payload.description) {
        window.showToast('All skill fields are required.', 'error');
        return;
      }
      try {
        const res = await window.apiFetch('/api/skills', {
          method: 'POST',
          body: JSON.stringify(payload),
        });
        window.showToast(res.message, 'success');
        bootstrap.Modal.getOrCreateInstance(document.getElementById('newSkillModal')).hide();
        loadSkillsCatalog();
      } catch (err) {
        window.showToast(err.message, 'error');
      }
    });
  });
})();
