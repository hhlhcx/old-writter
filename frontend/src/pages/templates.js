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
        <label>选择小说文件（.txt）</label>
        <div class="file-drop-zone" id="file-drop-zone">
          <input type="file" id="import-file-input" accept=".txt,.md,text/plain" style="display:none;">
          <div class="file-drop-content">
            <span style="font-size:32px;">&#128196;</span>
            <p id="file-drop-text">点击选择文件，或将文件拖拽到此处</p>
            <p class="text-dim" style="font-size:11px;">支持 .txt 文件</p>
          </div>
        </div>
        <div id="file-preview" style="display:none;margin-top:8px;"></div>
      </div>
      <div id="extract-preview"></div>
      <div class="modal-actions">
        <button class="btn" id="modal-cancel">取消</button>
        <button class="btn btn-primary" id="btn-extract" disabled>解析角色</button>
        <button class="btn btn-primary" id="btn-save-template" style="display:none;">保存为模板</button>
      </div>
    </div>
  `;
  document.body.appendChild(modal);

  let extractedChars = [];
  let extractedChapters = [];
  let sourcePreview = '';
  let fileText = '';

  const fileInput = modal.querySelector('#import-file-input');
  const dropZone = modal.querySelector('#file-drop-zone');
  const dropText = modal.querySelector('#file-drop-text');
  const filePreview = modal.querySelector('#file-preview');
  const btnExtract = modal.querySelector('#btn-extract');

  function handleFile(file) {
    if (!file) return;
    if (!file.name.endsWith('.txt') && !file.name.endsWith('.md') && file.type && !file.type.startsWith('text/')) {
      alert('请选择 .txt 文本文件');
      return;
    }
    dropText.textContent = `读取中: ${file.name}...`;
    const reader = new FileReader();
    reader.onload = () => {
      fileText = reader.result;
      dropZone.style.display = 'none';
      filePreview.style.display = 'block';
      const sizeKB = (file.size / 1024).toFixed(1);
      filePreview.innerHTML = `
        <div class="test-result-card success">
          <div class="test-result-title">已加载: ${esc(file.name)} (${sizeKB} KB)</div>
          <div class="test-result-detail" style="max-height:120px;overflow-y:auto;white-space:pre-wrap;font-size:11px;">${esc(fileText.substring(0, 500))}${fileText.length > 500 ? '\n...' : ''}</div>
        </div>
      `;
      btnExtract.disabled = false;
    };
    reader.onerror = () => { alert('读取文件失败'); };
    reader.readAsText(file);
  }

  dropZone.addEventListener('click', () => fileInput.click());
  dropZone.addEventListener('dragover', (e) => { e.preventDefault(); dropZone.classList.add('dragover'); });
  dropZone.addEventListener('dragleave', () => { dropZone.classList.remove('dragover'); });
  dropZone.addEventListener('drop', (e) => {
    e.preventDefault();
    dropZone.classList.remove('dragover');
    const file = e.dataTransfer.files[0];
    handleFile(file);
  });
  fileInput.addEventListener('change', () => {
    handleFile(fileInput.files[0]);
  });

  modal.querySelector('#modal-cancel').addEventListener('click', () => modal.remove());
  btnExtract.addEventListener('click', async () => {
    if (!fileText) return alert('请先选择文件');
    btnExtract.disabled = true;
    btnExtract.textContent = '解析中...';
    const preview = modal.querySelector('#extract-preview');

    try {
      const result = await extractCharacters(fileText);
      extractedChars = result.characters || [];
      extractedChapters = result.chapters || [];
      sourcePreview = result.source_preview || '';
      if (!extractedChars.length) {
        preview.innerHTML = '<div class="test-result-card error" style="margin-top:12px;"><div class="test-result-title">未识别到角色</div></div>';
        btnExtract.disabled = false;
        btnExtract.textContent = '解析角色';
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
      btnExtract.textContent = '重新解析';
      btnExtract.disabled = false;
    } catch (e) {
      preview.innerHTML = `<div class="test-result-card error" style="margin-top:12px;"><div class="test-result-title">解析失败</div><div class="test-result-detail">${esc(e.message)}</div></div>`;
      btnExtract.disabled = false;
      btnExtract.textContent = '解析角色';
    }
  });

  modal.querySelector('#btn-save-template').addEventListener('click', async () => {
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

  modal.addEventListener('click', (e) => { if (e.target === modal) modal.remove(); });
}

function esc(s) {
  if (!s) return '';
  const d = document.createElement('div');
  d.textContent = s;
  return d.innerHTML;
}
