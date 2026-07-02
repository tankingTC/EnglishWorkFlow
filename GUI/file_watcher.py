"""File change watcher for covers/ and .cache/"""
import time
import threading
from pathlib import Path


class FileWatcher:
    def __init__(self):
        self._watching = False
        self._thread = None
        self._callbacks = []
        self._snapshots = {}
        self._poll_interval = 2
    def watch(self, paths, callback):
        self._callbacks.append(callback)
        for p in paths:
            path = Path(p)
            self._snapshots[str(path)] = self._snapshot(path)
        if not self._watching:
            self._watching = True
            self._thread = threading.Thread(target=self._loop, daemon=True)
            self._thread.start()
    def stop(self):
        self._watching = False
    def _snapshot(self, path):
        snap = {}
        if path.is_file():
            try: snap[str(path)] = path.stat().st_mtime
            except OSError: pass
        elif path.is_dir():
            for f in path.rglob("*"):
                if f.is_file():
                    try: snap[str(f)] = f.stat().st_mtime
                    except OSError: pass
        return snap
    def _loop(self):
        while self._watching:
            time.sleep(self._poll_interval)
            for path_str, old_snap in list(self._snapshots.items()):
                new_snap = self._snapshot(Path(path_str))
                added = set(new_snap.keys()) - set(old_snap.keys())
                removed = set(old_snap.keys()) - set(new_snap.keys())
                modified = {k for k in set(new_snap.keys()) & set(old_snap.keys()) if new_snap[k] != old_snap[k]}
                if added or removed or modified:
                    self._snapshots[path_str] = new_snap
                    for cb in self._callbacks:
                        try:
                            cb({"added": [Path(p).name for p in added], "removed": [Path(p).name for p in removed], "modified": [Path(p).name for p in modified]})
                        except Exception: pass
