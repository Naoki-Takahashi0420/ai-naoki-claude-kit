#!/usr/bin/env python3
"""終わるとき: あなたが「おつかれ」などと言い、作業をしたのに今日の記録が無ければ、記録してから終わらせる。
作業の途中や雑談では何もしない。"""
import datetime
from kitlib import memo_dir, read_input, read_transcript, say

WRAPUP = ["おつかれ", "お疲れ", "ありがと", "今日はここまで", "ここまでで", "終わり", "おわり",
          "終了", "また明日", "おやすみ", "寝ます", "寝る", "切り上げ", "bye", "thank"]
WORK_TOOLS = {"Edit", "Write", "Bash", "NotebookEdit"}


def main():
    data = read_input()
    if data.get("stop_hook_active"):
        return
    tp = data.get("transcript_path")
    if not tp:
        return
    last_user, _, tools = read_transcript(tp)
    low = last_user.lower()
    if not any(k.lower() in low for k in WRAPUP):
        return
    if sum(1 for name, _ in tools if name in WORK_TOOLS) < 2:
        return  # 雑談だけなら記録しない
    memo = memo_dir()
    today = datetime.date.today().isoformat()
    for _, inp in tools:
        if f"Daily/{today}" in inp and memo.name in inp:
            return  # この会話の中ですでに書いた
    say({"decision": "block",
         "reason": (f"終わる前に、スキル memo-record で今日の記録を {memo}/Daily/{today}.md に書いてください"
                    "（やったこと・学び・次にやることを10行以内）。書いたら、足した行をそのまま短く見せて終わってください。")})


if __name__ == "__main__":
    main()
