"""PEMA GUI v2.0 — Entry Point
Optimized for: fast startup, low memory, smooth window controls.
"""
import sys
import os
import webbrowser

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import webview
except ImportError:
    webview = None

from .server import Server, find_free_port
from .api import WindowAPI


def start_server_in_thread(server):
    import threading
    t = threading.Thread(target=server.run, daemon=True, name="pema-http")
    t.start()
    return t


def _get_screen_center(win_w, win_h):
    """Calculate screen center position for the window."""
    try:
        # Preferred: pywebview.screen (v5+)
        import webview as _wv
        screens = _wv.screens
        if screens:
            s = screens[0]
            sx, sy = s["position"][0], s["position"][1]
            sw, sh = s["size"][0], s["size"][1]
            return sx + (sw - win_w) // 2, sy + (sh - win_h) // 2
    except Exception:
        pass
    try:
        # Fallback: tkinter
        import tkinter as _tk
        _r = _tk.Tk()
        _r.withdraw()
        sw, sh = _r.winfo_screenwidth(), _r.winfo_screenheight()
        _r.destroy()
        return (sw - win_w) // 2, (sh - win_h) // 2
    except Exception:
        pass
    # Last resort: approximate center on typical 1080p
    return 240, 90


def main():
    server = Server()
    port = server.port
    url = f"http://localhost:{port}"

    start_server_in_thread(server)

    # Wait for server to bind
    import time
    time.sleep(0.6)

    if webview:
        window_api = WindowAPI()
        win_w, win_h = 1440, 900
        cx, cy = _get_screen_center(win_w, win_h)
        window = webview.create_window(
            "PEMA口语教材系统",
            url,
            x=cx, y=cy,
            width=win_w,
            height=win_h,
            min_size=(1200, 750),
            frameless=True,
            easy_drag=True,       # Native OS drag — works on all backends
            background_color="#0B0C10",
            js_api=window_api,
        )
        # Bind window reference after creation
        window_api.set_window(window)
        webview.start(
            gui="edgechromium" if sys.platform == "win32" else None,
            debug=False,
        )
    else:
        print(f"浏览器模式: {url}")
        webbrowser.open(url)
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("关闭中...")


if __name__ == "__main__":
    main()
