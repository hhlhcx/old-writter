// ===== Settings Page =====
import { getSettings, updateSettings, testConnection as apiTestConnection, listModels } from '../api.js';

let container;
let presetModels = [];  // from settings.model_presets — always available for dropdowns
let allModels = [];     // from API fetch only — shown in model list panel
let currentModeModels = {};

const MODE_DEFS = [
  { id: 'pattern_detection', label: '章节检测', group: 'extraction' },
  { id: 'extraction', label: '角色提取', group: 'extraction' },
  { id: 'merge', label: '角色合并', group: 'extraction' },
  { id: 'author', label: '剧情策划', group: 'writing' },
  { id: 'director', label: '场景导演', group: 'writing' },
  { id: 'character', label: '角色扮演', group: 'writing' },
  { id: 'intent', label: '角色意图', group: 'writing' },
  { id: 'reflect', label: '角色反思', group: 'writing' },
  { id: 'mediator', label: '意图调解', group: 'writing' },
  { id: 'narrator', label: '叙事写作', group: 'writing' },
  { id: 'editor', label: '编辑润色', group: 'writing' },
];

function dropdownModels() {
  // Merge presets + API models for dropdown options (deduplicate by id)
  const seen = new Set();
  const merged = [];
  for (const m of allModels) { seen.add(m.id); merged.push(m); }
  for (const m of presetModels) {
    if (!seen.has(m.id)) { seen.add(m.id); merged.push(m); }
  }
  return merged;
}

export function render() {
  container = document.createElement('div');
  container.innerHTML = `
    <div class="page-header">
      <h2>设置</h2>
    </div>
    <div class="settings-form">
      <div class="settings-group">
        <h3>模型配置</h3>
        <div class="form-group">
          <label>全局默认模型</label>
          <div class="model-select-row">
            <select id="set-model-preset">
              <option value="">-- 选择预设模型 --</option>
            </select>
            <span class="text-dim" style="padding: 0 8px;">或</span>
            <input id="set-model" placeholder="输入自定义模型 ID" style="flex: 1;">
          </div>
          <div class="settings-hint" id="model-hint">当前使用: <strong id="current-model">-</strong></div>
        </div>
      </div>

      <div class="settings-group">
        <h3>分模式模型配置 <span class="text-dim" style="font-weight:normal;font-size:12px;">留空则使用全局默认</span></h3>
        <div id="mode-models-grid" class="mode-models-grid"></div>
      </div>

      <div class="settings-group">
        <h3>API 配置</h3>
        <div class="form-group">
          <label>API Key</label>
          <div class="api-key-row">
            <input type="password" id="set-api-key" placeholder="sk-..." style="flex: 1;">
            <button class="btn btn-icon" id="btn-toggle-key" title="显示/隐藏">&#128065;</button>
          </div>
          <div class="settings-status" id="api-key-status"></div>
        </div>
        <div class="form-group">
          <label>Base URL</label>
          <input id="set-base-url" placeholder="https://api.deepseek.com">
          <div class="settings-hint">OpenAI 兼容接口地址，支持 DeepSeek、OpenAI、本地 Ollama 等</div>
        </div>
      </div>

      <div class="settings-actions">
        <button class="btn btn-primary" id="btn-save-settings">保存设置</button>
        <button class="btn" id="btn-test-connection">测试连接</button>
        <button class="btn" id="btn-fetch-models">获取模型列表</button>
      </div>

      <div id="settings-message" class="mt-16"></div>
      <div id="test-result" class="test-result hidden"></div>
      <div id="model-list-panel" class="model-list-panel hidden"></div>
    </div>
  `;
  document.getElementById('content').innerHTML = '';
  document.getElementById('content').appendChild(container);
}

export function mount() {
  loadSettings();

  document.getElementById('btn-save-settings').addEventListener('click', saveSettings);
  document.getElementById('btn-test-connection').addEventListener('click', testConnection);
  document.getElementById('btn-fetch-models').addEventListener('click', fetchModels);

  document.getElementById('set-model-preset').addEventListener('change', (e) => {
    const val = e.target.value;
    if (val) {
      document.getElementById('set-model').value = val;
    }
  });

  document.getElementById('btn-toggle-key').addEventListener('click', () => {
    const input = document.getElementById('set-api-key');
    input.type = input.type === 'password' ? 'text' : 'password';
  });
}

