// ===== Characters Page =====
import { getCurrentPid, setCurrentPid } from '../app.js';
import { listCharacters, addCharacter, updateCharacter, deleteCharacter, getProject, listProjects, listTemplates, importFromTemplate } from '../api.js';

let pid = null;
let characters = [];
let container;

export function render() {
  container = document.createElement('div');
  container.innerHTML = `
    <div class="page-header">
      <div>
        <h2>角色管理</h2>
        <div class="text-dim" style="font-size:13px;margin-top:2px;" id="char-project-info">选择一个项目</div>
      </div>
      <div style="display:flex;gap:8px;">
        <button class="btn" id="btn-import-tmpl">从模板导入</button>
        <button class="btn btn-primary" id="btn-add-char">+ 添加角色</button>
      </div>
    </div>
    <div id="char-list"></div>
  `;
  document.getElementById('content').innerHTML = '';
  document.getElementById('content').appendChild(container);
}

export function mount() {
  document.getElementById('btn-add-char').addEventListener('click', showAddModal);
  document.getElementById('btn-import-tmpl').addEventListener('click', showImportTemplateModal);
  loadData();
}

export function unmount() {
  characters = [];
}

async function loadData() {
  // Auto-select project if we have one
  if (!pid) {
    pid = getCurrentPid();
    if (!pid) {
      try {
        const projects = await listProjects();
        if (projects.length) {
          pid = projects[0].id;
          setCurrentPid(pid);
        }
      } catch {}
    }
  }

  if (!pid) {
    document.getElementById('char-list').innerHTML = '<div class="empty-state"><p>请先在首页创建项目</p></div>';
    document.getElementById('char-project-info').textContent = '未选择项目';
    return;
  }

  try {
    const project = await getProject(pid);
    document.getElementById('char-project-info').textContent = `项目: ${project.name}`;
  } catch {}

  const list = document.getElementById('char-list');
  list.innerHTML = '<div class="page-loading">加载角色...</div>';
  try {
    characters = await listCharacters(pid);
    renderCharacters();
  } catch (e) {
    list.innerHTML = `<div class="empty-state"><p>加载失败: ${e.message}</p></div>`;
  }
}

function renderCharacters() {
  const list = document.getElementById('char-list');
  if (!characters.length) {
    list.innerHTML = '<div class="empty-state"><p>还没有角色，点击右上角添加</p></div>';
    return;
  }
  list.innerHTML = `<div class="char-grid">${characters.map(c => renderCharCard(c)).join('')}</div>`;

  // Attach edit handlers
  list.querySelectorAll('.btn-edit-char').forEach(el => {
    el.addEventListener('click', (e) => {
      e.stopPropagation();
      const cid = el.dataset.cid;
      const c = characters.find(x => x.id === cid);
      if (c) showEditModal(c);
    });
  });

  // Attach delete handlers
  list.querySelectorAll('.btn-delete-char').forEach(el => {
    el.addEventListener('click', async (e) => {
      e.stopPropagation();
      const cid = el.dataset.cid;
      if (confirm('确定删除此角色？')) {
        try {
          await deleteCharacter(pid, cid);
          loadData();
        } catch (err) {
          alert('删除失败: ' + err.message);
        }
      }
    });
  });
}

function renderCharCard(c) {
  const emotions = c.emotions?.current || c.current_emotion || '';
  const memories = c.memory?.short_term || [];
  const isMain = c.role === 'main';
  return `
    <div class="card char-card">
      <div class="char-card-actions">
        <button class="btn btn-sm btn-edit-char" data-cid="${c.id}">编辑</button>
        <button class="btn btn-sm btn-danger btn-delete-char" data-cid="${c.id}">删除</button>
      </div>
      <div class="char-card-header">
        <div class="char-avatar">${esc(c.name?.charAt(0) || '?')}</div>
        <div class="char-info">
          <div class="char-name">${esc(c.name)}</div>
          <span class="char-role-badge ${isMain ? 'main' : ''}">${isMain ? '主角' : '配角'}</span>
          <div class="char-detail">${esc((c.personality?.traits || []).join('、') || c.background?.substring(0, 40) || '')}</div>
        </div>
      </div>
      ${emotions ? `<div class="char-emotions"><span class="emotion-tag">${esc(emotions)}</span></div>` : ''}
      ${memories.length ? `<div class="char-memory"><p>最近: ${esc(memories[0]?.substring(0, 60) || '')}</p></div>` : ''}
    </div>
  `;
}

