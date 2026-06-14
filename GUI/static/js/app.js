/* ══════════════════════════════════════════════════════════════
   PEMA GUI v2.0 — Main Application
   Theme system, Chinese localization, Audio module, Help modal
   ══════════════════════════════════════════════════════════════ */
class App {
  constructor() {
    this.currentPage = 'hub';
    this.particles = null;
    this.workflow = null;
    this.isRunning = false;
    this.selectedDay = null;
    this.imgFilterDay = 'all';
    this.currentStudent = localStorage.getItem('pema-student') || 'zhf';
    this.params = { use_ai: true, force: false, no_images: false, direct_pdf: true, start_day: 1, end_day: 21, student: this.currentStudent };
    this._cacheStatus = {};
    this._outputStatus = {};
    this._students = [];
    this.theme = new ThemeManager();
  }

  init() {
    this.setupNav();
    this.setupTitleBar();
    this.setupStudentSelector();
    this.setupHelpModal();
    this.showPage('hub');
    window.backend.connectWS(m => this.onWS(m));
    this.initHub();
    this.initSidePanel();
    this.loadStudents();
    this.loadHubData();
  }

  /* ══════════ Navigation ══════════ */
  setupNav() {
    document.querySelectorAll('.nav-item[data-page]').forEach(el => {
      el.addEventListener('click', () => this.showPage(el.dataset.page));
    });
  }

  showPage(p) {
    this.currentPage = p;
    document.querySelectorAll('.nav-item[data-page]').forEach(el =>
      el.classList.toggle('active', el.dataset.page === p));
    document.querySelectorAll('.page').forEach(el => {
      el.style.display = el.id === 'page-' + p ? '' : 'none';
    });
    if (p === 'hub') this.loadHubData();
    if (p === 'assets') this.loadFiles();
    if (p === 'vision') this.loadVision();
    if (p === 'audio') this.loadAudio();
    if (p === 'students') this.loadStudents();
    if (p === 'core') this.loadConfig();
  }

  /* ══════════ Title Bar ══════════ */
  setupTitleBar() {
    // Theme toggle (local only, no pywebview dependency)
    document.getElementById('btn-theme')?.addEventListener('click', () => {
      const t = this.theme.toggle();
      Notification.show(t === 'light' ? '已切换到浅色主题' : '已切换到深色主题', 'info');
    });
    // Window controls (minimize/maximize/close) are handled by window-bridge.js
    // which binds directly to the pywebview.api — no duplicate handlers here.
  }

  /* ══════════ Student Selector ══════════ */
  setupStudentSelector() {
    const select = document.getElementById('student-select');
    if (!select) return;
    
    // Set initial value
    select.value = this.currentStudent;
    
    // Handle change
    select.addEventListener('change', (e) => {
      const student = e.target.value;
      this.switchStudent(student);
    });
    
    // Add student management buttons
    document.getElementById('btn-add-student')?.addEventListener('click', () => {
      document.getElementById('add-student-form').style.display = 'block';
    });
    document.getElementById('btn-cancel-student')?.addEventListener('click', () => {
      document.getElementById('add-student-form').style.display = 'none';
      this.clearStudentForm();
    });
    document.getElementById('btn-save-student')?.addEventListener('click', () => {
      this.saveStudent();
    });
  }

  async switchStudent(student) {
    this.currentStudent = student;
    this.params.student = student;
    localStorage.setItem('pema-student', student);
    
    // Refresh all data
    this.loadHubData();
    this.loadStudents();
    
    Notification.show('已切换到学员: ' + this.getStudentName(student), 'success');
  }

  getStudentName(id) {
    const names = { zhf: '郑豪风', akang: '阿康', hoz: 'Hoz' };
    return names[id] || id;
  }

  async loadStudents() {
    try {
      const result = await window.backend.api('GET', '/api/students');
      this._students = result.students || [];
      this.renderStudentList();
      this.updateStudentSelect();
    } catch (e) {
      console.warn('加载学员列表失败:', e);
    }
  }

  renderStudentList() {
    const container = document.getElementById('student-list');
    if (!container) return;
    
    if (this._students.length === 0) {
      container.innerHTML = '<div style="text-align:center;padding:20px;color:var(--text-muted);font-size:12px;">暂无学员</div>';
      return;
    }
    
    container.innerHTML = this._students.map(s => `
      <div class="student-card ${s.id === this.currentStudent ? 'current' : ''}">
        <div class="student-card-header">
          <div class="student-card-title">
            <div class="student-avatar">${s.name.charAt(0)}</div>
            <div>
              <div class="student-name">${s.name}</div>
              <div class="student-id">${s.id}</div>
            </div>
          </div>
          <div class="student-card-actions">
            ${s.id !== this.currentStudent ? 
              `<button class="btn btn-secondary" style="font-size:10px;padding:4px 8px;" onclick="window.app.switchStudent('${s.id}')">设为当前</button>` :
              `<span class="badge green">当前</span>`}
          </div>
        </div>
        <div class="student-card-info">
          <div class="student-info-item">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>
            <span class="student-info-label">输入:</span>
            <span class="student-info-value" style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${s.input_dir}</span>
          </div>
          <div class="student-info-item">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 19a2 2 0 01-2 2H4a2 2 0 01-2-2V5a2 2 0 012-2h5l2 3h9a2 2 0 012 2z"/></svg>
            <span class="student-info-label">输出:</span>
            <span class="student-info-value" style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${s.output_dir}</span>
          </div>
        </div>
        <div class="student-stats" style="margin-top:12px;">
          <div class="student-stat ${s.cache_days >= 21 ? 'complete' : 'partial'}">
            <span class="stat-icon">📅</span>
            <span class="stat-value">${s.cache_days || 0}</span>
            <span class="stat-label">天已缓存</span>
          </div>
          <div class="student-stat ${s.images_count >= 400 ? 'complete' : 'partial'}">
            <span class="stat-icon">🖼️</span>
            <span class="stat-value">${s.images_count || 0}</span>
            <span class="stat-label">配图</span>
          </div>
          <div class="student-stat ${s.audio_count >= 84 ? 'complete' : 'partial'}">
            <span class="stat-icon">🎵</span>
            <span class="stat-value">${s.audio_count || 0}</span>
            <span class="stat-label">音频</span>
          </div>
        </div>
      </div>
    `).join('');
  }

