"""Google Sheets CLI commands — read, write, create, and manage spreadsheets."""

import json

import click
from rich.console import Console
from rich.table import Table

from .auth import get_service

console = Console()


def _get_sheets():
    return get_service("sheets", "v4")


@click.group()
def sheets():
    """Manage Google Sheets — read, write, create spreadsheets."""
    pass


@sheets.command("read")
@click.argument("spreadsheet_id")
@click.option("--range", "cell_range", default="Sheet1", help="Cell range (e.g. 'Sheet1!A1:D10')")
def read_sheet(spreadsheet_id, cell_range):
    """Read data from a spreadsheet."""
    service = _get_sheets()
    result = service.spreadsheets().values().get(
        spreadsheetId=spreadsheet_id, range=cell_range
    ).execute()
    values = result.get("values", [])

    if not values:
        console.print("[yellow]No data found.[/yellow]")
        return

    table = Table(title=f"Sheet: {cell_range}", show_lines=True)
    # Use first row as headers
    for col in values[0]:
        table.add_column(str(col), style="cyan")

    for row in values[1:]:
        # Pad row to match header count
        padded = row + [""] * (len(values[0]) - len(row))
        table.add_row(*[str(c) for c in padded])

    console.print(table)


@sheets.command("write")
@click.argument("spreadsheet_id")
@click.option("--range", "cell_range", required=True, help="Cell range to write to (e.g. 'Sheet1!A1')")
@click.option("--values", required=True, help='JSON array of rows, e.g. \'[["Name","Age"],["Alice",30]]\'')
def write_sheet(spreadsheet_id, cell_range, values):
    """Write data to a spreadsheet."""
    service = _get_sheets()
    data = json.loads(values)
    body = {"values": data}
    result = service.spreadsheets().values().update(
        spreadsheetId=spreadsheet_id, range=cell_range,
        valueInputOption="USER_ENTERED", body=body
    ).execute()
    console.print(f"[green]✓[/green] Updated {result.get('updatedCells', 0)} cells in range {cell_range}")


@sheets.command("append")
@click.argument("spreadsheet_id")
@click.option("--range", "cell_range", default="Sheet1", help="Range to append to")
@click.option("--values", required=True, help='JSON array of rows to append')
def append_sheet(spreadsheet_id, cell_range, values):
    """Append rows to a spreadsheet."""
    service = _get_sheets()
    data = json.loads(values)
    body = {"values": data}
    result = service.spreadsheets().values().append(
        spreadsheetId=spreadsheet_id, range=cell_range,
        valueInputOption="USER_ENTERED", body=body
    ).execute()
    updates = result.get("updates", {})
    console.print(f"[green]✓[/green] Appended {updates.get('updatedRows', 0)} rows")


@sheets.command("create")
@click.option("--title", required=True, help="Spreadsheet title")
@click.option("--sheet-names", default=None, help="Comma-separated sheet names")
def create_sheet(title, sheet_names):
    """Create a new spreadsheet."""
    service = _get_sheets()
    body = {"properties": {"title": title}}
    if sheet_names:
        body["sheets"] = [{"properties": {"title": name.strip()}} for name in sheet_names.split(",")]

    result = service.spreadsheets().create(body=body).execute()
    console.print(f"[green]✓[/green] Created spreadsheet: {result['spreadsheetUrl']}")
    console.print(f"   ID: {result['spreadsheetId']}")


@sheets.command("info")
@click.argument("spreadsheet_id")
def sheet_info(spreadsheet_id):
    """Show spreadsheet metadata and sheet names."""
    service = _get_sheets()
    result = service.spreadsheets().get(spreadsheetId=spreadsheet_id).execute()

    console.print(f"\n[bold cyan]Title:[/bold cyan] {result['properties']['title']}")
    console.print(f"[bold cyan]URL:[/bold cyan] {result['spreadsheetUrl']}")
    console.print(f"[bold cyan]Sheets:[/bold cyan]")
    for sheet in result.get("sheets", []):
        props = sheet["properties"]
        console.print(f"  • {props['title']} ({props['sheetId']}) — "
                       f"{props.get('gridProperties', {}).get('rowCount', '?')} rows × "
                       f"{props.get('gridProperties', {}).get('columnCount', '?')} cols")
