"""Gmail CLI commands — send, read, search, list labels, and manage emails."""

import base64
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from pathlib import Path

import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text

from .auth import get_service

console = Console()


def _get_gmail():
    return get_service("gmail", "v1")


def _decode_body(payload):
    """Recursively extract plain text from a message payload."""
    if payload.get("body", {}).get("data"):
        return base64.urlsafe_b64decode(payload["body"]["data"]).decode("utf-8", errors="replace")

    parts = payload.get("parts", [])
    for part in parts:
        mime = part.get("mimeType", "")
        if mime == "text/plain" and part.get("body", {}).get("data"):
            return base64.urlsafe_b64decode(part["body"]["data"]).decode("utf-8", errors="replace")
    for part in parts:
        result = _decode_body(part)
        if result:
            return result
    return ""


def _get_header(headers, name):
    """Get a header value by name."""
    for h in headers:
        if h["name"].lower() == name.lower():
            return h["value"]
    return ""


@click.group()
def gmail():
    """Manage Gmail — send, read, search, and organize emails."""
    pass


@gmail.command("send")
@click.option("--to", required=True, help="Recipient email address")
@click.option("--subject", required=True, help="Email subject")
@click.option("--body", required=True, help="Email body (plain text)")
@click.option("--cc", default=None, help="CC recipients (comma-separated)")
@click.option("--bcc", default=None, help="BCC recipients (comma-separated)")
@click.option("--attach", default=None, type=click.Path(exists=True), help="Path to file attachment")
def send_email(to, subject, body, cc, bcc, attach):
    """Send an email."""
    service = _get_gmail()

    if attach:
        message = MIMEMultipart()
        message.attach(MIMEText(body, "plain"))
        filepath = Path(attach)
        part = MIMEBase("application", "octet-stream")
        part.set_payload(filepath.read_bytes())
        encoders.encode_base64(part)
        part.add_header("Content-Disposition", f"attachment; filename={filepath.name}")
        message.attach(part)
    else:
        message = MIMEText(body)

    message["to"] = to
    message["subject"] = subject
    if cc:
        message["cc"] = cc
    if bcc:
        message["bcc"] = bcc

    raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
    result = service.users().messages().send(userId="me", body={"raw": raw}).execute()
    console.print(f"[green]✓[/green] Email sent successfully (ID: {result['id']})")


@gmail.command("inbox")
@click.option("--count", "-n", default=10, help="Number of messages to show")
@click.option("--unread", is_flag=True, help="Show only unread messages")
def list_inbox(count, unread):
    """List recent inbox messages."""
    service = _get_gmail()
    query = "in:inbox"
    if unread:
        query += " is:unread"

    results = service.users().messages().list(userId="me", q=query, maxResults=count).execute()
    messages = results.get("messages", [])

    if not messages:
        console.print("[yellow]No messages found.[/yellow]")
        return

    table = Table(title="Inbox", show_lines=True)
    table.add_column("#", style="dim", width=4)
    table.add_column("From", style="cyan", max_width=30)
    table.add_column("Subject", style="white", max_width=50)
    table.add_column("Date", style="green", width=20)
    table.add_column("ID", style="dim", width=18)

    for i, msg in enumerate(messages, 1):
        detail = service.users().messages().get(userId="me", id=msg["id"], format="metadata",
                                                 metadataHeaders=["From", "Subject", "Date"]).execute()
        headers = detail.get("payload", {}).get("headers", [])
        table.add_row(
            str(i),
            _get_header(headers, "From")[:30],
            _get_header(headers, "Subject")[:50],
            _get_header(headers, "Date")[:20],
            msg["id"],
        )

    console.print(table)


@gmail.command("read")
@click.argument("message_id")
def read_email(message_id):
    """Read a specific email by message ID."""
    service = _get_gmail()
    msg = service.users().messages().get(userId="me", id=message_id, format="full").execute()
    headers = msg.get("payload", {}).get("headers", [])

    console.print(Panel(
        Text.from_markup(
            f"[bold cyan]From:[/bold cyan] {_get_header(headers, 'From')}\n"
            f"[bold cyan]To:[/bold cyan] {_get_header(headers, 'To')}\n"
            f"[bold cyan]Date:[/bold cyan] {_get_header(headers, 'Date')}\n"
            f"[bold cyan]Subject:[/bold cyan] {_get_header(headers, 'Subject')}"
        ),
        title="Email Details"
    ))

    body = _decode_body(msg.get("payload", {}))
    if body:
        console.print("\n" + body)
    else:
        console.print("[yellow]No plain text body found.[/yellow]")


@gmail.command("search")
@click.argument("query")
@click.option("--count", "-n", default=10, help="Max results")
def search_emails(query, count):
    """Search emails with Gmail query syntax."""
    service = _get_gmail()
    results = service.users().messages().list(userId="me", q=query, maxResults=count).execute()
    messages = results.get("messages", [])

    if not messages:
        console.print("[yellow]No messages matching query.[/yellow]")
        return

    table = Table(title=f"Search: {query}", show_lines=True)
    table.add_column("#", style="dim", width=4)
    table.add_column("From", style="cyan", max_width=30)
    table.add_column("Subject", style="white", max_width=50)
    table.add_column("ID", style="dim", width=18)

    for i, msg in enumerate(messages, 1):
        detail = service.users().messages().get(userId="me", id=msg["id"], format="metadata",
                                                 metadataHeaders=["From", "Subject"]).execute()
        headers = detail.get("payload", {}).get("headers", [])
        table.add_row(str(i), _get_header(headers, "From")[:30], _get_header(headers, "Subject")[:50], msg["id"])

    console.print(table)


@gmail.command("labels")
def list_labels():
    """List all Gmail labels."""
    service = _get_gmail()
    results = service.users().labels().list(userId="me").execute()
    labels = results.get("labels", [])

    table = Table(title="Gmail Labels")
    table.add_column("Name", style="cyan")
    table.add_column("ID", style="dim")
    table.add_column("Type", style="green")

    for label in sorted(labels, key=lambda x: x["name"]):
        table.add_row(label["name"], label["id"], label.get("type", "user"))

    console.print(table)


@gmail.command("trash")
@click.argument("message_id")
def trash_email(message_id):
    """Move an email to trash."""
    service = _get_gmail()
    service.users().messages().trash(userId="me", id=message_id).execute()
    console.print(f"[green]✓[/green] Message {message_id} moved to trash.")
