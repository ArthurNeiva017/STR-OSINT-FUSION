"""
core/investigation_service.py — Serviço principal de orquestração de investigações.

Ponto de entrada único para CLI e Web. Coordena:
  - Criação e persistência de investigações
  - Execução sequencial/paralela das ferramentas
  - Normalização e consolidação de resultados
  - Publicação de eventos via WebSocket
  - Geração de relatórios PDF
"""

from __future__ import annotations

import asyncio
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import AsyncIterator, Callable, Optional

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from core.database import get_db, _get_session_factory
from core.exceptions import (
    InvestigationNotFoundError,
    ToolNotFoundError,
    ToolNotImplementedError,
)
from core.models import Finding, Investigation, Report, ToolExecution
from core.result_normalizer import consolidate_findings, normalize_output
from core.schemas import (
    DashboardStats,
    FindingSchema,
    InvestigationCreate,
    InvestigationDetail,
    InvestigationFilter,
    InvestigationSummary,
)
from core.tool_registry import ToolRegistry
from core.tool_runner import ToolRunner
from core.validator import validate_target

logger = logging.getLogger(__name__)

_RESULTS_BASE = Path("results")
_LOGS_BASE = Path("logs")


# ── Geração de ID ──────────────────────────────────────────────────────────────

async def _generate_investigation_id(session: AsyncSession) -> str:
    """Gera um ID único no formato INV-AAAAMMDD-NNN."""
    today = datetime.utcnow().strftime("%Y%m%d")
    prefix = f"INV-{today}-"

    # Conta investigações do dia
    result = await session.execute(
        select(func.count(Investigation.id)).where(
            Investigation.id.like(f"{prefix}%")
        )
    )
    count = (result.scalar() or 0) + 1
    candidate = f"{prefix}{count:03d}"

    # Garante unicidade mesmo com concorrência
    existing = await session.get(Investigation, candidate)
    while existing is not None:
        count += 1
        candidate = f"{prefix}{count:03d}"
        existing = await session.get(Investigation, candidate)

    return candidate


# ── Serviço ───────────────────────────────────────────────────────────────────

