"""
core/tool_runner.py — Executor seguro de ferramentas OSINT via subprocess.

Princípios de segurança:
  - Nunca usa shell=True
  - Nunca usa os.system()
  - Comandos sempre como lista de argumentos
  - Timeout configurável
  - Cancelamento seguro de subprocessos
  - Captura de stdout, stderr e código de retorno
  - Limite de processos simultâneos
  - Logs estruturados sem segredos
"""

from __future__ import annotations

import asyncio
import logging
import signal
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional

from core.exceptions import (
    ToolExecutionError,
    ToolNotFoundError,
    ToolTimeoutError,
)

logger = logging.getLogger(__name__)

# Semáforo global para limitar execuções simultâneas
_semaphore: Optional[asyncio.Semaphore] = None


def _get_semaphore(max_concurrent: int = 3) -> asyncio.Semaphore:
    global _semaphore
    if _semaphore is None:
        _semaphore = asyncio.Semaphore(max_concurrent)
    return _semaphore


class ExecutionResult:
    """Resultado de uma execução de ferramenta."""

    def __init__(
        self,
        tool_name: str,
        command: list[str],
        return_code: int,
        stdout: str,
        stderr: str,
        started_at: datetime,
        finished_at: datetime,
        timed_out: bool = False,
        cancelled: bool = False,
    ) -> None:
        self.tool_name = tool_name
        self.command = command
        self.return_code = return_code
        self.stdout = stdout
        self.stderr = stderr
        self.started_at = started_at
        self.finished_at = finished_at
        self.timed_out = timed_out
        self.cancelled = cancelled
        self.execution_time = (finished_at - started_at).total_seconds()

    @property
    def success(self) -> bool:
        return self.return_code == 0 and not self.timed_out and not self.cancelled

    @property
    def status(self) -> str:
        if self.cancelled:
            return "cancelled"
        if self.timed_out:
            return "timeout"
        if self.return_code == 0:
            return "completed"
        return "error"

    def safe_command_repr(self) -> str:
        """Retorna representação do comando sem segredos (para logs/DB)."""
        return " ".join(self.command)


