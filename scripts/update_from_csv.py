#!/usr/bin/env python3
"""Build offline app data from an Excel-editable CSV master list."""
import csv, json, hashlib, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = ROOT / "data" / "teams_master.csv"
JSON_PATH = ROOT / "data" / "teams.json"
JS_PATH = ROOT / "app-data.js"
PDF_DIR = ROOT / "assets" / "pdf"

TYPE_MAP = {
    "野球": "baseball", "少年野球": "baseball", "baseball": "baseball",
    "ソフトボール": "softball", "ソフト": "softball", "softball": "softball",
}

def stop(message):
    raise SystemExit("\nエラー: " + message + "\n\nteams_master.csv を確認し、修正後にもう一度実行してください。")

def main():
    if not CSV_PATH.is_file():
        stop("data/teams_master.csv が見つかりません。配布したCSVテンプレートを data フォルダに入れてください。")
    if not JSON_PATH.is_file():
        stop("data/teams.json が見つかりません。既存アプリのフォルダで実行してください。")
    original = json.loads(JSON_PATH.read_text(encoding="utf-8"))
    municipalities = original.get("municipalities")
    if not isinstance(municipalities, list):
        stop("teams.json に市町村一覧がありません。元のアプリ一式を確認してください。")
    valid_municipalities = {m["name"] for m in municipalities}
    teams, seen_keys, seen_ids = [], set(), set()
    with CSV_PATH.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        required = ["チーム名", "市町村", "種別", "PDFファイル名", "備考"]
        if not reader.fieldnames or any(h not in reader.fieldnames for h in required):
            stop("CSVの見出し行がテンプレートと異なります。列名を変更せず、配布テンプレートを使ってください。")
        for row_no, row in enumerate(reader, start=2):
            name = (row.get("チーム名") or "").strip()
            municipality = (row.get("市町村") or "").strip()
            type_text = (row.get("種別") or "").strip().lower()
            pdf_name = (row.get("PDFファイル名") or "").strip()
            if not any([(row.get(h) or "").strip() for h in required]):
                continue
            if not name and not municipality and not type_text and not pdf_name:
                continue
            if not name:
                stop(f"CSVの {row_no} 行目：チーム名が空欄です。")
            if municipality not in valid_municipalities:
                stop(f"CSVの {row_no} 行目：市町村「{municipality}」がアプリの市町村一覧と一致しません。表記を確認してください。")
            if type_text not in TYPE_MAP:
                stop(f"CSVの {row_no} 行目：種別「{type_text}」が不明です。「野球」または「ソフトボール」と入力してください。")
            team_type = TYPE_MAP[type_text]
            key = (name, municipality, team_type)
            if key in seen_keys:
                stop(f"CSVの {row_no} 行目：同じチーム名・市町村・種別の登録が重複しています（{name}）。")
            seen_keys.add(key)
           
            if pdf_name:
                # ファイル名だけを許可
                if Path(pdf_name).name != pdf_name or '/' in pdf_name or '\\' in pdf_name:
                    stop(f"CSVの {row_no} 行目：ファイル名だけを入力してください。")

                # PDF・JPEG・JPG・PNGに対応
                allowed_extensions = ('.pdf', '.jpeg', '.jpg', '.png')
                if not pdf_name.lower().endswith(allowed_extensions):
                    stop(f"CSVの {row_no} 行目：PDF・JPEG・JPG・PNGのいずれかを指定してください（{pdf_name}）。")

                pdf_path = PDF_DIR / pdf_name
                if not pdf_path.is_file():
                    stop(f"CSVの {row_no} 行目：紹介資料が見つかりません: assets/pdf/{pdf_name}。ファイルを assets/pdf フォルダに入れてください。")

                pdf_value = f"assets/pdf/{pdf_name}"
            else:
                pdf_value = ""

            raw = f"{municipality}|{name}|{team_type}".encode('utf-8')
            team_id = "team-" + hashlib.sha1(raw).hexdigest()[:12]
            if team_id in seen_ids:
                stop(f"IDが重複しました（{name}）。チーム名・市町村・種別を確認してください。")
            seen_ids.add(team_id)
            teams.append({"id": team_id, "name": name, "municipality": municipality, "type": team_type, "pdf": pdf_value})
    if not teams:
        stop("登録できるチームがありません。CSVに少なくとも1チーム入力してください。")
    # Back up files before replacing them.
    JSON_PATH.with_suffix('.json.bak').write_text(JSON_PATH.read_text(encoding='utf-8'), encoding='utf-8')
    if JS_PATH.exists():
        JS_PATH.with_suffix('.js.bak').write_text(JS_PATH.read_text(encoding='utf-8'), encoding='utf-8')
    data = {"municipalities": municipalities, "teams": teams}
    JSON_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding='utf-8')
    JS_PATH.write_text("window.MIYAZAKI_APP_DATA = " + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ";\n", encoding='utf-8')
    print("\n更新が完了しました！")
    print(f"登録チーム数: {len(teams)}")
    print(f"PDFあり: {sum(bool(t['pdf']) for t in teams)} 件 / PDFなし: {sum(not bool(t['pdf']) for t in teams)} 件")
    print("app-data.js と teams.json を更新しました。index.html を開き直して確認してください。")
    print("更新前のデータは teams.json.bak / app-data.js.bak に保存しました。")
    print("注意：CSVの一覧を正として反映するため、CSVにないチームは今回の登録データから外れます。次回以降も全チームをCSVに残してください。")

if __name__ == '__main__':
    try:
        main()
    except json.JSONDecodeError as e:
        stop(f"teams.json の形式に問題があります: {e}")
    except UnicodeDecodeError:
        stop("CSVの文字コードを読み取れません。ExcelからCSV UTF-8形式で保存するか、配布テンプレートを使ってください。")
