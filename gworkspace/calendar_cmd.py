"""Google Calendar CLI commands — list events, create events, manage calendars."""

from datetime import datetime, timedelta

import click
from dateutil import parser as dateparser
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from .auth import get_service

console = Console()


def _get_calendar():
    return get_service("calendar", "v3")


def _parse_datetime(dt_str):
    """Parse a datetime string into ISO format."""
    dt = dateparser.parse(dt_str)
    return dt.isoformat()


@click.group()
def calendar():
    """Manage Google Calendar — view, create, and manage events."""
    pass


@calendar.command("today")
@click.option("--cal", "calendar_id", default="primary", help="Calendar ID (default: primary)")
def today_events(calendar_id):
    """Show today's events."""
    service = _get_calendar()
    now = datetime.utcnow()
    start = now.replace(hour=0, minute=0, second=0, microsecond=0).isoformat() + "Z"
    end = (now.replace(hour=23, minute=59, second=59, microsecond=0)).isoformat() + "Z"

    events = service.events().list(
        calendarId=calendar_id, timeMin=start, timeMax=end,
        singleEvents=True, orderBy="startTime"
    ).execute().get("items", [])

    if not events:
        console.print("[yellow]No events today.[/yellow]")
        return

    table = Table(title=f"Today's Events — {now.strftime('%A, %B %d')}")
    table.add_column("Time", style="cyan", width=20)
    table.add_column("Event", style="white", max_width=40)
    table.add_column("Location", style="dim", max_width=30)
    table.add_column("ID", style="dim", width=30)

    for event in events:
        start_dt = event["start"].get("dateTime", event["start"].get("date", ""))
        if "T" in start_dt:
            time_str = dateparser.parse(start_dt).strftime("%I:%M %p")
        else:
            time_str = "All day"
        table.add_row(time_str, event.get("summary", "(No title)"),
                       event.get("location", ""), event["id"][:30])

    console.print(table)


@calendar.command("upcoming")
@click.option("--days", "-d", default=7, help="Number of days ahead to show")
@click.option("--count", "-n", default=20, help="Max events to show")
@click.option("--cal", "calendar_id", default="primary", help="Calendar ID")
def upcoming_events(days, count, calendar_id):
    """Show upcoming events."""
    service = _get_calendar()
    now = datetime.utcnow()
    time_min = now.isoformat() + "Z"
    time_max = (now + timedelta(days=days)).isoformat() + "Z"

    events = service.events().list(
        calendarId=calendar_id, timeMin=time_min, timeMax=time_max,
        maxResults=count, singleEvents=True, orderBy="startTime"
    ).execute().get("items", [])

    if not events:
        console.print(f"[yellow]No events in the next {days} days.[/yellow]")
        return

    table = Table(title=f"Upcoming Events (next {days} days)")
    table.add_column("Date", style="green", width=12)
    table.add_column("Time", style="cyan", width=12)
    table.add_column("Event", style="white", max_width=40)
    table.add_column("Location", style="dim", max_width=25)

    for event in events:
        start_dt = event["start"].get("dateTime", event["start"].get("date", ""))
        if "T" in start_dt:
            parsed = dateparser.parse(start_dt)
            date_str = parsed.strftime("%b %d")
            time_str = parsed.strftime("%I:%M %p")
        else:
            date_str = start_dt
            time_str = "All day"
        table.add_row(date_str, time_str, event.get("summary", "(No title)"),
                       event.get("location", ""))

    console.print(table)


@calendar.command("create")
@click.option("--title", required=True, help="Event title")
@click.option("--start", "start_time", required=True, help="Start time (e.g. '2025-03-15 2pm', 'tomorrow 10:00')")
@click.option("--end", "end_time", default=None, help="End time (defaults to 1 hour after start)")
@click.option("--location", default=None, help="Event location")
@click.option("--description", default=None, help="Event description")
@click.option("--attendees", default=None, help="Comma-separated email addresses")
@click.option("--cal", "calendar_id", default="primary", help="Calendar ID")
def create_event(title, start_time, end_time, location, description, attendees, calendar_id):
    """Create a calendar event."""
    service = _get_calendar()

    start_dt = dateparser.parse(start_time)
    if end_time:
        end_dt = dateparser.parse(end_time)
    else:
        end_dt = start_dt + timedelta(hours=1)

    event_body = {
        "summary": title,
        "start": {"dateTime": start_dt.isoformat(), "timeZone": "UTC"},
        "end": {"dateTime": end_dt.isoformat(), "timeZone": "UTC"},
    }

    if location:
        event_body["location"] = location
    if description:
        event_body["description"] = description
    if attendees:
        event_body["attendees"] = [{"email": e.strip()} for e in attendees.split(",")]

    result = service.events().insert(calendarId=calendar_id, body=event_body).execute()
    console.print(f"[green]✓[/green] Event created: {result.get('htmlLink', result['id'])}")


@calendar.command("delete")
@click.argument("event_id")
@click.option("--cal", "calendar_id", default="primary", help="Calendar ID")
@click.option("--confirm", is_flag=True, help="Skip confirmation")
def delete_event(event_id, calendar_id, confirm):
    """Delete a calendar event."""
    service = _get_calendar()
    event = service.events().get(calendarId=calendar_id, eventId=event_id).execute()

    if not confirm:
        if not click.confirm(f"Delete event '{event.get('summary', event_id)}'?"):
            return

    service.events().delete(calendarId=calendar_id, eventId=event_id).execute()
    console.print(f"[green]✓[/green] Event deleted.")


@calendar.command("calendars")
def list_calendars():
    """List all calendars."""
    service = _get_calendar()
    result = service.calendarList().list().execute()
    calendars = result.get("items", [])

    table = Table(title="Your Calendars")
    table.add_column("Name", style="cyan", max_width=30)
    table.add_column("ID", style="dim", max_width=45)
    table.add_column("Access", style="green", width=12)

    for cal in calendars:
        table.add_row(cal["summary"], cal["id"], cal.get("accessRole", ""))

    console.print(table)
