"""
webapp/routes/dashboard.py — Rotas principais do dashboard e histórico.
"""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from core.schemas import InvestigationFilter
from webapp.dependencies import ServiceDep

router = APIRouter(tags=["Dashboard"])
templates = Jinja2Templates(directory="webapp/templates")


@router.get("/", response_class=HTMLResponse)
async def dashboard_page(request: Request, service: ServiceDep):
    """Página principal do Dashboard."""
    stats = await service.get_dashboard_stats()
    return templates.TemplateResponse("index.html", {
        "request": request,
        "stats": stats,
    })


@router.get("/history", response_class=HTMLResponse)
async def history_page(request: Request, service: ServiceDep):
    """Página do Histórico de investigações."""
    # Listar as últimas 500 para visualização na tabela
    invs = await service.list_investigations(InvestigationFilter(limit=500))
    return templates.TemplateResponse("history.html", {
        "request": request,
        "investigations": invs,
    })
