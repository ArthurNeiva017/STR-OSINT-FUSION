"""
cli/banner.py — Banner principal e formatação visual com Rich.
"""

from rich.console import Console
from rich.panel import Panel
from rich.text import Text

console = Console()

BANNER_TEXT = """
╔══════════════════════════════════════════════════════╗
║                    OSINT FUSION                      ║
║          Open Source Intelligence Platform           ║
╚══════════════════════════════════════════════════════╝
"""

def print_banner() -> None:
    """Exibe o banner principal do OSINT Fusion."""
    console.clear()
    text = Text(BANNER_TEXT.strip(), style="bold cyan", justify="center")
    console.print(text)
    console.print()

def print_header(title: str) -> None:
    """Exibe um cabeçalho para as telas da CLI."""
    console.clear()
    console.print(Panel(f"[bold white]{title}[/]", style="cyan", expand=False))
    console.print()

def print_error(message: str) -> None:
    """Exibe uma mensagem de erro em vermelho."""
    console.print(f"[bold red]❌ ERRO:[/] {message}")

def print_success(message: str) -> None:
    """Exibe uma mensagem de sucesso em verde."""
    console.print(f"[bold green]✅ SUCESSO:[/] {message}")

def print_warning(message: str) -> None:
    """Exibe um aviso em amarelo."""
    console.print(f"[bold yellow]⚠️ AVISO:[/] {message}")
