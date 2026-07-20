"""
core/schemas.py — Schemas Pydantic para validação e serialização.

Usados tanto pela API REST/WebSocket quanto pela CLI para garantir
consistência dos dados entre as duas interfaces.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


# ── Ferramentas ──────────────────────────────────────────────────────────────

class ToolInfo(BaseModel):
    """Informações de uma ferramenta registrada."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    category: str
    executable: str
    enabled: bool
    timeout: int
    supported_targets: list[str]
    output_formats: list[str]
    requires_api: bool
    api_optional: bool = False
    github: str
    license: str
    install_hint: str
    installed: bool = False
    version: Optional[str] = None
    executable_path: Optional[str] = None
    notes: Optional[str] = None


# ── Achados ──────────────────────────────────────────────────────────────────

class FindingSchema(BaseModel):
    """Schema de um achado normalizado."""

    model_config = ConfigDict(from_attributes=True)

    id: Optional[int] = None
    finding_type: str
    value: str
    source: str
    status: str = "unknown"
    confidence: str = "unknown"
    metadata: dict[str, Any] = Field(default_factory=dict)


# ── Execuções de Ferramenta ──────────────────────────────────────────────────

class ToolExecutionSchema(BaseModel):
    """Schema de execução de uma ferramenta."""

    model_config = ConfigDict(from_attributes=True)

    id: Optional[int] = None
    tool_name: str
    status: str
    command: Optional[str] = None
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    execution_time: Optional[float] = None
    return_code: Optional[int] = None
    error_message: Optional[str] = None
    findings: list[FindingSchema] = Field(default_factory=list)


# ── Investigações ────────────────────────────────────────────────────────────

class InvestigationCreate(BaseModel):
    """Dados para criar uma nova investigação."""

    target: str = Field(..., min_length=1, max_length=512)
    target_type: str = Field(..., pattern=r"^(email|username|domain)$")
    tools: list[str] = Field(..., min_length=1)
    description: Optional[str] = Field(None, max_length=1024)


class InvestigationSummary(BaseModel):
    """Resumo de uma investigação para listagens."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    target: str
    target_type: str
    description: Optional[str] = None
    status: str
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    created_at: datetime
    result_directory: Optional[str] = None
    report_path: Optional[str] = None
    duration_seconds: Optional[float] = None


class InvestigationDetail(InvestigationSummary):
    """Detalhes completos de uma investigação incluindo execuções e achados."""

    tool_executions: list[ToolExecutionSchema] = Field(default_factory=list)
    findings: list[FindingSchema] = Field(default_factory=list)


# ── Relatórios ───────────────────────────────────────────────────────────────

class ReportSchema(BaseModel):
    """Schema de um relatório gerado."""

    model_config = ConfigDict(from_attributes=True)

    id: Optional[int] = None
    investigation_id: str
    file_path: str
    generated_at: datetime
    file_size: Optional[int] = None
    hash: Optional[str] = None


# ── WebSocket ────────────────────────────────────────────────────────────────

class WSEvent(BaseModel):
    """Evento enviado via WebSocket para o frontend."""

    event: str
    """Tipo do evento: 'progress', 'tool_start', 'tool_done', 'log', 'complete', 'error'."""

    investigation_id: str
    data: dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# ── Respostas da API ──────────────────────────────────────────────────────────

class APIResponse(BaseModel):
    """Envelope genérico de resposta da API."""

    success: bool
    message: str
    data: Optional[Any] = None


class DashboardStats(BaseModel):
    """Estatísticas para o dashboard."""

    total_investigations: int = 0
    completed: int = 0
    errors: int = 0
    running: int = 0
    tools_installed: int = 0
    reports_generated: int = 0
    by_target_type: dict[str, int] = Field(default_factory=dict)
    recent_investigations: list[InvestigationSummary] = Field(default_factory=list)


# ── Filtros ───────────────────────────────────────────────────────────────────

class InvestigationFilter(BaseModel):
    """Filtros para busca no histórico."""

    investigation_id: Optional[str] = None
    target: Optional[str] = None
    target_type: Optional[str] = None
    status: Optional[str] = None
    tool: Optional[str] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    limit: int = Field(50, ge=1, le=500)
    offset: int = Field(0, ge=0)
