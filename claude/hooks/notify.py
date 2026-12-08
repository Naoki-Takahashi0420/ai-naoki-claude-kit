#!/usr/bin/env python3
"""Claude が止まったら Mac に通知する（待ち時間をなくす）。
使い方: notify.py wait（あなたの確認を待っている）／ notify.py done（ひと区切りついた）。Mac 以外では何もしない。"""
import os
import subprocess
import sys
from kitlib import read_input

TITLES = {"wait": ("Claude：確認待ち", "Funk", "あなたの確認を待っています"),
          "done": ("Claude：ひと区切り", "Glass", "次の指示を待っています")}


def main():
    data = read_input()
    if sys.platform != "darwin":
        return
    kind = sys.argv[1] if len(sys.argv) > 1 else "done"
    title, sound, fallback = TITLES.get(kind, TITLES["done"])
    msg = (data.get("message") or fallback)[:200]
    folder = os.path.basename(data.get("cwd") or "") or "Claude Code"
    script = ('on run argv\n'
              'display notification (item 1 of argv) with title (item 2 of argv) subtitle (item 3 of argv) sound name (item 4 of argv)\n'
              'end run')
    try:
        subprocess.run(["osascript", "-e", script, msg, title, folder, sound],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
    except Exception:
        pass


if __name__ == "__main__":
    main()