function showAddModal() {
  if (!pid) return alert('请先创建项目');
  const modal = document.createElement('div');
  modal.className = 'modal-overlay';
  modal.innerHTML = `
    <div class="modal">
      <h2>添加角色</h2>
      <div class="form-group">
        <label>角色名称</label>
        <input id="new-char-name" placeholder="例如：林星辰">
      </div>
      <div class="form-group">
        <label>角色类型</label>
        <select id="new-char-role">
          <option value="main">主角</option>
          <option value="supporting">配角</option>
        </select>
      </div>
      <div class="form-group">
        <label>角色背景</label>
        <textarea id="new-char-bg" placeholder="角色的性格、经历、目标..." rows="4"></textarea>
      </div>
      <div class="modal-actions">
        <button class="btn" id="modal-cancel">取消</button>
        <button class="btn btn-primary" id="modal-confirm">添加</button>
      </div>
    </div>
  `;
  document.body.appendChild(modal);

  modal.querySelector('#modal-cancel').addEventListener('click', () => modal.remove());
  modal.querySelector('#modal-confirm').addEventListener('click', async () => {
    const name = modal.querySelector('#new-char-name').value.trim();
    const role = modal.querySelector('#new-char-role').value;
    const background = modal.querySelector('#new-char-bg').value.trim();
    if (!name) return alert('请输入角色名称');
    try {
      await addCharacter(pid, { name, role, background, config: {} });
      modal.remove();
      loadData();
    } catch (e) {
      alert('添加失败: ' + e.message);
    }
  });
  modal.querySelector('#new-char-name').focus();
  modal.addEventListener('click', (e) => { if (e.target === modal) modal.remove(); });
}

function showEditModal(c) {
  const modal = document.createElement('div');
  modal.className = 'modal-overlay';
  modal.innerHTML = `
    <div class="modal">
      <h2>编辑角色</h2>
      <div class="form-group">
        <label>角色名称</label>
        <input id="edit-char-name" value="${esc(c.name)}">
      </div>
      <div class="form-group">
        <label>角色类型</label>
        <select id="edit-char-role">
          <option value="main" ${c.role === 'main' ? 'selected' : ''}>主角</option>
          <option value="supporting" ${c.role === 'supporting' ? 'selected' : ''}>配角</option>
        </select>
      </div>
      <div class="form-group">
        <label>角色背景</label>
        <textarea id="edit-char-bg" rows="4">${esc(c.background || '')}</textarea>
      </div>
      <div class="modal-actions">
        <button class="btn" id="modal-cancel">取消</button>
        <button class="btn btn-primary" id="modal-confirm">保存</button>
      </div>
    </div>
  `;
  document.body.appendChild(modal);

  modal.querySelector('#modal-cancel').addEventListener('click', () => modal.remove());
  modal.querySelector('#modal-confirm').addEventListener('click', async () => {
    const name = modal.querySelector('#edit-char-name').value.trim();
    const role = modal.querySelector('#edit-char-role').value;
    const background = modal.querySelector('#edit-char-bg').value.trim();
    if (!name) return alert('请输入角色名称');
    try {
      await updateCharacter(pid, c.id, { name, role, background });
      modal.remove();
      loadData();
    } catch (e) {
      alert('保存失败: ' + e.message);
    }
  });
  modal.querySelector('#edit-char-name').focus();
  modal.addEventListener('click', (e) => { if (e.target === modal) modal.remove(); });
}

function showImportTemplateModal() {
  if (!pid) return alert('请先创建项目');
  const modal = document.createElement('div');
  modal.className = 'modal-overlay';
  modal.innerHTML = `
    <div class="modal" style="min-width:640px;">
      <h2>从模板导入角色</h2>
      <div id="tmpl-picker-content"><div class="page-loading">加载模板...</div></div>
      <div class="modal-actions">
        <button class="btn" id="modal-cancel">取消</button>
        <button class="btn btn-primary" id="btn-import-confirm" disabled>导入选中角色</button>
      </div>
    </div>
  `;
  document.body.appendChild(modal);

  modal.querySelector('#modal-cancel').addEventListener('click', () => modal.remove());
  modal.addEventListener('click', (e) => { if (e.target === modal) modal.remove(); });

  // Load templates
  loadTemplatesForPicker(modal);
}

