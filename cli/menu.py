"""
cli/menu.py — Menu principal da CLI do OSINT Fusion.
"""

from __future__ import annotations

import asyncio
import sys

import questionary

from cli.banner import print_banner
from cli.dashboard import show_dashboard
from cli.investigations import history, new_investigation
from cli.reports import generate_report_cli
from cli.tool_manager import manage_tools
from core.investigation_service import InvestigationService
from core.tool_registry import ToolRegistry


async def start_cli(service: InvestigationService, registry: ToolRegistry) -> None:
    """Inicia o loop principal da interface de linha de comando."""
    
    while True:
        print_banner()

        choices = [
            "1. Nova Investigação",
            "2. Dashboard",
            "3. Histórico de Investigações",
            "4. Gerenciar Ferramentas",
            "5. Gerar Relatório",
            "0. Voltar/Sair"
        ]

        action = questionary.select(
            "Selecione uma opção:",
            choices=choices
        ).ask()

        if not action or action.startswith("0"):
            break
            
        elif action.startswith("1"):
            await new_investigation(service, registry)
            
        elif action.startswith("2"):
            await show_dashboard(service)
            
        elif action.startswith("3"):
            await history(service)
            
        elif action.startswith("4"):
            manage_tools(registry)
            
        elif action.startswith("5"):
            await generate_report_cli(service)

    # Limpa a tela ao sair
    print("\033[H\033[J", end="")
