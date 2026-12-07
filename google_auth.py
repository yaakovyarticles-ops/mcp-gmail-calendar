"""Load Google credentials (client_secret + token.json) from a private folder.

The secret files never live in this repository. Their folder is given by the
GOOGLE_PRIVATE_DIR environment variable (the same folder used in L05).
"""

from __future__ import annotations

import glob
import os
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = [
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/calendar",
]


def _private_dir() -> Path:
    value = os.environ.get("GOOGLE_PRIVATE_DIR")
    if not value:
        raise RuntimeError(
            "GOOGLE_PRIVATE_DIR is not set. Point it at the folder that holds "
            "client_secret*.json and token.json."
        )
    path = Path(value).expanduser()
    if not path.is_dir():
        raise RuntimeError(f"GOOGLE_PRIVATE_DIR does not exist: {path}")
    return path


def get_credentials() -> Credentials:
    folder = _private_dir()
    token_path = folder / "token.json"
    creds: Credentials | None = None

    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)

    if creds and creds.valid:
        return creds

    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
    else:
        secrets = sorted(glob.glob(str(folder / "client_secret*.json")))
        if not secrets:
            raise RuntimeError(f"No client_secret*.json found in {folder}")
        flow = InstalledAppFlow.from_client_secrets_file(secrets[0], SCOPES)
        creds = flow.run_local_server(port=0)

    token_path.write_text(creds.to_json())
    return creds


def gmail_service():
    return build("gmail", "v1", credentials=get_credentials(), cache_discovery=False)


def calendar_service():
    return build("calendar", "v3", credentials=get_credentials(), cache_discovery=False)


if __name__ == "__main__":
    # One-time login: `uv run google_auth.py` opens the browser and saves token.json.
    get_credentials()
    print("token.json is ready in", _private_dir())
