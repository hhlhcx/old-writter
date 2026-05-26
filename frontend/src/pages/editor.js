// ===== Editor Page =====
import { getCurrentPid, getCurrentChapter, setCurrentChapter } from '../app.js';
import { getProject, getChapter, listChapters, generateChapter,
         listCharacters, listCharacterGroups, createCharacterGroup, deleteCharacterGroup,
         getCharacter, planScene } from '../api.js';

let pid, project, chapters;
let isGenerating = false;
let container;
let selectedCharacterIds = [];
let selectedPlanDirection = '';
let allCharacters = [];
let charGroups = {};

export function render(params) {
  pid = params.pid || getCurrentPid();
  container = document.createElement('div');
  container.innerHTML = `
    <div class="editor-toolbar" id="editor-toolbar">
      <select class="chapter-select" id="chapter-select"></select>
      <span class="text-dim" style="flex:1;" id="project-name-display"></span>
      <div class="generate-controls">
        <div class="char-select-area">
          <button class="btn btn-sm" id="btn-char-picker">选择角色</button>
          <span class="text-dim char-count" id="char-count">未选</span>
          <button class="btn btn-sm btn-plan" id="btn-plan">AI 剧情策划</button>
        </div>
        <div class="generate-row">
          <label class="mode-select" title="导演制：导演规划场景；角色自治：角色主动提出意图">
            <input type="radio" name="autonomy-mode" value="director" checked> 导演制
          </label>
          <label class="mode-select" title="角色根据自身记忆、情绪、目标主动驱动剧情">
            <input type="radio" name="autonomy-mode" value="autonomous"> 角色自治
          </label>
          <button class="btn btn-primary" id="btn-generate">生成下一场景</button>
        </div>
        <div class="plan-tag" id="plan-tag" style="display:none;"></div>
      </div>
    </div>
    <div class="progress-container" id="progress-container">
      <div class="progress-steps" id="progress-steps"></div>
      <div class="progress-label" id="progress-label">准备中...</div>
    </div>
    <div class="editor-layout">
      <div class="editor-left">
        <div class="editor-side-panel" style="flex:1;">
          <h3>场景列表</h3>
          <ul class="scene-list" id="scene-list">
            <li class="text-dim">加载中...</li>
          </ul>
        </div>
      </div>
      <div class="editor-center">
        <div class="editor-content" id="editor-content"></div>
      </div>
      <div class="editor-right">
        <div class="editor-side-panel" id="char-state-panel">
          <h3>角色状态</h3>
          <div id="char-states"><div class="text-dim">等待生成...</div></div>
        </div>
      </div>
    </div>
  `;
  document.getElementById('content').innerHTML = '';
  document.getElementById('content').appendChild(container);
}

export function mount() {
  loadProject();
  document.getElementById('btn-generate').addEventListener('click', startGeneration);
  document.getElementById('btn-char-picker').addEventListener('click', showCharacterPicker);
  document.getElementById('btn-plan').addEventListener('click', startPlanning);
  document.getElementById('chapter-select').addEventListener('change', (e) => {
    setCurrentChapter(parseInt(e.target.value));
    loadChapterContent();
  });
}

export function unmount() {
  isGenerating = false;
  pid = null;
  selectedCharacterIds = [];
  selectedPlanDirection = '';
}

async function loadProject() {
  try {
    project = await getProject(pid);
    document.getElementById('project-name-display').textContent = `「${project.name}」`;
    const sel = document.getElementById('chapter-select');
    sel.innerHTML = '';
    for (let i = 1; i <= project.chapters; i++) {
      const opt = document.createElement('option');
      opt.value = i;
      opt.textContent = `第 ${i} 章`;
      if (i === getCurrentChapter()) opt.selected = true;
      sel.appendChild(opt);
    }
    chapters = await listChapters(pid);
    allCharacters = await listCharacters(pid);
    charGroups = await listCharacterGroups(pid);
    // Auto-select default group if it exists
    if (charGroups.default) {
      selectedCharacterIds = [...charGroups.default];
    }
    updateCharCount();
    renderSceneList();
    loadChapterContent();
    loadCharacterStates();
  } catch (e) {
    document.getElementById('editor-content').textContent = '加载项目失败: ' + e.message;
  }
}

