// API Configuration
const API_BASE = 'http://localhost:8000';

// DOM Elements
const elements = {
  healthStatus: document.getElementById('health-status'),
  healthText: document.querySelector('.health-text'),
  configInput: document.getElementById('config-input'),
  objectiveInput: document.getElementById('objective-input'),
  plaintextInput: document.getElementById('plaintext-input'),
  strategySelect: document.getElementById('strategy-select'),
  ragToggle: document.getElementById('rag-toggle'),
  analyzeBtn: document.getElementById('analyze-btn'),
  resultsPlaceholder: document.getElementById('results-placeholder'),
  resultsError: document.getElementById('results-error'),
  errorMessage: document.getElementById('error-message'),
  resultsContent: document.getElementById('results-content'),
  summaryContent: document.getElementById('summary-content'),
  issuesContent: document.getElementById('issues-content'),
  toolEvidenceSection: document.getElementById('tool-evidence-section'),
  toolEvidenceJson: document.getElementById('tool-evidence-json'),
  parsedConfigSection: document.getElementById('parsed-config-section'),
  parsedConfigJson: document.getElementById('parsed-config-json'),
  ragSnippetsSection: document.getElementById('rag-snippets-section'),
  ragHitsList: document.getElementById('rag-hits-list')
};

// Initialize app
document.addEventListener('DOMContentLoaded', () => {
  initTheme();
  loadHealth();
  loadStrategies();
  setupEventListeners();
  initWelcome();
});

// Theme Management
function initTheme() {
  const savedTheme = localStorage.getItem('theme');
  const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
  const theme = savedTheme || (prefersDark ? 'dark' : 'light');
  document.documentElement.setAttribute('data-theme', theme);
}

function toggleTheme() {
  const currentTheme = document.documentElement.getAttribute('data-theme');
  const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
  document.documentElement.setAttribute('data-theme', newTheme);
  localStorage.setItem('theme', newTheme);
}

function smoothScrollTo(selector) {
  const el = document.querySelector(selector);
  if (!el) return;
  el.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

// Setup event listeners
function setupEventListeners() {
  elements.analyzeBtn.addEventListener('click', analyzeConfig);
  elements.configInput.addEventListener('input', updateAnalyzeButtonState);
  elements.strategySelect.addEventListener('change', updateAnalyzeButtonState);
  document.getElementById('theme-toggle').addEventListener('click', toggleTheme);
}

// Update analyze button state
function updateAnalyzeButtonState() {
  const hasConfig = elements.configInput.value.trim().length > 0;
  const hasStrategy = elements.strategySelect.value && elements.strategySelect.value !== '';
  elements.analyzeBtn.disabled = !hasConfig || !hasStrategy;
}

// Load health status
async function loadHealth() {
  try {
    const response = await fetch(`${API_BASE}/health`);
    if (!response.ok) throw new Error('Backend unavailable');
    
    const data = await response.json();
    elements.healthStatus.className = 'health-status health-ok';
    elements.healthText.textContent = `${data.llm_provider} / ${data.model}`;
  } catch (error) {
    elements.healthStatus.className = 'health-status health-error';
    elements.healthText.textContent = 'Backend offline';
    console.error('Health check failed:', error);
  }
}

// Load strategies
async function loadStrategies() {
  try {
    const response = await fetch(`${API_BASE}/strategies`);
    if (!response.ok) throw new Error('Failed to load strategies');
    
    const data = await response.json();
    elements.strategySelect.innerHTML = '<option value="">Select analysis mode...</option>';
    
    data.strategies.forEach(strategy => {
      const option = document.createElement('option');
      option.value = strategy;
      option.textContent = formatStrategyName(strategy);
      elements.strategySelect.appendChild(option);
    });
    
    updateAnalyzeButtonState();
  } catch (error) {
    elements.strategySelect.innerHTML = '<option value="">Failed to load strategies</option>';
    console.error('Failed to load strategies:', error);
  }
}

// Format strategy name for display
function formatStrategyName(strategy) {
  return strategy
    .split('_')
    .map(word => word.charAt(0).toUpperCase() + word.slice(1))
    .join(' ');
}

// Analyze configuration
async function analyzeConfig() {
  const configText = elements.configInput.value.trim();
  const strategy = elements.strategySelect.value;
  
  if (!configText || !strategy) return;
  
  // Show loading state
  elements.analyzeBtn.classList.add('loading');
  elements.analyzeBtn.disabled = true;
  hideResults();
  
  try {
    const requestBody = {
      strategy: strategy,
      config_text: configText,
      rag: elements.ragToggle.checked
    };
    
    const objective = elements.objectiveInput.value.trim();
    if (objective) requestBody.objective = objective;
    
    const plaintext = elements.plaintextInput.value.trim();
    if (plaintext) requestBody.plaintext = plaintext;
    
    const response = await fetch(`${API_BASE}/analyze`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(requestBody)
    });
    
    if (!response.ok) {
      const errorText = await response.text();
      throw new Error(errorText || `HTTP ${response.status}`);
    }
    
    const data = await response.json();
    renderResults(data);
  } catch (error) {
    showError(error.message || 'Failed to analyze configuration. Please check if the backend is running.');
  } finally {
    elements.analyzeBtn.classList.remove('loading');
    updateAnalyzeButtonState();
  }
}

