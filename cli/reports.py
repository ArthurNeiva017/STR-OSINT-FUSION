"""
cli/reports.py — Geração de relatórios na CLI.
"""

from __future__ import annotations

import asyncio
from pathlib import Path

import questionary

from cli.banner import console, print_error, print_header, print_success, print_warning
from core.investigation_service import InvestigationService
from core.report_generator import ReportGenerator, REPORTLAB_AVAILABLE


async def generate_report_cli(service: InvestigationService) -> None:
    """Gera um relatório PDF para uma investigação existente."""
    print_header("Geração de Relatórios")

    if not REPORTLAB_AVAILABLE:
        print_error("A biblioteca ReportLab não está instalada.")
        print_warning("Execute: pip install reportlab")
        input("\nPressione Enter para voltar...")
        return

    inv_id = questionary.text("Informe o ID da Investigação (ex: INV-...):").ask()
    if not inv_id:
        return

    with console.status(f"Carregando dados da investigação {inv_id}..."):
        try:
            detail = await service.get_investigation(inv_id)
        except Exception as e:
            print_error(f"Erro ao carregar investigação: {e}")
            input("\nPressione Enter para voltar...")
            return

    if detail.status not in ("completed", "error"):
        print_warning("A investigação ainda não foi concluída.")
        if not questionary.confirm("Gerar relatório mesmo assim?").ask():
            return

    # Preparar gerador
    generator = ReportGenerator()
    
    # Resolver caminho de saída
    out_dir = Path(detail.result_directory) if detail.result_directory else Path("results") / detail.id
    out_path = out_dir / "report.pdf"
    
    # O ReportGenerator precisa dos objetos originais, mas a API retorna schemas
    # Para o PDF, precisamos reconstruir instâncias vazias compatíveis ou adaptar
    # Como a CLI já tem o objeto do DB via get_investigation, vamos buscar as instâncias reais.
    
    with console.status("Gerando PDF..."):
        try:
            from core.database import _get_session_factory
            from core.models import Investigation
            from sqlalchemy.orm import selectinload
            from sqlalchemy import select
            
            factory = _get_session_factory()
            async with factory() as session:
                result = await session.execute(
                    select(Investigation)
                    .where(Investigation.id == inv_id)
                    .options(
                        selectinload(Investigation.tool_executions),
                        selectinload(Investigation.findings),
                    )
                )
                inv = result.scalar_one_or_none()
                
                if inv:
                    # Gera usando a classe
                    # Converter findings Model -> Schema
                    from core.schemas import FindingSchema
                    findings_schemas = [FindingSchema.model_validate(f) for f in inv.findings]
                    
                    report = generator.generate(inv, inv.tool_executions, findings_schemas, out_path)
                    
                    # Atualiza o caminho no banco
                    inv.report_path = str(out_path)
                    await session.commit()
                    
                    print_success(f"Relatório gerado em: {out_path.resolve()}")
                else:
                    print_error("Investigação não encontrada no banco.")
                    
        except Exception as e:
            print_error(f"Falha ao gerar relatório: {e}")

    input("\nPressione Enter para voltar...")
