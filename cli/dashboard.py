"""
cli/dashboard.py — Dashboard da interface de linha de comando.
"""

from __future__ import annotations

import asyncio

from rich.table import Table

from cli.banner import console, print_header
from core.investigation_service import InvestigationService


async def show_dashboard(service: InvestigationService) -> None:
    """Exibe o painel de estatísticas no terminal."""
    print_header("Dashboard")

    with console.status("Carregando estatísticas..."):
        stats = await service.get_dashboard_stats()

    # Tabela de status
    table = Table(title="Visão Geral", show_header=False, box=None)
    table.add_column("Métrica", style="bold cyan")
    table.add_column("Valor", style="white")

    table.add_row("Total de Investigações", str(stats.total_investigations))
    table.add_row("Em Andamento", f"[yellow]{stats.running}[/]")
    table.add_row("Concluídas", f"[green]{stats.completed}[/]")
    table.add_row("Com Erro", f"[red]{stats.errors}[/]")
    table.add_row("Relatórios Gerados", str(stats.reports_generated))
    table.add_row("Ferramentas Instaladas", str(stats.tools_installed))

    console.print(table)
    console.print()

    # Recentes
    if stats.recent_investigations:
        recent_table = Table(title="Últimas Investigações")
        recent_table.add_column("ID", style="cyan")
        recent_table.add_column("Alvo", style="white")
        recent_table.add_column("Tipo", style="magenta")
        recent_table.add_column("Status", style="bold")
        recent_table.add_column("Data", style="dim")

        for inv in stats.recent_investigations:
            status_color = "green" if inv.status == "completed" else "red" if inv.status == "error" else "yellow"
            recent_table.add_row(
                inv.id,
                inv.target,
                inv.target_type,
                f"[{status_color}]{inv.status}[/]",
                inv.created_at.strftime("%Y-%m-%d %H:%M")
            )

        console.print(recent_table)

    console.print("\nPressione [bold cyan]Enter[/] para voltar ao menu.")
    input()
