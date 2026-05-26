// ===== App Entry Point =====
import { checkHealth } from './api.js';

let currentRoute = 'home';
let currentPid = null;
let currentChapter = 1;
let currentPage = null;

const routes = {};

async function loadPage(name) {
  try {
    const mod = await import(`./pages/${name}.js`);
    routes[name] = mod;
    return mod;
  } catch (e) {
    console.error(`Failed to load page: ${name}`, e);
    return null;
  }
}

export async function navigate(route, params = {}) {
  if (currentPage?.unmount) currentPage.unmount();
  currentRoute = route;

  // Update nav
  document.querySelectorAll('.nav-list li').forEach(el => {
    el.classList.toggle('active', el.dataset.route === route);
  });

  const mod = routes[route] || await loadPage(route);
  if (!mod) {
    document.getElementById('content').innerHTML = '<div class="page-loading">页面加载失败</div>';
    return;
  }
  currentPage = mod;
  mod.render(params);
  if (mod.mount) mod.mount(params);
}

export function getCurrentPid() { return currentPid; }
export function setCurrentPid(pid) { currentPid = pid; }
export function getCurrentChapter() { return currentChapter; }
export function setCurrentChapter(num) { currentChapter = num; }

// Init
document.addEventListener('DOMContentLoaded', async () => {
  // Nav clicks
  document.querySelectorAll('.nav-list li').forEach(el => {
    el.addEventListener('click', () => {
      const route = el.dataset.route;
      if (route === 'editor' && !currentPid) {
        navigate('home');
        return;
      }
      navigate(route);
    });
  });

  // Backend status check
  const statusDot = document.getElementById('backend-status');
  const statusText = document.getElementById('status-text');
  const ok = await checkHealth();
  if (ok) {
    statusDot.className = 'status-indicator ok';
    statusText.textContent = '后端在线';
  } else {
    statusDot.className = 'status-indicator err';
    statusText.textContent = '后端离线';
  }

  // Start at home
  navigate('home');
});
