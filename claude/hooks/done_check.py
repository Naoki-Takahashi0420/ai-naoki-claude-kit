#!/usr/bin/env python3
"""終わるとき: Claude が「できました」と言ったのに、確かめた証拠が1つも書いていなければ、1回だけ書き直させる。"""
import re
from kitlib import read_input, read_transcript, say

DONE = re.compile(r"完了しました|完了です|できました|できあがりました|直しました|修正しました|対応しました|反映しました|作成しました|動くようになりました")
EVIDENCE = re.compile(r"確かめ|確認し|開いて|開いた|開くと|読み戻|動かし|実行し|表示され|スクショ|画面で|結果|出力|200|http|ログ|テスト|未確認|まだ動かして|【推測】")


def main():
    data = read_input()
    if data.get("stop_hook_active"):
        return
    tp = data.get("transcript_path")
    if not tp:
        return
    _, said, _ = read_transcript(tp)
    tail = said[-3000:]
    if DONE.search(tail) and not EVIDENCE.search(tail):
        say({"decision": "block",
             "reason": ("「できた」と報告していますが、確かめた証拠が書いてありません。"
                        "実際に開く・動かす・読み戻すのどれかで確かめて、その結果を報告に足してください。"
                        "確かめられないなら「作りました。まだ動かして確かめていません」と書き直してください。")})


if __name__ == "__main__":
    main()
