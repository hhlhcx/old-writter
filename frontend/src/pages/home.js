// ===== Home Page =====
import { navigate, setCurrentPid, setCurrentChapter } from '../app.js';
import { listProjects, createProject, updateProject, deleteProject } from '../api.js';

let projects = [];
let container;

export function render() {
  container = document.createElement('div');
  container.innerHTML = `
    <div class="page-header">
      <h2>我的项目</h2>
      <button class="btn btn-primary" id="btn-new-project">+ 新建项目</button>
    </div>
    <div id="project-list"></div>
  `;
  document.getElementById('content').innerHTML = '';
  document.getElementById('content').appendChild(container);
}

export function mount() {
  document.getElementById('btn-new-project').addEventListener('click', showCreateModal);
  loadProjects();
}

export function unmount() {
  projects = [];
}

async function loadProjects() {
  const list = document.getElementById('project-list');
  list.innerHTML = '<div class="page-loading">加载中...</div>';
  try {
    projects = await listProjects();
    renderProjects();
  } catch (e) {
    list.innerHTML = `<div class="empty-state"><p>加载失败: ${e.message}</p><button class="btn" onclick="location.reload()">重试</button></div>`;
  }
}

function renderProjects() {
  const list = document.getElementById('project-list');
  if (!projects.length) {
    list.innerHTML = `<div class="empty-state"><p>还没有项目，创建一个开始写作吧</p></div>`;
    return;
  }
  list.innerHTML = `<div class="project-grid">${projects.map(p => `
    <div class="card project-card" data-pid="${p.id}">
      <div class="card-actions">
        <button class="btn btn-sm btn-edit-project" data-pid="${p.id}">编辑</button>
      </div>
      <div class="card-title">${esc(p.name)}</div>
      <div class="card-desc">${esc(p.outline || '无大纲')}</div>
      <div class="card-meta">
        <span>共 ${p.chapters} 章</span>
        <span class="chapter-badge">当前: 第${p.current_chapter || 1}章</span>
        <span style="margin-left:auto;">${p.created_at ? new Date(p.created_at).toLocaleDateString('zh-CN') : ''}</span>
      </div>
    </div>
  `).join('')}</div>`;

  list.querySelectorAll('.project-card').forEach(el => {
    el.addEventListener('click', () => {
      const pid = el.dataset.pid;
      setCurrentPid(pid);
      setCurrentChapter(1);
      navigate('editor', { pid });
    });
    // Right-click context for delete
    el.addEventListener('contextmenu', (e) => {
      e.preventDefault();
      const pid = el.dataset.pid;
      const p = projects.find(x => x.id === pid);
      if (confirm(`确定删除项目 "${p?.name}"？此操作不可恢复。`)) {
        deleteProject(pid).then(() => loadProjects()).catch(e => alert('删除失败: ' + e.message));
      }
    });
  });

  // Attach edit handlers
  list.querySelectorAll('.btn-edit-project').forEach(btn => {
    btn.addEventListener('click', (e) => {
      e.stopPropagation();
      const pid = btn.dataset.pid;
      const p = projects.find(x => x.id === pid);
      if (p) showEditProjectModal(p);
    });
  });
}

function showCreateModal() {
  const modal = document.createElement('div');
  modal.className = 'modal-overlay';
  modal.innerHTML = `
    <div class="modal">
      <h2>新建项目</h2>
      <div class="form-group">
        <label>项目名称</label>
        <input id="new-name" placeholder="例如：星辰大海" value="">
      </div>
      <div class="form-group">
        <label>故事大纲</label>
        <textarea id="new-outline" placeholder="故事的核心梗概、主题..." rows="4"></textarea>
      </div>
      <div class="form-group">
        <label>章节数量</label>
        <input id="new-chapters" type="number" min="1" max="50" value="5">
      </div>
      <div class="modal-actions">
        <button class="btn" id="modal-cancel">取消</button>
        <button class="btn btn-primary" id="modal-confirm">创建</button>
      </div>
    </div>
  `;
  document.body.appendChild(modal);

  modal.querySelector('#modal-cancel').addEventListener('click', () => modal.remove());
  modal.querySelector('#modal-confirm').addEventListener('click', async () => {
    const name = modal.querySelector('#new-name').value.trim();
    const outline = modal.querySelector('#new-outline').value.trim();
    const chapters = parseInt(modal.querySelector('#new-chapters').value) || 5;
    if (!name) return alert('请输入项目名称');
    try {
      await createProject(name, outline, chapters);
      modal.remove();
      loadProjects();
    } catch (e) {
      alert('创建失败: ' + e.message);
    }
  });
  // Enter to submit
  modal.querySelector('#new-name').addEventListener('keydown', (e) => {
    if (e.key === 'Enter') e.preventDefault();
  });
  modal.querySelector('#new-name').focus();
  // Close on overlay click
  modal.addEventListener('click', (e) => { if (e.target === modal) modal.remove(); });
}

function showEditProjectModal(p) {
  const modal = document.createElement('div');
  modal.className = 'modal-overlay';
  modal.innerHTML = `
    <div class="modal">
      <h2>编辑项目</h2>
      <div class="form-group">
        <label>项目名称</label>
        <input id="edit-name" value="${esc(p.name)}">
      </div>
      <div class="form-group">
        <label>故事大纲</label>
        <textarea id="edit-outline" rows="4">${esc(p.outline || '')}</textarea>
      </div>
      <div class="form-group">
        <label>章节数量</label>
        <input id="edit-chapters" type="number" min="1" max="50" value="${p.chapters}">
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
    const name = modal.querySelector('#edit-name').value.trim();
    const outline = modal.querySelector('#edit-outline').value.trim();
    const chapters = parseInt(modal.querySelector('#edit-chapters').value) || 5;
    if (!name) return alert('请输入项目名称');
    try {
      await updateProject(p.id, { name, outline, chapters });
      modal.remove();
      loadProjects();
    } catch (e) {
      alert('保存失败: ' + e.message);
    }
  });
  modal.querySelector('#edit-name').focus();
  modal.addEventListener('click', (e) => { if (e.target === modal) modal.remove(); });
}

function esc(s) {
  if (!s) return '';
  const d = document.createElement('div');
  d.textContent = s;
  return d.innerHTML;
}