  updateStudentSelect() {
    const select = document.getElementById('student-select');
    if (!select) return;
    
    // Save current value
    const currentValue = select.value;
    
    // Update options
    select.innerHTML = this._students.map(s => 
      `<option value="${s.id}" ${s.id === this.currentStudent ? 'selected' : ''}>${s.name}</option>`
    ).join('');
  }

  clearStudentForm() {
    document.getElementById('new-student-name').value = '';
    document.getElementById('new-student-id').value = '';
    document.getElementById('new-student-input').value = '';
  }

  async saveStudent() {
    const name = document.getElementById('new-student-name').value.trim();
    const id = document.getElementById('new-student-id').value.trim();
    const inputDir = document.getElementById('new-student-input').value.trim();
    
    if (!name || !id || !inputDir) {
      Notification.show('请填写完整信息', 'error');
      return;
    }
    
    try {
      const result = await window.backend.api('POST', '/api/students', { name, id, input_dir: inputDir });
      if (result.status === 'ok') {
        Notification.show('学员添加成功', 'success');
        document.getElementById('add-student-form').style.display = 'none';
        this.clearStudentForm();
        this.loadStudents();
      } else {
        Notification.show('添加失败: ' + (result.error || '未知错误'), 'error');
      }
    } catch (e) {
      Notification.show('添加失败: ' + e.message, 'error');
    }
  }

  /* ══════════ Help Modal ══════════ */
  setupHelpModal() {
    const modal = document.getElementById('help-modal');
    document.getElementById('btn-help')?.addEventListener('click', () => {
      modal.style.display = modal.style.display === 'none' ? 'flex' : 'none';
    });
    document.getElementById('btn-close-help')?.addEventListener('click', () => {
      modal.style.display = 'none';
    });
    modal?.addEventListener('click', (e) => {
      if (e.target === modal) modal.style.display = 'none';
    });
    // Tab switching
    modal?.querySelectorAll('.modal-tab').forEach(tab => {
      tab.addEventListener('click', () => {
        modal.querySelectorAll('.modal-tab').forEach(t => t.classList.remove('active'));
        modal.querySelectorAll('.modal-tab-content').forEach(c => c.classList.remove('active'));
        tab.classList.add('active');
        document.getElementById('tab-' + tab.dataset.tab)?.classList.add('active');
      });
    });
    // Keyboard shortcuts
    document.addEventListener('keydown', (e) => {
      if (e.ctrlKey && e.key === 'h') { e.preventDefault(); modal.style.display = modal.style.display === 'none' ? 'flex' : 'none'; }
      if (e.key === 'Escape') modal.style.display = 'none';
      if (e.ctrlKey && e.key === 'g') { e.preventDefault(); if (this.isRunning) this.cancelGen(); else this.startGen(); }
      if (e.ctrlKey && e.key === 's') { e.preventDefault(); this.saveConfig(); }
    });
  }

  /* ══════════ Hub Module ══════════ */
  initHub() {
    document.getElementById('engine-btn')?.addEventListener('click', () => {
      if (this.isRunning) this.cancelGen(); else this.startGen();
    });
    document.getElementById('toggle-ai')?.addEventListener('change', e => { this.params.use_ai = e.target.checked; });
    document.getElementById('toggle-force')?.addEventListener('change', e => { this.params.force = e.target.checked; });
    this.setupSliders();
    this.workflow = new WorkflowCanvas(document.getElementById("workflow-canvas"));
    const c = document.getElementById("particle-canvas");
    if (c) this.particles = new ParticleSystem(c);
    this.initValDots();
    // Asset buttons
    document.getElementById('btn-refresh-files')?.addEventListener('click', () => this.loadFiles());
    document.getElementById('btn-refresh-images')?.addEventListener('click', () => this.loadVision());
    document.getElementById('btn-gen-all-images')?.addEventListener('click', () => this.genAllImages());
    document.getElementById('btn-save-config')?.addEventListener('click', () => this.saveConfig());
    document.getElementById('file-upload-input')?.addEventListener('change', e => this.uploadFile(e));
    // Audio buttons
    document.getElementById('btn-audio-generate')?.addEventListener('click', () => this.generateAudio());
    document.getElementById('btn-audio-upload')?.addEventListener('click', () => this.uploadAudio());
    document.getElementById('btn-audio-qrcode')?.addEventListener('click', () => this.generateQRCode());
    document.getElementById('btn-audio-verify')?.addEventListener('click', () => this.verifyAudio());
    document.getElementById('btn-copy-qr-url')?.addEventListener('click', () => {
      navigator.clipboard?.writeText(document.getElementById('qr-url-display')?.textContent || '');
      Notification.show('已复制！', 'success');
    });
    document.getElementById('btn-open-player')?.addEventListener('click', () => {
      window.open('http://jkenglish.top/index.html', '_blank');
    });
    this.setupDropzone();
  }

