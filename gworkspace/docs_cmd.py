"""Google Docs CLI commands — create, read, and append to documents."""

import click
from rich.console import Console
from rich.panel import Panel

from .auth import get_service

console = Console()


def _get_docs():
    return get_service("docs", "v1")


def _extract_text(doc):
    """Extract plain text from a Google Doc body."""
    text = ""
    for element in doc.get("body", {}).get("content", []):
        paragraph = element.get("paragraph")
        if paragraph:
            for pe in paragraph.get("elements", []):
                text_run = pe.get("textRun")
                if text_run:
                    text += text_run.get("content", "")
    return text


@click.group()
def docs():
    """Manage Google Docs — create, read, and edit documents."""
    pass


@docs.command("read")
@click.argument("document_id")
def read_doc(document_id):
    """Read the text content of a Google Doc."""
    service = _get_docs()
    doc = service.documents().get(documentId=document_id).execute()
    title = doc.get("title", "Untitled")
    text = _extract_text(doc)

    console.print(Panel(f"[bold cyan]{title}[/bold cyan]\n\nDocument ID: {document_id}", title="Google Doc"))
    console.print(text)


@docs.command("create")
@click.option("--title", required=True, help="Document title")
@click.option("--body", default=None, help="Initial text content")
def create_doc(title, body):
    """Create a new Google Doc."""
    service = _get_docs()
    doc = service.documents().create(body={"title": title}).execute()
    doc_id = doc["documentId"]

    if body:
        service.documents().batchUpdate(
            documentId=doc_id,
            body={"requests": [{"insertText": {"location": {"index": 1}, "text": body}}]}
        ).execute()

    console.print(f"[green]✓[/green] Created document: https://docs.google.com/document/d/{doc_id}/edit")
    console.print(f"   ID: {doc_id}")


@docs.command("append")
@click.argument("document_id")
@click.option("--text", required=True, help="Text to append to the document")
def append_doc(document_id, text):
    """Append text to the end of a Google Doc."""
    service = _get_docs()

    # Get current document to find the end index
    doc = service.documents().get(documentId=document_id).execute()
    body_content = doc.get("body", {}).get("content", [])
    end_index = body_content[-1]["endIndex"] - 1 if body_content else 1

    service.documents().batchUpdate(
        documentId=document_id,
        body={"requests": [{"insertText": {"location": {"index": end_index}, "text": "\n" + text}}]}
    ).execute()

    console.print(f"[green]✓[/green] Text appended to document {document_id}")


@docs.command("info")
@click.argument("document_id")
def doc_info(document_id):
    """Show document metadata."""
    service = _get_docs()
    doc = service.documents().get(documentId=document_id).execute()
    text = _extract_text(doc)

    console.print(f"\n[bold cyan]Title:[/bold cyan] {doc.get('title', 'Untitled')}")
    console.print(f"[bold cyan]ID:[/bold cyan] {doc['documentId']}")
    console.print(f"[bold cyan]URL:[/bold cyan] https://docs.google.com/document/d/{doc['documentId']}/edit")
    console.print(f"[bold cyan]Characters:[/bold cyan] {len(text)}")
    console.print(f"[bold cyan]Words:[/bold cyan] ~{len(text.split())}")
