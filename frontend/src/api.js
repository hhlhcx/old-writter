// ===== API Client =====
const API_BASE = 'http://localhost:18237';

async function api(path, options = {}) {
  const url = `${API_BASE}${path}`;
  const res = await fetch(url, {
    headers: { 'Content-Type': 'application/json', ...options.headers },
    ...options,
  });
  if (!res.ok) {
    let msg;
    try { const e = await res.json(); msg = e.detail || JSON.stringify(e); }
    catch { msg = res.statusText; }
    throw new Error(msg);
  }
  return res.json();
}

// --- Health ---
export async function checkHealth() {
  try { return await api('/health'); }
  catch { return null; }
}

// --- Projects ---
export async function createProject(name, outline, chapters) {
  return api('/projects', { method: 'POST', body: JSON.stringify({ name, outline, chapters }) });
}
export async function listProjects() {
  return api('/projects');
}
export async function getProject(pid) {
  return api(`/projects/${pid}`);
}
export async function updateProject(pid, data) {
  return api(`/projects/${pid}`, { method: 'PUT', body: JSON.stringify(data) });
}
export async function deleteProject(pid) {
  return api(`/projects/${pid}`, { method: 'DELETE' });
}

// --- Chapters ---
export async function listChapters(pid) {
  return api(`/projects/${pid}/chapters`);
}
export async function getChapter(pid, num) {
  return api(`/projects/${pid}/chapters/${num}`);
}

// --- Characters ---
export async function addCharacter(pid, data) {
  return api(`/projects/${pid}/characters`, { method: 'POST', body: JSON.stringify(data) });
}
export async function listCharacters(pid) {
  return api(`/projects/${pid}/characters`);
}
export async function getCharacter(pid, cid) {
  return api(`/projects/${pid}/characters/${cid}`);
}
export async function updateCharacter(pid, cid, data) {
  return api(`/projects/${pid}/characters/${cid}`, { method: 'PUT', body: JSON.stringify(data) });
}
export async function deleteCharacter(pid, cid) {
  return api(`/projects/${pid}/characters/${cid}`, { method: 'DELETE' });
}

// --- Settings ---
export async function getSettings() {
  return api('/settings');
}
export async function updateSettings(data) {
  return api('/settings', { method: 'PUT', body: JSON.stringify(data) });
}
export async function testConnection(apiKey, baseUrl, model) {
  const body = {};
  if (apiKey) body.api_key = apiKey;
  if (baseUrl) body.base_url = baseUrl;
  if (model) body.model = model;
  return api('/settings/test-connection', {
    method: 'POST',
    body: JSON.stringify(body),
  });
}
export async function listModels() {
  return api('/settings/models');
}

// --- Templates ---
export async function extractCharacters(text) {
  return api('/templates/extract', { method: 'POST', body: JSON.stringify({ text }) });
}
export async function saveTemplate(name, characters, chapters = []) {
  return api('/templates', { method: 'POST', body: JSON.stringify({ name, characters, chapters }) });
}
export async function listTemplates() {
  return api('/templates');
}
export async function deleteTemplate(tid) {
  return api(`/templates/${tid}`, { method: 'DELETE' });
}
export async function importFromTemplate(pid, characters, mode = 'full') {
  return api(`/projects/${pid}/characters/from-template`, {
    method: 'POST',
    body: JSON.stringify({ characters, mode }),
  });
}

// --- Character Groups ---
export async function listCharacterGroups(pid) {
  return api(`/projects/${pid}/character-groups`);
}
export async function createCharacterGroup(pid, name, characterIds) {
  return api(`/projects/${pid}/character-groups`, {
    method: 'POST',
    body: JSON.stringify({ name, character_ids: characterIds }),
  });
}
export async function updateCharacterGroup(pid, name, data) {
  return api(`/projects/${pid}/character-groups/${encodeURIComponent(name)}`, {
    method: 'PUT',
    body: JSON.stringify(data),
  });
}
export async function deleteCharacterGroup(pid, name) {
  return api(`/projects/${pid}/character-groups/${encodeURIComponent(name)}`, {
    method: 'DELETE',
  });
}

// --- Plan ---
export async function planScene(pid, chapterNum) {
  return api(`/projects/${pid}/plan`, {
    method: 'POST',
    body: JSON.stringify({ chapter_num: chapterNum }),
  });
}

// --- Generate (SSE Stream) ---
export function generateChapter(pid, chapterNum, callbacks, autonomyMode = 'director', characterIds = [], planDirection = '') {
  const { onStep, onContent, onComplete, onError } = callbacks;

  fetch(`${API_BASE}/projects/${pid}/generate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      chapter_num: chapterNum,
      autonomy_mode: autonomyMode,
      character_ids: characterIds,
      plan_direction: planDirection,
    }),
  }).then(async (res) => {
    if (!res.ok) {
      let msg;
      try { const e = await res.json(); msg = e.detail || JSON.stringify(e); }
      catch { msg = res.statusText; }
      onError?.(msg);
      return;
    }
    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop() || '';
      for (const line of lines) {
        if (!line.startsWith('data: ')) continue;
        const payload = line.slice(6).trim();
        if (!payload) continue;
        try {
          const event = JSON.parse(payload);
          switch (event.event) {
            case 'step': onStep?.(event.data); break;
            case 'content': onContent?.(event.data); break;
            case 'complete': onComplete?.(event.data); break;
            case 'error': onError?.(event.data?.message || '未知错误'); break;
          }
        } catch (e) {
          // skip malformed events
        }
      }
    }
  }).catch((err) => {
    onError?.(err.message || '网络错误');
  });
}
