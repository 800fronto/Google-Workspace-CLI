"""Google Drive CLI commands — list, upload, download, search, share, and delete files."""

import os
from pathlib import Path

import click
from rich.console import Console
from rich.table import Table
from googleapiclient.http import MediaFileUpload, MediaIoBaseDownload

from .auth import get_service

console = Console()

MIME_FOLDERS = "application/vnd.google-apps.folder"
EXPORT_MIMES = {
    "application/vnd.google-apps.document": ("Google Doc", "application/pdf", ".pdf"),
    "application/vnd.google-apps.spreadsheet": ("Google Sheet", "text/csv", ".csv"),
    "application/vnd.google-apps.presentation": ("Google Slides", "application/pdf", ".pdf"),
}


def _get_drive():
    return get_service("drive", "v3")


def _format_size(size_bytes):
    if size_bytes is None:
        return "-"
    size = int(size_bytes)
    for unit in ["B", "KB", "MB", "GB"]:
        if size < 1024:
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} TB"


@click.group()
def drive():
    """Manage Google Drive — upload, download, list, search, and share files."""
    pass


@drive.command("list")
@click.option("--folder", default=None, help="Folder ID to list (default: root)")
@click.option("--count", "-n", default=20, help="Number of files to show")
def list_files(folder, count):
    """List files in Drive."""
    service = _get_drive()
    query = f"'{folder or 'root'}' in parents and trashed = false"
    results = service.files().list(
        q=query, pageSize=count,
        fields="files(id, name, mimeType, size, modifiedTime)",
        orderBy="modifiedTime desc"
    ).execute()
    files = results.get("files", [])

    if not files:
        console.print("[yellow]No files found.[/yellow]")
        return

    table = Table(title="Google Drive Files", show_lines=True)
    table.add_column("Name", style="cyan", max_width=40)
    table.add_column("Type", style="green", width=15)
    table.add_column("Size", style="white", width=10)
    table.add_column("Modified", style="dim", width=20)
    table.add_column("ID", style="dim", width=35)

    for f in files:
        ftype = "📁 Folder" if f["mimeType"] == MIME_FOLDERS else f["mimeType"].split(".")[-1][:15]
        table.add_row(f["name"], ftype, _format_size(f.get("size")), f.get("modifiedTime", "")[:19], f["id"])

    console.print(table)


@drive.command("upload")
@click.argument("filepath", type=click.Path(exists=True))
@click.option("--folder", default=None, help="Target folder ID")
@click.option("--name", default=None, help="Custom name for the uploaded file")
def upload_file(filepath, folder, name):
    """Upload a file to Drive."""
    service = _get_drive()
    path = Path(filepath)
    file_name = name or path.name

    metadata = {"name": file_name}
    if folder:
        metadata["parents"] = [folder]

    media = MediaFileUpload(str(path), resumable=True)
    result = service.files().create(body=metadata, media_body=media, fields="id, name").execute()
    console.print(f"[green]✓[/green] Uploaded '{result['name']}' (ID: {result['id']})")


@drive.command("download")
@click.argument("file_id")
@click.option("--output", "-o", default=".", help="Output directory or file path")
def download_file(file_id, output):
    """Download a file from Drive by ID."""
    import io
    service = _get_drive()

    # Get file metadata
    meta = service.files().get(fileId=file_id, fields="name, mimeType, size").execute()
    mime = meta.get("mimeType", "")

    out_path = Path(output)

    # Handle Google Workspace files (export them)
    if mime in EXPORT_MIMES:
        label, export_mime, ext = EXPORT_MIMES[mime]
        if out_path.is_dir():
            out_path = out_path / (meta["name"] + ext)
        request = service.files().export_media(fileId=file_id, mimeType=export_mime)
        console.print(f"[dim]Exporting {label} as {ext}...[/dim]")
    else:
        if out_path.is_dir():
            out_path = out_path / meta["name"]
        request = service.files().get_media(fileId=file_id)

    buffer = io.BytesIO()
    downloader = MediaIoBaseDownload(buffer, request)
    done = False
    while not done:
        status, done = downloader.next_chunk()
        if status:
            console.print(f"  Download {int(status.progress() * 100)}%")

    out_path.write_bytes(buffer.getvalue())
    console.print(f"[green]✓[/green] Downloaded to {out_path}")


@drive.command("search")
@click.argument("query")
@click.option("--count", "-n", default=20, help="Max results")
def search_files(query, count):
    """Search for files in Drive."""
    service = _get_drive()
    results = service.files().list(
        q=f"name contains '{query}' and trashed = false",
        pageSize=count,
        fields="files(id, name, mimeType, size, modifiedTime)"
    ).execute()
    files = results.get("files", [])

    if not files:
        console.print("[yellow]No files found.[/yellow]")
        return

    table = Table(title=f"Search: {query}")
    table.add_column("Name", style="cyan", max_width=40)
    table.add_column("Modified", style="dim", width=20)
    table.add_column("ID", style="dim", width=35)

    for f in files:
        table.add_row(f["name"], f.get("modifiedTime", "")[:19], f["id"])

    console.print(table)


@drive.command("mkdir")
@click.argument("name")
@click.option("--parent", default=None, help="Parent folder ID")
def create_folder(name, parent):
    """Create a folder in Drive."""
    service = _get_drive()
    metadata = {"name": name, "mimeType": MIME_FOLDERS}
    if parent:
        metadata["parents"] = [parent]

    result = service.files().create(body=metadata, fields="id, name").execute()
    console.print(f"[green]✓[/green] Created folder '{result['name']}' (ID: {result['id']})")


@drive.command("share")
@click.argument("file_id")
@click.option("--email", required=True, help="Email to share with")
@click.option("--role", type=click.Choice(["reader", "writer", "commenter"]), default="reader", help="Permission role")
def share_file(file_id, email, role):
    """Share a file with a user."""
    service = _get_drive()
    permission = {"type": "user", "role": role, "emailAddress": email}
    service.permissions().create(fileId=file_id, body=permission, sendNotificationEmail=True).execute()
    console.print(f"[green]✓[/green] Shared with {email} as {role}")


@drive.command("delete")
@click.argument("file_id")
@click.option("--confirm", is_flag=True, help="Skip confirmation")
def delete_file(file_id, confirm):
    """Move a file to trash."""
    service = _get_drive()
    meta = service.files().get(fileId=file_id, fields="name").execute()

    if not confirm:
        if not click.confirm(f"Trash '{meta['name']}'?"):
            return

    service.files().update(fileId=file_id, body={"trashed": True}).execute()
    console.print(f"[green]✓[/green] '{meta['name']}' moved to trash.")