// Hide all results
function hideResults() {
  elements.resultsPlaceholder.classList.add('hidden');
  elements.resultsError.classList.add('hidden');
  elements.resultsContent.classList.add('hidden');
}

// Show error
function showError(message) {
  hideResults();
  elements.errorMessage.textContent = message;
  elements.resultsError.classList.remove('hidden');
}

// Render results
function renderResults(data) {
  hideResults();
  elements.resultsContent.classList.remove('hidden');
  
  // Render summary
  renderSummary(data);
  
  // Render issues
  renderIssues(data);
  
  // Render tool evidence
  renderToolEvidence(data.tool_report);
  
  // Render parsed config
  renderParsedConfig(data.parsed_config);
  
  // Render RAG snippets
  renderRagSnippets(data.rag_hits);
}

// Render summary section
function renderSummary(data) {
  let summaryText = '';
  
  if (data.llm_json && data.llm_json.summary) {
    summaryText = data.llm_json.summary;
  } else if (data.llm_raw) {
    summaryText = data.llm_raw.substring(0, 300);
    if (data.llm_raw.length > 300) summaryText += '...';
  } else {
    summaryText = 'No summary available.';
  }
  
  elements.summaryContent.textContent = summaryText;
}

// Render issues section
function renderIssues(data) {
  elements.issuesContent.innerHTML = '';
  
  if (data.llm_json && Array.isArray(data.llm_json.issues) && data.llm_json.issues.length > 0) {
    data.llm_json.issues.forEach((issue, index) => {
      const issueCard = createIssueCard(issue, index);
      elements.issuesContent.appendChild(issueCard);
    });
  } else if (data.llm_raw) {
    const rawBlock = document.createElement('pre');
    rawBlock.className = 'raw-output';
    rawBlock.textContent = data.llm_raw;
    elements.issuesContent.appendChild(rawBlock);
  } else {
    elements.issuesContent.innerHTML = '<p class="no-data">No issues found.</p>';
  }
}

// Create issue card
function createIssueCard(issue, index) {
  const card = document.createElement('div');
  card.className = 'issue-card';
  
  const severity = (issue.severity || 'low').toLowerCase();
  const category = issue.category || 'General';
  
  let html = `
    <div class="issue-header">
      <span class="issue-title">${escapeHtml(issue.title || `Issue ${index + 1}`)}</span>
      <div class="issue-meta">
        <span class="badge badge-severity-${severity}">${severity}</span>
        <span class="badge badge-category">${escapeHtml(category)}</span>
      </div>
    </div>
  `;
  
  if (issue.impact) {
    html += `<p class="issue-impact">${escapeHtml(issue.impact)}</p>`;
  }
  
  if (issue.fix) {
    html += `
      <div class="issue-fix">
        <div class="issue-fix-label">Recommended Fix</div>
        <p class="issue-fix-desc">${escapeHtml(issue.fix.description || '')}</p>
        ${issue.fix.config_snippet ? `<pre class="code-snippet">${escapeHtml(issue.fix.config_snippet)}</pre>` : ''}
      </div>
    `;
  }
  
  if (Array.isArray(issue.evidence) && issue.evidence.length > 0) {
    const evidenceId = `evidence-${index}`;
    html += `
      <div class="evidence-section">
        <button class="evidence-toggle" onclick="toggleEvidence('${evidenceId}', this)">
          Show Evidence
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M6 9l6 6 6-6"/>
          </svg>
        </button>
        <ul class="evidence-list hidden" id="${evidenceId}">
          ${issue.evidence.map(e => `<li>${escapeHtml(e)}</li>`).join('')}
        </ul>
      </div>
    `;
  }
  
  card.innerHTML = html;
  return card;
}

