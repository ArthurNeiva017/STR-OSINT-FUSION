"""
webapp/routes/reports.py — Rotas para relatórios PDF.
"""

from pathlib import Path
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates

from core.report_generator import ReportGenerator, REPORTLAB_AVAILABLE
from webapp.dependencies import ServiceDep

router = APIRouter(prefix="/reports", tags=["Reports"])
templates = Jinja2Templates(directory="webapp/templates")


@router.get("/", response_class=HTMLResponse)
async def reports_page(request: Request, service: ServiceDep):
    """Página de listagem de relatórios (baseada em investigações concluídas)."""
    # Apenas para simplificar a demo, vamos listar as investigações que têm relatório
    from core.schemas import InvestigationFilter
    
    invs = await service.list_investigations(InvestigationFilter(limit=500))
    reports_list = [inv for inv in invs if inv.report_path]
    
    return templates.TemplateResponse("reports.html", {
        "request": request,
        "reports": reports_list,
        "reportlab_available": REPORTLAB_AVAILABLE,
    })


@router.post("/api/generate/{inv_id}")
async def generate_report_api(inv_id: str, service: ServiceDep):
    """Gera um PDF para uma investigação e atualiza o banco."""
    if not REPORTLAB_AVAILABLE:
        return JSONResponse(status_code=400, content={"success": False, "message": "ReportLab não instalado."})

    try:
        generator = ReportGenerator()
        
        # Obter os dados diretamente do banco (necessário instâncias, não apenas schemas)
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
            
            if not inv:
                raise HTTPException(status_code=404, detail="Investigação não encontrada")
                
            out_dir = Path(inv.result_directory) if inv.result_directory else Path("results") / inv.id
            out_path = out_dir / "report.pdf"
            
            from core.schemas import FindingSchema
            findings_schemas = [FindingSchema.model_validate(f) for f in inv.findings]
            
            report = generator.generate(inv, inv.tool_executions, findings_schemas, out_path)
            
            inv.report_path = str(out_path)
            await session.commit()
            
            return {"success": True, "message": "Relatório gerado com sucesso."}
            
    except Exception as e:
        return JSONResponse(status_code=500, content={"success": False, "message": str(e)})


@router.get("/download/{inv_id}")
async def download_report(inv_id: str, service: ServiceDep):
    """Faz o download do relatório PDF."""
    try:
        detail = await service.get_investigation(inv_id)
        if not detail.report_path or not Path(detail.report_path).exists():
            raise HTTPException(status_code=404, detail="Relatório não encontrado")
            
        return FileResponse(
            detail.report_path,
            filename=f"OSINT_Report_{inv_id}.pdf",
            media_type="application/pdf"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
