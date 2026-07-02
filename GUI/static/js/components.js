/* ══════════════════════════════════════════════════════════════
   PEMA UI Component Library v2.0
   ══════════════════════════════════════════════════════════════ */

/* ── Toggle Switch ── */
function createToggle(id, label, checked = false, onChange = null) {
  const wrap = document.createElement('label');
  wrap.className = 'toggle';
  wrap.innerHTML = `<input type="checkbox" id="${id}" ${checked ? 'checked' : ''}>
    <div class="toggle-track"></div><div class="toggle-thumb"></div>`;
  if (onChange) wrap.querySelector('input').addEventListener('change', (e) => onChange(e.target.checked));
  return wrap;
}

/* ── Status Light ── */
function createStatusLight(state) {
  const el = document.createElement('span');
  el.className = `status-light ${state}`;
  return el;
}

/* ── Badge ── */
function createBadge(text, color) {
  const el = document.createElement('span');
  el.className = `badge ${color || ''}`;
  el.textContent = text;
  return el;
}

/* ── Notification Bar ── */
class Notification {
  static show(message, type = 'info', duration = 3000) {
    let bar = document.querySelector('.notify-bar');
    if (!bar) {
      bar = document.createElement('div');
      bar.className = 'notify-bar';
      document.body.appendChild(bar);
    }
    bar.textContent = message;
    bar.className = `notify-bar ${type} show`;
    clearTimeout(bar._timer);
    bar._timer = setTimeout(() => bar.classList.remove('show'), duration);
  }
}

/* ── Dropzone ── */
function createDropzone(config) {
  const el = document.createElement('div');
  el.className = 'dropzone';
  el.innerHTML = `
    <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
      <path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4M17 8l-5-5-5 5M12 3v12"/>
    </svg>
    <span style="font-size:11px">${config.label || '拖拽文件到此处'}</span>
    <span style="font-size:9px;color:var(--text-weak)">${config.hint || ''}</span>`;
  el.addEventListener('dragover', (e) => { e.preventDefault(); el.classList.add('dragover'); });
  el.addEventListener('dragleave', () => el.classList.remove('dragover'));
  el.addEventListener('drop', (e) => {
    e.preventDefault(); el.classList.remove('dragover');
    if (config.onDrop) config.onDrop(e.dataTransfer.files);
  });
  el.addEventListener('click', () => {
    const inp = document.createElement('input');
    inp.type = 'file'; inp.multiple = config.multiple || false;
    inp.accept = config.accept || '*';
    inp.onchange = () => { if (config.onDrop) config.onDrop(inp.files); };
    inp.click();
  });
  return el;
}

/* ── Key Slot ── */
function createKeySlot(keyName, label, testFn) {
  const el = document.createElement('div');
  el.className = 'key-slot';
  el.innerHTML = `
    <span class="status-light gray"></span>
    <span class="label">${label}</span>
    <input class="input" type="password" placeholder="${keyName}" data-key="${keyName}" value="">
    <button class="test-btn" title="测试连接">
      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <path d="M22 11.08V12a10 10 0 11-5.93-9.14"/>
        <polyline points="22 4 12 14.01 9 11.01"/>
      </svg>
    </button>`;
  const btn = el.querySelector('.test-btn');
  const light = el.querySelector('.status-light');
  btn.addEventListener('click', async () => {
    btn.classList.add('testing');
    btn.classList.remove('success', 'failed');
    const result = await testFn(keyName);
    btn.classList.remove('testing');
    if (result.connected) {
      btn.classList.add('success');
      light.className = 'status-light green';
    } else {
      btn.classList.add('failed');
      light.className = 'status-light red';
    }
  });
  return el;
}

/* ── File Card ── */
function createFileCard(file) {
  const el = document.createElement('div');
  el.className = 'file-card';
  const icon = file.type === 'docx' ? '📄' : file.type === 'cover' ? '🖼️' : '📁';
  el.innerHTML = `<div class="icon">${icon}</div><div class="name">${file.name}</div>`;
  return el;
}

/* ── Image Card ── */
function createImageCard(imgData) {
  const el = document.createElement('div');
  el.className = 'img-card';
  el.innerHTML = `
    <img src="${imgData.src}" alt="${imgData.word}" loading="lazy">
    <div class="overlay"><div class="word">${imgData.word}</div></div>
    <div class="actions">
      <button class="btn-icon" title="重新生成" onclick="event.stopPropagation()">
        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M23 4v6h-6M1 20v-6h6"/>
          <path d="M3.51 9a9 9 0 0114.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0020.49 15"/>
        </svg>
      </button>
      <button class="btn-icon" title="删除" onclick="event.stopPropagation()">
        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M3 6h18M19 6v14a2 2 0 01-2 2H7a2 2 0 01-2-2V6m3 0V4a2 2 0 012-2h4a2 2 0 012 2v2"/>
        </svg>
      </button>
    </div>`;
  return el;
}

/* ══════════════════════════════════════════════════════════════
   NEW Components v2.0
   ══════════════════════════════════════════════════════════════ */

/* ── Collapsible Section ── */
function createCollapsible(title, contentHtml, countText, isOpen = false) {
  const section = document.createElement('div');
  section.className = 'collapsible-section' + (isOpen ? ' open' : '');
  section.innerHTML = `
    <div class="collapsible-header">
      <span class="collapsible-icon">▶</span>
      <span class="collapsible-title">${title}</span>
      ${countText ? `<span class="collapsible-count">${countText}</span>` : ''}
    </div>
    <div class="collapsible-content" style="${isOpen ? '' : 'display:none;'}">${contentHtml}</div>`;
  section.querySelector('.collapsible-header').addEventListener('click', () => {
    const content = section.querySelector('.collapsible-content');
    const isOpen = section.classList.contains('open');
    if (isOpen) {
      section.classList.remove('open');
      content.style.display = 'none';
    } else {
      section.classList.add('open');
      content.style.display = '';
    }
  });
  return section;
}

/* ── Theme Manager ── */
class ThemeManager {
  constructor() {
    this._key = 'pema-theme';
    try {
      this._current = localStorage.getItem(this._key);
    } catch(e) { this._current = null; }
    // Default to dark if no stored preference
    if (!this._current || this._current !== 'light') this._current = 'dark';
    this.apply(this._current);
  }
  apply(theme) {
    this._current = theme;
    if (theme === 'light') {
      document.documentElement.setAttribute('data-theme', 'light');
    } else {
      document.documentElement.removeAttribute('data-theme');
    }
    try { localStorage.setItem(this._key, theme); } catch(e) {}
  }
  toggle() {
    this.apply(this._current === 'dark' ? 'light' : 'dark');
    return this._current;
  }
  get current() { return this._current; }
}
