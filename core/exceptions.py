"""
core/exceptions.py — Exceções personalizadas do OSINT Fusion.

Todas as exceções do domínio derivam de OsintFusionError, permitindo
captura centralizada tanto na CLI quanto na API Web.
"""


class OsintFusionError(Exception):
    """Exceção base do OSINT Fusion."""


# ── Validação ────────────────────────────────────────────────────────────────

class ValidationError(OsintFusionError):
    """Alvo ou parâmetro inválido fornecido pelo usuário."""


class InvalidEmailError(ValidationError):
    """Endereço de e-mail com formato inválido."""


class InvalidUsernameError(ValidationError):
    """Username com caracteres não permitidos ou tamanho inválido."""


class InvalidDomainError(ValidationError):
    """Domínio com formato inválido ou caracteres perigosos."""


# ── Segurança ────────────────────────────────────────────────────────────────

class SecurityError(OsintFusionError):
    """Violação de política de segurança."""


class RootExecutionError(SecurityError):
    """Sistema iniciado como root sem necessidade técnica documentada."""


class CommandInjectionError(SecurityError):
    """Tentativa de injeção de comando detectada na entrada do usuário."""


class PathTraversalError(SecurityError):
    """Tentativa de path traversal detectada."""


# ── Ferramentas ──────────────────────────────────────────────────────────────

class ToolError(OsintFusionError):
    """Erro genérico relacionado a uma ferramenta OSINT."""


class ToolNotFoundError(ToolError):
    """Ferramenta não encontrada no sistema (não instalada)."""


class ToolNotImplementedError(ToolError):
    """Ferramenta sem suporte a automação via subprocess (ex.: Mr.Holmes)."""


class ToolTimeoutError(ToolError):
    """Ferramenta excedeu o tempo máximo de execução."""


class ToolExecutionError(ToolError):
    """Erro durante a execução da ferramenta (código de retorno != 0)."""


# ── Investigações ────────────────────────────────────────────────────────────

class InvestigationError(OsintFusionError):
    """Erro genérico de investigação."""


class InvestigationNotFoundError(InvestigationError):
    """Investigação não encontrada no banco de dados."""


class InvestigationAlreadyRunningError(InvestigationError):
    """Tentativa de iniciar investigação que já está em andamento."""


# ── Relatórios ───────────────────────────────────────────────────────────────

class ReportError(OsintFusionError):
    """Erro na geração de relatório PDF."""


# ── Configuração ─────────────────────────────────────────────────────────────

class ConfigError(OsintFusionError):
    """Erro de configuração do sistema."""
