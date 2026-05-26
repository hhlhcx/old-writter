// ===== Templates Page =====
import { extractCharacters, saveTemplate, listTemplates, deleteTemplate } from '../api.js';

let templates = [];
let container;

export function render() {
  container = document.createElement('div');
  container.innerHTML = `
    <div class="page-header">
      <h2>角色模板</h2>
      <button class="btn btn-primary" id="btn-import-novel">+ 导入小说</button>
    </div>
    <div id="tmpl-list"></div>
  `;
  document.getElementById('content').innerHTML = '';
  document.getElementById('content').appendChild(container);
}

export function mount() {
  document.getElementById('btn-import-novel').addEventListener('click', showImportModal);
  loadTemplates();
}

export function unmount() {
  templates = [];
}

async function loadTemplates() {
  const list = document.getElementById('tmpl-list');
  list.innerHTML = '<div class="page-loading">加载模板...</div>';
  try {
    templates = await listTemplates();
    renderTemplates();
  } catch (e) {
    list.innerHTML = `<div class="empty-state"><p>加载失败: ${e.message}</p></div>`;
  }
}

function renderTemplates() {
  const list = document.getElementById('tmpl-list');
  if (!templates.length) {
    list.innerHTML = '<div class="empty-state"><p>还没有模板，点击右上角导入小说</p></div>';
    return;
  }
  list.innerHTML = `<div class="tmpl-grid">${templates.map(t => renderTemplateCard(t)).join('')}</div>`;

  // Attach event handlers
  list.querySelectorAll('.btn-tmpl-delete').forEach(el => {
    el.addEventListener('click', async (e) => {
      e.stopPropagation();
      const tid = el.dataset.tid;
      if (confirm('确定删除此模板？')) {
        try {
          await deleteTemplate(tid);
          loadTemplates();
        } catch (err) {
          alert('删除失败: ' + err.message);
        }
      }
    });
  });
  list.querySelectorAll('.tmpl-card').forEach(el => {
    el.addEventListener('click', (e) => {
      if (e.target.closest('.btn-tmpl-delete')) return;
      el.classList.toggle('expanded');
    });
  });
}

function renderTemplateCard(t) {
  const chars = t.characters || [];
  const mains = chars.filter(c => c.role === 'main');
  const supporting = chars.filter(c => c.role !== 'main');
  return `
    <div class="card tmpl-card" data-tid="${t.id}">
      <div class="tmpl-card-header">
        <div>
          <div class="card-title">${esc(t.name || '未命名模板')}</div>
          <div class="card-meta">${chars.length} 个角色 · ${new Date(t.created_at).toLocaleDateString()}</div>
        </div>
        <button class="btn btn-sm btn-danger btn-tmpl-delete" data-tid="${t.id}">删除</button>
      </div>
      <div class="card-desc">${esc(t.source_preview?.substring(0, 100) || '')}</div>
      <div class="tmpl-char-summary">
        ${mains.map(c => `<span class="emotion-tag">主角: ${esc(c.name)}</span>`).join('')}
        ${supporting.map(c => `<span class="emotion-tag">配角: ${esc(c.name)}</span>`).join('')}
      </div>
      <div class="tmpl-char-detail">
        ${chars.map(c => `
          <div class="tmpl-char-item">
            <div class="tmpl-char-name">${esc(c.name)} <span class="char-role-badge ${c.role === 'main' ? 'main' : ''}">${c.role === 'main' ? '主角' : '配角'}</span></div>
            <div class="tmpl-char-personality">
              性格: ${(c.personality?.traits || []).join('、') || '未知'}
              ${(c.memory?.long_term || []).length ? ` · 记忆${c.memory.long_term.length}条` : ''}
            </div>
            ${(c.memory?.long_term || []).length ? `<div class="tmpl-char-memories">${c.memory.long_term.slice(0, 3).map(m => `<div class="state-item-memory">${esc(m)}</div>`).join('')}${c.memory.long_term.length > 3 ? `<div class="state-item-memory text-dim">...还有${c.memory.long_term.length - 3}条</div>` : ''}</div>` : ''}
          </div>
        `).join('')}
      </div>
    </div>
  `;
}