// Toggle evidence visibility
window.toggleEvidence = function(id, button) {
  const list = document.getElementById(id);
  if (list) {
    list.classList.toggle('hidden');
    button.classList.toggle('open');
    button.childNodes[0].textContent = list.classList.contains('hidden') ? 'Show Evidence' : 'Hide Evidence';
  }
};

// Render tool evidence
function renderToolEvidence(toolReport) {
  if (toolReport && Object.keys(toolReport).length > 0) {
    elements.toolEvidenceJson.textContent = JSON.stringify(toolReport, null, 2);
    elements.toolEvidenceSection.classList.remove('hidden');
  } else {
    elements.toolEvidenceSection.classList.add('hidden');
  }
}

// Render parsed config
function renderParsedConfig(parsedConfig) {
  if (parsedConfig && Object.keys(parsedConfig).length > 0) {
    elements.parsedConfigJson.textContent = JSON.stringify(parsedConfig, null, 2);
    elements.parsedConfigSection.classList.remove('hidden');
  } else {
    elements.parsedConfigSection.classList.add('hidden');
  }
}

// Render RAG snippets
function renderRagSnippets(ragHits) {
  elements.ragHitsList.innerHTML = '';
  
  if (Array.isArray(ragHits) && ragHits.length > 0) {
    ragHits.forEach(hit => {
      const hitEl = document.createElement('div');
      hitEl.className = 'rag-hit';
      hitEl.innerHTML = `
        <div class="rag-hit-header">
          <span class="rag-hit-id">${escapeHtml(hit.doc_id || 'Unknown')}${hit.chunk_id ? ` / ${escapeHtml(hit.chunk_id)}` : ''}</span>
          <span class="rag-hit-score">Score: ${(hit.score || 0).toFixed(3)}</span>
        </div>
        <p class="rag-hit-text">${escapeHtml(hit.text || '')}</p>
      `;
      elements.ragHitsList.appendChild(hitEl);
    });
    elements.ragSnippetsSection.classList.remove('hidden');
  } else {
    elements.ragSnippetsSection.classList.add('hidden');
  }
}

// Toggle collapsible sections
window.toggleCollapsible = function(id) {
  const section = document.getElementById(`${id}-section`);
  if (section) {
    section.classList.toggle('open');
  }
};

// Escape HTML to prevent XSS
function escapeHtml(text) {
  if (!text) return '';
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}

/* =========================================
   Welcome Page Router
   ========================================= */
function initWelcome() {
  const welcome = document.getElementById('welcome');
  const appShell = document.getElementById('app-shell');
  const startBtn = document.getElementById('start-btn');
  const homeBtn = document.getElementById('home-btn');
  const skipBtn = document.getElementById('skip-btn');
  const featureSection = document.querySelector('.feature-showcase');
  const heroQuestionsBtn = document.getElementById('hero-questions-btn');

  function showWelcome() {
    if (appShell) appShell.classList.remove('hidden');
    startDotBg(false);
    startHeroBg(false);
  }

  function showApp() {
    if (welcome) welcome.style.display = 'none';
    if (appShell) appShell.classList.remove('hidden');
    startDotBg(false);
    startHeroBg(false);
    const cfg = document.getElementById('config-input');
    if (cfg) cfg.focus();
  }

  // default: show welcome first
  showWelcome();

  if (startBtn) startBtn.addEventListener('click', () => {
    showApp();
    smoothScrollTo('#config-input');
  });
  if (homeBtn) homeBtn.addEventListener('click', showWelcome);
  if (skipBtn) skipBtn.addEventListener('click', () => {
    showApp();
    setTimeout(() => {
      if (featureSection) featureSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }, 50);
  });
  if (heroQuestionsBtn) heroQuestionsBtn.addEventListener('click', () => smoothScrollTo('#hero-panel-anchor'));
}

