"""PEMA GUI v2.0 — PyWebView JS API Bridge
Provides window control (minimize/maximize/restore/close/drag) to frontend JS.

Key design: start_drag() is a BLOCKING call in PyWebView's native layer.
When called synchronously through the JS API bridge, it can deadlock the
entire event loop because the bridge uses a single shared thread.
Solution: run start_drag() in a daemon thread so the JS bridge returns
immediately and the native drag loop runs independently.
"""

import threading


class WindowAPI:
    """JS API exposed to the webview as window.pywebview.api"""

    def __init__(self):
        self._window = None
        self._dragging = False

    def set_window(self, window):
        """Called after window creation to bind the pywebview window reference."""
        self._window = window

    # ── Window Controls ──

    def minimize(self):
        """Minimize the window."""
        if self._window:
            try:
                self._window.minimize()
            except Exception:
                pass

    def maximize(self):
        """Maximize the window."""
        if self._window:
            try:
                self._window.maximize()
            except Exception:
                pass

    def restore(self):
        """Restore from maximized state."""
        if self._window:
            try:
                self._window.restore()
            except Exception:
                pass

    def close(self):
        """Close the window."""
        if self._window:
            try:
                self._window.destroy()
            except Exception:
                pass

    def start_drag(self):
        """Start window drag in a background thread.

        CRITICAL: pywebview.window.start_drag() is a blocking call that
        takes over the mouse until button-release. If called synchronously
        through the JS→Python bridge, the bridge thread blocks and the JS
        side never gets a response, causing the UI to freeze.

        Fix: fire-and-forget in a daemon thread so the bridge returns
        immediately.
        """
        if self._window and not self._dragging:
            self._dragging = True

            def _drag():
                try:
                    self._window.start_drag()
                except Exception:
                    pass
                finally:
                    self._dragging = False

            t = threading.Thread(target=_drag, daemon=True)
            t.start()

    def is_maximized(self):
        """Check if window is currently maximized."""
        if self._window:
            try:
                return self._window.maximized
            except Exception:
                pass
        return False

    def get_size(self):
        """Return (width, height) of the window."""
        if self._window:
            try:
                s = self._window.get_size()
                return {"width": s[0], "height": s[1]}
            except Exception:
                pass
        return {"width": 1440, "height": 900}