function showImportModal() {
  const modal = document.createElement('div');
  modal.className = 'modal-overlay';
  modal.innerHTML = `
    <div class="modal" style="min-width:600px;">
      <h2>导入小说</h2>
      <div class="form-group">
        <label>粘贴小说文本</label>
        <textarea id="import-text" placeholder="将小说文本粘贴到这里..." rows="10"></textarea>
      </div>
      <div id="extract-preview"></div>
      <div class="modal-actions">
        <button class="btn" id="modal-cancel">取消</button>
        <button class="btn btn-primary" id="btn-extract">解析角色</button>
        <button class="btn btn-primary" id="btn-save-template" style="display:none;">保存为模板</button>
      </div>
    </div>
  `;
  document.body.appendChild(modal);

  let extractedChars = [];
  let extractedChapters = [];
  let sourcePreview = '';

  modal.querySelector('#modal-cancel').addEventListener('click', () => modal.remove());
  modal.querySelector('#btn-extract').addEventListener('click', async () => {
    const text = modal.querySelector('#import-text').value.trim();
    if (!text) return alert('请粘贴小说文本');
    const btn = modal.querySelector('#btn-extract');
    btn.disabled = true;
    btn.textContent = '解析中...';
    const preview = modal.querySelector('#extract-preview');

    try {
      const result = await extractCharacters(text);
      extractedChars = result.characters || [];
      extractedChapters = result.chapters || [];
      sourcePreview = result.source_preview || '';
      if (!extractedChars.length) {
        preview.innerHTML = '<div class="test-result-card error" style="margin-top:12px;"><div class="test-result-title">未识别到角色</div></div>';
        btn.disabled = false;
        btn.textContent = '解析角色';
        return;
      }
      preview.innerHTML = `
        <div class="test-result-card success" style="margin-top:12px;">
          <div class="test-result-title">识别到 ${extractedChars.length} 个角色</div>
        </div>
        <div class="tmpl-char-detail" style="margin-top:8px;">
          ${extractedChars.map((c, i) => `
            <div class="tmpl-char-item">
              <div style="display:flex;align-items:center;gap:8px;">
                <input class="tmpl-char-name-input" data-idx="${i}" value="${esc(c.name)}" style="width:150px;">
                <select class="tmpl-char-role-select" data-idx="${i}">
                  <option value="main" ${c.role === 'main' ? 'selected' : ''}>主角</option>
                  <option value="supporting" ${c.role === 'supporting' ? 'selected' : ''}>配角</option>
                </select>
              </div>
              <div class="tmpl-char-personality">性格: ${(c.personality?.traits || []).join('、') || '未知'}</div>
              ${(c.memory?.long_term || []).length ? `<div class="state-item-memory">记忆: ${c.memory.long_term.slice(0, 2).join('；')}</div>` : ''}
            </div>
          `).join('')}
        </div>
      `;
      modal.querySelector('#btn-save-template').style.display = '';
      btn.textContent = '重新解析';
      btn.disabled = false;
    } catch (e) {
      preview.innerHTML = `<div class="test-result-card error" style="margin-top:12px;"><div class="test-result-title">解析失败</div><div class="test-result-detail">${esc(e.message)}</div></div>`;
      btn.disabled = false;
      btn.textContent = '解析角色';
    }
  });

  modal.querySelector('#btn-save-template').addEventListener('click', async () => {
    // Apply any name/role edits from preview
    modal.querySelectorAll('.tmpl-char-name-input').forEach(inp => {
      const idx = parseInt(inp.dataset.idx);
      if (extractedChars[idx]) extractedChars[idx].name = inp.value.trim();
    });
    modal.querySelectorAll('.tmpl-char-role-select').forEach(sel => {
      const idx = parseInt(sel.dataset.idx);
      if (extractedChars[idx]) extractedChars[idx].role = sel.value;
    });

    const name = prompt('请输入模板名称（如小说名）:', '');
    if (!name) return;
    try {
      await saveTemplate(name, extractedChars, extractedChapters);
      modal.remove();
      loadTemplates();
    } catch (e) {
      alert('保存失败: ' + e.message);
    }
  });

  modal.querySelector('#import-text').focus();
  modal.addEventListener('click', (e) => { if (e.target === modal) modal.remove(); });
}

function esc(s) {
  if (!s) return '';
  const d = document.createElement('div');
  d.textContent = s;
  return d.innerHTML;
}
