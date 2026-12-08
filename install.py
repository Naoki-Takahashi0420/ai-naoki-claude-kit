#!/usr/bin/env python3
"""AI直希のClaude設定キット — 入れる／外す。

  python3 install.py              入れる（もう入っていれば、新しい版に入れ替える）
  python3 install.py --check      何が変わるかを見せるだけ（何も書かない）
  python3 install.py --uninstall  外す（記憶の置き場 AIメモ は消さない）

  --claude-dir DIR  Claude Code の設定の場所（既定 ~/.claude）
  --memo-dir DIR    記憶の置き場（既定 ~/Documents/AIメモ）

書き換える前の CLAUDE.md・settings.json・同じ名前のスキルは、
<claude-dir>/ai-naoki-kit-backup/<日時>/ に控えを取ってから書き換える。消さない。
"""
import argparse
import datetime
import json
import shutil
import sys
from pathlib import Path

VERSION = "2026-12"
START = "<!-- AI-NAOKI-KIT:START"
END = "<!-- AI-NAOKI-KIT:END -->"
HOOK_MARK = "/ai-naoki-kit/hooks/"
SKILLS = ["memo-record", "memo-recall", "fix-sweep"]
SRC = Path(__file__).resolve().parent


def hook_entries(hooks_dir: Path):
    def cmd(name, *args):
        a = "".join(f" {x}" for x in args)
        return {"type": "command", "command": f'python3 "{hooks_dir / name}"{a}', "timeout": 15}
    ev = {
        "SessionStart": [cmd("memo_start.py")],
        "Stop": [cmd("memo_stop.py"), cmd("done_check.py")],
    }
    if sys.platform == "darwin":
        ev["Stop"].append(cmd("notify.py", "done"))
        ev["Notification"] = [cmd("notify.py", "wait")]
    return ev


def strip_block(text: str) -> str:
    s = text.find(START)
    if s < 0:
        return text
    e = text.find(END, s)
    if e < 0:
        return text  # 終わりの印が無いときは触らない
    return (text[:s].rstrip("\n") + "\n" + text[e + len(END):].lstrip("\n")).strip("\n") + "\n"


def strip_hooks(settings: dict) -> dict:
    hooks = settings.get("hooks") or {}
    for ev in list(hooks):
        groups = []
        for g in hooks[ev] or []:
            hs = [h for h in g.get("hooks", []) if HOOK_MARK not in str(h.get("command", ""))]
            if hs:
                g = dict(g, hooks=hs)
                groups.append(g)
        if groups:
            hooks[ev] = groups
        else:
            del hooks[ev]
    if hooks:
        settings["hooks"] = hooks
    else:
        settings.pop("hooks", None)
    return settings


