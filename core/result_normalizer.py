"""
core/result_normalizer.py — Normalização de saídas das ferramentas OSINT.

Cada ferramenta produz saída em formato diferente. Este módulo contém
parsers individuais que transformam as saídas brutas no formato normalizado
comum do OSINT Fusion.

IMPORTANTE: Nunca classificar automaticamente um resultado como 'confirmed'
quando a ferramenta fornece apenas um indício. Usar 'possible', 'found',
'not_found' ou 'unknown'.
"""

from __future__ import annotations

import csv
import json
import logging
import re
from pathlib import Path
from typing import Any

from core.schemas import FindingSchema

logger = logging.getLogger(__name__)


def _safe_parse_json(text: str) -> Any:
    """Tenta parsear JSON; retorna None em caso de erro."""
    try:
        return json.loads(text)
    except (json.JSONDecodeError, ValueError):
        return None


# ── Parsers individuais ───────────────────────────────────────────────────────

def parse_sherlock(stdout: str, output_dir: Path) -> list[FindingSchema]:
    """
    Parseia a saída do Sherlock.

    Sherlock produz linhas no formato:
        [+] Platform: https://platform.com/username
        [-] Platform: Not Found!

    Também suporta arquivo CSV se disponível.
    """
    findings: list[FindingSchema] = []

    # Tentar arquivo CSV primeiro (mais confiável)
    csv_files = list(output_dir.glob("*.csv"))
    if csv_files:
        try:
            with csv_files[0].open("r", encoding="utf-8", newline="") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    name = row.get("name", "").strip()
                    url = row.get("url_user", row.get("url", "")).strip()
                    if name and url:
                        findings.append(FindingSchema(
                            finding_type="possible_account",
                            value=name,
                            source="Sherlock",
                            status="possible",
                            confidence="medium",
                            metadata={"url": url},
                        ))
            return findings
        except Exception as e:
            logger.warning("Erro ao parsear CSV do Sherlock: %s", e)

    # Fallback: parsear stdout
    for line in stdout.splitlines():
        line = line.strip()
        if line.startswith("[+]"):
            # Formato: [+] Nome: URL
            match = re.match(r'\[\+\]\s+(.+?):\s+(https?://\S+)', line)
            if match:
                platform = match.group(1).strip()
                url = match.group(2).strip()
                findings.append(FindingSchema(
                    finding_type="possible_account",
                    value=platform,
                    source="Sherlock",
                    status="possible",
                    confidence="medium",
                    metadata={"url": url},
                ))

    return findings


def parse_maigret(stdout: str, output_dir: Path) -> list[FindingSchema]:
    """
    Parseia a saída do Maigret em formato JSON.

    Maigret produz um arquivo JSON com estrutura de sites encontrados.
    """
    findings: list[FindingSchema] = []

    # Procurar arquivo JSON gerado
    json_files = list(output_dir.glob("*.json"))
    for jf in json_files:
        try:
            data = json.loads(jf.read_text(encoding="utf-8"))
            sites = data.get("sites", {})
            for site_name, site_data in sites.items():
                if isinstance(site_data, dict):
                    status = site_data.get("status", {})
                    status_id = status.get("id", "").lower() if isinstance(status, dict) else ""
                    if status_id == "claimed":
                        url = site_data.get("url_user", "")
                        findings.append(FindingSchema(
                            finding_type="possible_account",
                            value=site_name,
                            source="Maigret",
                            status="possible",
                            confidence="medium",
                            metadata={"url": url, "site_data": site_data},
                        ))
            break
        except Exception as e:
            logger.warning("Erro ao parsear JSON do Maigret (%s): %s", jf.name, e)

    # Fallback: stdout
    if not findings:
        for line in stdout.splitlines():
            if "[+]" in line or "Found" in line:
                findings.append(FindingSchema(
                    finding_type="possible_account",
                    value=line.strip(),
                    source="Maigret",
                    status="possible",
                    confidence="low",
                    metadata={},
                ))

    return findings