async function loadChapterContent() {
  const num = getCurrentChapter();
  const content = document.getElementById('editor-content');
  content.textContent = '加载中...';
  try {
    const ch = await getChapter(pid, num);
    // Display scenes or full content
    const scenes = ch.scenes || [];
    if (scenes.length) {
      content.textContent = scenes.map((s, i) =>
        `【场景 ${i + 1}】${s.title || ''}\n${s.text || ''}`
      ).join('\n\n---\n\n');
    } else {
      content.textContent = ch.content || '（空）';
    }
    renderSceneList();
  } catch (e) {
    if (e.message.includes('404')) {
      content.textContent = '本章尚未生成内容，点击"生成下一场景"开始。';
    } else {
      content.textContent = '加载失败: ' + e.message;
    }
  }
}

async function renderSceneList() {
  const list = document.getElementById('scene-list');
  try {
    const ch = await getChapter(pid, getCurrentChapter());
    const scenes = ch.scenes || [];
    if (!scenes.length) {
      list.innerHTML = '<li class="text-dim">暂无场景</li>';
      return;
    }
    list.innerHTML = scenes.map((s, i) =>
      `<li data-scene="${i}" class="${i === scenes.length - 1 ? 'active' : ''}">场景 ${i + 1}: ${esc(s.title || '无标题')}</li>`
    ).join('');
  } catch {
    list.innerHTML = '<li class="text-dim">暂无场景</li>';
  }
}

async function loadCharacterStates() {
  const panel = document.getElementById('char-states');
  if (!allCharacters.length) {
    panel.innerHTML = '<div class="text-dim">暂无角色</div>';
    return;
  }
  panel.innerHTML = '<div class="text-dim">加载中...</div>';
  try {
    const states = await Promise.all(allCharacters.map(c => getCharacter(pid, c.id)));
    panel.innerHTML = states.map(s => renderCharState(s)).join('');
  } catch {
    panel.innerHTML = '<div class="text-dim">加载角色状态失败</div>';
  }
}

function renderCharState(s) {
  const isMain = s.role === 'main';
  const emotions = s.emotions || {};
  const memory = s.memory || {};
  const relationships = s.relationships || {};
  const goals = s.goals || {};
  const arc = s.arc || {};

  return `
    <div class="char-state-card">
      <div class="char-state-header">
        <span class="char-state-name">${esc(s.name)}</span>
        <span class="char-role-badge ${isMain ? 'main' : ''}">${isMain ? '主角' : '配角'}</span>
      </div>
      ${emotions.current ? `
        <div class="char-state-row">
          <span class="char-state-label">情绪</span>
          <span class="emotion-tag">${esc(emotions.current)}</span>
          ${emotions.intensity != null ? `<span class="text-dim" style="font-size:11px;">强度: ${Math.round(emotions.intensity * 100)}%</span>` : ''}
        </div>` : ''}
      ${s.current_mood && s.current_mood !== emotions.current ? `
        <div class="char-state-row">
          <span class="char-state-label">心境</span>
          <span class="text-dim">${esc(s.current_mood)}</span>
        </div>` : ''}
      ${goals.short_term || goals.long_term ? `
        <div class="char-state-row">
          <span class="char-state-label">目标</span>
          <span style="font-size:12px;">${esc(goals.short_term || goals.long_term || '')}</span>
        </div>` : ''}
      ${memory.short_term?.length ? `
        <div class="char-state-row">
          <span class="char-state-label">近期记忆</span>
          <div class="char-state-memories">${memory.short_term.slice(-3).map(m => `<div class="state-item-memory">${esc(typeof m === 'string' ? m : m.content || '')}</div>`).join('')}</div>
        </div>` : ''}
      ${isMain && Object.keys(relationships).length ? `
        <div class="char-state-row">
          <span class="char-state-label">关系</span>
          <div style="font-size:12px;">${Object.entries(relationships).slice(0, 3).map(([k, v]) => `<span class="text-dim">${esc(k)}:</span> ${esc(typeof v === 'string' ? v : '')}`).join('<br>')}</div>
        </div>` : ''}
      ${arc.phase ? `
        <div class="char-state-row">
          <span class="char-state-label">弧光</span>
          <span style="font-size:12px;">${esc(arc.phase)}${arc.development ? ` · ${esc(arc.development)}` : ''}</span>
        </div>` : ''}
    </div>
  `;
}

