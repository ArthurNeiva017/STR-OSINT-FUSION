"""
core/models.py — Modelos SQLAlchemy para o banco de dados do OSINT Fusion.

Tabelas:
  - Investigation: metadados de cada investigação
  - ToolExecution: execução de cada ferramenta por investigação
  - Finding: achados individuais normalizados
  - Report: relatórios PDF gerados
"""

from __future__ import annotations

import json
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    """Base declarativa compartilhada por todos os modelos."""


class Investigation(Base):
    """Representa uma investigação OSINT completa."""

    __tablename__ = "investigations"

    id = Column(String(32), primary_key=True)
    """ID no formato INV-AAAAMMDD-NNN."""

    target = Column(String(512), nullable=False)
    """Alvo da investigação (e-mail, username ou domínio)."""

    target_type = Column(String(16), nullable=False)
    """Tipo do alvo: 'email', 'username' ou 'domain'."""

    description = Column(Text, nullable=True)
    """Descrição opcional fornecida pelo usuário."""

    status = Column(String(16), nullable=False, default="pending")
    """Status: 'pending', 'running', 'completed', 'error', 'cancelled'."""

    started_at = Column(DateTime, nullable=True)
    finished_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, default=func.now())
    updated_at = Column(DateTime, nullable=False, default=func.now(), onupdate=func.now())

    result_directory = Column(String(512), nullable=True)
    """Caminho relativo ao diretório de resultados desta investigação."""

    report_path = Column(String(512), nullable=True)
    """Caminho relativo ao PDF gerado (se existir)."""

    # Relacionamentos
    tool_executions: list[ToolExecution] = relationship(
        "ToolExecution",
        back_populates="investigation",
        cascade="all, delete-orphan",
    )
    findings: list[Finding] = relationship(
        "Finding",
        back_populates="investigation",
        cascade="all, delete-orphan",
    )
    reports: list[Report] = relationship(
        "Report",
        back_populates="investigation",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Investigation id={self.id!r} target={self.target!r} status={self.status!r}>"

    @property
    def duration_seconds(self) -> Optional[float]:
        """Duração em segundos (None se ainda não concluída)."""
        if self.started_at and self.finished_at:
            return (self.finished_at - self.started_at).total_seconds()
        return None


class ToolExecution(Base):
    """Representa a execução de uma ferramenta dentro de uma investigação."""

    __tablename__ = "tool_executions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    investigation_id = Column(
        String(32), ForeignKey("investigations.id", ondelete="CASCADE"), nullable=False
    )
    tool_name = Column(String(64), nullable=False)
    """Identificador da ferramenta (ex.: 'sherlock')."""

    status = Column(String(16), nullable=False, default="pending")
    """Status: 'pending', 'running', 'completed', 'error', 'timeout', 'cancelled'."""

    command = Column(Text, nullable=True)
    """Comando executado (sem segredos/chaves de API)."""

    started_at = Column(DateTime, nullable=True)
    finished_at = Column(DateTime, nullable=True)
    execution_time = Column(Float, nullable=True)
    """Duração em segundos."""

    return_code = Column(Integer, nullable=True)
    stdout_path = Column(String(512), nullable=True)
    stderr_path = Column(String(512), nullable=True)
    normalized_result_path = Column(String(512), nullable=True)
    error_message = Column(Text, nullable=True)

    # Relacionamentos
    investigation: Investigation = relationship("Investigation", back_populates="tool_executions")
    findings: list[Finding] = relationship(
        "Finding",
        back_populates="tool_execution",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return (
            f"<ToolExecution id={self.id} tool={self.tool_name!r} status={self.status!r}>"
        )


class Finding(Base):
    """Achado individual normalizado de uma ferramenta."""

    __tablename__ = "findings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    investigation_id = Column(
        String(32), ForeignKey("investigations.id", ondelete="CASCADE"), nullable=False
    )
    tool_execution_id = Column(
        Integer, ForeignKey("tool_executions.id", ondelete="CASCADE"), nullable=True
    )

    finding_type = Column(String(64), nullable=False)
    """Ex.: 'possible_account', 'email', 'subdomain', 'ip_address'."""

    value = Column(String(1024), nullable=False)
    """O valor encontrado (nome da plataforma, subdomínio, etc.)."""

    source = Column(String(64), nullable=False)
    """Ferramenta de origem."""

    status = Column(String(32), nullable=False, default="unknown")
    """Status do achado: 'found', 'not_found', 'possible', 'unknown'."""

    confidence = Column(String(16), nullable=False, default="unknown")
    """Nível de confiança: 'low', 'medium', 'high', 'unknown'."""

    _metadata_json = Column("metadata", Text, nullable=True)
    """Dados adicionais serializados em JSON."""

    # Relacionamentos
    investigation: Investigation = relationship("Investigation", back_populates="findings")
    tool_execution: ToolExecution = relationship("ToolExecution", back_populates="findings")

    @property
    def metadata(self) -> dict:
        if self._metadata_json:
            return json.loads(self._metadata_json)
        return {}

    @metadata.setter
    def metadata(self, value: dict) -> None:
        self._metadata_json = json.dumps(value, ensure_ascii=False)

    def __repr__(self) -> str:
        return f"<Finding id={self.id} type={self.finding_type!r} value={self.value!r}>"


class Report(Base):
    """Relatório PDF gerado para uma investigação."""

    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, autoincrement=True)
    investigation_id = Column(
        String(32), ForeignKey("investigations.id", ondelete="CASCADE"), nullable=False
    )
    file_path = Column(String(512), nullable=False)
    generated_at = Column(DateTime, nullable=False, default=func.now())
    file_size = Column(Integer, nullable=True)
    """Tamanho do arquivo em bytes."""

    hash = Column(String(64), nullable=True)
    """SHA-256 do arquivo PDF."""

    # Relacionamentos
    investigation: Investigation = relationship("Investigation", back_populates="reports")

    def __repr__(self) -> str:
        return f"<Report id={self.id} investigation={self.investigation_id!r}>"