def parse_holehe(stdout: str, output_dir: Path) -> list[FindingSchema]:
    """
    Parseia a saída do Holehe.

    Holehe produz linhas no formato:
        [+] plataforma — conta existente
        [-] plataforma — não encontrada
        [x] plataforma — não existe

    Ou arquivo CSV com colunas: name, exists, emailrecovery, phoneNumber, others
    """
    findings: list[FindingSchema] = []

    # Tentar CSV
    csv_files = list(output_dir.glob("*.csv"))
    if csv_files:
        try:
            with csv_files[0].open("r", encoding="utf-8", newline="") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    name = row.get("name", "").strip()
                    exists = str(row.get("exists", "")).strip().lower()
                    if name and exists == "true":
                        findings.append(FindingSchema(
                            finding_type="possible_account",
                            value=name,
                            source="Holehe",
                            status="possible",
                            confidence="medium",
                            metadata={
                                "email_recovery": row.get("emailrecovery", ""),
                                "phone": row.get("phoneNumber", ""),
                            },
                        ))
            return findings
        except Exception as e:
            logger.warning("Erro ao parsear CSV do Holehe: %s", e)

    # Fallback: stdout
    for line in stdout.splitlines():
        line = line.strip()
        if line.startswith("[+]"):
            match = re.match(r'\[\+\]\s+(\S+)', line)
            if match:
                platform = match.group(1).strip()
                findings.append(FindingSchema(
                    finding_type="possible_account",
                    value=platform,
                    source="Holehe",
                    status="possible",
                    confidence="medium",
                    metadata={},
                ))

    return findings


def parse_theharvester(stdout: str, output_dir: Path) -> list[FindingSchema]:
    """
    Parseia a saída do theHarvester em JSON ou texto.
    """
    findings: list[FindingSchema] = []

    # Tentar JSON
    json_files = list(output_dir.glob("*.json"))
    for jf in json_files:
        try:
            data = json.loads(jf.read_text(encoding="utf-8"))
            # Emails
            for email in data.get("emails", []):
                if isinstance(email, str):
                    findings.append(FindingSchema(
                        finding_type="email",
                        value=email.strip(),
                        source="theHarvester",
                        status="found",
                        confidence="medium",
                        metadata={},
                    ))
            # Hosts/subdomínios
            for host in data.get("hosts", []):
                if isinstance(host, str):
                    findings.append(FindingSchema(
                        finding_type="subdomain",
                        value=host.strip(),
                        source="theHarvester",
                        status="found",
                        confidence="medium",
                        metadata={},
                    ))
            # IPs
            for ip in data.get("ips", []):
                if isinstance(ip, str):
                    findings.append(FindingSchema(
                        finding_type="ip_address",
                        value=ip.strip(),
                        source="theHarvester",
                        status="found",
                        confidence="medium",
                        metadata={},
                    ))
            break
        except Exception as e:
            logger.warning("Erro ao parsear JSON do theHarvester: %s", e)

    # Fallback: stdout com regex
    if not findings:
        email_pattern = re.compile(r'[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}')
        for match in email_pattern.finditer(stdout):
            findings.append(FindingSchema(
                finding_type="email",
                value=match.group().lower(),
                source="theHarvester",
                status="found",
                confidence="low",
                metadata={},
            ))

    return findings


def parse_subfinder(stdout: str, output_dir: Path) -> list[FindingSchema]:
    """
    Parseia a saída do Subfinder em JSONL ou texto simples.

    Subfinder com -oJ produz JSON Lines (um JSON por linha).
    """
    findings: list[FindingSchema] = []

    # Tentar arquivo JSONL
    jsonl_files = list(output_dir.glob("*.json")) + list(output_dir.glob("*.jsonl"))
    if jsonl_files:
        try:
            content = jsonl_files[0].read_text(encoding="utf-8")
            for line in content.splitlines():
                line = line.strip()
                if not line:
                    continue
                obj = _safe_parse_json(line)
                if obj and isinstance(obj, dict):
                    host = obj.get("host", "").strip()
                    source = obj.get("source", [])
                    if host:
                        findings.append(FindingSchema(
                            finding_type="subdomain",
                            value=host,
                            source="Subfinder",
                            status="found",
                            confidence="medium",
                            metadata={"source": source},
                        ))
                elif isinstance(obj, str) and obj:
                    findings.append(FindingSchema(
                        finding_type="subdomain",
                        value=obj,
                        source="Subfinder",
                        status="found",
                        confidence="medium",
                        metadata={},
                    ))
            return findings
        except Exception as e:
            logger.warning("Erro ao parsear JSONL do Subfinder: %s", e)

    # Fallback: stdout (um subdomínio por linha)
    for line in stdout.splitlines():
        line = line.strip()
        if line and "." in line and not line.startswith("["):
            findings.append(FindingSchema(
                finding_type="subdomain",
                value=line,
                source="Subfinder",
                status="found",
                confidence="medium",
                metadata={},
            ))

    return findings


