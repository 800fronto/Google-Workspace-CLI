"""Main CLI entry point — ties all Google Workspace services together."""

import click
from rich.console import Console

from . import __version__
from .gmail_cmd import gmail
from .drive_cmd import drive
from .calendar_cmd import calendar
from .sheets_cmd import sheets
from .docs_cmd import docs
from .contacts_cmd import contacts
from .auth import get_credentials, CONFIG_DIR, CREDENTIALS_PATH, TOKEN_PATH

console = Console()


@click.group()
@click.version_option(version=__version__, prog_name="gw")
def cli():
    """
    Google Workspace CLI — manage Gmail, Drive, Calendar, Sheets, Docs & Contacts from your terminal.

    \b
    Getting started:
      1. Set up a Google Cloud project and enable APIs
      2. Create OAuth 2.0 credentials (Desktop app)
      3. Save credentials.json to ~/.gworkspace/credentials.json
      4. Run: gw auth login
    """
    pass


@click.group()
def auth():
    """Manage authentication."""
    pass


@auth.command("login")
def auth_login():
    """Authenticate with Google (opens browser)."""
    console.print("[dim]Starting OAuth flow...[/dim]")
    creds = get_credentials()
    console.print(f"[green]✓[/green] Authenticated successfully!")
    console.print(f"  Token saved to: {TOKEN_PATH}")


@auth.command("status")
def auth_status():
    """Check authentication status."""
    if TOKEN_PATH.exists():
        try:
            creds = get_credentials()
            if creds and creds.valid:
                console.print("[green]✓[/green] Authenticated and token is valid.")
            else:
                console.print("[yellow]⚠[/yellow] Token exists but may need refresh.")
        except Exception as e:
            console.print(f"[red]✗[/red] Token error: {e}")
    else:
        console.print("[red]✗[/red] Not authenticated. Run: gw auth login")


@auth.command("logout")
def auth_logout():
    """Remove stored credentials."""
    if TOKEN_PATH.exists():
        TOKEN_PATH.unlink()
        console.print("[green]✓[/green] Token removed. You'll need to re-authenticate.")
    else:
        console.print("[yellow]No token found.[/yellow]")


@auth.command("path")
def auth_path():
    """Show config file paths."""
    console.print(f"[bold cyan]Config dir:[/bold cyan]    {CONFIG_DIR}")
    console.print(f"[bold cyan]Credentials:[/bold cyan]   {CREDENTIALS_PATH}")
    console.print(f"[bold cyan]Token:[/bold cyan]         {TOKEN_PATH}")


# Register all command groups
cli.add_command(auth)
cli.add_command(gmail)
cli.add_command(drive)
cli.add_command(calendar)
cli.add_command(sheets)
cli.add_command(docs)
cli.add_command(contacts)


if __name__ == "__main__":
    cli()
