/* ══════════════════════════════════════════════════════════════
   PEMA Window Bridge v2.4 — PyWebView JS API integration
   Handles: minimize, maximize, restore, close
   with smooth maximize/restore animation transition.

   DRAG: Handled by PyWebView easy_drag=True (native OS drag).
   CSS -webkit-app-region: no-drag on interactive elements prevents
   accidental window drag when clicking buttons/inputs.
   ══════════════════════════════════════════════════════════════ */
(function () {
  'use strict';

  /* ── Wait for pywebview API to be ready ── */
  function waitForAPI(cb) {
    if (window.pywebview && window.pywebview.api) {
      cb();
    } else {
      window.addEventListener('pywebviewready', cb);
    }
  }

  waitForAPI(function () {
    const api = window.pywebview.api;
    let isMaximized = false;

    const titleBar = document.querySelector('.title-bar');
    if (titleBar) {
      titleBar.style.cursor = 'default';
    }

    /* ══════════════════════════════════════════
       1. Maximize / Restore with animation
       ══════════════════════════════════════════ */
    const appFrame = document.querySelector('.app-frame');

    function animateMaximize(toMaximized) {
      if (appFrame) {
        appFrame.classList.add('window-transitioning');
        setTimeout(function () {
          appFrame.classList.remove('window-transitioning');
        }, 300);
      }
      const btn = document.getElementById('btn-maximize');
      if (btn) btn.classList.toggle('maximized', toMaximized);
      isMaximized = toMaximized;
    }

    /* ── Window Control Buttons ── */
    function bindBtn(id, fn) {
      var el = document.getElementById(id);
      if (el) el.addEventListener('click', fn);
    }

    bindBtn('btn-minimize', function () {
      api.minimize();
    });

    bindBtn('btn-maximize', function () {
      if (isMaximized) {
        api.restore();
        animateMaximize(false);
      } else {
        api.maximize();
        animateMaximize(true);
      }
    });

    bindBtn('btn-close', function () {
      if (appFrame) {
        appFrame.style.transition = 'opacity 200ms ease-out';
        appFrame.style.opacity = '0';
      }
      setTimeout(function () { api.close(); }, 200);
    });

    // Double-click title bar → maximize/restore
    if (titleBar) {
      titleBar.addEventListener('dblclick', function (e) {
        if (e.target.closest('button') || e.target.closest('.controls')) return;
        document.getElementById('btn-maximize').click();
      });
    }

    // Sync isMaximized state from Python on focus (handles OS-level changes)
    window.addEventListener('focus', function () {
      try {
        var pythonMax = api.is_maximized();
        if (pythonMax !== isMaximized) {
          animateMaximize(pythonMax);
        }
      } catch (e) { /* ignore */ }
    });

    /* ══════════════════════════════════════════
       3. Expose WindowBridge for App class
       ══════════════════════════════════════════ */
    window.WindowBridge = {
      minimize: function () { api.minimize(); },
      maximize: function () {
        api.maximize();
        animateMaximize(true);
      },
      restore: function () {
        api.restore();
        animateMaximize(false);
      },
      close: function () {
        if (appFrame) {
          appFrame.style.transition = 'opacity 200ms ease-out';
          appFrame.style.opacity = '0';
        }
        setTimeout(function () { api.close(); }, 200);
      },
      toggleMaximize: function () {
        document.getElementById('btn-maximize').click();
      },
      isMaximized: function () { return isMaximized; }
    };

    console.log('[PEMA] WindowBridge v2.4 initialized');
  });
})();
