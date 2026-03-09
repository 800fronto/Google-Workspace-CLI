"""Google Contacts CLI commands — list, search, create, and manage contacts."""

import click
from rich.console import Console
from rich.table import Table

from .auth import get_service

console = Console()


def _get_people():
    return get_service("people", "v1")


def _get_name(person):
    names = person.get("names", [{}])
    return names[0].get("displayName", "(No name)") if names else "(No name)"


def _get_email(person):
    emails = person.get("emailAddresses", [{}])
    return emails[0].get("value", "") if emails else ""


def _get_phone(person):
    phones = person.get("phoneNumbers", [{}])
    return phones[0].get("value", "") if phones else ""


def _get_org(person):
    orgs = person.get("organizations", [{}])
    if orgs:
        parts = []
        if orgs[0].get("name"):
            parts.append(orgs[0]["name"])
        if orgs[0].get("title"):
            parts.append(orgs[0]["title"])
        return " / ".join(parts)
    return ""


@click.group()
def contacts():
    """Manage Google Contacts — list, search, create, and delete contacts."""
    pass


@contacts.command("list")
@click.option("--count", "-n", default=20, help="Number of contacts to show")
def list_contacts(count):
    """List your contacts."""
    service = _get_people()
    results = service.people().connections().list(
        resourceName="people/me",
        pageSize=count,
        personFields="names,emailAddresses,phoneNumbers,organizations"
    ).execute()
    connections = results.get("connections", [])

    if not connections:
        console.print("[yellow]No contacts found.[/yellow]")
        return

    table = Table(title="Google Contacts", show_lines=True)
    table.add_column("Name", style="cyan", max_width=25)
    table.add_column("Email", style="white", max_width=30)
    table.add_column("Phone", style="green", width=18)
    table.add_column("Organization", style="dim", max_width=25)

    for person in connections:
        table.add_row(_get_name(person), _get_email(person), _get_phone(person), _get_org(person))

    console.print(table)


@contacts.command("search")
@click.argument("query")
@click.option("--count", "-n", default=10, help="Max results")
def search_contacts(query, count):
    """Search contacts by name or email."""
    service = _get_people()
    results = service.people().searchContacts(
        query=query,
        pageSize=count,
        readMask="names,emailAddresses,phoneNumbers,organizations"
    ).execute()
    people = results.get("results", [])

    if not people:
        console.print(f"[yellow]No contacts matching '{query}'.[/yellow]")
        return

    table = Table(title=f"Search: {query}")
    table.add_column("Name", style="cyan", max_width=25)
    table.add_column("Email", style="white", max_width=30)
    table.add_column("Phone", style="green", width=18)

    for result in people:
        person = result.get("person", {})
        table.add_row(_get_name(person), _get_email(person), _get_phone(person))

    console.print(table)


@contacts.command("create")
@click.option("--name", required=True, help="Full name")
@click.option("--email", default=None, help="Email address")
@click.option("--phone", default=None, help="Phone number")
@click.option("--company", default=None, help="Company name")
@click.option("--title", default=None, help="Job title")
def create_contact(name, email, phone, company, title):
    """Create a new contact."""
    service = _get_people()

    parts = name.split(" ", 1)
    body = {
        "names": [{"givenName": parts[0], "familyName": parts[1] if len(parts) > 1 else ""}],
    }
    if email:
        body["emailAddresses"] = [{"value": email}]
    if phone:
        body["phoneNumbers"] = [{"value": phone}]
    if company or title:
        org = {}
        if company:
            org["name"] = company
        if title:
            org["title"] = title
        body["organizations"] = [org]

    result = service.people().createContact(body=body).execute()
    console.print(f"[green]✓[/green] Contact '{name}' created (ID: {result['resourceName']})")


@contacts.command("delete")
@click.argument("resource_name")
@click.option("--confirm", is_flag=True, help="Skip confirmation")
def delete_contact(resource_name, confirm):
    """Delete a contact by resource name (e.g. people/c1234567890)."""
    service = _get_people()

    if not confirm:
        if not click.confirm(f"Delete contact {resource_name}?"):
            return

    service.people().deleteContact(resourceName=resource_name).execute()
    console.print(f"[green]✓[/green] Contact deleted.")
