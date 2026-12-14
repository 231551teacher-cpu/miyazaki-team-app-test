#!/usr/bin/env python3
"""Update app-data.js from data/teams.json for file:// offline startup."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JSON_PATH = ROOT / "data" / "teams.json"
JS_PATH = ROOT / "app-data.js"

def main():
    data = json.loads(JSON_PATH.read_text(encoding="utf-8"))
    if not isinstance(data.get("municipalities"), list) or not isinstance(data.get("teams"), list):
        raise SystemExit("エラー: teams.json に municipalities と teams の配列が必要です。")
    ids = [t.get("id") for t in data["teams"]]
    if len(ids) != len(set(ids)):
        raise SystemExit("エラー: チームの id が重複しています。各チームに異なる id を設定してください。")
    allowed_types = {"baseball", "softball"}
    for i, team in enumerate(data["teams"], 1):
        for field in ("id", "name", "municipality", "type", "pdf"):
            if field not in team:
                raise SystemExit(f"エラー: teams の {i} 件目に {field} がありません。")
        if team["type"] not in allowed_types:
            raise SystemExit(f"エラー: {team['name']} の type は baseball または softball にしてください。")
        if team["municipality"] not in {m["name"] for m in data["municipalities"]}:
            raise SystemExit(f"エラー: {team['name']} の municipality が市町村一覧にありません。表記を確認してください。")
        pdf = team["pdf"]
        if pdf and not (ROOT / pdf).is_file():
            raise SystemExit(f"エラー: {team['name']} の PDF が見つかりません: {pdf}")
    JS_PATH.write_text(
        "window.MIYAZAKI_APP_DATA = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n",
        encoding="utf-8"
    )
    print("更新しました: app-data.js")
    print(f"登録チーム数: {len(data['teams'])}")
    print("index.html を再読み込みして確認してください。")

if __name__ == "__main__":
    main()
