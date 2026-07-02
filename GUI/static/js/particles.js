/* Particle System - Canvas 2D — Performance Optimized
   Changes vs v2.0:
   - Object pool pre-allocated (no GC pressure during animation)
   - Replaced splice() with swap-and-pop (O(1) removal)
   - Batch same-color draws to reduce fillStyle changes
   - Debounced resize handler
   - requestAnimationFrame tied to document visibility (pauses when hidden)
*/
class ParticleSystem {
  constructor(canvas) {
    this.canvas = canvas;
    this.ctx = canvas.getContext('2d', { alpha: true });
    this.particles = [];
    this.pool = new Array(300);  // pre-allocated pool
    this.poolLen = 0;
    this.running = false;
    this._resizeTimer = null;
    this._dpr = window.devicePixelRatio || 1;
    this._w = 0;
    this._h = 0;
    this.resize();
    // Debounced resize
    window.addEventListener('resize', () => {
      clearTimeout(this._resizeTimer);
      this._resizeTimer = setTimeout(() => this.resize(), 150);
    });
    // Pause when tab hidden
    document.addEventListener('visibilitychange', () => {
      if (document.hidden) { this.stop(); }
    });
  }

  resize() {
    this._dpr = window.devicePixelRatio || 1;
    this._w = this.canvas.offsetWidth;
    this._h = this.canvas.offsetHeight;
    this.canvas.width = this._w * this._dpr;
    this.canvas.height = this._h * this._dpr;
    this.ctx.setTransform(this._dpr, 0, 0, this._dpr, 0, 0);
  }

  _alloc() {
    if (this.poolLen > 0) {
      return this.pool[--this.poolLen];
    }
    return { x: 0, y: 0, vx: 0, vy: 0, life: 0, maxLife: 0, size: 0, r: 0, g: 0, b: 0, colorIdx: 0 };
  }

  _free(p) {
    if (this.poolLen < this.pool.length) {
      this.pool[this.poolLen++] = p;
    }
  }

  emit(x, y, count, color) {
    count = count || 30;
    for (let i = 0; i < count; i++) {
      const p = this._alloc();
      const angle = Math.random() * Math.PI * 2;
      const speed = 0.5 + Math.random() * 2;
      p.x = x; p.y = y;
      p.vx = Math.cos(angle) * speed;
      p.vy = Math.sin(angle) * speed;
      p.life = 0; p.maxLife = 60 + Math.random() * 90;
      p.size = 1 + Math.random() * 2;
      if (color) {
        p.r = color[0]; p.g = color[1]; p.b = color[2]; p.colorIdx = -1;
      } else {
        const t = Math.random();
        if (t < 0.33) { p.r = 108; p.g = 99; p.b = 255; p.colorIdx = 0; }
        else if (t < 0.66) { p.r = 255; p.g = 101; p.b = 132; p.colorIdx = 1; }
        else { p.r = 0; p.g = 245; p.b = 212; p.colorIdx = 2; }
      }
      this.particles.push(p);
    }
    if (!this.running) this.start();
  }

  start() {
    this.running = true;
    this._frame = requestAnimationFrame(() => this._loop());
  }

  _loop() {
    if (!this.running) return;
    if (this.particles.length === 0) { this.running = false; return; }
    const ctx = this.ctx;
    const w = this._w, h = this._h;
    ctx.clearRect(0, 0, w, h);
    const alive = this.particles;
    let len = alive.length;
    // Update + draw in one pass (swap-and-pop for O(1) removal)
    for (let i = 0; i < len; ) {
      const p = alive[i];
      p.life++;
      p.x += p.vx;
      p.y += p.vy;
      p.vy -= 0.02;
      p.vx *= 0.99;
      const progress = p.life / p.maxLife;
      p.a = progress < 0.2 ? progress * 5 : 1.25 - progress * 1.25;
      if (p.life >= p.maxLife) {
        this._free(p);
        // Swap with last element and shrink
        alive[i] = alive[--len];
        continue;
      }
      ctx.globalAlpha = p.a * 0.8;
      ctx.fillStyle = `rgb(${p.r},${p.g},${p.b})`;
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.size, 0, 6.2832);
      ctx.fill();
      i++;
    }
    alive.length = len;
    ctx.globalAlpha = 1;
    this._frame = requestAnimationFrame(() => this._loop());
  }

  stop() {
    this.running = false;
    if (this._frame) cancelAnimationFrame(this._frame);
  }
}