  setupSliders() {
    const mn = document.getElementById('day-min'), mx = document.getElementById('day-max');
    const sl = document.getElementById('day-selected'), ml = document.getElementById('day-min-val'), xl = document.getElementById('day-max-val');
    if (!mn || !mx) return;
    const update = () => {
      let a = parseInt(mn.value), b = parseInt(mx.value);
      if (a > b) { mn.value = b; a = b; }
      sl.style.left = ((a - 1) / 20 * 100) + "%";
      sl.style.width = (((b - 1) / 20 - (a - 1) / 20) * 100) + "%";
      ml.textContent = a; xl.textContent = b;
      this.params.start_day = a; this.params.end_day = b;
      document.getElementById('status-text').textContent = a + ' - ' + b;
    };
    mn.addEventListener("input", update);
    mx.addEventListener("input", update);
    update();
  }

  initValDots() {
    const c = document.getElementById('val-dots');
    if (!c) return;
    const mods = [
      {id:'obj', label:'教学目标'}, {id:'time', label:'时间轴'}, {id:'vocab', label:'核心词汇'},
      {id:'ext', label:'延展词汇'}, {id:'expr', label:'口语表达'}, {id:'read', label:'阅读材料'},
      {id:'list', label:'听力材料'}, {id:'role', label:'角色扮演'}, {id:'spk', label:'演讲框架'},
      {id:'test', label:'每日自测'}
    ];
    mods.forEach(m => {
      const d = document.createElement("span");
      d.className = "val-dot missing";
      d.id = "val-" + m.id;
      d.title = m.label;
      c.appendChild(d);
    });
  }

  initSidePanel() {
    document.getElementById('btn-toggle-panel')?.addEventListener('click', () => {
      document.getElementById('side-panel')?.classList.toggle('open');
    });
    document.getElementById('btn-close-panel')?.addEventListener('click', () => {
      document.getElementById('side-panel')?.classList.remove('open');
    });
  }

  /* ── Hub Data Loading ── */
  async loadHubData() {
    await Promise.all([
      this.loadCacheStatus(),
      this.loadOutputStatus(),
      this.loadImagesCount(),
    ]);
  }

  async loadCacheStatus() {
    try {
      const data = await window.backend.api('GET', '/api/preview/cache-status');
      this._cacheStatus = data;
      this.renderDayGrid(data);
      this.updateStats(data);
      this.updateValidationDots(data);
    } catch (e) { console.warn("缓存状态加载失败:", e); }
  }

  async loadOutputStatus() {
    try {
      const data = await window.backend.api('GET', '/api/output/status');
      this._outputStatus = data;
      const el = document.getElementById('st-output');
      if (el) {
        el.textContent = data.merged_exists ? data.merged_size_mb + " MB" : '无PDF';
      }
    } catch (e) {}
  }

  async loadImagesCount() {
    try {
      const data = await window.backend.api('GET', '/api/images/status');
      document.getElementById('st-images').textContent = data.total || 0;
    } catch (e) {}
  }

  /* ── Day Grid ── */
  renderDayGrid(cacheData) {
    const grid = document.getElementById('day-grid');
    if (!grid) return;
    grid.innerHTML = "";
    for (let d = 1; d <= 21; d++) {
      const info = cacheData[d] || { cached: false, modules: 0, total: 10 };
      const cell = document.createElement("div");
      cell.className = "day-cell";
      if (info.cached) cell.classList.add("cached");
      if (info.cached && info.modules >= info.total) cell.classList.add("full");
      else if (info.cached && info.modules > 0) cell.classList.add("partial");
      cell.innerHTML = '<span class="day-num">' + d + '</span><span class="day-mods">' + info.modules + '/' + info.total + '</span>';
      cell.addEventListener("click", () => this.selectDay(d));
      grid.appendChild(cell);
    }
  }

  async selectDay(day) {
    this.selectedDay = day;
    document.querySelectorAll('.day-cell').forEach(c => c.style.outline = 'none');
    const cells = document.querySelectorAll('.day-cell');
    if (cells[day - 1]) cells[day - 1].style.outline = "2px solid var(--accent-primary)";
    await this.loadDayPreview(day);
  }

  async loadDayPreview(day) {
    const panel = document.getElementById('preview-content');
    const tag = document.getElementById('preview-day-tag');
    if (!panel) return;
    if (tag) tag.textContent = "Day " + day;
    panel.innerHTML = '<div style="color:var(--text-weak);font-size:11px;">加载中...</div>';
    try {
      const res = await fetch('/api/preview/day/' + day);
      if (!res.ok) throw new Error('HTTP ' + res.status);
      const data = await res.json();
      if (data.error) {
        panel.innerHTML = '<div style="color:var(--accent-secondary);font-size:11px;">' + this.esc(data.error) + '</div>';
        return;
      }
      this.renderPreviewPanel(panel, data);
    } catch (e) {
      console.warn('[PEMA] 预览加载失败:', e);
      panel.innerHTML = '<div style="color:var(--accent-secondary);font-size:11px;">预览加载失败: ' + this.esc(String(e.message || e)) + '</div>';
    }
  }