async function loadTemplatesForPicker(modal) {
  const content = modal.querySelector('#tmpl-picker-content');
  try {
    const templates = await listTemplates();
    if (!templates.length) {
      content.innerHTML = '<div class="empty-state"><p>还没有模板，请先在「模板」页面导入小说</p></div>';
      return;
    }
    content.innerHTML = `
      <div style="display:flex;gap:16px;height:400px;">
        <div style="width:200px;overflow-y:auto;border-right:1px solid var(--border);padding-right:12px;" id="tmpl-list-pane">
          ${templates.map((t, i) => `
            <div class="tmpl-pick-item${i === 0 ? ' active' : ''}" data-tid="${t.id}" data-idx="${i}" style="padding:8px;border-radius:4px;cursor:pointer;font-size:13px;color:var(--text-secondary);border-left:3px solid transparent;">
              <div style="font-weight:600;">${esc(t.name)}</div>
              <div style="font-size:11px;color:var(--text-dim);">${(t.characters || []).length} 个角色</div>
            </div>
          `).join('')}
        </div>
        <div style="flex:1;overflow-y:auto;" id="tmpl-chars-pane">
        </div>
      </div>
      <div style="margin-top:12px;display:flex;align-items:center;gap:12px;">
        <span style="font-size:13px;color:var(--text-secondary);">导入模式：</span>
        <label class="mode-select"><input type="radio" name="import-mode" value="personality" checked> 仅性格</label>
        <label class="mode-select"><input type="radio" name="import-mode" value="full"> 性格+记忆</label>
      </div>
    `;

    // Store templates data for click handlers
    const tmplData = templates;

    // Render chars for first template
    function renderChars(idx) {
      const t = tmplData[idx];
      const chars = t.characters || [];
      const pane = modal.querySelector('#tmpl-chars-pane');
      pane.innerHTML = chars.map((c, ci) => `
        <label style="display:flex;gap:8px;padding:8px;border-radius:4px;cursor:pointer;align-items:flex-start;" class="tmpl-char-pick">
          <input type="checkbox" data-ci="${ci}" style="margin-top:4px;">
          <div>
            <div style="font-weight:600;">${esc(c.name)} <span class="char-role-badge ${c.role === 'main' ? 'main' : ''}">${c.role === 'main' ? '主角' : '配角'}</span></div>
            <div style="font-size:12px;color:var(--text-secondary);">性格: ${(c.personality?.traits || []).join('、') || '未知'}</div>
            ${c.background ? `<div style="font-size:12px;color:var(--text-dim);margin-top:2px;">${esc(c.background.substring(0, 80))}</div>` : ''}
            ${(c.memory?.long_term || []).length ? `<div style="font-size:11px;color:var(--primary);margin-top:2px;">${c.memory.long_term.length} 条记忆</div>` : ''}
          </div>
        </label>
      `).join('');

      // Update import button state on checkbox change
      pane.querySelectorAll('input[type="checkbox"]').forEach(cb => {
        cb.addEventListener('change', updateImportBtn);
      });
    }

    function updateImportBtn() {
      const checked = modal.querySelectorAll('#tmpl-chars-pane input[type="checkbox"]:checked');
      modal.querySelector('#btn-import-confirm').disabled = checked.length === 0;
    }

    // Template list click handler
    modal.querySelectorAll('.tmpl-pick-item').forEach(el => {
      el.addEventListener('click', () => {
        modal.querySelectorAll('.tmpl-pick-item').forEach(e => { e.classList.remove('active'); e.style.borderLeftColor = 'transparent'; e.style.color = 'var(--text-secondary)'; });
        el.classList.add('active');
        el.style.borderLeftColor = 'var(--primary)';
        el.style.color = 'var(--text)';
        renderChars(parseInt(el.dataset.idx));
      });
    });

    // Set initial active style
    modal.querySelector('.tmpl-pick-item.active').style.borderLeftColor = 'var(--primary)';
    modal.querySelector('.tmpl-pick-item.active').style.color = 'var(--text)';
    renderChars(0);

    // Import button handler
    modal.querySelector('#btn-import-confirm').addEventListener('click', async () => {
      const activeItem = modal.querySelector('.tmpl-pick-item.active');
      if (!activeItem) return;
      const t = tmplData[parseInt(activeItem.dataset.idx)];
      const checkedBoxes = modal.querySelectorAll('#tmpl-chars-pane input[type="checkbox"]:checked');
      const selectedChars = Array.from(checkedBoxes).map(cb => t.characters[parseInt(cb.dataset.ci)]);
      if (!selectedChars.length) return;
      const mode = modal.querySelector('input[name="import-mode"]:checked')?.value || 'personality';
      const btn = modal.querySelector('#btn-import-confirm');
      btn.disabled = true;
      btn.textContent = '导入中...';
      try {
        await importFromTemplate(pid, selectedChars, mode);
        modal.remove();
        loadData();
      } catch (e) {
        alert('导入失败: ' + e.message);
        btn.disabled = false;
        btn.textContent = '导入选中角色';
      }
    });
  } catch (e) {
    content.innerHTML = `<div class="empty-state"><p>加载模板失败: ${e.message}</p></div>`;
  }
}

function esc(s) {
  if (!s) return '';
  const d = document.createElement('div');
  d.textContent = s;
  return d.innerHTML;
}
