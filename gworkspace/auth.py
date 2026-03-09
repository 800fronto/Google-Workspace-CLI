"""Google OAuth 2.0 authentication and service builder."""

import os
import sys
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# All scopes needed across services
SCOPES = [
    # Gmail
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/gmail.readonly",
    # Drive
    "https://www.googleapis.com/auth/drive",
    # Calendar
    "https://www.googleapis.com/auth/calendar",
    # Sheets
    "https://www.googleapis.com/auth/spreadsheets",
    # Docs
    "https://www.googleapis.com/auth/documents",
    # Contacts / People
    "https://www.googleapis.com/auth/contacts",
]

CONFIG_DIR = Path.home() / ".gworkspace"
TOKEN_PATH = CONFIG_DIR / "token.json"
CREDENTIALS_PATH = CONFIG_DIR / "credentials.json"


def ensure_config_dir():
    """Create the config directory if it doesn't exist."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)


def get_credentials() -> Credentials:
    """Load or create OAuth credentials via browser-based flow."""
    ensure_config_dir()
    creds = None

    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not CREDENTIALS_PATH.exists():
                print(
                    f"\n[Error] No credentials.json found at {CREDENTIALS_PATH}\n"
                    "\nTo set up Google API credentials:\n"
                    "  1. Go to https://console.cloud.google.com/apis/credentials\n"
                    "  2. Create an OAuth 2.0 Client ID (Desktop application)\n"
                    "  3. Download the JSON and save it as:\n"
                    f"     {CREDENTIALS_PATH}\n"
                    "  4. Enable the APIs you need in the Google Cloud Console:\n"
                    "     - Gmail API\n"
                    "     - Google Drive API\n"
                    "     - Google Calendar API\n"
                    "     - Google Sheets API\n"
                    "     - Google Docs API\n"
                    "     - People API (for Contacts)\n"
                )
                sys.exit(1)

            flow = InstalledAppFlow.from_client_secrets_file(
                str(CREDENTIALS_PATH), SCOPES
            )
            creds = flow.run_local_server(port=0)

        # Save the token for future runs
        TOKEN_PATH.write_text(creds.to_json())

    return creds


def get_service(api: str, version: str):
    """Build and return an authenticated Google API service.

    Args:
        api: The API name (e.g. 'gmail', 'drive', 'calendar', 'sheets', 'docs', 'people')
        version: The API version (e.g. 'v1', 'v3', 'v4')
    """
    creds = get_credentials()
    return build(api, version, credentials=creds)
