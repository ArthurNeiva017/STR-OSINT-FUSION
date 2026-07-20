"""
webapp/routes/investigations.py — Rotas para as investigações OSINT.
"""

import asyncio
from fastapi import APIRouter, BackgroundTasks, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates

from core.schemas import InvestigationCreate, InvestigationFilter
from webapp.dependencies import RegistryDep, ServiceDep

router = APIRouter(prefix="/investigations", tags=["Investigations"])
templates = Jinja2Templates(directory="webapp/templates")


@router.get("/new", response_class=HTMLResponse)
async def new_investigation_page(request: Request, registry: RegistryDep):
    """Página de nova investigação."""
    registry.refresh_all()
    tools = registry.enabled()
    return templates.TemplateResponse("new_investigation.html", {
        "request": request,
        "tools": tools,
    })


@router.post("/api/create")
async def create_investigation_api(
    data: InvestigationCreate, 
    service: ServiceDep,
    background_tasks: BackgroundTasks
):
    """Endpoint API para criar e iniciar uma investigação."""
    try:
        inv = await service.create_investigation(data)
        
        # Inicia a execução em background
        background_tasks.add_task(
            service.run_investigation,
            inv.id,
            data.tools
        )
        
        return {"success": True, "message": "Investigação iniciada.", "data": {"id": inv.id}}
    except Exception as e:
        return JSONResponse(status_code=400, content={"success": False, "message": str(e)})


@router.get("/{inv_id}", response_class=HTMLResponse)
async def view_investigation(request: Request, inv_id: str, service: ServiceDep):
    """Página de detalhes de uma investigação."""
    try:
        detail = await service.get_investigation(inv_id)
        return templates.TemplateResponse("investigation_detail.html", {
            "request": request,
            "inv": detail,
        })
    except Exception:
        raise HTTPException(status_code=404, detail="Investigação não encontrada")


@router.post("/api/{inv_id}/cancel")
async def cancel_investigation_api(inv_id: str, service: ServiceDep):
    """Cancela uma investigação em andamento."""
    try:
        await service.cancel_investigation(inv_id)
        return {"success": True, "message": "Investigação cancelada."}
    except Exception as e:
        return JSONResponse(status_code=400, content={"success": False, "message": str(e)})


@router.delete("/api/{inv_id}")
async def delete_investigation_api(inv_id: str, service: ServiceDep):
    """Exclui uma investigação."""
    try:
        await service.delete_investigation(inv_id)
        return {"success": True, "message": "Investigação excluída."}
    except Exception as e:
        return JSONResponse(status_code=400, content={"success": False, "message": str(e)})