class InvestigationService:
    """
    Orquestrador central de investigações OSINT.

    Usado tanto pela CLI quanto pela API Web para garantir lógica única.
    """

    def __init__(
        self,
        registry: ToolRegistry,
        runner: Optional[ToolRunner] = None,
        event_callback: Optional[Callable[[str, dict], None]] = None,
    ) -> None:
        """
        Args:
            registry: Registro de ferramentas disponíveis.
            runner: Executor de ferramentas (criado automaticamente se None).
            event_callback: Função chamada com (event_type, data) para WebSocket.
        """
        self._registry = registry
        self._runner = runner or ToolRunner(max_concurrent=3, log_callback=self._log)
        self._event_callback = event_callback

    def _log(self, message: str) -> None:
        logger.info(message)
        if self._event_callback:
            self._event_callback("log", {"message": message})

    def _emit(self, investigation_id: str, event: str, data: dict) -> None:
        if self._event_callback:
            self._event_callback(event, {"investigation_id": investigation_id, **data})

    # ── Criação ───────────────────────────────────────────────────────────────

    async def create_investigation(
        self, data: InvestigationCreate
    ) -> InvestigationSummary:
        """
        Cria uma nova investigação no banco de dados.

        Valida o alvo antes de persistir.
        """
        # Validar alvo
        normalized_target = validate_target(data.target, data.target_type)

        factory = _get_session_factory()
        async with factory() as session:
            inv_id = await _generate_investigation_id(session)
            result_dir = _RESULTS_BASE / inv_id

            inv = Investigation(
                id=inv_id,
                target=normalized_target,
                target_type=data.target_type,
                description=data.description,
                status="pending",
                result_directory=str(result_dir),
            )
            session.add(inv)
            await session.commit()
            await session.refresh(inv)

            logger.info("Investigação criada: %s | Alvo: %s", inv_id, normalized_target)
            return InvestigationSummary.model_validate(inv)

    # ── Execução ──────────────────────────────────────────────────────────────

    async def run_investigation(
        self,
        investigation_id: str,
        tool_ids: list[str],
    ) -> InvestigationDetail:
        """
        Executa uma investigação completa.

        Args:
            investigation_id: ID da investigação a executar.
            tool_ids: Lista de IDs das ferramentas a usar.

        Returns:
            InvestigationDetail com todos os resultados.
        """
        factory = _get_session_factory()
        async with factory() as session:
            inv = await session.get(Investigation, investigation_id)
            if not inv:
                raise InvestigationNotFoundError(investigation_id)

            # Preparar diretórios
            result_dir = Path(inv.result_directory)
            raw_dir = result_dir / "raw"
            normalized_dir = result_dir / "normalized"
            logs_dir = result_dir / "logs"

            for d in (raw_dir, normalized_dir, logs_dir):
                d.mkdir(parents=True, exist_ok=True)

            # Atualizar status para running
            inv.status = "running"
            inv.started_at = datetime.utcnow()
            await session.commit()

            self._emit(investigation_id, "progress", {"status": "running", "tools": tool_ids})

            all_findings: list[FindingSchema] = []
            has_error = False

            for tool_id in tool_ids:
                tool_exec = await self._run_tool(
                    session=session,
                    investigation_id=investigation_id,
                    target=inv.target,
                    target_type=inv.target_type,
                    tool_id=tool_id,
                    raw_dir=raw_dir,
                    normalized_dir=normalized_dir,
                )
                # Salvar achados no DB
                if tool_exec.id is not None:
                    exec_findings = normalize_output(tool_id, "", raw_dir / tool_id)
                    all_findings.extend(exec_findings)
                    for f in exec_findings:
                        finding = Finding(
                            investigation_id=investigation_id,
                            tool_execution_id=tool_exec.id,
                            finding_type=f.finding_type,
                            value=f.value,
                            source=f.source,
                            status=f.status,
                            confidence=f.confidence,
                        )
                        finding.metadata = f.metadata
                        session.add(finding)

                if tool_exec.status == "error":
                    has_error = True

                await session.commit()

            # Salvar investigation.json
            consolidated = consolidate_findings(all_findings)
            self._save_investigation_json(inv, tool_ids, consolidated, result_dir)

            # Finalizar investigação
            inv.status = "error" if has_error else "completed"
            inv.finished_at = datetime.utcnow()
            await session.commit()

            self._emit(investigation_id, "complete", {
                "status": inv.status,
                "findings_count": len(consolidated),
            })

            logger.info(
                "Investigação %s finalizada: %s | %d achados",
                investigation_id, inv.status, len(consolidated)
            )

            return await self.get_investigation(investigation_id)

    async def _run_tool(
        self,
        session: AsyncSession,
        investigation_id: str,
        target: str,
        target_type: str,
        tool_id: str,
        raw_dir: Path,
        normalized_dir: Path,
    ) -> ToolExecution:
        """Executa uma ferramenta individual e persiste o resultado."""
        from modules import get_tool_module

        self._emit(investigation_id, "tool_start", {"tool": tool_id, "status": "running"})

        # Criar registro de execução
        tool_exec = ToolExecution(
            investigation_id=investigation_id,
            tool_name=tool_id,
            status="running",
            started_at=datetime.utcnow(),
        )
        session.add(tool_exec)
        await session.flush()  # Obtém o ID

        tool_output_dir = raw_dir / tool_id
        tool_output_dir.mkdir(parents=True, exist_ok=True)

        try:
            module = get_tool_module(tool_id)
            tool_info = self._registry.get(tool_id)

            command = module.build_command(
                target=target,
                target_type=target_type,
                output_dir=tool_output_dir,
            )

            tool_exec.command = " ".join(command)

            result = await self._runner.run(
                tool_name=tool_id,
                command=command,
                output_dir=tool_output_dir,
                timeout=tool_info.timeout,
                process_key=f"{investigation_id}:{tool_id}",
            )

            tool_exec.status = result.status
            tool_exec.return_code = result.return_code
            tool_exec.finished_at = result.finished_at
            tool_exec.execution_time = result.execution_time
            tool_exec.stdout_path = str(tool_output_dir / f"{tool_id}.stdout")
            tool_exec.stderr_path = str(tool_output_dir / f"{tool_id}.stderr")

            if not result.success and not result.timed_out and not result.cancelled:
                tool_exec.error_message = result.stderr[:2048] if result.stderr else None

        except (ToolNotFoundError, ToolNotImplementedError) as e:
            tool_exec.status = "error"
            tool_exec.error_message = str(e)
            tool_exec.finished_at = datetime.utcnow()
            logger.warning("[%s] %s", tool_id, e)

        except Exception as e:
            tool_exec.status = "error"
            tool_exec.error_message = str(e)[:2048]
            tool_exec.finished_at = datetime.utcnow()
            logger.error("[%s] Erro inesperado: %s", tool_id, e, exc_info=True)

        self._emit(investigation_id, "tool_done", {
            "tool": tool_id,
            "status": tool_exec.status,
        })

        return tool_exec

    # ── Consultas ─────────────────────────────────────────────────────────────

    async def get_investigation(self, investigation_id: str) -> InvestigationDetail:
        """Retorna detalhes completos de uma investigação."""
        factory = _get_session_factory()
        async with factory() as session:
            from sqlalchemy.orm import selectinload
            result = await session.execute(
                select(Investigation)
                .where(Investigation.id == investigation_id)
                .options(
                    selectinload(Investigation.tool_executions),
                    selectinload(Investigation.findings),
                )
            )
            inv = result.scalar_one_or_none()
            if not inv:
                raise InvestigationNotFoundError(investigation_id)
            return InvestigationDetail.model_validate(inv)

    async def list_investigations(
        self, filters: Optional[InvestigationFilter] = None
    ) -> list[InvestigationSummary]:
        """Lista investigações com filtros opcionais."""
        factory = _get_session_factory()
        async with factory() as session:
            query = select(Investigation).order_by(Investigation.created_at.desc())

            if filters:
                if filters.investigation_id:
                    query = query.where(Investigation.id.contains(filters.investigation_id))
                if filters.target:
                    query = query.where(Investigation.target.contains(filters.target))
                if filters.target_type:
                    query = query.where(Investigation.target_type == filters.target_type)
                if filters.status:
                    query = query.where(Investigation.status == filters.status)
                if filters.date_from:
                    query = query.where(Investigation.created_at >= filters.date_from)
                if filters.date_to:
                    query = query.where(Investigation.created_at <= filters.date_to)

                query = query.offset(filters.offset).limit(filters.limit)
            else:
                query = query.limit(50)

            result = await session.execute(query)
            investigations = result.scalars().all()
            return [InvestigationSummary.model_validate(inv) for inv in investigations]

    async def delete_investigation(self, investigation_id: str) -> None:
        """Exclui uma investigação e seus dados do banco."""
        factory = _get_session_factory()
        async with factory() as session:
            inv = await session.get(Investigation, investigation_id)
            if not inv:
                raise InvestigationNotFoundError(investigation_id)
            await session.delete(inv)
            await session.commit()
            logger.info("Investigação excluída: %s", investigation_id)

    async def cancel_investigation(self, investigation_id: str) -> None:
        """Cancela uma investigação em andamento."""
        # Cancela todos os processos associados
        keys_to_cancel = [
            key for key in self._runner._active_processes
            if key.startswith(f"{investigation_id}:")
        ]
        for key in keys_to_cancel:
            await self._runner.cancel(key)

        factory = _get_session_factory()
        async with factory() as session:
            inv = await session.get(Investigation, investigation_id)
            if inv and inv.status == "running":
                inv.status = "cancelled"
                inv.finished_at = datetime.utcnow()
                await session.commit()

    async def get_dashboard_stats(self) -> DashboardStats:
        """Retorna estatísticas para o dashboard."""
        factory = _get_session_factory()
        async with factory() as session:
            # Totais
            total_result = await session.execute(select(func.count(Investigation.id)))
            total = total_result.scalar() or 0

            completed_result = await session.execute(
                select(func.count(Investigation.id)).where(Investigation.status == "completed")
            )
            completed = completed_result.scalar() or 0

            errors_result = await session.execute(
                select(func.count(Investigation.id)).where(Investigation.status == "error")
            )
            errors = errors_result.scalar() or 0

            running_result = await session.execute(
                select(func.count(Investigation.id)).where(Investigation.status == "running")
            )
            running = running_result.scalar() or 0

            reports_result = await session.execute(select(func.count(Report.id)))
            reports = reports_result.scalar() or 0

            # Recentes
            recent_result = await session.execute(
                select(Investigation).order_by(Investigation.created_at.desc()).limit(5)
            )
            recent = [InvestigationSummary.model_validate(i) for i in recent_result.scalars()]

            # Por tipo
            by_type: dict[str, int] = {}
            for t in ("email", "username", "domain"):
                r = await session.execute(
                    select(func.count(Investigation.id)).where(Investigation.target_type == t)
                )
                by_type[t] = r.scalar() or 0

            tools_installed = sum(
                1 for t in self._registry.all() if t.installed
            )

            return DashboardStats(
                total_investigations=total,
                completed=completed,
                errors=errors,
                running=running,
                tools_installed=tools_installed,
                reports_generated=reports,
                by_target_type=by_type,
                recent_investigations=recent,
            )

    # ── Auxiliares ────────────────────────────────────────────────────────────

    def _save_investigation_json(
        self,
        inv: Investigation,
        tool_ids: list[str],
        findings: list[FindingSchema],
        result_dir: Path,
    ) -> None:
        """Salva o arquivo investigation.json com os dados consolidados."""
        data = {
            "investigation_id": inv.id,
            "target": inv.target,
            "target_type": inv.target_type,
            "description": inv.description,
            "status": inv.status,
            "started_at": inv.started_at.isoformat() if inv.started_at else None,
            "finished_at": inv.finished_at.isoformat() if inv.finished_at else None,
            "tools_used": tool_ids,
            "findings": [f.model_dump() for f in findings],
        }
        out_file = result_dir / "investigation.json"
        out_file.write_text(
            json.dumps(data, ensure_ascii=False, indent=2, default=str),
            encoding="utf-8",
        )
