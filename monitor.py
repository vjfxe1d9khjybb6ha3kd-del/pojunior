import json
import os
import time
from pathlib import Path
import requests

STATE_FILE = Path("state.json")
API_URL = "https://players.pokemon-card.com/event_search"

PARAMS = {
    "prefecture": "13",     # 東京都
    "event_type": "3:2",    # シティリーグ
    "league_type": "2",     # ジュニアリーグ
    "offset": "0",
    "accepting": "true",    # 募集中のみ
    "order": "1",
}

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Referer": "https://players.pokemon-card.com/",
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
    print("Fetched events count:", len(events))
    changed = False

    for item in events:
        # ▼ テスト用：一時的に「東京都・ジュニア」の条件を外し、空きあり(fullOccupiedFlg==0)を確認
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
        print("Sent webhook status:", r.status_code)
        r.raise_for_status()
        notified.add(key)
        changed = True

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
