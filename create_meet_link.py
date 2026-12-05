#!/usr/bin/env python3
"""Google Meet REST API v2 で会議スペースを作成し、参加リンクを表示するスクリプト。"""

from __future__ import annotations

import sys
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# このスコープを変更した場合は、既存の token.json を削除して再認証してください。
SCOPES = ["https://www.googleapis.com/auth/meetings.space.created"]

SCRIPT_DIR = Path(__file__).resolve().parent
CREDENTIALS_PATH = SCRIPT_DIR / "credentials.json"
TOKEN_PATH = SCRIPT_DIR / "token.json"


def authenticate() -> Credentials:
    """OAuth 2.0 で認証し、有効な認証情報を返す。

    credentials.json / token.json の中身は標準出力・ログに出力しない。
    前回課題の token.json は使わず、このフォルダのファイルだけを使う。
    """
    if not CREDENTIALS_PATH.is_file():
        raise FileNotFoundError(
            "credentials.json が見つかりません。"
            " Google Cloud で作成したデスクトップアプリ用 OAuth クライアントの JSON を "
            f"{CREDENTIALS_PATH} に配置してください。"
        )

    creds: Credentials | None = None

    if TOKEN_PATH.is_file():
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
            except Exception as exc:  # noqa: BLE001 - 原因を日本語で伝えるため
                raise RuntimeError(
                    "アクセストークンの更新に失敗しました。"
                    " token.json を削除してから再実行し、"
                    "ブラウザで再認証してください。"
                    f" 詳細: {exc}"
                ) from exc
        else:
            try:
                flow = InstalledAppFlow.from_client_secrets_file(
                    str(CREDENTIALS_PATH), SCOPES
                )
                creds = flow.run_local_server(port=0)
            except Exception as exc:  # noqa: BLE001
                raise RuntimeError(
                    "Google アカウントの認証に失敗しました。"
                    " credentials.json が正しいか、"
                    "ブラウザでのログイン・許可が完了したかを確認してください。"
                    f" 詳細: {exc}"
                ) from exc

        TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")

    return creds


def create_meeting_space(service) -> dict:
    """spaces.create で新しい会議スペースを作成し、応答を返す。"""
    return service.spaces().create(body={}).execute()


def main() -> int:
    # 1) 認証
    try:
        creds = authenticate()
    except FileNotFoundError as exc:
        print(f"エラー: {exc}", file=sys.stderr)
        return 1
    except RuntimeError as exc:
        print(f"エラー: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:  # noqa: BLE001
        print(
            f"エラー: 認証処理中に予期しない問題が発生しました。詳細: {exc}",
            file=sys.stderr,
        )
        return 1

    # 2) 会議スペース作成（spaces.create）
    try:
        service = build("meet", "v2", credentials=creds)
        space = create_meeting_space(service)
    except HttpError as exc:
        print(
            "エラー: Google Meet の会議スペース作成に失敗しました。"
            " Google Meet API が有効か、"
            "OAuth 同意画面で meetings.space.created スコープが許可されているかを確認してください。"
            f" ステータス: {exc.resp.status} / 詳細: {exc}",
            file=sys.stderr,
        )
        return 1
    except Exception as exc:  # noqa: BLE001
        print(
            f"エラー: 会議スペース作成中に予期しない問題が発生しました。詳細: {exc}",
            file=sys.stderr,
        )
        return 1

    # 3) 参加リンク（meetingUri）の取得と表示
    meeting_uri = space.get("meetingUri")
    if not meeting_uri:
        print(
            "エラー: 会議スペースは作成されましたが、meetingUri を取得できませんでした。",
            file=sys.stderr,
        )
        return 1

    print("会議スペースの作成に成功しました。")
    print(f"参加リンク: {meeting_uri}")

    meeting_code = space.get("meetingCode")
    if meeting_code:
        print(f"会議コード: {meeting_code}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