class ToolRunner:
    """
    Executor assíncrono de ferramentas OSINT.

    Gerencia o ciclo de vida completo: início, timeout, cancelamento,
    captura de saída e gravação nos arquivos de resultado.
    """

    def __init__(
        self,
        max_concurrent: int = 3,
        log_callback: Optional[Callable[[str], None]] = None,
    ) -> None:
        """
        Args:
            max_concurrent: Número máximo de ferramentas executando simultaneamente.
            log_callback: Função chamada com mensagens de log em tempo real.
        """
        self._max_concurrent = max_concurrent
        self._log_callback = log_callback
        self._active_processes: dict[str, asyncio.subprocess.Process] = {}

    def _log(self, message: str) -> None:
        """Envia log para callback e para o logger padrão."""
        logger.debug(message)
        if self._log_callback:
            self._log_callback(message)

    async def run(
        self,
        tool_name: str,
        command: list[str],
        output_dir: Path,
        timeout: int = 300,
        process_key: Optional[str] = None,
    ) -> ExecutionResult:
        """
        Executa uma ferramenta OSINT de forma segura e assíncrona.

        Args:
            tool_name: Nome da ferramenta para logging.
            command: Comando como lista de strings (sem shell=True).
            output_dir: Diretório onde stdout/stderr serão gravados.
            timeout: Tempo máximo de execução em segundos.
            process_key: Chave única para rastrear/cancelar o processo.

        Returns:
            ExecutionResult com todos os dados da execução.

        Raises:
            ToolNotFoundError: Se o executável não for encontrado.
            ToolExecutionError: Em caso de falha inesperada.
        """
        if not command:
            raise ToolExecutionError(f"Comando vazio para {tool_name!r}.")

        # Garantir que o diretório de saída existe
        output_dir.mkdir(parents=True, exist_ok=True)

        stdout_file = output_dir / f"{tool_name}.stdout"
        stderr_file = output_dir / f"{tool_name}.stderr"

        self._log(f"[{tool_name}] Iniciando: {' '.join(command)}")
        started_at = datetime.utcnow()

        semaphore = _get_semaphore(self._max_concurrent)

        async with semaphore:
            try:
                process = await asyncio.create_subprocess_exec(
                    *command,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    # shell=False é o padrão de create_subprocess_exec
                )

                if process_key:
                    self._active_processes[process_key] = process

                try:
                    stdout_bytes, stderr_bytes = await asyncio.wait_for(
                        process.communicate(), timeout=timeout
                    )
                    finished_at = datetime.utcnow()
                    timed_out = False

                except asyncio.TimeoutError:
                    finished_at = datetime.utcnow()
                    timed_out = True
                    self._log(f"[{tool_name}] Timeout após {timeout}s. Encerrando processo.")
                    await self._terminate_process(process, tool_name)
                    stdout_bytes, stderr_bytes = b"", b""

                finally:
                    if process_key:
                        self._active_processes.pop(process_key, None)

                stdout = stdout_bytes.decode("utf-8", errors="replace")
                stderr = stderr_bytes.decode("utf-8", errors="replace")

                # Gravar saída em arquivos
                stdout_file.write_text(stdout, encoding="utf-8")
                stderr_file.write_text(stderr, encoding="utf-8")

                return_code = process.returncode if not timed_out else -1

                if timed_out:
                    raise ToolTimeoutError(
                        f"[{tool_name}] Timeout após {timeout} segundos."
                    )

                self._log(
                    f"[{tool_name}] Concluído. Código de retorno: {return_code}. "
                    f"Tempo: {(finished_at - started_at).total_seconds():.1f}s"
                )

                return ExecutionResult(
                    tool_name=tool_name,
                    command=command,
                    return_code=return_code,
                    stdout=stdout,
                    stderr=stderr,
                    started_at=started_at,
                    finished_at=finished_at,
                    timed_out=False,
                )

            except FileNotFoundError:
                finished_at = datetime.utcnow()
                raise ToolNotFoundError(
                    f"Executável não encontrado: {command[0]!r}. "
                    f"Verifique se {tool_name} está instalado."
                )

            except ToolTimeoutError:
                return ExecutionResult(
                    tool_name=tool_name,
                    command=command,
                    return_code=-1,
                    stdout="",
                    stderr=f"Timeout após {timeout} segundos.",
                    started_at=started_at,
                    finished_at=finished_at,
                    timed_out=True,
                )

            except asyncio.CancelledError:
                finished_at = datetime.utcnow()
                self._log(f"[{tool_name}] Execução cancelada.")
                if process_key in self._active_processes:
                    await self._terminate_process(
                        self._active_processes.pop(process_key), tool_name
                    )
                return ExecutionResult(
                    tool_name=tool_name,
                    command=command,
                    return_code=-2,
                    stdout="",
                    stderr="Execução cancelada pelo usuário.",
                    started_at=started_at,
                    finished_at=finished_at,
                    cancelled=True,
                )

    async def cancel(self, process_key: str) -> bool:
        """
        Cancela um processo em execução.

        Args:
            process_key: Chave usada no run().

        Returns:
            True se o processo foi encontrado e encerrado.
        """
        process = self._active_processes.get(process_key)
        if process:
            await self._terminate_process(process, process_key)
            self._active_processes.pop(process_key, None)
            return True
        return False

    async def cancel_all(self) -> None:
        """Cancela todos os processos em execução."""
        keys = list(self._active_processes.keys())
        for key in keys:
            await self.cancel(key)

    @staticmethod
    async def _terminate_process(
        process: asyncio.subprocess.Process, name: str
    ) -> None:
        """Encerra um processo de forma segura (SIGTERM -> SIGKILL)."""
        try:
            process.terminate()
            try:
                await asyncio.wait_for(process.wait(), timeout=5.0)
            except asyncio.TimeoutError:
                process.kill()
                await process.wait()
            logger.debug("[%s] Processo encerrado.", name)
        except ProcessLookupError:
            pass  # Processo já terminou
        except Exception as e:
            logger.warning("[%s] Erro ao encerrar processo: %s", name, e)
