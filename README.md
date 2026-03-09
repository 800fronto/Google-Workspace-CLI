# Google Workspace CLI

A command-line tool for managing Google Workspace services from your terminal. Send emails, manage Drive files, create calendar events, edit spreadsheets, work with docs, and manage contacts — all without leaving the command line.

## Services

| Command | Service | What you can do |
|---------|---------|-----------------|
| `gw gmail` | Gmail | Send, read, search emails; list labels; trash messages |
| `gw drive` | Google Drive | Upload, download, list, search, share, create folders |
| `gw calendar` | Google Calendar | View today/upcoming events; create & delete events |
| `gw sheets` | Google Sheets | Read, write, append data; create spreadsheets |
| `gw docs` | Google Docs | Read, create, append text to documents |
| `gw contacts` | Google Contacts | List, search, create, delete contacts |
| `gw auth` | Authentication | Login, logout, check status |

## Quick Start

### 1. Install

```bash
git clone https://github.com/800fronto/Google-Workspace-CLI.git
cd Google-Workspace-CLI
pip install -e .
```

### 2. Set Up Google Cloud Credentials

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project (or select an existing one)
3. Enable these APIs:
   - Gmail API
   - Google Drive API
   - Google Calendar API
   - Google Sheets API
   - Google Docs API
   - People API
4. Go to **APIs & Services → Credentials**
5. Click **Create Credentials → OAuth 2.0 Client ID**
6. Select **Desktop application**
7. Download the JSON file and save it as:

```bash
mkdir -p ~/.gworkspace
mv ~/Downloads/client_secret_*.json ~/.gworkspace/credentials.json
```

### 3. Authenticate

```bash
gw auth login
```

This opens your browser for Google OAuth. After granting access, your token is saved locally at `~/.gworkspace/token.json`.

## Usage Examples

### Gmail

```bash
# List inbox
gw gmail inbox

# List 5 unread messages
gw gmail inbox --unread -n 5

# Send an email
gw gmail send --to "alice@example.com" --subject "Hello" --body "Hi Alice!"

# Send with attachment
gw gmail send --to "bob@example.com" --subject "Report" --body "See attached." --attach report.pdf

# Search emails
gw gmail search "from:alice subject:project"

# Read a specific email
gw gmail read MESSAGE_ID

# List labels
gw gmail labels
```

### Google Drive

```bash
# List files in root
gw drive list

# List files in a specific folder
gw drive list --folder FOLDER_ID

# Upload a file
gw drive upload ./report.pdf

# Download a file
gw drive download FILE_ID -o ./downloads/

# Search for files
gw drive search "quarterly report"

# Create a folder
gw drive mkdir "Project Files"

# Share a file
gw drive share FILE_ID --email "alice@example.com" --role writer
```

### Google Calendar

```bash
# Show today's events
gw calendar today

# Show next 14 days
gw calendar upcoming --days 14

# Create an event
gw calendar create --title "Team Standup" --start "2025-03-20 10:00" --end "2025-03-20 10:30"

# Create with location and attendees
gw calendar create \
  --title "Client Meeting" \
  --start "tomorrow 2pm" \
  --location "Conference Room A" \
  --attendees "alice@example.com,bob@example.com"

# List all calendars
gw calendar calendars
```

### Google Sheets

```bash
# Read a spreadsheet
gw sheets read SPREADSHEET_ID --range "Sheet1!A1:D10"

# Write data
gw sheets write SPREADSHEET_ID --range "Sheet1!A1" --values '[["Name","Score"],["Alice",95]]'

# Append rows
gw sheets append SPREADSHEET_ID --values '[["Bob",87],["Charlie",92]]'

# Create a new spreadsheet
gw sheets create --title "Sales Tracker" --sheet-names "Q1,Q2,Q3,Q4"

# Show spreadsheet info
gw sheets info SPREADSHEET_ID
```

### Google Docs

```bash
# Read a document
gw docs read DOCUMENT_ID

# Create a new document
gw docs create --title "Meeting Notes" --body "Notes from today's meeting..."

# Append text
gw docs append DOCUMENT_ID --text "Additional notes here."

# Show document info
gw docs info DOCUMENT_ID
```

### Google Contacts

```bash
# List contacts
gw contacts list

# Search contacts
gw contacts search "Alice"

# Create a contact
gw contacts create --name "Alice Smith" --email "alice@example.com" --phone "+1-555-0123" --company "Acme Inc"
```

### Authentication

```bash
# Check auth status
gw auth status

# Log out (remove token)
gw auth logout

# Show config paths
gw auth path
```

## Configuration

All config files are stored in `~/.gworkspace/`:

| File | Purpose |
|------|---------|
| `credentials.json` | Your OAuth client credentials (from Google Cloud Console) |
| `token.json` | Auto-generated access token (created after first login) |

**Important:** Never commit `credentials.json` or `token.json` to version control.

## Requirements

- Python 3.9+
- A Google Cloud project with the relevant APIs enabled
- OAuth 2.0 credentials (Desktop application type)

## License

MIT