def parse_mailaccess(stdout: str, output_dir: Path) -> list[FindingSchema]:
    """
    Parseia a saída do MailAccess em JSONL.

    MailAccess produz JSONL com achados estruturados.
    """
    findings: list[FindingSchema] = []

    jsonl_files = list(output_dir.glob("*.jsonl")) + list(output_dir.glob("*.json"))
    for jf in jsonl_files:
        try:
            content = jf.read_text(encoding="utf-8")
            for line in content.splitlines():
                line = line.strip()
                if not line:
                    continue
                obj = _safe_parse_json(line)
                if isinstance(obj, dict):
                    finding_type = obj.get("type", "generic_finding")
                    value = obj.get("value", obj.get("platform", str(obj)))
                    confidence_raw = obj.get("confidence", "unknown")
                    findings.append(FindingSchema(
                        finding_type=finding_type,
                        value=str(value),
                        source="MailAccess",
                        status="possible",
                        confidence=confidence_raw if confidence_raw in ("low", "medium", "high") else "unknown",
                        metadata=obj,
                    ))
            break
        except Exception as e:
            logger.warning("Erro ao parsear JSONL do MailAccess: %s", e)

    # Fallback: stdout
    if not findings:
        for line in stdout.splitlines():
            line = line.strip()
            if line and ("[+]" in line or "found" in line.lower()):
                findings.append(FindingSchema(
                    finding_type="generic_finding",
                    value=line,
                    source="MailAccess",
                    status="possible",
                    confidence="low",
                    metadata={},
                ))

    return findings


# ── Dispatcher principal ──────────────────────────────────────────────────────

_PARSERS = {
    "sherlock": parse_sherlock,
    "maigret": parse_maigret,
    "holehe": parse_holehe,
    "theharvester": parse_theharvester,
    "subfinder": parse_subfinder,
    "mailaccess": parse_mailaccess,
}


def normalize_output(
    tool_name: str,
    stdout: str,
    output_dir: Path,
) -> list[FindingSchema]:
    """
    Normaliza a saída de uma ferramenta para o formato comum.

    Args:
        tool_name: ID da ferramenta.
        stdout: Saída capturada do stdout.
        output_dir: Diretório com arquivos de saída da ferramenta.

    Returns:
        Lista de FindingSchema normalizados.
    """
    parser = _PARSERS.get(tool_name)
    if not parser:
        logger.warning("Nenhum parser disponível para: %s", tool_name)
        return []

    try:
        findings = parser(stdout, output_dir)
        # Deduplicar por (type, value, source)
        seen: set[tuple] = set()
        unique: list[FindingSchema] = []
        for f in findings:
            key = (f.finding_type, f.value.lower(), f.source)
            if key not in seen:
                seen.add(key)
                unique.append(f)
        logger.debug("[%s] %d achado(s) normalizados.", tool_name, len(unique))
        return unique
    except Exception as e:
        logger.error("Erro ao normalizar saída de %s: %s", tool_name, e, exc_info=True)
        return []


def consolidate_findings(
    all_findings: list[FindingSchema],
) -> list[FindingSchema]:
    """
    Consolida achados de múltiplas ferramentas removendo duplicatas e
    identificando achados conflitantes.

    Preserva a fonte original de cada achado.
    Não afirma vínculo de identidade sem evidência suficiente.

    Args:
        all_findings: Lista de achados de todas as ferramentas.

    Returns:
        Lista consolidada de achados únicos.
    """
    seen: dict[tuple, FindingSchema] = {}

    for finding in all_findings:
        key = (finding.finding_type, finding.value.lower())
        if key not in seen:
            seen[key] = finding
        else:
            # Achado já existe de outra fonte — eleva confiança
            existing = seen[key]
            if existing.source != finding.source:
                # Múltiplas fontes confirmam — eleva confiança (mas não marca como confirmado)
                confidence_order = {"unknown": 0, "low": 1, "medium": 2, "high": 3}
                if confidence_order.get(finding.confidence, 0) > confidence_order.get(existing.confidence, 0):
                    existing.confidence = finding.confidence
                # Registra fontes adicionais nos metadados
                sources = existing.metadata.get("additional_sources", [])
                if finding.source not in sources:
                    sources.append(finding.source)
                    existing.metadata["additional_sources"] = sources

    return list(seen.values())
