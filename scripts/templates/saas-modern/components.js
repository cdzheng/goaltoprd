// Shared components for generated demos
function navigateTo(pageId) {
  document.querySelectorAll('.page').forEach(function(page) {
    page.classList.remove('active');
  });

  var target = document.getElementById('page-' + pageId);
  if (target) target.classList.add('active');

  document.querySelectorAll('.nav-item').forEach(function(item) {
    item.classList.remove('active');
  });
  var navItem = document.querySelector('.nav-item[data-page="' + pageId + '"]');
  if (navItem) navItem.classList.add('active');

  var sidebar = document.getElementById('sidebar');
  if (sidebar && window.innerWidth <= 768) sidebar.classList.remove('open');

  var main = document.getElementById('main-content');
  if (main) main.scrollTop = 0;
}

function toggleSidebar() {
  var sidebar = document.getElementById('sidebar');
  if (sidebar) sidebar.classList.toggle('open');
}

function switchTab(btn, containerId, idx) {
  var container = document.getElementById(containerId);
  if (!container) return;
  container.querySelectorAll('.tab-btn').forEach(function(tab) {
    tab.classList.remove('active');
  });
  container.querySelectorAll('.tab-panel').forEach(function(panel) {
    panel.classList.remove('active');
  });
  btn.classList.add('active');
  var panel = container.querySelector('.tab-panel[data-tab="' + idx + '"]');
  if (panel) panel.classList.add('active');
}

function filterTable(input, tableId) {
  var filter = input.value.toLowerCase();
  var table = document.getElementById(tableId);
  if (!table) return;
  table.querySelectorAll('tbody tr').forEach(function(row) {
    row.style.display = row.textContent.toLowerCase().includes(filter) ? '' : 'none';
  });
}

function sortTable(th, tableId) {
  var table = document.getElementById(tableId);
  if (!table) return;
  var tbody = table.querySelector('tbody');
  if (!tbody) return;

  var rows = Array.from(tbody.querySelectorAll('tr'));
  var colIdx = Array.from(th.parentElement.children).indexOf(th);
  var asc = th.dataset.sortDir !== 'asc';

  rows.sort(function(a, b) {
    var aVal = (a.children[colIdx] && a.children[colIdx].textContent.trim()) || '';
    var bVal = (b.children[colIdx] && b.children[colIdx].textContent.trim()) || '';
    var aNum = parseFloat(aVal.replace(/[^0-9.\-]/g, ''));
    var bNum = parseFloat(bVal.replace(/[^0-9.\-]/g, ''));
    if (!Number.isNaN(aNum) && !Number.isNaN(bNum)) {
      return asc ? aNum - bNum : bNum - aNum;
    }
    return asc ? aVal.localeCompare(bVal, 'zh-CN') : bVal.localeCompare(aVal, 'zh-CN');
  });

  rows.forEach(function(row) { tbody.appendChild(row); });
  table.querySelectorAll('th').forEach(function(header) {
    header.textContent = header.textContent.replace(/ [▲▼]$/, '');
    header.dataset.sortDir = '';
  });
  th.dataset.sortDir = asc ? 'asc' : 'desc';
  th.textContent += asc ? ' ▲' : ' ▼';
}

function showModal(title, body, confirmText, onConfirm) {
  var overlay = document.getElementById('modal-overlay');
  var titleEl = document.getElementById('modal-title');
  var bodyEl = document.getElementById('modal-body');
  var confirmBtn = document.getElementById('modal-confirm');
  if (!overlay || !titleEl || !bodyEl || !confirmBtn) return;

  titleEl.textContent = title || '提示';
  bodyEl.innerHTML = body || '';
  confirmBtn.textContent = confirmText || '确认';
  confirmBtn.onclick = function() {
    if (onConfirm) onConfirm();
    closeModal();
  };
  overlay.classList.add('show');
}

function closeModal() {
  var overlay = document.getElementById('modal-overlay');
  if (overlay) overlay.classList.remove('show');
}

function showToast(message, duration) {
  var toast = document.getElementById('toast');
  if (!toast) return;
  toast.textContent = message || '';
  toast.classList.add('show');
  window.setTimeout(function() {
    toast.classList.remove('show');
  }, duration || 2500);
}

function handleFormSubmit(btn) {
  var form = btn.closest('.form-container');
  if (!form) return;

  var inputs = form.querySelectorAll('input, textarea, select');
  var details = '';
  inputs.forEach(function(input) {
    if ((input.type === 'checkbox' || input.type === 'radio') && input.checked) {
      details += '<strong>' + input.name + ':</strong> 已选择<br>';
    } else if (input.type !== 'checkbox' && input.type !== 'radio' && input.value) {
      details += '<strong>' + input.name + ':</strong> ' + input.value + '<br>';
    }
  });

  var title = form.querySelector('.form-title');
  var formName = title ? title.textContent : '表单';
  showModal(formName + ' - 提交确认', details || '未填写任何内容。', '确认提交', function() {
    showToast('提交成功');
    inputs.forEach(function(input) {
      if (input.type !== 'checkbox' && input.type !== 'radio') input.value = '';
      if (input.type === 'checkbox' || input.type === 'radio') input.checked = false;
    });
  });
}

document.addEventListener('keydown', function(event) {
  if (event.key === 'Escape') closeModal();
});

document.addEventListener('click', function(event) {
  var sidebar = document.getElementById('sidebar');
  if (!sidebar || !sidebar.classList.contains('open')) return;
  if (!sidebar.contains(event.target) && event.target.id !== 'menu-toggle') {
    sidebar.classList.remove('open');
  }
});