/* =========================================
   Hero Canvas Background (dot shader inspired)
   ========================================= */
let heroBgStop = null;

function startHeroBg(shouldRun) {
  if (heroBgStop) {
    heroBgStop();
    heroBgStop = null;
  }
  const canvas = document.getElementById('hero-bg');
  const wrapper = document.getElementById('welcome');
  if (!shouldRun || !canvas || !wrapper) return;

  const prefersReduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (prefersReduced) return;

  const ctx = canvas.getContext('2d');
  if (!ctx) return;

  const cssVar = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  const accent = cssVar('--accent-primary') || '#2563eb';
  const theme = document.documentElement.getAttribute('data-theme') || 'light';
  const accentRgb = hexToRgb(accent);

  let raf = 0;
  let width = 0;
  let height = 0;
  const pointer = { x: 0.6, y: 0.3, active: false };

  function hexToRgb(hex) {
    const h = hex.replace('#', '');
    const r = parseInt(h.slice(0, 2), 16);
    const g = parseInt(h.slice(2, 4), 16);
    const b = parseInt(h.slice(4, 6), 16);
    return { r, g, b };
  }

  function resize() {
    const rect = wrapper.getBoundingClientRect();
    const dpr = Math.max(1, window.devicePixelRatio || 1);
    width = Math.floor(rect.width * dpr);
    height = Math.floor(rect.height * dpr);
    canvas.width = width;
    canvas.height = height;
    canvas.style.width = `${rect.width}px`;
    canvas.style.height = `${rect.height}px`;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function onMove(e) {
    const rect = wrapper.getBoundingClientRect();
    pointer.x = (e.clientX - rect.left) / rect.width;
    pointer.y = (e.clientY - rect.top) / rect.height;
    pointer.active = true;
  }

  function draw(timeMs) {
    const w = canvas.clientWidth;
    const h = canvas.clientHeight;
    ctx.clearRect(0, 0, w, h);

    const t = timeMs * 0.001;
    const angle = t * 0.08;
    const cos = Math.cos(angle);
    const sin = Math.sin(angle);
    const grid = 44;
    const cols = Math.ceil(w / grid) + 2;
    const rows = Math.ceil(h / grid) + 2;
    const baseOpacity = theme === 'dark' ? 0.16 : 0.12;

    for (let y = -1; y < rows; y++) {
      for (let x = -1; x < cols; x++) {
        const px = x * grid - grid;
        const py = y * grid - grid;
        const rx = (px - w / 2) * cos - (py - h / 2) * sin + w / 2;
        const ry = (px - w / 2) * sin + (py - h / 2) * cos + h / 2;

        const dx = pointer.x * w - rx;
        const dy = pointer.y * h - ry;
        const dist = Math.hypot(dx, dy);
        const influence = Math.max(0, 1 - dist / 420);
        const pulse = 0.6 + 0.4 * Math.sin(t * 1.4 + (x + y) * 0.35);
        const alpha = baseOpacity * pulse * (1 + influence * 1.8);

        ctx.fillStyle = `rgba(${accentRgb.r},${accentRgb.g},${accentRgb.b},${alpha})`;
        ctx.beginPath();
        ctx.arc(rx, ry, 1.8 + influence * 2.6, 0, Math.PI * 2);
        ctx.fill();
      }
    }

    raf = requestAnimationFrame(draw);
  }

  resize();
  window.addEventListener('resize', resize, { passive: true });
  wrapper.addEventListener('pointermove', onMove, { passive: true });

  heroBgStop = () => {
    cancelAnimationFrame(raf);
    window.removeEventListener('resize', resize);
    wrapper.removeEventListener('pointermove', onMove);
  };

  raf = requestAnimationFrame(draw);
}

/* =========================================
   Dot Grid Canvas Background (shader-inspired)
   ========================================= */
let dotBgRunning = false;
let dotBgRAF = 0;
let dotBgCleanup = null;

function startDotBg(shouldRun) {
  if (dotBgCleanup) {
    dotBgCleanup();
    dotBgCleanup = null;
  }

  const canvas = document.getElementById('dot-bg');
  if (!canvas || !shouldRun) {
    dotBgRunning = false;
    return;
  }

  const prefersReduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (prefersReduced) return;

  dotBgRunning = true;

  const ctx = canvas.getContext('2d');
  if (!ctx) return;

  const trail = [];
  const trailMax = 18;

  function cssVar(name) {
    return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  }

  function resize() {
    const rect = canvas.getBoundingClientRect();
    const dpr = Math.max(1, window.devicePixelRatio || 1);
    canvas.width = Math.floor(rect.width * dpr);
    canvas.height = Math.floor(rect.height * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function onMove(e) {
    const rect = canvas.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    trail.unshift({ x, y, t: performance.now() });
    if (trail.length > trailMax) trail.pop();
  }

  function getTheme() {
    const theme = document.documentElement.getAttribute('data-theme') || 'light';
    const accent = cssVar('--accent-primary') || '#2563eb';
    return { theme, accent };
  }

  function hexToRgb(hex) {
    const h = hex.replace('#','').trim();
    if (h.length !== 6) return { r: 37, g: 99, b: 235 };
    return {
      r: parseInt(h.slice(0,2),16),
      g: parseInt(h.slice(2,4),16),
      b: parseInt(h.slice(4,6),16)
    };
  }

  function smoothstep(a, b, x) {
    const t = Math.max(0, Math.min(1, (x - a) / (b - a)));
    return t * t * (3 - 2 * t);
  }

  function draw(timeMs) {
    if (!dotBgRunning) return;

    const { theme, accent } = getTheme();
    const { r: ar, g: ag, b: ab } = hexToRgb(accent);

    const w = canvas.clientWidth;
    const h = canvas.clientHeight;

    ctx.clearRect(0, 0, w, h);

    const t = timeMs * 0.001;
    const gridSize = 38;
    const baseOpacity = theme === 'dark' ? 0.12 : 0.08;

    const cx = w * 0.70;
    const cy = h * 0.35;

    const now = performance.now();
    const influences = trail
      .map(p => ({ x: p.x, y: p.y, a: Math.max(0, 1 - (now - p.t) / 700) }))
      .filter(p => p.a > 0);

    const cols = Math.ceil(w / gridSize) + 2;
    const rows = Math.ceil(h / gridSize) + 2;

    for (let iy = 0; iy < rows; iy++) {
      for (let ix = 0; ix < cols; ix++) {
        const x0 = ix * gridSize;
        const y0 = iy * gridSize;

        const dy = y0 / h;
        const screenMask = dy;
        const dist = Math.hypot((x0 - cx) / w, (y0 - cy) / h);
        const radialMask = smoothstep(0.20, 0.95, dist);

        const pulse = 0.5 + 0.5 * Math.sin(t * 1.6 + dist * 10.0);

        let trailBoost = 0;
        for (const p of influences) {
          const d = Math.hypot(x0 - p.x, y0 - p.y);
          const m = Math.max(0, 1 - d / 180);
          trailBoost = Math.max(trailBoost, m * p.a);
        }

        const op = baseOpacity * (0.55 + 0.45 * pulse) * (0.35 + 0.65 * screenMask) * (1.0 - radialMask)
          * (1.0 + trailBoost * 2.0);

        if (op < 0.01) continue;

        const size = 1.2 + (1.4 * trailBoost) + (0.6 * pulse * (1.0 - radialMask));

        ctx.fillStyle = `rgba(${ar},${ag},${ab},${op})`;
        ctx.beginPath();
        ctx.arc(x0, y0, size, 0, Math.PI * 2);
        ctx.fill();
      }
    }

    dotBgRAF = requestAnimationFrame(draw);
  }

  resize();
  window.addEventListener('resize', resize, { passive: true });
  window.addEventListener('pointermove', onMove, { passive: true });

  dotBgCleanup = () => {
    dotBgRunning = false;
    cancelAnimationFrame(dotBgRAF);
    window.removeEventListener('resize', resize);
    window.removeEventListener('pointermove', onMove);
  };

  cancelAnimationFrame(dotBgRAF);
  dotBgRAF = requestAnimationFrame(draw);
}

/* =========================================
   Glowing Cards (vanilla pointer-follow)
   ========================================= */
(function initGlowingCards() {
  const cards = Array.from(document.querySelectorAll('[data-glow-card]'));
  if (!cards.length) return;

  const prefersReduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  const state = new Map(); // card -> {rect, cx, cy, current, anim}
  const easeOutCubic = (t) => 1 - Math.pow(1 - t, 3);

  function measure(card) {
    const rect = card.getBoundingClientRect();
    const cx = rect.left + rect.width / 2;
    const cy = rect.top + rect.height / 2;
    return { rect, cx, cy };
  }

  function ensureState(card) {
    if (!state.has(card)) {
      const m = measure(card);
      state.set(card, { ...m, current: 0, anim: null });
    }
    return state.get(card);
  }

  function refreshAll() {
    cards.forEach((c) => {
      const s = ensureState(c);
      const m = measure(c);
      s.rect = m.rect;
      s.cx = m.cx;
      s.cy = m.cy;
    });
  }

  function setActive(card, on) {
    card.style.setProperty('--glow-active', on ? '1' : '0');
    const border = card.querySelector('.glow-border');
    if (border) border.style.opacity = on ? '1' : '0';
  }

  function animateAngle(card, from, to, durationMs) {
    const s = ensureState(card);
    if (prefersReduced) {
      s.current = to;
      card.style.setProperty('--glow-start', String(to));
      return;
    }

    const start = performance.now();
    const dur = Math.max(80, durationMs || 220);

    if (s.anim) cancelAnimationFrame(s.anim);
    function tick(now) {
      const t = Math.min(1, (now - start) / dur);
      const v = from + (to - from) * easeOutCubic(t);
      s.current = v;
      card.style.setProperty('--glow-start', String(v));
      if (t < 1) s.anim = requestAnimationFrame(tick);
    }
    s.anim = requestAnimationFrame(tick);
  }

  function normalizeAngle(a) {
    let x = a % 360;
    if (x < 0) x += 360;
    return x;
  }

  function shortestAngle(from, to) {
    const a = normalizeAngle(from);
    const b = normalizeAngle(to);
    let diff = ((b - a + 540) % 360) - 180;
    return a + diff;
  }

  let lastX = 0, lastY = 0;
  function onMove(e) {
    lastX = e.clientX;
    lastY = e.clientY;

    cards.forEach((card) => {
      const s = ensureState(card);
      const { rect, cx, cy } = s;

      const proximity = parseFloat(getComputedStyle(card).getPropertyValue('--glow-proximity')) || 70;
      const inactiveZone = parseFloat(getComputedStyle(card).getPropertyValue('--glow-inactive-zone')) || 0.18;

      const inside =
        lastX > rect.left - proximity &&
        lastX < rect.right + proximity &&
        lastY > rect.top - proximity &&
        lastY < rect.bottom + proximity;

      if (!inside) {
        setActive(card, false);
        return;
      }

      // Disable near center
      const minDim = Math.min(rect.width, rect.height);
      const inactiveRadius = (minDim / 2) * inactiveZone;
      const dist = Math.hypot(lastX - cx, lastY - cy);
      if (dist < inactiveRadius) {
        setActive(card, false);
        return;
      }

      setActive(card, true);

      // Angle: rotate so highlight "faces" pointer
      const raw = (Math.atan2(lastY - cy, lastX - cx) * 180) / Math.PI + 90;
      const target = normalizeAngle(raw);

      const current = parseFloat(getComputedStyle(card).getPropertyValue('--glow-start')) || s.current || 0;
      const newTarget = shortestAngle(current, target);

      animateAngle(card, current, newTarget, 220);
    });
  }

  function onScrollOrResize() {
    refreshAll();
    // Update with last known pointer position
    if (lastX || lastY) onMove({ clientX: lastX, clientY: lastY });
  }

  refreshAll();
  window.addEventListener('resize', onScrollOrResize, { passive: true });
  window.addEventListener('scroll', onScrollOrResize, { passive: true });
  window.addEventListener('pointermove', onMove, { passive: true });

  // Keyboard focus glow (accessibility)
  cards.forEach((c) => {
    c.setAttribute('tabindex', '0');
    c.addEventListener('focus', () => setActive(c, true));
    c.addEventListener('blur', () => setActive(c, false));
  });
})();