def load_settings(p: Path):
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text(encoding="utf-8") or "{}")
    except Exception as e:
        sys.exit(f"止めました：{p} が読めません（書き方が壊れています: {e}）。何も書き換えていません。")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--uninstall", action="store_true")
    ap.add_argument("--claude-dir", default="~/.claude")
    ap.add_argument("--memo-dir", default="~/Documents/AIメモ")
    a = ap.parse_args()

    if sys.version_info < (3, 8):
        sys.exit("止めました：python3 が古すぎます（3.8 以上が必要）。")
    cdir = Path(a.claude_dir).expanduser().resolve()
    memo = Path(a.memo_dir).expanduser()
    kit = cdir / "ai-naoki-kit"
    claude_md = cdir / "CLAUDE.md"
    settings_p = cdir / "settings.json"
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    backup = cdir / "ai-naoki-kit-backup" / stamp
    n = 1
    while backup.exists():  # 同じ秒に2回動かしても、前の控えに混ぜない
        n += 1
        backup = cdir / "ai-naoki-kit-backup" / f"{stamp}_{n}"
    plan, done = [], []

    settings = load_settings(settings_p)  # 壊れていたらここで止まる
    try:
        prev = json.loads((kit / "kit.json").read_text(encoding="utf-8"))
    except Exception:
        prev = {}
    moved_mine = dict(prev.get("your_skills_moved") or {})  # 名前 → 控えの場所（あなたが前から持っていた同じ名前のスキル）

    if a.uninstall:
        plan += [f"{claude_md} からキットの決まりを外す", f"{settings_p} からキットのフックを外す",
                 f"スキル {', '.join(SKILLS)} を控えに移す", f"{kit} を控えに移す",
                 f"記憶の置き場 {memo} はそのまま残す"]
    else:
        if not (SRC / "claude" / "CLAUDE.md.part").exists():
            sys.exit(f"止めました：キットの中身が {SRC} に見つかりません。zip を展開した場所で動かしてください。")
        plan += [f"{claude_md} の最後に、キットの決まりを入れる（前の版が入っていれば入れ替え）",
                 f"{settings_p} に、キットのフック（起動時に記憶を読む・終わりの記録・完了前の点検・通知）を足す",
                 f"スキル {', '.join(SKILLS)} を {cdir / 'skills'} に置く",
                 f"記憶の置き場 {memo} を作る（あるファイルは上書きしない）"]

    print("== AI直希のClaude設定キット", VERSION, "（--uninstall）" if a.uninstall else "")
    for p in plan:
        print(" -", p)
    if a.check:
        print("== 下見だけです。何も書き換えていません。")
        return

    backup.mkdir(parents=True, exist_ok=True)
    for p in (claude_md, settings_p):
        if p.exists():
            shutil.copy2(p, backup / p.name)
    done.append(f"控え：{backup}")

    # 1. 決まり（CLAUDE.md）
    old = claude_md.read_text(encoding="utf-8") if claude_md.exists() else ""
    body = strip_block(old) if old else ""
    if not a.uninstall:
        part = (SRC / "claude" / "CLAUDE.md.part").read_text(encoding="utf-8")
        part = part.replace("{{MEMO}}", str(memo)).replace("{{VERSION}}", VERSION)
        body = (body.rstrip("\n") + "\n\n" if body.strip() else "") + part
    cdir.mkdir(parents=True, exist_ok=True)
    claude_md.write_text(body, encoding="utf-8")
    done.append(f"決まり：{claude_md}")

    # 2. スキル
    sdir = cdir / "skills"
    for name in SKILLS:
        t = sdir / name
        if t.exists():
            ours = (t / ".ai-naoki-kit").exists()
            (backup / "skills").mkdir(parents=True, exist_ok=True)
            shutil.move(str(t), str(backup / "skills" / name))
            if not ours:
                moved_mine[name] = str(backup / "skills" / name)
                done.append(f"あなたが前から持っていたスキル {name} を控えに移した（外すときに元に戻す）")
        if a.uninstall:
            mine = moved_mine.pop(name, None)
            if mine and Path(mine).exists():
                sdir.mkdir(parents=True, exist_ok=True)
                shutil.move(mine, str(t))
                done.append(f"あなたのスキル {name} を元に戻した")
        else:
            sdir.mkdir(parents=True, exist_ok=True)
            shutil.copytree(SRC / "claude" / "skills" / name, t)
            (t / ".ai-naoki-kit").write_text(VERSION + "\n", encoding="utf-8")
    done.append(("外したスキル：" if a.uninstall else "スキル：") + ", ".join(SKILLS))

    # 3. フック（settings.json）
    settings = strip_hooks(settings)
    if not a.uninstall:
        if kit.exists():
            shutil.move(str(kit), str(backup / "ai-naoki-kit"))
        (kit / "hooks").mkdir(parents=True)
        for f in (SRC / "claude" / "hooks").glob("*.py"):
            shutil.copy2(f, kit / "hooks" / f.name)
        shutil.copy2(SRC / "install.py", kit / "install.py")
        (kit / "kit.json").write_text(json.dumps(
            {"version": VERSION, "memo_dir": str(memo), "installed_at": stamp,
             "your_skills_moved": moved_mine}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")
        hooks = settings.setdefault("hooks", {})
        for ev, hs in hook_entries(kit / "hooks").items():
            hooks.setdefault(ev, []).append({"hooks": hs})
    elif kit.exists():
        shutil.move(str(kit), str(backup / "ai-naoki-kit"))
    settings_p.write_text(json.dumps(settings, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    done.append(f"フック：{settings_p}")

    # 4. 記憶の置き場
    if not a.uninstall:
        for f in (SRC / "memo").rglob("*"):
            dst = memo / f.relative_to(SRC / "memo")
            if f.is_dir():
                dst.mkdir(parents=True, exist_ok=True)
            elif not dst.exists() and f.name != ".keep":
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, dst)
        for d in ("Daily", "Projects", "Learning"):
            (memo / d).mkdir(parents=True, exist_ok=True)
        now = datetime.datetime.now()
        daily = memo / "Daily" / f"{now:%Y-%m-%d}.md"
        head = "" if daily.exists() else f"# {now:%Y-%m-%d}\n"
        with daily.open("a", encoding="utf-8") as fh:
            fh.write(f"{head}\n## {now:%H:%M} 設定\n### やったこと\n"
                     f"- AI直希のClaude設定キット（{VERSION}版）を入れた。決まり・記憶の置き場・終わりの記録・完了前の点検・通知・スキル3つ（memo-record・memo-recall・fix-sweep）\n"
                     "### 次にやること\n- Claude Code を起動し直して「おはよう。前回なにやったっけ？」と話しかけ、この記録を読めるか確かめる\n")
        done.append(f"記憶の置き場：{memo}（今日の日記に、入れたことを1件書いた）")

    for d in done:
        print(" *", d)
    if a.uninstall:
        print("== 外し終わりました。Claude Code を一度終了して、起動し直してください。")
    else:
        print("== 入れ終わりました。Claude Code を一度終了して、起動し直してください。")


if __name__ == "__main__":
    main()