export function unmount() {
  presetModels = [];
  allModels = [];
}

async function loadSettings() {
  try {
    const s = await getSettings();

    const keyInput = document.getElementById('set-api-key');
    keyInput.placeholder = s.api_key_set ? '已设置（留空则不修改）' : '未设置 API Key';
    document.getElementById('api-key-status').textContent = s.api_key_set ? '已配置 API Key' : '未配置';
    document.getElementById('api-key-status').className = 'settings-status ' + (s.api_key_set ? 'ok' : 'err');

    document.getElementById('set-model').value = s.model || '';
    document.getElementById('current-model').textContent = s.model || '-';

    // Store presets separately from API-fetched models
    presetModels = [];
    if (s.model_presets) {
      for (const group of s.model_presets) {
        for (const m of group.models) {
          presetModels.push(m);
        }
      }
    }

    // Global dropdown: use API-fetched models if available, otherwise presets
    const dropdownSource = allModels.length ? dropdownModels() : (s.model_presets || []);
    renderModelPresetDropdown('set-model-preset', s.model, dropdownSource);

    currentModeModels = s.mode_models || {};
    renderModeModelsGrid(currentModeModels);

    document.getElementById('set-base-url').value = s.base_url || '';

    // Refresh model list panel if we have API models
    if (allModels.length) renderModelList();
  } catch (e) {
    showMessage('加载设置失败: ' + e.message, 'err');
  }
}

function renderModelPresetDropdown(selectId, selectedModel, models) {
  const select = document.getElementById(selectId);
  select.innerHTML = '<option value="">-- 选择模型 --</option>';

  if (!models || !models.length) return;

  // Flat list: [{id, name}, ...] from API fetch
  if (models[0].id !== undefined && models[0].provider === undefined) {
    for (const m of models) {
      const opt = document.createElement('option');
      opt.value = m.id;
      opt.textContent = m.name || m.id;
      if (m.id === selectedModel) opt.selected = true;
      select.appendChild(opt);
    }
    return;
  }

  // Grouped list: [{provider, models}, ...] from presets
  for (const group of models) {
    const optgroup = document.createElement('optgroup');
    optgroup.label = group.provider;
    for (const m of group.models) {
      const opt = document.createElement('option');
      opt.value = m.id;
      opt.textContent = `${m.name} (${m.id})`;
      if (m.id === selectedModel) opt.selected = true;
      optgroup.appendChild(opt);
    }
    select.appendChild(optgroup);
  }
}

function renderModeModelsGrid(modeModels) {
  const grid = document.getElementById('mode-models-grid');
  if (!grid) return;

  const models = dropdownModels();

  const groups = {
    extraction: { label: '角色提取', modes: [] },
    writing: { label: '小说写作', modes: [] },
  };
  for (const m of MODE_DEFS) {
    groups[m.group].modes.push(m);
  }

  let html = '';
  for (const [groupKey, group] of Object.entries(groups)) {
    html += `<div class="mode-group"><div class="mode-group-title">${group.label}</div>`;
    for (const mode of group.modes) {
      const current = modeModels[mode.id] || '';
      html += `
        <div class="mode-row">
          <label class="mode-label">${mode.label}</label>
          <select class="mode-select-input" data-mode="${mode.id}">
            <option value="">全局默认</option>
            ${models.map(m => `<option value="${m.id}" ${m.id === current ? 'selected' : ''}>${m.id}</option>`).join('')}
          </select>
        </div>
      `;
    }
    html += '</div>';
  }
  grid.innerHTML = html;
}

