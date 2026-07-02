/* 2.5D Workflow Canvas */
class WorkflowCanvas {
  constructor(container) {
    this.container = container;
    this.nodes = [
      { id: 'docx', label: 'DOCX', icon: '<path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/><polyline points="14 2 14 8 20 8"/>' },
      { id: 'parse', label: 'Parse', icon: '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>' },
      { id: 'images', label: 'Images', icon: '<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><path d="M21 15l-5-5L5 21"/>' },
      { id: 'layout', label: 'Layout', icon: '<rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/>' },
      { id: 'render', label: 'PDF', icon: '<path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/>' },
      { id: 'merge', label: 'Merge', icon: '<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>' },
    ];
    this.states = {};
    this.render();
  }

  render() {
    this.container.innerHTML = '';
    this.container.style.cssText = 'display:flex;align-items:center;justify-content:center;gap:4px;padding:16px;';
    this.nodes.forEach((node, i) => {
      const el = document.createElement('div');
      el.className = 'wf-node';
      el.id = 'wf-' + node.id;
      el.innerHTML = `<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">${node.icon}</svg><span class="label">${node.label}</span>`;
      this.container.appendChild(el);
      if (i < this.nodes.length - 1) {
        const conn = document.createElement('div');
        conn.className = 'wf-connector';
        conn.id = 'wf-conn-' + i;
        this.container.appendChild(conn);
      }
    });
  }

  setActive(nodeId) {
    this.nodes.forEach((n, i) => {
      const el = document.getElementById('wf-' + n.id);
      el.className = 'wf-node';
      if (n.id === nodeId) el.classList.add('active');
      // Mark previous as done
      const ni = this.nodes.findIndex(x => x.id === nodeId);
      if (i < ni) el.classList.add('done');
    });
    // Connectors
    const ni = this.nodes.findIndex(x => x.id === nodeId);
    for (let i = 0; i < ni; i++) {
      const conn = document.getElementById('wf-conn-' + i);
      if (conn) conn.className = 'wf-connector done';
    }
    if (ni >= 0) {
      const conn = document.getElementById('wf-conn-' + (ni - 1));
      if (conn) conn.className = 'wf-connector active';
    }
  }

  setDone() {
    this.nodes.forEach((n) => {
      document.getElementById('wf-' + n.id).className = 'wf-node done';
    });
    for (let i = 0; i < this.nodes.length - 1; i++) {
      const conn = document.getElementById('wf-conn-' + i);
      if (conn) conn.className = 'wf-connector done';
    }
  }

  setFailed(nodeId) {
    document.getElementById('wf-' + nodeId).className = 'wf-node failed';
  }

  reset() {
    this.nodes.forEach((n) => {
      document.getElementById('wf-' + n.id).className = 'wf-node';
    });
    for (let i = 0; i < this.nodes.length - 1; i++) {
      const conn = document.getElementById('wf-conn-' + i);
      if (conn) conn.className = 'wf-connector';
    }
  }
}
