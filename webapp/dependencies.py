"""
webapp/dependencies.py — Injeção de dependências do FastAPI.
"""

from typing import Annotated

from fastapi import Depends, Request

from core.investigation_service import InvestigationService
from core.tool_registry import ToolRegistry, get_registry

# Registros e Serviços globais
# O InvestigationService precisa ser injetado nas rotas

def get_tool_registry() -> ToolRegistry:
    return get_registry()

def get_investigation_service(request: Request) -> InvestigationService:
    # A instância do serviço será armazenada no app state para acesso via request
    # ou podemos criá-la dinamicamente
    return request.app.state.investigation_service

RegistryDep = Annotated[ToolRegistry, Depends(get_tool_registry)]
ServiceDep = Annotated[InvestigationService, Depends(get_investigation_service)]
