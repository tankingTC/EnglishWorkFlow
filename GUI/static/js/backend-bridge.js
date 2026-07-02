/* ══════════════════════════════════════════════════════════════
   PEMA Backend Bridge v2.1 — API Communication Layer
   Optimized: request dedup, AbortController timeout, WS reconnect
   ══════════════════════════════════════════════════════════════ */
class BackendBridge {
  constructor(baseUrl) {
    this.baseUrl = baseUrl || window.location.origin;
    this.ws = null;
    this._reconnectTimer = null;
    this._pending = Object.create(null);  // in-flight request dedup
  }

  async request(method, path, body) {
    // Dedup identical GET requests within 200ms window
    const key = method + ':' + path;
    if (method === 'GET' && this._pending[key]) {
      return this._pending[key];
    }
    const ctrl = new AbortController();
    const timer = setTimeout(function () { ctrl.abort(); }, 30000);
    const opts = {
      method: method,
      headers: { 'Content-Type': 'application/json' },
      signal: ctrl.signal,
    };
    if (body) opts.body = JSON.stringify(body);
    var promise = fetch(this.baseUrl + path, opts)
      .then(function (r) { return r.json(); })
      .finally(function () {
        clearTimeout(timer);
        delete this._pending[key];
      }.bind(this));
    if (method === 'GET') this._pending[key] = promise;
    return promise;
  }

  async api(method, path, body) {
    return this.request(method, path, body);
  }

  /* ── Core APIs ── */
  async getStatus() { return this.request('GET', '/api/status'); }
  async startGeneration(params) { return this.request('POST', '/api/generate', params); }
  async cancelGeneration() { return this.request('POST', '/api/cancel'); }
  async validate() { return this.request('GET', '/api/validate'); }
  async getConfig() { return this.request('GET', '/api/config'); }
  async putConfig(data) { return this.request('PUT', '/api/config', data); }
  async testKey(keyName) { return this.request('POST', '/api/test-key', { key_name: keyName }); }

  /* ── File APIs ── */
  async getFiles() { return this.request('GET', '/api/files/list'); }
  async uploadFile(file) {
    var fd = new FormData();
    fd.append('file', file);
    var res = await fetch(this.baseUrl + '/api/files/upload', { method: 'POST', body: fd });
    return res.json();
  }

  /* ── Image APIs ── */
  async getImagesStatus() { return this.request('GET', '/api/images/status'); }
  async generateImages(params) { return this.request('POST', '/api/images/generate', params); }

  /* ── Audio APIs ── */
  async getAudioStatus() { return this.request('GET', '/api/audio/status'); }
  async generateAudio(params) { return this.request('POST', '/api/audio/generate', params); }
  async uploadAudio(params) { return this.request('POST', '/api/audio/upload', params); }
  async generateQRCode() { return this.request('POST', '/api/audio/qrcode'); }
  async verifyAudio() { return this.request('POST', '/api/audio/verify'); }

  /* ── Preview APIs ── */
  async getPreviewDay(day) { return this.request('GET', '/api/preview/day/' + day); }
  async getCacheStatus() { return this.request('GET', '/api/preview/cache-status'); }
  async getOutputStatus() { return this.request('GET', '/api/output/status'); }

  /* ── WebSocket with auto-reconnect ── */
  connectWS(onMessage) {
    var self = this;
    var wsUrl = this.baseUrl.replace('http', 'ws') + '/ws/progress';
    this.ws = new WebSocket(wsUrl);
    this.ws.onmessage = function (e) {
      try { onMessage(JSON.parse(e.data)); } catch (err) { console.error('WS解析错误', err); }
    };
    this.ws.onclose = function () {
      self._reconnectTimer = setTimeout(function () { self.connectWS(onMessage); }, 3000);
    };
    this.ws.onerror = function () {};
  }

  disconnectWS() {
    if (this._reconnectTimer) clearTimeout(this._reconnectTimer);
    if (this.ws) { this.ws.close(); this.ws = null; }
  }
}

window.backend = new BackendBridge();
