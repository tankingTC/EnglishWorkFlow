import sys
import os
import webbrowser

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import webview
except ImportError:
    webview = None

from .server import Server, find_free_port


def start_server_in_thread(server):
    import threading
    t = threading.Thread(target=server.run, daemon=True)
    t.start()
    return t


def main():
    server = Server()
    port = server.port
    url = f"http://localhost:{port}"

    start_server_in_thread(server)

    import time
    time.sleep(1)

    if webview:
        window = webview.create_window(
            "PEMA",
            url,
            width=1440,
            height=900,
            min_size=(1200, 750),
            frameless=True,
            easy_drag=True,
            background_color="#0B0C10",
        )
        webview.start(gui="edgechromium" if sys.platform == "win32" else None)
    else:
        print(f"Opening {url} in browser...")
        webbrowser.open(url)
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("Shutting down.")


if __name__ == "__main__":
    main()