function renderModelList(note) {
  const panel = document.getElementById('model-list-panel');
  if (!panel) return;

  if (!allModels.length) {
    panel.classList.add('hidden');
    return;
  }

  panel.classList.remove('hidden');
  const subtitle = note
    ? `<span class="text-dim" style="font-weight:normal;font-size:12px;">${allModels.length} 个（${note}）</span>`
    : `<span class="text-dim" style="font-weight:normal;font-size:12px;">${allModels.length} 个</span>`;
  panel.innerHTML = `
    <div class="settings-group">
      <h3>API 可用模型列表 ${subtitle}</h3>
      <div class="model-list-grid">
        ${allModels.map(m => `<div class="model-list-item"><span class="model-list-id">${esc(m.id)}</span><span class="model-list-name">${esc(m.name || m.id)}</span></div>`).join('')}
      </div>
    </div>
  `;
}

async function fetchModels() {
  const btn = document.getElementById('btn-fetch-models');
  btn.disabled = true;
  btn.textContent = '获取中...';
  try {
    const data = await listModels();
    if (data.models && data.models.length) {
      allModels = data.models;
      renderModelPresetDropdown('set-model-preset', document.getElementById('set-model').value, allModels);
      renderModeModelsGrid(currentModeModels);
      renderModelList();
      showMessage(`获取到 ${data.models.length} 个模型`, 'ok');
    } else {
      allModels = [];
      renderModelList();
      showMessage(data.note || 'API 未返回模型列表', 'dim');
    }
  } catch (e) {
    showMessage('获取模型失败: ' + e.message, 'err');
  } finally {
    btn.disabled = false;
    btn.textContent = '获取模型列表';
  }
}

function collectModeModels() {
  const selects = document.querySelectorAll('.mode-select-input');
  const result = {};
  selects.forEach(sel => {
    const mode = sel.dataset.mode;
    const val = sel.value;
    if (val) result[mode] = val;
  });
  currentModeModels = result;
  return result;
}

async function saveSettings() {
  const apiKey = document.getElementById('set-api-key').value.trim();
  const model = document.getElementById('set-model').value.trim();
  const baseUrl = document.getElementById('set-base-url').value.trim();
  const modeModels = collectModeModels();

  const body = {};
  if (apiKey) body.api_key = apiKey;
  if (model) body.model = model;
  if (baseUrl) body.base_url = baseUrl;
  body.mode_models = modeModels;

  try {
    await updateSettings(body);
    showMessage('保存成功', 'ok');
    document.getElementById('set-api-key').value = '';
    document.getElementById('current-model').textContent = model || '-';
    loadSettings();
  } catch (e) {
    showMessage('保存失败: ' + e.message, 'err');
  }
}

async function testConnection() {
  const msg = document.getElementById('settings-message');
  const result = document.getElementById('test-result');
  msg.textContent = '正在测试连接...';
  msg.className = 'mt-16 text-dim';
  result.classList.add('hidden');

  const apiKey = document.getElementById('set-api-key').value.trim();
  const baseUrl = document.getElementById('set-base-url').value.trim();
  const model = document.getElementById('set-model').value.trim();

  try {
    const data = await apiTestConnection(apiKey, baseUrl, model);

    if (data.ok) {
      msg.textContent = '连接成功';
      msg.className = 'mt-16 settings-status ok';
      result.innerHTML = `
        <div class="test-result-card success">
          <div class="test-result-title">连接正常</div>
          <div class="test-result-detail">模型: ${data.model}</div>
          <div class="test-result-detail">地址: ${data.base_url}</div>
          ${data.response_preview ? `<div class="test-result-detail">响应: ${data.response_preview}</div>` : ''}
        </div>
      `;
    } else {
      msg.textContent = '连接失败';
      msg.className = 'mt-16 settings-status err';
      result.innerHTML = `
        <div class="test-result-card error">
          <div class="test-result-title">连接失败</div>
          <div class="test-result-detail">${data.error}</div>
        </div>
      `;
    }
    result.classList.remove('hidden');
  } catch (e) {
    msg.textContent = '测试失败: ' + e.message;
    msg.className = 'mt-16 settings-status err';
  }
}

function showMessage(text, type) {
  const el = document.getElementById('settings-message');
  el.textContent = text;
  el.className = 'mt-16 settings-status ' + (type || '');
}

function esc(s) {
  if (!s) return '';
  const d = document.createElement('div');
  d.textContent = s;
  return d.innerHTML;
}
