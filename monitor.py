import os
import time
import requests


def send_test_notification(webhook_url: str, round_num: int) -> None:
    msg = f"🔔 Discord通知テスト（{round_num}回目）: 通知が届いているか確認中！"
    res = requests.post(
        webhook_url,
        json={"content": msg},
        timeout=10,
    )
    print(f"[round {round_num}] Discord status: {res.status_code}")
    res.raise_for_status()


def main() -> None:
    webhook_url = os.environ["DISCORD_WEBHOOK_URL"]

    for i in range(4):
        try:
            send_test_notification(webhook_url, i + 1)
        except Exception as e:
            print(f"[round {i + 1}] Error: {e}")
        if i < 3:
            time.sleep(58)


if __name__ == "__main__":
    main()
