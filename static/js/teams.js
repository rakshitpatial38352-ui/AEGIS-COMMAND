/* Teams & Team Members Roster Management */

(function () {
  let teamsCache = [];
  let allAgents = [];

  async function loadAgentsOptions() {
    try {
      const res = await window.apiFetch('/api/agents');
      allAgents = res.data || [];
      const leaderSelect = document.getElementById('teamLeaderSelect');
      const memberSelect = document.getElementById('rosterAgentSelect');

      leaderSelect.innerHTML =
        '<option value="">-- Unassigned --</option>' +
        allAgents.map((a) => `<option value="${a.agent_id}">${window.escapeHtml(a.codename)} (${window.escapeHtml(a.real_identity)})</option>`).join('');

      memberSelect.innerHTML = allAgents
        .map((a) => `<option value="${a.agent_id}">${window.escapeHtml(a.codename)} — ${window.escapeHtml(a.real_identity)}</option>`)
        .join('');
    } catch (err) {
      window.showToast(err.message, 'error');
    }
  }

  async function loadTeams() {
    const params = new URLSearchParams();
    const search = document.getElementById('teamSearchInput').value.trim();
    const status = document.getElementById('teamStatusFilter').value;
    if (search) params.set('search', search);
    if (status) params.set('status', status);

    try {
      const res = await window.apiFetch('/api/teams?' + params.toString());
      teamsCache = res.data || [];
      renderTeamsGrid(teamsCache);
    } catch (err) {
      window.showToast(err.message, 'error');
    }
  }

  function renderTeamsGrid(teams) {
    const grid = document.getElementById('teamsGrid');
    if (!teams.length) {
      grid.innerHTML = '<div class="col-12 text-center text-secondary py-5">No strike teams match your filter.</div>';
      return;
    }

    grid.innerHTML = teams
      .map(
        (t) => `
      <div class="col-md-6 col-xl-4">
        <div class="glass-card p-4 h-100 d-flex flex-column">
          <div class="d-flex justify-content-between align-items-start gap-2 mb-2">
            <div>
              <h5 class="fw-bold text-white mb-1">${window.escapeHtml(t.team_name)}</h5>
              <div class="small text-secondary">
                <i class="fa-solid fa-crown text-warning me-1"></i>Leader:
                <span class="font-mono-code text-info fw-semibold">${t.leader_codename ? window.escapeHtml(t.leader_codename) : 'Unassigned'}</span>
              </div>
            </div>
            ${window.statusBadge(t.status)}
          </div>
          <p class="small text-secondary flex-grow-1 my-3">${window.escapeHtml(t.description)}</p>
          <div class="p-2 rounded-2 mb-3" style="background: rgba(5,11,24,0.7); border: 1px solid rgba(148,168,204,0.14);">
            <div class="d-flex justify-content-between align-items-center mb-1">
              <span class="small text-uppercase text-muted fw-bold">Operatives (${t.member_count})</span>
            </div>
            <div class="small text-light text-truncate" title="${window.escapeHtml(t.member_codenames || 'None')}">
              ${t.member_codenames ? window.escapeHtml(t.member_codenames) : '<span class="text-muted">No members assigned</span>'}
            </div>
          </div>
          <div class="d-flex gap-2">
            <button class="btn btn-sm btn-cyber flex-grow-1" onclick="openTeamRoster(${t.team_id})">
              <i class="fa-solid fa-users me-1"></i>Roster (${t.member_count})
            </button>
            <button class="btn btn-sm btn-ghost" title="Edit Team" onclick="openEditTeam(${t.team_id})"><i class="fa-solid fa-pen-to-square text-warning"></i></button>
            <button class="btn btn-sm btn-ghost" title="Delete Team" onclick="deleteTeamRecord(${t.team_id}, '${window.escapeHtml(t.team_name)}')"><i class="fa-solid fa-trash-can text-danger"></i></button>
          </div>
        </div>
      </div>
    `
      )
      .join('');
  }

  window.openEditTeam = function (teamId) {
    const t = teamsCache.find((x) => x.team_id === teamId);
    if (!t) return;
    document.getElementById('teamModalTitle').innerHTML = '<i class="fa-solid fa-pen-to-square text-info me-2"></i>Edit Strike Team';
    document.getElementById('teamIdInput').value = t.team_id;
    document.getElementById('teamName').value = t.team_name;
    document.getElementById('teamLeaderSelect').value = t.team_leader_id || '';
    document.getElementById('teamStatus').value = t.status;
    document.getElementById('teamDescription').value = t.description;
    bootstrap.Modal.getOrCreateInstance(document.getElementById('teamFormModal')).show();
  };

  window.deleteTeamRecord = function (teamId, name) {
    window.confirmDelete({
      title: 'Disband & Delete Team',
      message: `Permanently delete "${name}"? Agents remain in the agency registry, only team membership links are removed.`,
      onConfirm: async () => {
        try {
          const res = await window.apiFetch(`/api/teams/${teamId}`, { method: 'DELETE' });
          window.showToast(res.message, 'success');
          loadTeams();
        } catch (err) {
          window.showToast(err.message, 'error');
        }
      },
    });
  };

  window.openTeamRoster = async function (teamId) {
    document.getElementById('rosterTeamId').value = teamId;
    await refreshTeamRoster(teamId);
    bootstrap.Modal.getOrCreateInstance(document.getElementById('teamMembersModal')).show();
  };

  async function refreshTeamRoster(teamId) {
    try {
      const res = await window.apiFetch(`/api/teams/${teamId}`);
      const t = res.data;
      document.getElementById('rosterTeamTitle').textContent = t.team_name;
      document.getElementById('rosterTeamLeader').textContent = t.leader_codename
        ? `Team Leader: ${t.leader_codename} (${t.leader_name})`
        : 'No Team Leader Assigned';

      const list = document.getElementById('teamMembersList');
      if (!t.members.length) {
        list.innerHTML = '<div class="text-secondary small py-2">No operatives currently assigned to this team.</div>';
        return;
      }
      list.innerHTML = t.members
        .map(
          (m) => `
        <div class="d-flex justify-content-between align-items-center p-2 mb-2 rounded-2" style="background: rgba(5,11,24,0.72); border: 1px solid rgba(148,168,204,0.16);">
          <div>
            <span class="font-mono-code text-info fw-bold">${window.escapeHtml(m.codename)}</span>
            <span class="text-white small ms-2">${window.escapeHtml(m.real_identity)}</span>
            ${m.is_leader ? '<span class="badge bg-warning bg-opacity-25 text-warning ms-2">LEADER</span>' : ''}
            <div class="small text-secondary">${window.escapeHtml(m.member_role)} &bull; Joined ${window.escapeHtml(m.joined_date)}</div>
          </div>
          <div class="d-flex align-items-center gap-2">
            ${window.statusBadge(m.agent_status)}
            <button class="btn btn-sm btn-ghost text-danger" title="Remove from Team" onclick="removeMemberFromTeam(${t.team_id}, ${m.agent_id})">
              <i class="fa-solid fa-user-minus"></i>
            </button>
          </div>
        </div>
      `
        )
        .join('');
    } catch (err) {
      window.showToast(err.message, 'error');
    }
  }

  window.removeMemberFromTeam = async function (teamId, agentId) {
    try {
      const res = await window.apiFetch(`/api/teams/${teamId}/members/${agentId}`, { method: 'DELETE' });
      window.showToast(res.message, 'success');
      await refreshTeamRoster(teamId);
      loadTeams();
    } catch (err) {
      window.showToast(err.message, 'error');
    }
  };

  document.addEventListener('DOMContentLoaded', () => {
    loadAgentsOptions();
    loadTeams();

    document.getElementById('teamSearchInput').addEventListener('input', loadTeams);
    document.getElementById('teamStatusFilter').addEventListener('change', loadTeams);

    document.getElementById('openAddTeamBtn').addEventListener('click', () => {
      document.getElementById('teamForm').reset();
      document.getElementById('teamIdInput').value = '';
      document.getElementById('teamModalTitle').innerHTML = '<i class="fa-solid fa-users-gear text-info me-2"></i>Establish Strike Team';
      bootstrap.Modal.getOrCreateInstance(document.getElementById('teamFormModal')).show();
    });

    document.getElementById('teamForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      const id = document.getElementById('teamIdInput').value;
      const payload = {
        team_name: document.getElementById('teamName').value.trim(),
        team_leader_id: document.getElementById('teamLeaderSelect').value || null,
        status: document.getElementById('teamStatus').value,
        description: document.getElementById('teamDescription').value.trim(),
      };
      if (!payload.team_name || !payload.description) {
        window.showToast('Team name and description are required.', 'error');
        return;
      }
      try {
        const res = await window.apiFetch(id ? `/api/teams/${id}` : '/api/teams', {
          method: id ? 'PUT' : 'POST',
          body: JSON.stringify(payload),
        });
        window.showToast(res.message, 'success');
        bootstrap.Modal.getOrCreateInstance(document.getElementById('teamFormModal')).hide();
        loadTeams();
      } catch (err) {
        window.showToast(err.message, 'error');
      }
    });

    document.getElementById('addTeamMemberForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      const teamId = document.getElementById('rosterTeamId').value;
      const agentId = document.getElementById('rosterAgentSelect').value;
      const role = document.getElementById('rosterMemberRole').value.trim() || 'Field Operative';
      try {
        const res = await window.apiFetch(`/api/teams/${teamId}/members`, {
          method: 'POST',
          body: JSON.stringify({ members: [{ agent_id: Number(agentId), member_role: role }] }),
        });
        window.showToast(res.message, 'success');
        await refreshTeamRoster(teamId);
        loadTeams();
      } catch (err) {
        window.showToast(err.message, 'error');
      }
    });
  });
})();
