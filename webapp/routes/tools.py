"""
webapp/routes/tools.py — Rotas para visualização e gerenciamento de ferramentas.
"""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates

from webapp.dependencies import RegistryDep

router = APIRouter(prefix="/tools", tags=["Tools"])
templates = Jinja2Templates(directory="webapp/templates")


@router.get("/", response_class=HTMLResponse)
async def tools_page(request: Request, registry: RegistryDep):
    """Página com a lista de ferramentas."""
    registry.refresh_all()
    tools = registry.all()
    return templates.TemplateResponse("tools.html", {
        "request": request,
        "tools": tools,
    })


@router.post("/api/toggle/{tool_id}")
async def toggle_tool_api(tool_id: str, registry: RegistryDep):
    """Ativa ou desativa uma ferramenta."""
    try:
        tool = registry.get(tool_id)
        registry.set_enabled(tool_id, not tool.enabled)
        return {"success": True, "enabled": not tool.enabled}
    except Exception as e:
        return JSONResponse(status_code=400, content={"success": False, "message": str(e)})