function startGeneration() {
  if (isGenerating) return;

  if (!selectedCharacterIds.length) {
    alert('请先选择参与角色（点击"选择角色"按钮）');
    return;
  }

  isGenerating = true;
  const btn = document.getElementById('btn-generate');
  btn.disabled = true;
  btn.textContent = '生成中...';

  const progressContainer = document.getElementById('progress-container');
  const progressSteps = document.getElementById('progress-steps');
  const progressLabel = document.getElementById('progress-label');
  progressContainer.classList.add('active');

  const mode = document.querySelector('input[name="autonomy-mode"]:checked')?.value || 'director';
  const steps = mode === 'autonomous'
    ? ['意图', '协调', '角色', '叙述', '编辑', '保存']
    : ['导演', '角色', '叙述', '编辑', '保存'];
  progressSteps.innerHTML = steps.map((s, i) =>
    `<div class="progress-step" data-step="${i}" title="${s}"></div>`
  ).join('');

  const content = document.getElementById('editor-content');

  const currentPlanDir = selectedPlanDirection;
  generateChapter(pid, getCurrentChapter(), {
    onStep(data) {
      const { step, total, agent, status } = data;
      const dots = progressSteps.querySelectorAll('.progress-step');
      for (let i = 0; i < total && i < dots.length; i++) {
        dots[i].className = 'progress-step' + (i < step ? ' done' : i === step && status === 'working' ? ' active' : '');
      }
      progressLabel.innerHTML = `<span class="agent-name">${agent}</span>: ${status === 'done' ? '完成' : status === 'started' ? '开始' : '工作中...'}`;
    },
    onContent(data) {
      const { text, scene } = data;
      if (scene === 1) {
        content.textContent = '';
      }
      content.textContent += `\n\n【场景 ${scene}】\n${text}`;
      content.scrollTop = content.scrollHeight;
      renderSceneList();
    },
    onComplete(data) {
      const { word_count } = data;
      progressLabel.textContent = `生成完成！字数: ${word_count}`;
      progressSteps.querySelectorAll('.progress-step').forEach(el => el.className = 'progress-step done');
      isGenerating = false;
      btn.disabled = false;
      btn.textContent = '生成下一场景';
      // Clear plan direction after successful generation
      if (selectedPlanDirection) {
        clearPlanDirection();
      }
      setTimeout(() => progressContainer.classList.remove('active'), 3000);
      loadChapterContent();
      loadCharacterStates();
    },
    onError(msg) {
      progressLabel.textContent = `错误: ${msg}`;
      isGenerating = false;
      btn.disabled = false;
      btn.textContent = '生成下一场景';
      setTimeout(() => progressContainer.classList.remove('active'), 5000);
    },
  }, mode, selectedCharacterIds, currentPlanDir);
}

function updateCharCount() {
  const el = document.getElementById('char-count');
  if (!selectedCharacterIds.length) {
    el.textContent = '未选';
  } else {
    el.textContent = `${selectedCharacterIds.length} 个已选`;
  }
}

function clearPlanDirection() {
  selectedPlanDirection = '';
  const tag = document.getElementById('plan-tag');
  tag.style.display = 'none';
  tag.innerHTML = '';
}