  renderPreviewPanel(container, data) {
    let html = "";
    if (data.title) {
      html += '<div style="font-size:13px;color:var(--text-primary);font-weight:600;margin-bottom:12px;">' + this.esc(data.title) + '</div>';
    }

    // Collapsible sections for each module
    const sections = [];

    // 教学目标
    if (data.objectives && data.objectives.length) {
      let content = '';
      data.objectives.forEach(o => {
        content += '<div style="font-size:10px;color:var(--text-muted);padding:2px 0;">' + this.esc(o) + '</div>';
      });
      sections.push({ title: '教学目标', count: data.objectives.length, content, open: true });
    }

    // 核心词汇
    if (data.vocab_count > 0) {
      let content = '<div style="display:flex;flex-wrap:wrap;gap:4px;">';
      (data.vocab_sample || []).forEach(v => {
        content += '<span class="vocab-chip"><b>' + this.esc(v.word) + '</b> ' + this.esc(v.translation) + '</span>';
      });
      content += '</div>';
      sections.push({ title: '核心词汇', count: data.vocab_count, content, open: true });
    }

    // 延展词汇
    if (data.ext_vocab_count > 0) {
      let content = '<div style="display:flex;flex-wrap:wrap;gap:4px;">';
      (data.ext_sample || []).forEach(v => {
        content += '<span class="vocab-chip"><b>' + this.esc(v.word) + '</b> ' + this.esc(v.translation) + '</span>';
      });
      content += '</div>';
      sections.push({ title: '延展词汇', count: data.ext_vocab_count, content, open: false });
    }

    // 口语表达
    if (data.layers) {
      const layerNames = { layer1: 'Layer 1 基础陈述', layer2: 'Layer 2 日常互动', layer3: 'Layer 3 高级逻辑' };
      for (const [lk, items] of Object.entries(data.layers)) {
        if (!items || !items.length) continue;
        let content = '';
        items.forEach(it => {
          content += '<div style="margin-bottom:4px;"><div style="font-size:10px;color:var(--text-secondary);font-weight:500;">' + this.esc(it.pattern) + '</div>';
          if (it.example) content += '<div style="font-size:9px;color:var(--text-weak);font-style:italic;">' + this.esc(it.example) + '</div></div>';
        });
        sections.push({ title: layerNames[lk] || lk, count: items.length, content, open: false });
      }
    }

    // Content lengths (Reading, Listening, Roleplay, Speech, Self-Test)
    const lengths = [
      ['阅读材料', data.reading_len], ['听力材料', data.listening_len],
      ['角色扮演', data.roleplay_len], ['演讲框架', data.speech_len], ['每日自测', data.test_len]
    ];
    const hasLengths = lengths.some(([, l]) => l > 0);
    if (hasLengths) {
      let content = '<div style="display:flex;flex-direction:column;gap:3px;">';
      lengths.forEach(([name, len]) => {
        if (len > 0) {
          const pct = Math.min(100, Math.round(len / 2000 * 100));
          content += '<div style="display:flex;align-items:center;gap:6px;"><span style="font-size:9px;color:var(--text-muted);width:60px;">' + name + '</span>';
          content += '<div style="flex:1;height:4px;background:var(--border-primary);border-radius:2px;"><div style="height:100%;width:' + pct + '%;background:var(--gradient-iridescent);border-radius:2px;"></div></div>';
          content += '<span style="font-size:9px;color:var(--text-weak);">' + len + '</span></div>';
        }
      });
      content += '</div>';
      sections.push({ title: '内容长度', count: '', content, open: false });
    }

    // Images for this day
    const images = data.images || [];
    if (images.length > 0) {
      let content = '<div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(80px,1fr));gap:6px;">';
      images.forEach(img => {
        content += '<div style="background:var(--bg-elevated);border-radius:6px;border:1px solid var(--border-primary);overflow:hidden;transition:all 150ms;cursor:pointer;" onmouseover="this.style.borderColor=\'var(--accent-primary)\';this.style.transform=\'scale(1.05)\'" onmouseout="this.style.borderColor=\'var(--border-primary)\';this.style.transform=\'scale(1)\'">';
        content += '<div style="width:100%;height:60px;display:flex;align-items:center;justify-content:center;background:var(--bg-input);">';
        content += '<img src="' + img.url + '" alt="' + this.esc(img.name) + '" loading="lazy" style="max-width:100%;max-height:100%;object-fit:contain;" onerror="this.style.display=\'none\';this.parentNode.innerHTML=\'<span style=font-size:9px;color:var(--text-weak)>\\u2639</span>\'">';
        content += '</div>';
        content += '<div style="padding:4px 6px;font-size:8px;color:var(--text-muted);text-align:center;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">' + this.esc(img.name) + '</div>';
        content += '</div>';
      });
      content += '</div>';
      sections.push({ title: '单词配图', count: images.length, content, open: false });
    }

    // Render collapsible sections
    if (sections.length > 0 && container.appendChild) {
      container.innerHTML = '';
      sections.forEach(s => {
        const el = createCollapsible(s.title, s.content, s.count ? String(s.count) : '', s.open);
        container.appendChild(el);
      });
    } else if (sections.length === 0) {
      container.innerHTML = '<div style="color:var(--text-weak);font-size:11px;">暂无内容</div>';
    }
  }

