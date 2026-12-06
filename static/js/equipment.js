/* Equipment & Gadgets CRUD and Agent Assignment */

(function () {
  let equipCache = [];
  let agentsList = [];

  async function loadAgentsOptions() {
    try {
      const res = await window.apiFetch('/api/agents');
      agentsList = res.data || [];
      const opts = '<option value="">-- Unassigned (Armory) --</option>' +
        agentsList.map((a) => `<option value="${a.agent_id}">${window.escapeHtml(a.codename)} (${window.escapeHtml(a.real_identity)})</option>`).join('');
      document.getElementById('equipAgentSelect').innerHTML = opts;
      document.getElementById('quickAssignAgentSelect').innerHTML = opts;
    } catch (err) {
      window.showToast(err.message, 'error');
    }
  }

  async function loadEquipment() {
    const params = new URLSearchParams();
    const search = document.getElementById('eqSearchInput').value.trim();
    const category = document.getElementById('eqCategoryFilter').value;
    const availability = document.getElementById('eqAvailabilityFilter').value;
    const condition = document.getElementById('eqConditionFilter').value;

    if (search) params.set('search', search);
    if (category) params.set('category', category);
    if (availability) params.set('availability', availability);
    if (condition) params.set('condition', condition);

    try {
      const res = await window.apiFetch('/api/equipment?' + params.toString());
      equipCache = res.data || [];
      renderEquipmentTable(equipCache);
    } catch (err) {
      window.showToast(err.message, 'error');
    }
  }

  function renderEquipmentTable(items) {
    const tbody = document.getElementById('equipmentTableBody');
    if (!items.length) {
      tbody.innerHTML = '<tr><td colspan="7" class="text-center text-secondary py-4">No equipment matches your filters.</td></tr>';
      return;
    }

    tbody.innerHTML = items
      .map(
        (e) => `
      <tr>
        <td class="font-mono-code text-info small fw-semibold">${window.escapeHtml(e.serial_number)}</td>
        <td>
          <div class="fw-semibold text-white">${window.escapeHtml(e.equipment_name)}</div>
          <div class="small text-secondary">${window.escapeHtml(e.notes || '')}</div>
        </td>
        <td><span class="badge bg-info bg-opacity-10 text-info border border-info border-opacity-25">${window.escapeHtml(e.category)}</span></td>
        <td>${window.statusBadge(e.condition_status)}</td>
        <td>${window.statusBadge(e.availability_status)}</td>
        <td>
          ${
            e.assigned_agent_codename
              ? `<span class="font-mono-code text-info fw-semibold">${window.escapeHtml(e.assigned_agent_codename)}</span>
                 <div class="small text-secondary">Issued ${window.escapeHtml(e.assigned_date || '')}</div>`
              : '<span class="text-muted small">In Armory Vault</span>'
          }
        </td>
        <td class="text-end text-nowrap">
          <button class="btn btn-sm btn-ghost me-1" title="Assign / Return" onclick="openQuickAssignEquip(${e.equipment_id})"><i class="fa-solid fa-user-tag text-info"></i></button>
          <button class="btn btn-sm btn-ghost me-1" title="Edit" onclick="openEditEquip(${e.equipment_id})"><i class="fa-solid fa-pen-to-square text-warning"></i></button>
          <button class="btn btn-sm btn-ghost" title="Delete" onclick="deleteEquipRecord(${e.equipment_id}, '${window.escapeHtml(e.equipment_name)}')"><i class="fa-solid fa-trash-can text-danger"></i></button>
        </td>
      </tr>
    `
      )
      .join('');
  }

  window.openEditEquip = function (id) {
    const e = equipCache.find((x) => x.equipment_id === id);
    if (!e) return;
    document.getElementById('equipModalTitle').innerHTML = '<i class="fa-solid fa-pen-to-square text-info me-2"></i>Edit Equipment';
    document.getElementById('equipIdInput').value = e.equipment_id;
    document.getElementById('equipSerial').value = e.serial_number;
    document.getElementById('equipName').value = e.equipment_name;
    document.getElementById('equipCategory').value = e.category;
    document.getElementById('equipCondition').value = e.condition_status;
    document.getElementById('equipAgentSelect').value = e.assigned_agent_id || '';
    document.getElementById('equipNotes').value = e.notes || '';
    bootstrap.Modal.getOrCreateInstance(document.getElementById('equipFormModal')).show();
  };

  window.openQuickAssignEquip = function (id) {
    const e = equipCache.find((x) => x.equipment_id === id);
    if (!e) return;
    document.getElementById('quickAssignEquipId').value = e.equipment_id;
    document.getElementById('quickAssignEquipName').textContent = `${e.equipment_name} (${e.serial_number})`;
    document.getElementById('quickAssignAgentSelect').value = e.assigned_agent_id || '';
    bootstrap.Modal.getOrCreateInstance(document.getElementById('assignEquipModal')).show();
  };

  window.deleteEquipRecord = function (id, name) {
    window.confirmDelete({
      title: 'Decommission & Delete Hardware',
      message: `Remove "${name}" permanently from the armory database?`,
      onConfirm: async () => {
        try {
          const res = await window.apiFetch(`/api/equipment/${id}`, { method: 'DELETE' });
          window.showToast(res.message, 'success');
          loadEquipment();
        } catch (err) {
          window.showToast(err.message, 'error');
        }
      },
    });
  };

  document.addEventListener('DOMContentLoaded', () => {
    loadAgentsOptions();
    loadEquipment();

    document.getElementById('eqSearchInput').addEventListener('input', loadEquipment);
    document.getElementById('eqCategoryFilter').addEventListener('change', loadEquipment);
    document.getElementById('eqAvailabilityFilter').addEventListener('change', loadEquipment);
    document.getElementById('eqConditionFilter').addEventListener('change', loadEquipment);

    document.getElementById('openAddEquipBtn').addEventListener('click', () => {
      document.getElementById('equipForm').reset();
      document.getElementById('equipIdInput').value = '';
      document.getElementById('equipModalTitle').innerHTML = '<i class="fa-solid fa-microchip text-info me-2"></i>Register New Gadget';
      bootstrap.Modal.getOrCreateInstance(document.getElementById('equipFormModal')).show();
    });

    document.getElementById('equipForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      const id = document.getElementById('equipIdInput').value;
      const agentId = document.getElementById('equipAgentSelect').value;
      const condition = document.getElementById('equipCondition').value;
      const payload = {
        serial_number: document.getElementById('equipSerial').value.trim(),
        equipment_name: document.getElementById('equipName').value.trim(),
        category: document.getElementById('equipCategory').value,
        condition_status: condition,
        availability_status: agentId ? 'Assigned' : 'Available',
        assigned_agent_id: agentId || null,
        notes: document.getElementById('equipNotes').value.trim(),
      };
      if (!payload.serial_number || !payload.equipment_name) {
        window.showToast('Serial number and equipment name are required.', 'error');
        return;
      }
      try {
        const res = await window.apiFetch(id ? `/api/equipment/${id}` : '/api/equipment', {
          method: id ? 'PUT' : 'POST',
          body: JSON.stringify(payload),
        });
        window.showToast(res.message, 'success');
        bootstrap.Modal.getOrCreateInstance(document.getElementById('equipFormModal')).hide();
        loadEquipment();
      } catch (err) {
        window.showToast(err.message, 'error');
      }
    });

    document.getElementById('assignEquipForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      const id = document.getElementById('quickAssignEquipId').value;
      const agentId = document.getElementById('quickAssignAgentSelect').value;
      try {
        const res = await window.apiFetch(`/api/equipment/${id}/assign`, {
          method: 'PUT',
          body: JSON.stringify({ agent_id: agentId || null }),
        });
        window.showToast(res.message, 'success');
        bootstrap.Modal.getOrCreateInstance(document.getElementById('assignEquipModal')).hide();
        loadEquipment();
      } catch (err) {
        window.showToast(err.message, 'error');
      }
    });
  });
})();
