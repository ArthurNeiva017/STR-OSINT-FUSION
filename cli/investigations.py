"""
cli/investigations.py — Fluxos de investigação na CLI.
"""

from __future__ import annotations

import asyncio
from datetime import datetime

import questionary
from rich.table import Table

from cli.banner import console, print_error, print_header, print_success, print_warning
from core.exceptions import ValidationError
from core.investigation_service import InvestigationService
from core.schemas import InvestigationCreate, InvestigationFilter
from core.tool_registry import ToolRegistry


async def new_investigation(service: InvestigationService, registry: ToolRegistry) -> None:
    """Inicia uma nova investigação."""
    print_header("Nova Investigação")

    target_type = questionary.select(
        "Selecione o tipo de alvo:",
        choices=["email", "username", "domain"]
    ).ask()

    if not target_type:
        return

    target = questionary.text("Informe o alvo:").ask()
    if not target:
        return

    description = questionary.text("Descrição (opcional):").ask()

    # Filtra ferramentas compatíveis e instaladas
    registry.refresh_all()
    compatible_tools = registry.for_target_type(target_type)
    available_tools = [t for t in compatible_tools if t.installed]

    if not available_tools:
        print_warning(f"Nenhuma ferramenta instalada para o alvo '{target_type}'.")
        print_warning("Vá em 'Gerenciar ferramentas' para ver instruções de instalação.")
        input("\nPressione Enter para voltar...")
        return

    choices = [
        questionary.Choice(f"{t.name} (Tempo máx: {t.timeout}s)", value=t.id, checked=True)
        for t in available_tools
    ]

    selected_tools = questionary.checkbox(
        "Selecione as ferramentas para executar:",
        choices=choices
    ).ask()

    if not selected_tools:
        print_warning("Nenhuma ferramenta selecionada.")
        input("\nPressione Enter para voltar...")
        return

    # Confirmação
    console.print(f"\n[bold]Alvo:[/] {target} ({target_type})")
    console.print(f"[bold]Ferramentas:[/] {', '.join(selected_tools)}")
    
    if not questionary.confirm("Iniciar investigação agora?").ask():
        return

    # Cria a investigação
    try:
        inv = await service.create_investigation(
            InvestigationCreate(
                target=target,
                target_type=target_type,
                description=description,
                tools=selected_tools
            )
        )
    except ValidationError as e:
        print_error(str(e))
        input("\nPressione Enter para voltar...")
        return

    console.print(f"\n[bold green]Investigação criada:[/] {inv.id}")
    console.print("[cyan]Iniciando execução (isso pode demorar dependendo do timeout)...\n")

    # Hook para ver logs em tempo real na CLI (simplificado)
    def log_handler(event_type: str, data: dict):
        if event_type == "log":
            console.print(f"[dim]{data.get('message', '')}[/]")

    service._event_callback = log_handler

    try:
        with console.status(f"Executando {len(selected_tools)} ferramenta(s)..."):
            detail = await service.run_investigation(inv.id, selected_tools)

        print_header("Resultados da Investigação")
        console.print(f"[bold]ID:[/] {detail.id}")
        console.print(f"[bold]Alvo:[/] {detail.target}")
        console.print(f"[bold]Status:[/] {detail.status.upper()}")
        console.print(f"[bold]Total de Achados:[/] {len(detail.findings)}\n")

        if detail.findings:
            table = Table(title="Achados Consolidados")
            table.add_column("Tipo", style="cyan")
            table.add_column("Valor", style="white")
            table.add_column("Fonte", style="magenta")
            table.add_column("Confiança", style="yellow")

            for f in detail.findings[:20]:  # Mostrar até 20 na CLI
                table.add_row(f.finding_type, f.value, f.source, f.confidence)
            
            console.print(table)
            if len(detail.findings) > 20:
                console.print(f"[dim]... e mais {len(detail.findings) - 20} achados. Veja o relatório completo.[/]")
        else:
            console.print("[yellow]Nenhum achado retornado pelas ferramentas.[/]")

    except asyncio.CancelledError:
        print_warning("Execução cancelada.")
    except Exception as e:
        print_error(f"Erro durante execução: {e}")
    finally:
        service._event_callback = None
        input("\nPressione Enter para voltar ao menu...")


async def history(service: InvestigationService) -> None:
    """Exibe o histórico de investigações."""
    while True:
        print_header("Histórico de Investigações")
        
        with console.status("Carregando histórico..."):
            invs = await service.list_investigations(InvestigationFilter(limit=20))
            
        if not invs:
            print_warning("Nenhuma investigação encontrada.")
            input("\nPressione Enter para voltar...")
            return
            
        table = Table(show_lines=True)
        table.add_column("ID", style="cyan")
        table.add_column("Alvo", style="white")
        table.add_column("Tipo", style="dim")
        table.add_column("Status", justify="center")
        table.add_column("Data", justify="right")

        for inv in invs:
            status_color = "green" if inv.status == "completed" else "red" if inv.status == "error" else "yellow"
            table.add_row(
                inv.id,
                inv.target,
                inv.target_type,
                f"[{status_color}]{inv.status}[/]",
                inv.created_at.strftime("%Y-%m-%d %H:%M")
            )

        console.print(table)
        console.print()

        choices = [
            "1. Ver detalhes",
            "2. Excluir investigação",
            "0. Voltar"
        ]

        action = questionary.select("O que deseja fazer?", choices=choices).ask()

        if not action or action.startswith("0"):
            break
            
        elif action.startswith("1"):
            inv_id = questionary.text("Informe o ID da investigação:").ask()
            if inv_id:
                try:
                    detail = await service.get_investigation(inv_id)
                    console.print(f"\n[bold]Alvo:[/] {detail.target}")
                    console.print(f"[bold]Total Achados:[/] {len(detail.findings)}")
                    console.print(f"[bold]Diretório:[/] {detail.result_directory}")
                except Exception as e:
                    print_error(str(e))
                input("\nPressione Enter para continuar...")
                
        elif action.startswith("2"):
            inv_id = questionary.text("Informe o ID para excluir:").ask()
            if inv_id:
                if questionary.confirm(f"Tem certeza que deseja excluir {inv_id}?").ask():
                    try:
                        await service.delete_investigation(inv_id)
                        print_success("Excluída com sucesso.")
                    except Exception as e:
                        print_error(str(e))
                input("\nPressione Enter para continuar...")