  esc(s) { return (s || "").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;"); }
  _escAttr(s) { return (s || "").replace(/&/g,"&amp;").replace(/"/g,"&quot;").replace(/</g,"&lt;").replace(/>/g,"&gt;"); }

  /* ── Stats ── */
  updateStats(cacheData) {
    let cachedDays = 0, totalModules = 0;
    Object.values(cacheData).forEach(info => {
      if (info.cached) cachedDays++;
      totalModules += info.modules || 0;
    });
    document.getElementById('st-cached').textContent = cachedDays;
    document.getElementById('st-modules').textContent = totalModules;
  }

  updateValidationDots(cacheData) {
    const modMap = {
      obj: 'objectives', time: 'timelines', vocab: 'vocabularies', ext: 'extended_vocabularies',
      expr: 'expressions', read: 'reading_material', list: 'listening_material',
      role: 'roleplay_scenario', spk: 'speech_framework', test: 'daily_test'
    };
    Object.entries(modMap).forEach(([key]) => {
      const dot = document.getElementById('val-' + key);
      if (!dot) return;
      let count = 0;
      Object.values(cacheData).forEach(info => { if (info.cached) count++; });
      dot.className = 'val-dot ' + (count > 0 ? 'ok' : 'missing');
    });
  }

  /* ══════════ Generation ══════════ */
  async startGen() {
    this.isRunning = true;
    document.getElementById('engine-btn')?.classList.add('running');
    this.workflow?.reset();
    document.getElementById('log-output').innerHTML = '';
    document.getElementById('progress-fill').style.width = '0%';
    try {
      const r = await window.backend.startGeneration(this.params);
      if (r.error) { Notification.show(r.error, 'error'); this.stopEng(); }
    } catch (e) { Notification.show('启动失败: ' + e.message, 'error'); this.stopEng(); }
  }

  async cancelGen() {
    await window.backend.cancelGeneration();
    this.stopEng();
    Notification.show('已取消', 'warning');
  }

  stopEng() {
    this.isRunning = false;
    const b = document.getElementById('engine-btn');
    b?.classList.remove('running');
    b?.classList.add('done');
    setTimeout(() => b?.classList.remove('done'), 3000);
  }

  /* ══════════ WebSocket ══════════ */
  onWS(m) {
    if (m.type === 'progress') this.onProgress(m);
    else if (m.type === 'log') this.onLog(m);
    else if (m.type === 'error') this.onError(m);
    else if (m.type === 'done') this.onDone(m);
  }

  onProgress(m) {
    if (m.node) {
      this.workflow?.setActive(m.node);
      if (this.particles) {
        const el = document.getElementById('wf-' + m.node);
        if (el) {
          const r = el.getBoundingClientRect(), cr = document.getElementById('particle-canvas').getBoundingClientRect();
          this.particles.emit(r.left - cr.left + r.width / 2, r.top - cr.top + r.height / 2, 20);
        }
      }
    }
    if (m.pct !== undefined) document.getElementById('progress-fill').style.width = m.pct + '%';
    if (m.day) document.getElementById('status-text').textContent = 'Day ' + m.day + '/' + (m.total || 21);
  }

  onLog(m) {
    const e = document.getElementById('log-output');
    if (!e) return;
    const d = document.createElement("div");
    d.className = 'log-' + (m.level || 'info');
    d.textContent = m.msg || "";
    e.appendChild(d);
    e.scrollTop = e.scrollHeight;
    const p = document.getElementById('panel-log');
    if (p) {
      const pd = document.createElement("div");
      pd.style.cssText = 'padding:3px 0;border-bottom:1px solid var(--border-primary);font-size:10px;';
      pd.textContent = new Date().toLocaleTimeString() + ' ' + (m.msg || '');
      p.appendChild(pd);
      p.scrollTop = p.scrollHeight;
    }
  }

  onError(m) { Notification.show(m.msg || '错误', m.recoverable ? 'warning' : 'error'); }

  onDone(m) {
    this.stopEng();
    this.workflow?.setDone();
    if (this.particles) {
      const b = document.getElementById('engine-btn');
      if (b) {
        const r = b.getBoundingClientRect(), cr = document.getElementById('particle-canvas').getBoundingClientRect();
        this.particles.emit(r.left - cr.left + r.width / 2, r.top - cr.top + r.height / 2, 50, [0, 245, 212]);
      }
    }
    const s = m.stats || {};
    Notification.show('完成！' + (s.success || 0) + ' 天，耗时 ' + (s.elapsed_sec || 0).toFixed(1) + 's', 'success');
    this.loadHubData();
  }

  /* ══════════ Files (Assets) ══════════ */
  async loadFiles() {
    try {
      const d = await window.backend.api('GET', '/api/files/list');
      const files = d.files || [];
      const docxList = document.getElementById('docx-list');
      const docxCount = document.getElementById('docx-count');
      const docxFiles = files.filter(f => f.type === 'docx');
      if (docxCount) docxCount.textContent = docxFiles.length;
      if (docxList) {
        docxList.innerHTML = "";
        docxFiles.forEach(f => {
          const card = document.createElement("div");
          card.className = 'file-item';
          card.innerHTML = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="var(--accent-primary)" stroke-width="1.5"><path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/><polyline points="14 2 14 8 20 8"/></svg><span style="flex:1;font-size:11px;color:var(--text-secondary);">' + f.name + '</span>';
          docxList.appendChild(card);
        });
      }
      const coverList = document.getElementById('cover-list');
      const coverCount = document.getElementById('cover-count');
      const coverFiles = files.filter(f => f.type === 'cover');
      if (coverCount) coverCount.textContent = coverFiles.length;
      if (coverList) {
        coverList.innerHTML = "";
        coverFiles.forEach(f => {
          const card = document.createElement("div");
          card.className = 'cover-preview';
          const icon = f.name.toLowerCase().includes('cover') ? 'C' : 'T';
          card.innerHTML = '<span style="font-size:24px;color:var(--accent-primary);">' + icon + '</span><span style="font-size:9px;color:var(--text-muted);">' + f.name + '</span>';
          coverList.appendChild(card);
        });
      }
    } catch (e) { console.warn("文件加载失败:", e); }
  }

  async uploadFile(e) {
    const file = e.target.files[0];
    if (!file) return;
    const formData = new FormData();
    formData.append('file', file);
    try {
      await fetch('/api/files/upload', { method: 'POST', body: formData });
      Notification.show('已上传: ' + file.name, 'success');
      this.loadFiles();
    } catch (err) { Notification.show('上传失败', 'error'); }
    e.target.value = "";
  }

  setupDropzone() {
    const dz = document.getElementById('cover-dropzone');
    if (!dz) return;
    dz.addEventListener('dragover', e => { e.preventDefault(); dz.classList.add('dragover'); });
    dz.addEventListener('dragleave', () => dz.classList.remove('dragover'));
    dz.addEventListener('drop', e => {
      e.preventDefault(); dz.classList.remove('dragover');
      if (e.dataTransfer.files.length) {
        const formData = new FormData();
        formData.append('file', e.dataTransfer.files[0]);
        fetch('/api/files/upload', { method: 'POST', body: formData })
          .then(() => { Notification.show('已上传', 'success'); this.loadFiles(); });
      }
    });
  }

  /* ══════════ Vision ══════════ */
  async loadVision() {
    try {
      const data = await window.backend.api('GET', '/api/images/status');
      const days = data.days || {};
      document.getElementById('img-total').textContent = data.total || 0;
      const dayCount = Object.keys(days).length;
      document.getElementById('img-days').textContent = dayCount;
      document.getElementById('img-missing').textContent = 21 - dayCount;
      const filter = document.getElementById('img-day-filter');
      if (filter) {
        filter.innerHTML = '<span class="day-filter-item active" data-day="all">全部</span>';
        for (let d = 1; d <= 21; d++) {
          filter.innerHTML += '<span class="day-filter-item" data-day="' + d + '">D' + d + ' (' + (days['day' + d] || 0) + ')</span>';
        }
        filter.querySelectorAll('.day-filter-item').forEach(el => {
          el.addEventListener('click', () => {
            filter.querySelectorAll('.day-filter-item').forEach(x => x.classList.remove('active'));
            el.classList.add('active');
            this.imgFilterDay = el.dataset.day;
            this.renderImgGrid(days);
          });
        });
      }
      this.renderImgGrid(days);
    } catch (e) { console.warn("视界加载失败:", e); }
  }

  renderImgGrid(days) {
    const grid = document.getElementById('img-grid');
    const empty = document.getElementById('img-empty');
    if (!grid) return;
    grid.innerHTML = "";
    const entries = Object.entries(days);
    if (!entries.length) { if (empty) empty.style.display = ""; return; }
    if (empty) empty.style.display = "none";
    entries.forEach(([dayName, count]) => {
      if (this.imgFilterDay !== 'all' && dayName !== 'day' + this.imgFilterDay) return;
      for (let i = 0; i < Math.min(count, 6); i++) {
        const card = document.createElement("div");
        card.className = 'img-thumb';
        card.innerHTML = '<div style="width:100%;height:80px;background:var(--bg-elevated);border-radius:6px;display:flex;align-items:center;justify-content:center;border:1px solid var(--border-primary);"><span style="font-size:11px;color:var(--text-muted);">' + dayName + '/' + (i+1) + '</span></div>';
        grid.appendChild(card);
      }
      if (count > 6) {
        const more = document.createElement("div");
        more.className = 'img-thumb';
        more.innerHTML = '<div style="width:100%;height:80px;background:var(--bg-elevated);border-radius:6px;display:flex;align-items:center;justify-content:center;border:1px solid var(--border-primary);"><span style="font-size:11px;color:var(--accent-primary);">+' + (count-6) + '</span></div>';
        grid.appendChild(more);
      }
    });
  }

  async genAllImages() {
    try {
      await window.backend.api('POST', '/api/images/generate', { start_day: this.params.start_day, end_day: this.params.end_day });
      Notification.show('图片生成已启动', 'info');
    } catch (e) { Notification.show('启动失败', 'error'); }
  }

  /* ══════════ Audio Module ══════════ */
  async loadAudio() {
    try {
      const data = await window.backend.api('GET', '/api/audio/status');
      this.renderAudioStatus(data);
    } catch (e) {
      // Fallback: check audio files directly
      try {
        const output = await window.backend.api('GET', '/api/output/status');
        this.renderAudioFromOutput(output);
      } catch (e2) { console.warn("音频状态加载失败:", e2); }
    }
  }

  renderAudioStatus(data) {
    const total = data.total_expected || 84;
    const generated = data.generated || 0;
    document.getElementById('aud-generated').textContent = generated + '/' + total;
    document.getElementById('aud-uploaded').textContent = (data.uploaded || 0) + '/' + total;
    document.getElementById('aud-oss-status').textContent = data.oss_connected ? '已连接' : '未连接';
    this.renderAudioList(data.days || {});
  }

  renderAudioFromOutput(output) {
    // Parse audio info from output status
    const audioDir = output.audio || {};
    document.getElementById('aud-generated').textContent = '检测中...';
    document.getElementById('aud-oss-status').textContent = '未知';
  }

  renderAudioList(days) {
    const list = document.getElementById('audio-file-list');
    const empty = document.getElementById('audio-empty');
    if (!list) return;
    list.innerHTML = '';
    const dayEntries = Object.entries(days);
    if (!dayEntries.length) { if (empty) empty.style.display = ''; return; }
    if (empty) empty.style.display = 'none';
    const modLabels = { reading: '阅读材料', listening: '听力材料', roleplay: '角色扮演', speech: '演讲框架' };
    const modIcons = { reading: '📖', listening: '🎧', roleplay: '🎭', speech: '🎤' };
    dayEntries.forEach(([dayNum, info]) => {
      const card = document.createElement('div');
      card.className = 'audio-day-card';
      let modulesHtml = '';
      ['reading', 'listening', 'roleplay', 'speech'].forEach(mod => {
        const modInfo = info[mod] || {};
        const exists = modInfo.exists;
        const duration = modInfo.duration ? modInfo.duration + 's' : '--';
        modulesHtml += `<div class="audio-module-card">
          <div class="mod-icon">${modIcons[mod]}</div>
          <div class="mod-label">${modLabels[mod]}</div>
          <div class="mod-status ${exists ? 'exists' : 'missing'}">${exists ? '✓ ' + duration : '○ --'}</div>
        </div>`;
      });
      card.innerHTML = `<div class="audio-day-title">Day ${dayNum}: ${info.title || ''}</div><div class="audio-modules">${modulesHtml}</div>`;
      list.appendChild(card);
    });
  }

  async generateAudio() {
    try {
      await window.backend.api('POST', '/api/audio/generate', { start_day: this.params.start_day, end_day: this.params.end_day });
      Notification.show('音频生成已启动', 'info');
    } catch (e) { Notification.show('启动失败', 'error'); }
  }

  async uploadAudio() {
    try {
      await window.backend.api('POST', '/api/audio/upload', { start_day: this.params.start_day, end_day: this.params.end_day });
      Notification.show('音频上传已启动', 'info');
    } catch (e) { Notification.show('启动失败', 'error'); }
  }

  async generateQRCode() {
    try {
      const result = await window.backend.api('POST', '/api/audio/qrcode');
      if (result.qrcode_path) {
        const img = document.getElementById('qr-preview-img');
        if (img) img.innerHTML = '<img src="/qrcode/textbook_audio.png?t=' + Date.now() + '" alt="QR Code">';
        Notification.show('二维码已生成', 'success');
      }
    } catch (e) { Notification.show('生成失败', 'error'); }
  }

  async verifyAudio() {
    try {
      const result = await window.backend.api('POST', '/api/audio/verify');
      Notification.show('验证完成', 'success');
      this.loadAudio();
    } catch (e) { Notification.show('验证失败', 'error'); }
  }

  /* ══════════ Config (Core) ══════════ */
  _configData = null;
  _configMasked = true;

  async loadConfig() {
    try {
      const d = await window.backend.api('GET', '/api/config');
      this._configData = d;
      this._configMasked = true;
      const slots = document.getElementById('key-slots');
      const editor = document.getElementById('config-editor');
      if (slots) {
        slots.innerHTML = "";
        const keys = [
          {n:'QH_API_KEY', l:'启航API (seedream-5)', icon:'Q'},
          {n:'MIMO_API_KEY', l:'MIMO解析器', icon:'M'},
          {n:'ALIYUN_OSS_ACCESS_KEY', l:'阿里云OSS AccessKey', icon:'A'},
          {n:'ALIYUN_OSS_SECRET_KEY', l:'阿里云OSS SecretKey', icon:'S'}
        ];
        keys.forEach(k => {
          const val = d.masked?.[k.n] || "未配置";
          const slot = document.createElement("div");
          slot.className = 'key-slot';
          slot.innerHTML = '<span class="key-icon">' + k.icon + '</span><div style="flex:1;"><div style="font-size:11px;color:var(--text-primary);">' + k.l + '</div><div style="font-size:9px;color:var(--text-weak);font-family:var(--font-mono);">' + val + '</div></div><button class="btn btn-secondary" style="font-size:9px;padding:3px 8px;" data-key="' + k.n + '">测试</button>';
          slot.querySelector('button').addEventListener('click', async () => {
            const btn = slot.querySelector('button');
            btn.textContent = '...';
            try {
              const r = await window.backend.api('POST', '/api/test-key', { key_name: k.n });
              btn.textContent = r.connected ? '已连接' : '失败';
              btn.style.color = r.connected ? 'var(--accent-success)' : 'var(--accent-secondary)';
            } catch (e) { btn.textContent = '错误'; btn.style.color = 'var(--accent-secondary)'; }
            setTimeout(() => { btn.textContent = '测试'; btn.style.color = ''; }, 3000);
          });
          slots.appendChild(slot);
        });
      }
      this.renderConfigEditor(d, this._configMasked);
      this.renderSmartConfig(d);
      // Bind toggle button
      const toggleBtn = document.getElementById('btn-toggle-mask');
      if (toggleBtn && !toggleBtn._bound) {
        toggleBtn._bound = true;
        toggleBtn.addEventListener('click', () => {
          this._configMasked = !this._configMasked;
          const label = toggleBtn.querySelector('span');
          const svg = toggleBtn.querySelector('svg');
          if (this._configMasked) {
            label.textContent = '查看明文';
            svg.innerHTML = '<path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/>';
          } else {
            label.textContent = '隐藏密文';
            svg.innerHTML = '<path d="M17.94 17.94A10.07 10.07 0 0112 20c-7 0-11-8-11-8a18.45 18.45 0 015.06-5.94M9.9 4.24A9.12 9.12 0 0112 4c7 0 11 8 11 8a18.5 18.5 0 01-2.16 3.19m-6.72-1.07a3 3 0 11-4.24-4.24"/><line x1="1" y1="1" x2="23" y2="23"/>';
          }
          this.renderConfigEditor(this._configData, this._configMasked);
        });
      }
    } catch (e) { console.warn("配置加载失败:", e); }
  }

  renderConfigEditor(d, masked) {
    const editor = document.getElementById('config-editor');
    if (!editor) return;
    editor.innerHTML = "";
    const sensitiveKeys = new Set([
      'QH_API_KEY','MIMO_API_KEY','DASHSCOPE_API_KEY',
      'ALIYUN_OSS_ACCESS_KEY','ALIYUN_OSS_SECRET_KEY'
    ]);
    (d.keys || []).forEach(k => {
      const val = masked ? (d.masked?.[k] || '') : (d.raw?.[k] || d.masked?.[k] || '');
      const isSensitive = sensitiveKeys.has(k);
      const row = document.createElement("div");
      row.style.cssText = 'display:flex;align-items:center;gap:8px;';
      const inputType = (isSensitive && masked) ? 'password' : 'text';
      row.innerHTML = '<label style="font-size:10px;color:var(--text-muted);width:170px;font-family:var(--font-mono);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;" title="' + k + '">' + k + '</label>'
        + '<input class="input" style="flex:1;" type="' + inputType + '" value="' + this._escAttr(val) + '" data-key="' + k + '" autocomplete="off" spellcheck="false">'
        + (isSensitive ? '<span style="font-size:9px;color:var(--text-weak);width:40px;text-align:center;">密钥</span>' : '');
      editor.appendChild(row);
    });
  }

  renderSmartConfig(d) {
    const area = document.getElementById('smart-config-area');
    if (!area) return;
    const allKeys = d.keys || [];
    const configured = allKeys.filter(k => d.masked?.[k] && !d.masked[k].includes('****'));
    const missing = allKeys.filter(k => !d.masked?.[k] || d.masked[k] === '');
    const total = allKeys.length;

    // Config completeness gauge
    const pct = total > 0 ? Math.round(configured.length / total * 100) : 0;
    const statusColor = pct >= 80 ? 'var(--accent-success)' : pct >= 40 ? 'var(--accent-warning)' : 'var(--accent-secondary)';

    let html = '';
    // Completeness bar
    html += '<div style="display:flex;align-items:center;gap:10px;">';
    html += '<span style="font-size:11px;color:var(--text-secondary);width:80px;">配置完整度</span>';
    html += '<div style="flex:1;height:6px;background:var(--bg-elevated);border-radius:3px;overflow:hidden;">';
    html += '<div style="height:100%;width:' + pct + '%;background:' + statusColor + ';border-radius:3px;transition:width .4s;"></div>';
    html += '</div>';
    html += '<span style="font-size:11px;color:' + statusColor + ';width:44px;text-align:right;font-weight:600;">' + pct + '%</span>';
    html += '</div>';

    // Quick status chips
    const chips = [
      { label: '启航图片', ok: !!d.masked?.QH_API_KEY && !d.masked.QH_API_KEY.includes('****') },
      { label: 'MIMO解析', ok: !!d.masked?.MIMO_API_KEY && !d.masked.MIMO_API_KEY.includes('****') },
      { label: 'OSS上传', ok: !!d.masked?.ALIYUN_OSS_ACCESS_KEY && !d.masked.ALIYUN_OSS_ACCESS_KEY.includes('****') },
      { label: 'OSS密钥', ok: !!d.masked?.ALIYUN_OSS_SECRET_KEY && !d.masked.ALIYUN_OSS_SECRET_KEY.includes('****') },
    ];
    html += '<div style="display:flex;gap:6px;flex-wrap:wrap;">';
    chips.forEach(c => {
      const bg = c.ok ? 'rgba(0,245,212,0.12)' : 'rgba(255,101,132,0.12)';
      const fg = c.ok ? 'var(--accent-success)' : 'var(--accent-secondary)';
      const icon = c.ok ? '✓' : '○';
      html += '<span style="display:inline-flex;align-items:center;gap:4px;font-size:10px;padding:3px 10px;border-radius:12px;background:' + bg + ';color:' + fg + ';font-weight:500;">' + icon + ' ' + c.label + '</span>';
    });
    html += '</div>';

    // Missing keys hint
    if (missing.length > 0) {
      html += '<div style="font-size:10px;color:var(--text-muted);padding:6px 10px;background:var(--bg-elevated);border-radius:6px;border-left:3px solid var(--accent-secondary);">';
      html += '⚠ 缺少配置项: <span style="color:var(--text-secondary);font-family:var(--font-mono);">' + missing.join(', ') + '</span>';
      html += '</div>';
    }

    area.innerHTML = html;
  }

  async saveConfig() {
    const editor = document.getElementById('config-editor');
    if (!editor) return;
    const data = {};
    editor.querySelectorAll('input[data-key]').forEach(inp => {
      if (inp.value && inp.value !== '****' && !inp.value.includes('****')) {
        data[inp.dataset.key] = inp.value;
      }
    });
    if (Object.keys(data).length) {
      try {
        await window.backend.api('PUT', '/api/config', data);
        Notification.show('配置已保存', 'success');
        this._configMasked = true;
        this.loadConfig();
      } catch (e) { Notification.show('保存失败', 'error'); }
    }
  }
}

document.addEventListener('DOMContentLoaded', () => { window.app = new App(); window.app.init(); });
