"""
cli/tool_manager.py — Gerenciamento de ferramentas na CLI.
"""

from __future__ import annotations

import questionary
from rich.table import Table

from cli.banner import console, print_error, print_header, print_success, print_warning
from core.tool_registry import ToolRegistry


def manage_tools(registry: ToolRegistry) -> None:
    """Menu de gerenciamento de ferramentas."""
    while True:
        print_header("Gerenciar Ferramentas")
        
        # Atualiza o status de instalação
        registry.refresh_all()
        
        tools = registry.all()
        
        table = Table(show_lines=True)
        table.add_column("Ferramenta", style="cyan bold")
        table.add_column("Categoria", style="magenta")
        table.add_column("Status", justify="center")
        table.add_column("Habilitada", justify="center")
        table.add_column("Versão", style="dim")

        for tool in tools:
            status_str = "[green]Instalada[/]" if tool.installed else "[red]Não instalada[/]"
            enabled_str = "[green]Sim[/]" if tool.enabled else "[yellow]Não[/]"
            version = tool.version or "—"
            
            table.add_row(
                tool.name,
                tool.category,
                status_str,
                enabled_str,
                version
            )

        console.print(table)
        console.print()

        choices = [
            "1. Habilitar/Desabilitar ferramenta",
            "2. Ver instruções de instalação",
            "3. Recarregar status",
            "0. Voltar"
        ]

        action = questionary.select(
            "O que deseja fazer?",
            choices=choices
        ).ask()

        if not action or action.startswith("0"):
            break

        elif action.startswith("1"):
            tool_choices = [
                questionary.Choice(f"{t.name} ({'Habilitada' if t.enabled else 'Desabilitada'})", value=t.id)
                for t in tools
            ]
            tool_id = questionary.select("Selecione a ferramenta:", choices=tool_choices).ask()
            if tool_id:
                tool = registry.get(tool_id)
                registry.set_enabled(tool_id, not tool.enabled)
                print_success(f"{tool.name} foi {'habilitada' if not tool.enabled else 'desabilitada'}.")
                input("Pressione Enter para continuar...")

        elif action.startswith("2"):
            tool_choices = [questionary.Choice(t.name, value=t.id) for t in tools]
            tool_id = questionary.select("De qual ferramenta?", choices=tool_choices).ask()
            if tool_id:
                tool = registry.get(tool_id)
                console.print(f"\n[bold cyan]Instruções para {tool.name}[/]")
                console.print(f"Repositório: [underline blue]{tool.github}[/]")
                console.print(f"\n[bold]Sugestão de instalação:[/]\n{tool.install_hint}")
                if tool.notes:
                    console.print(f"\n[bold yellow]Notas:[/] {tool.notes}")
                console.print("\n[dim](O OSINT Fusion não instala ferramentas automaticamente. Execute o comando acima no seu terminal.)[/]")
                input("\nPressione Enter para continuar...")
