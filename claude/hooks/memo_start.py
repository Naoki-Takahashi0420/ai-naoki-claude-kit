#!/usr/bin/env python3
"""起動したとき: 記憶の置き場（直近3日の日記・失敗から学ぶ・台帳・案件の一覧）を Claude に読ませる。"""
import datetime
from kitlib import memo_dir, read_input, say

LIMIT = 9000


def head(p, n):
    try:
        return "\n".join(p.read_text(encoding="utf-8", errors="replace").splitlines()[:n])
    except Exception:
        return ""


def main():
    data = read_input()
    if data.get("source") == "resume":
        return
    memo = memo_dir()
    if not memo.is_dir():
        return
    today = datetime.date.today().isoformat()
    parts = [f"# 記憶の置き場（{memo}）を起動時に自動で読みました。今日は {today}。",
             "「前回なにやった」と聞かれたら、まずここに書いてあることから答える。書いていないことは作らない。"]
    daily = sorted((memo / "Daily").glob("*.md"), reverse=True)[:3]
    if daily:
        for d in daily:
            parts.append(f"## Daily/{d.name}\n{head(d, 60)}")
    else:
        parts.append("## Daily\n（まだ日記はありません）")
    fail = memo / "Learning" / "失敗から学ぶ.md"
    if fail.exists():
        lines = fail.read_text(encoding="utf-8", errors="replace").splitlines()
        body = lines if len(lines) <= 80 else lines[:8] + ["…（途中を省略）…"] + lines[-60:]
        parts.append("## Learning/失敗から学ぶ.md\n" + "\n".join(body))
    ledger = memo / "台帳.md"
    if ledger.exists():
        parts.append("## 台帳.md\n" + head(ledger, 60))
    projects = sorted(p.stem for p in (memo / "Projects").glob("*.md"))
    if projects:
        parts.append("## Projects（案件の一覧）\n" + "、".join(projects))
    text = "\n\n".join(parts)
    if len(text) > LIMIT:
        text = text[:LIMIT] + "\n…（長いので途中まで）"
    say({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": text}})


if __name__ == "__main__":
    main()
