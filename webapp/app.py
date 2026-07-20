"""
webapp/app.py — Instância principal da aplicação FastAPI.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from core.database import init_db
from core.investigation_service import InvestigationService
from core.tool_registry import get_registry
from webapp.routes import dashboard, investigations, reports, tools, websocket
from webapp.routes.websocket import manager


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Inicialização (startup)
    await init_db()
    
    registry = get_registry()
    
    # Callback para emitir eventos WebSocket
    def ws_callback(event: str, data: dict):
        import asyncio
        # Dispara broadcast de forma não bloqueante
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(manager.broadcast(event, data))
        except RuntimeError:
            pass

    app.state.investigation_service = InvestigationService(
        registry=registry,
        event_callback=ws_callback
    )
    
    yield
    
    # Encerramento (shutdown)
    # Cancela execuções em andamento
    await app.state.investigation_service._runner.cancel_all()


app = FastAPI(
    title="OSINT Fusion",
    description="Interface Web para o orquestrador de ferramentas OSINT.",
    version="1.0.0",
    docs_url=None,       # Desativado por padrão (segurança)
    redoc_url=None,      # Desativado por padrão
    lifespan=lifespan,
)

# Montagem de arquivos estáticos
app.mount("/static", StaticFiles(directory="webapp/static"), name="static")

# Registro de Rotas
app.include_router(dashboard.router)
app.include_router(investigations.router)
app.include_router(reports.router)
app.include_router(tools.router)
app.include_router(websocket.router)