function showCharacterPicker() {
  const overlay = document.createElement('div');
  overlay.className = 'modal-overlay';
  overlay.innerHTML = `
    <div class="modal char-picker-modal">
      <div class="modal-header">
        <h3>选择参与角色</h3>
        <button class="modal-close" id="char-picker-close">&times;</button>
      </div>
      <div class="modal-body">
        <div class="group-presets" id="group-presets">
          <span class="text-dim">角色组：</span>
        </div>
        <div class="char-checkbox-list" id="char-checkbox-list">
          <p class="text-dim">加载中...</p>
        </div>
      </div>
      <div class="modal-footer">
        <div class="save-group-row">
          <input type="text" class="form-input" id="new-group-name" placeholder="另存为角色组..." style="flex:1;">
          <button class="btn btn-sm" id="btn-save-group">保存</button>
        </div>
        <div class="modal-actions">
          <button class="btn" id="btn-cancel-picker">取消</button>
          <button class="btn btn-primary" id="btn-apply-picker">应用</button>
        </div>
      </div>
    </div>
  `;
  document.body.appendChild(overlay);

  // Build group preset buttons
  const presetsEl = document.getElementById('group-presets');
  const groupNames = Object.keys(charGroups);
  if (groupNames.length) {
    groupNames.forEach(name => {
      const btn = document.createElement('button');
      btn.className = 'btn btn-xs group-btn' + (name === 'default' ? ' group-default' : '');
      btn.textContent = name;
      btn.addEventListener('click', () => {
        selectedCharacterIds = [...(charGroups[name] || [])];
        renderCharCheckboxes();
        updateCharCount();
      });
      presetsEl.appendChild(btn);
    });
    // Delete group buttons
    groupNames.forEach(name => {
      const del = document.createElement('button');
      del.className = 'btn btn-xs btn-danger';
      del.textContent = '×';
      del.title = `删除组「${name}」`;
      del.addEventListener('click', async (e) => {
        e.stopPropagation();
        try {
          await deleteCharacterGroup(pid, name);
          delete charGroups[name];
          overlay.remove();
          showCharacterPicker();
        } catch (err) {
          alert('删除失败: ' + err.message);
        }
      });
      presetsEl.appendChild(del);
    });
  } else {
    presetsEl.innerHTML = '<span class="text-dim">暂无角色组，可从下方选择角色后保存</span>';
  }

  const listEl = document.getElementById('char-checkbox-list');

  function renderCharCheckboxes() {
    const mains = allCharacters.filter(c => c.role === 'main');
    const supports = allCharacters.filter(c => c.role === 'supporting');

    let html = '';
    if (mains.length) {
      html += '<div class="char-group-label">主角</div>';
      mains.forEach(c => {
        const checked = selectedCharacterIds.includes(c.id) ? 'checked' : '';
        html += `<label class="char-checkbox"><input type="checkbox" data-cid="${c.id}" ${checked}> ${esc(c.name)}</label>`;
      });
    }
    if (supports.length) {
      html += '<div class="char-group-label">配角</div>';
      supports.forEach(c => {
        const checked = selectedCharacterIds.includes(c.id) ? 'checked' : '';
        html += `<label class="char-checkbox"><input type="checkbox" data-cid="${c.id}" ${checked}> ${esc(c.name)}</label>`;
      });
    }
    listEl.innerHTML = html;

    // Attach change events
    listEl.querySelectorAll('input[type="checkbox"]').forEach(cb => {
      cb.addEventListener('change', () => {
        const cid = cb.dataset.cid;
        if (cb.checked) {
          if (!selectedCharacterIds.includes(cid)) selectedCharacterIds.push(cid);
        } else {
          selectedCharacterIds = selectedCharacterIds.filter(id => id !== cid);
        }
        updateCharCount();
      });
    });
  }

  renderCharCheckboxes();

  // Save as group
  document.getElementById('btn-save-group').addEventListener('click', async () => {
    const input = document.getElementById('new-group-name');
    const name = input.value.trim();
    if (!name) { alert('请输入组名'); return; }
    if (!selectedCharacterIds.length) { alert('请先选择角色'); return; }
    try {
      await createCharacterGroup(pid, name, selectedCharacterIds);
      charGroups = await listCharacterGroups(pid);
      overlay.remove();
      showCharacterPicker();
    } catch (err) {
      alert('保存失败: ' + err.message);
    }
  });

  // Close handlers
  document.getElementById('char-picker-close').addEventListener('click', () => overlay.remove());
  document.getElementById('btn-cancel-picker').addEventListener('click', () => overlay.remove());
  document.getElementById('btn-apply-picker').addEventListener('click', () => {
    updateCharCount();
    overlay.remove();
  });
  overlay.addEventListener('click', (e) => { if (e.target === overlay) overlay.remove(); });
}

