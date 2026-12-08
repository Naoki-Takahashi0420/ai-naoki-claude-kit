"""AI直希のClaude設定キット: フックの共通部品（記憶の置き場の場所・会話の記録の読み方）。"""
import json
import sys
from pathlib import Path

KIT_DIR = Path(__file__).resolve().parent.parent


def read_input():
    try:
        return json.load(sys.stdin)
    except Exception:
        return {}


def memo_dir():
    try:
        conf = json.loads((KIT_DIR / "kit.json").read_text(encoding="utf-8"))
        return Path(conf["memo_dir"]).expanduser()
    except Exception:
        return Path("~/Documents/AIメモ").expanduser()


def _text_of(content):
    if isinstance(content, str):
        return content
    out = []
    for c in content or []:
        if isinstance(c, dict) and c.get("type") == "text":
            out.append(c.get("text", ""))
    return "\n".join(out)


def read_transcript(path):
    """会話の記録（jsonl）を読み、(最後のあなたの発言, その後のClaudeの文, 会話全体のツールの使用) を返す。"""
    last_user, after = "", []
    tools = []
    try:
        lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
    except Exception:
        return "", "", []
    for ln in lines:
        try:
            d = json.loads(ln)
        except Exception:
            continue
        msg = d.get("message") or {}
        content = msg.get("content")
        if d.get("type") == "user":
            # ツールの結果（tool_result）は人の発言ではない
            if isinstance(content, list) and any(isinstance(c, dict) and c.get("type") == "tool_result" for c in content):
                continue
            t = _text_of(content).strip()
            if t and not t.startswith("<"):
                last_user, after = t, []
        elif d.get("type") == "assistant":
            t = _text_of(content)
            if t:
                after.append(t)
            for c in content or []:
                if isinstance(c, dict) and c.get("type") == "tool_use":
                    tools.append((c.get("name", ""), json.dumps(c.get("input", {}), ensure_ascii=False)))
    return last_user, "\n".join(after), tools


def say(obj):
    print(json.dumps(obj, ensure_ascii=False))
