import json
import os
import time
from pathlib import Path
import requests

STATE_FILE = Path("state.json")
API_URL = "https://players.pokemon-card.com/event_search"

# テスト用に地域・リーグの絞り込みをいったん外す（空きありだけ取る）
PARAMS = {
    "offset": "0",
    "accepting": "true",
    "order": "1",
}

# ブラウザからのアクセスっぽく見せるヘッダー（403対策）
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "ja,en-US;q=0.9,en;q=0.8",
    "Referer": "https://players.pokemon-card.com/event/search",
    "Origin": "https://players.pokemon-card.com",
}


def load_state() -> set[str]:
    if not STATE_FILE.exists():
        return set()
    return set(json.loads(STATE_FILE.read_text(encoding="utf-8")))


def save_state(keys: set[str]) -> None:
    STATE_FILE.write_text(
        json.dumps(sorted(keys), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def check_once(webhook_url: str, notified: set[str]) -> bool:
    res = requests.get(API_URL, params=PARAMS, headers=HEADERS, timeout=15)
    res.raise_for_status()
    events = res.json().get("event", [])
    print("取得できたイベント数:", len(events))
    changed = False

    for item in events:
        # ▼ テスト用：地域・リーグの条件を外して「空きあり(fullOccupiedFlg==0)」なら全部通す
        if item.get("fullOccupiedFlg") != 0:
            continue
        if item.get("discontinuance_flg", 0) != 0 or item.get("cancelFlg", 0) != 0:
            continue

        key = f"{item.get('event_holding_id')}:{item.get('fullOccupiedFlg')}:{item.get('entryStatusCode')}"
        if key in notified:
            continue

        msg = (
            f"🧪【テスト検知・空きあり】\n"
            f"地域: {item.get('prefecture_name', '')} / リーグ: {item.get('leagueName', '')}\n"
            f"イベント: {item.get('event_title', '')}\n"
            f"日程: {item.get('event_date', '')}（{item.get('event_date_week', '')}） {item.get('event_started_at', '')}\n"
            f"会場: {item.get('shop_name', '')}\n"
            f"状況: {item.get('entryStatus', '')}"
        )
        r = requests.post(webhook_url, json={"content": msg}, timeout=10)
        r.raise_for_status()
        notified.add(key)
        changed = True
        
        # テスト中に大量通知が来ないよう、1件送ったらストップする
        break

    return changed


def main() -> None:
    webhook_url = os.environ["DISCORD_WEBHOOK_URL"]
    notified = load_state()

    for i in range(4):
        try:
            if check_once(webhook_url, notified):
                save_state(notified)
        except Exception as e:
            print(f"Error on round {i + 1}: {e}")
        if i < 3:
            time.sleep(58)


if __name__ == "__main__":
    main()