async function startPlanning() {
  if (!selectedCharacterIds.length) {
    alert('请先选择参与角色');
    return;
  }

  const overlay = document.createElement('div');
  overlay.className = 'modal-overlay';
  overlay.innerHTML = `
    <div class="modal plan-modal">
      <div class="modal-header">
        <h3>AI 剧情策划</h3>
      </div>
      <div class="modal-body">
        <div class="plan-loading" id="plan-loading">
          <p class="text-dim">正在分析剧情走向...</p>
        </div>
        <div class="plan-analysis" id="plan-analysis" style="display:none;"></div>
        <div class="plan-options" id="plan-options" style="display:none;"></div>
      </div>
    </div>
  `;
  document.body.appendChild(overlay);

  try {
    const plan = await planScene(pid, getCurrentChapter());
    document.getElementById('plan-loading').style.display = 'none';

    // Show analysis
    const analysisEl = document.getElementById('plan-analysis');
    analysisEl.style.display = 'block';
    analysisEl.innerHTML = `<div class="plan-analysis-text">${esc(plan.analysis)}</div>`;

    // Show options
    const optionsEl = document.getElementById('plan-options');
    optionsEl.style.display = 'flex';
    optionsEl.innerHTML = plan.options.map((opt, i) => {
      const modeLabel = opt.suggested_mode === 'autonomous' ? '角色自治' : '导演制';
      return `
        <div class="plan-card" data-opt='${JSON.stringify(opt).replace(/'/g, "&#39;")}'>
          <div class="plan-card-header">
            <span class="plan-card-id">${esc(opt.id)}</span>
            <span class="plan-card-mode mode-${opt.suggested_mode}">${modeLabel}</span>
          </div>
          <div class="plan-card-title">${esc(opt.title)}</div>
          <div class="plan-card-summary">${esc(opt.summary)}</div>
          <div class="plan-card-detail">
            <span class="plan-detail-label">关键事件：</span>${esc(opt.key_events.join('、'))}
          </div>
          <div class="plan-card-detail">
            <span class="plan-detail-label">基调：</span>${esc(opt.tone)}<span class="plan-detail-sep">|</span>
            <span class="plan-detail-label">影响：</span>${esc(opt.story_impact)}
          </div>
        </div>
      `;
    }).join('');

    // Attach click handlers to cards
    optionsEl.querySelectorAll('.plan-card').forEach(card => {
      card.addEventListener('click', () => {
        const opt = JSON.parse(card.dataset.opt);
        // Set plan direction
        selectedPlanDirection = [
          `方向: ${opt.title}`,
          opt.summary,
          `关键事件: ${opt.key_events.join('、')}`,
          `基调: ${opt.tone}`,
          `建议角色: ${opt.characters.join(', ')}`,
        ].join('\n');
        // Auto-select the suggested mode
        const modeRadio = document.querySelector(`input[name="autonomy-mode"][value="${opt.suggested_mode}"]`);
        if (modeRadio) modeRadio.checked = true;
        // Show tag
        const tag = document.getElementById('plan-tag');
        tag.style.display = 'block';
        const modeLabel = opt.suggested_mode === 'autonomous' ? '角色自治' : '导演制';
        tag.innerHTML = `已选方向: ${esc(opt.title)} [${modeLabel}] <button class="btn btn-xs" id="btn-clear-plan">×</button>`;
        document.getElementById('btn-clear-plan').addEventListener('click', (e) => {
          e.stopPropagation();
          clearPlanDirection();
        });
        overlay.remove();
      });
    });
  } catch (err) {
    document.getElementById('plan-loading').innerHTML = `<p class="text-danger">分析失败: ${esc(err.message)}</p>`;
  }
}

function esc(s) {
  if (!s) return '';
  const d = document.createElement('div');
  d.textContent = s;
  return d.innerHTML;
}
