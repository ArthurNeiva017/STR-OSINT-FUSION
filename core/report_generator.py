"""
core/report_generator.py — Geração de relatórios PDF com ReportLab.

Gera relatórios profissionais com:
  - Capa com metadados da investigação
  - Resumo executivo
  - Resultados por ferramenta
  - Achados consolidados em tabela
  - Seção de limitações e aviso legal
  - Informações técnicas e rodapé

IMPORTANTE: O PDF nunca inclui chaves de API, tokens ou credenciais.
"""

from __future__ import annotations

import hashlib
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

from core.models import Investigation, Report, ToolExecution
from core.schemas import FindingSchema

logger = logging.getLogger(__name__)

# ReportLab
try:
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import (
        HRFlowable,
        PageBreak,
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False
    logger.warning("ReportLab não instalado. Geração de PDF indisponível.")


# ── Paleta de cores ──────────────────────────────────────────────────────────

_COLOR_PRIMARY = colors.HexColor("#1a1a2e")
_COLOR_ACCENT = colors.HexColor("#e94560")
_COLOR_SECONDARY = colors.HexColor("#16213e")
_COLOR_LIGHT = colors.HexColor("#f5f5f5")
_COLOR_WHITE = colors.white
_COLOR_GREY = colors.HexColor("#888888")
_COLOR_SUCCESS = colors.HexColor("#27ae60")
_COLOR_WARNING = colors.HexColor("#f39c12")
_COLOR_ERROR = colors.HexColor("#e74c3c")


def _get_status_color(status: str) -> object:
    if status in ("completed", "found"):
        return _COLOR_SUCCESS
    elif status in ("error", "timeout"):
        return _COLOR_ERROR
    elif status in ("running", "possible"):
        return _COLOR_WARNING
    return _COLOR_GREY


# ── Estilos ───────────────────────────────────────────────────────────────────

def _build_styles() -> dict:
    base = getSampleStyleSheet()
    styles = {
        "title": ParagraphStyle(
            "Title",
            parent=base["Title"],
            fontSize=28,
            textColor=_COLOR_WHITE,
            alignment=TA_CENTER,
            spaceAfter=6,
        ),
        "subtitle": ParagraphStyle(
            "Subtitle",
            fontSize=14,
            textColor=_COLOR_ACCENT,
            alignment=TA_CENTER,
            spaceAfter=4,
        ),
        "heading1": ParagraphStyle(
            "Heading1",
            fontSize=16,
            textColor=_COLOR_PRIMARY,
            fontName="Helvetica-Bold",
            spaceBefore=12,
            spaceAfter=6,
        ),
        "heading2": ParagraphStyle(
            "Heading2",
            fontSize=13,
            textColor=_COLOR_SECONDARY,
            fontName="Helvetica-Bold",
            spaceBefore=8,
            spaceAfter=4,
        ),
        "body": ParagraphStyle(
            "Body",
            fontSize=10,
            textColor=colors.black,
            spaceAfter=4,
        ),
        "caption": ParagraphStyle(
            "Caption",
            fontSize=8,
            textColor=_COLOR_GREY,
            alignment=TA_CENTER,
        ),
        "footer": ParagraphStyle(
            "Footer",
            fontSize=8,
            textColor=_COLOR_GREY,
            alignment=TA_CENTER,
        ),
        "cover_meta": ParagraphStyle(
            "CoverMeta",
            fontSize=11,
            textColor=_COLOR_LIGHT,
            alignment=TA_LEFT,
            spaceAfter=3,
        ),
        "limitation": ParagraphStyle(
            "Limitation",
            fontSize=9,
            textColor=colors.darkgrey,
            spaceAfter=3,
        ),
    }
    return styles


# ── Gerador principal ─────────────────────────────────────────────────────────

class ReportGenerator:
    """Gera relatórios PDF de investigações OSINT com ReportLab."""

    def generate(
        self,
        investigation: Investigation,
        tool_executions: list[ToolExecution],
        findings: list[FindingSchema],
        output_path: Path,
    ) -> Report:
        """
        Gera o relatório PDF e retorna o objeto Report.

        Args:
            investigation: Objeto Investigation com metadados.
            tool_executions: Execuções de ferramentas.
            findings: Achados consolidados.
            output_path: Caminho onde o PDF será salvo.

        Returns:
            Objeto Report com metadados do arquivo gerado.

        Raises:
            ImportError: Se ReportLab não estiver instalado.
            Exception: Em caso de erro na geração.
        """
        if not REPORTLAB_AVAILABLE:
            raise ImportError(
                "ReportLab não está instalado. Execute: pip install reportlab"
            )

        output_path.parent.mkdir(parents=True, exist_ok=True)
        styles = _build_styles()

        doc = SimpleDocTemplate(
            str(output_path),
            pagesize=A4,
            rightMargin=2 * cm,
            leftMargin=2 * cm,
            topMargin=2 * cm,
            bottomMargin=2 * cm,
            title=f"OSINT Fusion — {investigation.id}",
            author="OSINT Fusion",
            subject=f"Investigação OSINT: {investigation.target}",
        )

        story = []

        # 1. Capa
        story.extend(self._build_cover(investigation, styles))
        story.append(PageBreak())

        # 2. Resumo executivo
        story.extend(self._build_executive_summary(investigation, tool_executions, findings, styles))
        story.append(PageBreak())

        # 3. Resultados por ferramenta
        story.extend(self._build_tool_results(tool_executions, findings, styles))
        story.append(PageBreak())

        # 4. Achados consolidados
        story.extend(self._build_consolidated_findings(findings, styles))
        story.append(PageBreak())

        # 5. Limitações
        story.extend(self._build_limitations(styles))
        story.append(PageBreak())

        # 6. Informações técnicas
        story.extend(self._build_technical_info(investigation, tool_executions, output_path, styles))

        doc.build(story, onFirstPage=self._add_footer, onLaterPages=self._add_footer)

        # Calcular hash e tamanho
        file_size = output_path.stat().st_size
        file_hash = self._hash_file(output_path)

        report = Report(
            investigation_id=investigation.id,
            file_path=str(output_path),
            generated_at=datetime.utcnow(),
            file_size=file_size,
            hash=file_hash,
        )

        logger.info("Relatório gerado: %s (%d bytes)", output_path, file_size)
        return report

    # ── Seções ────────────────────────────────────────────────────────────────

    def _build_cover(self, inv: Investigation, styles: dict) -> list:
        elements = []

        elements.append(Spacer(1, 3 * cm))
        elements.append(Paragraph("OSINT FUSION", styles["title"]))
        elements.append(Paragraph("Relatório de Investigação OSINT", styles["subtitle"]))
        elements.append(HRFlowable(width="100%", thickness=2, color=_COLOR_ACCENT))
        elements.append(Spacer(1, 1 * cm))

        meta_data = [
            ("ID da Investigação", inv.id),
            ("Alvo", inv.target),
            ("Tipo do Alvo", inv.target_type.upper()),
            ("Status", inv.status.upper()),
            ("Data de Início", _fmt_dt(inv.started_at)),
            ("Data de Término", _fmt_dt(inv.finished_at)),
            ("Descrição", inv.description or "—"),
        ]

        for label, value in meta_data:
            elements.append(
                Paragraph(f"<b>{label}:</b> {value}", styles["cover_meta"])
            )

        elements.append(Spacer(1, 2 * cm))
        elements.append(
            Paragraph(
                f"Gerado em: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}",
                styles["caption"],
            )
        )
        return elements

    def _build_executive_summary(
        self,
        inv: Investigation,
        executions: list[ToolExecution],
        findings: list[FindingSchema],
        styles: dict,
    ) -> list:
        elements = [Paragraph("Resumo Executivo", styles["heading1"])]
        elements.append(HRFlowable(width="100%", thickness=1, color=_COLOR_GREY))
        elements.append(Spacer(1, 0.3 * cm))

        completed = sum(1 for e in executions if e.status == "completed")
        errors = sum(1 for e in executions if e.status == "error")
        duration = inv.duration_seconds

        summary_rows = [
            ["Ferramentas utilizadas", str(len(executions))],
            ["Ferramentas concluídas", str(completed)],
            ["Ferramentas com erro", str(errors)],
            ["Total de achados", str(len(findings))],
            ["Duração total", f"{duration:.1f}s" if duration else "—"],
        ]

        table = Table(summary_rows, colWidths=[8 * cm, 8 * cm])
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), _COLOR_LIGHT),
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
            ("PADDING", (0, 0), (-1, -1), 6),
        ]))
        elements.append(table)
        elements.append(Spacer(1, 0.5 * cm))

        elements.append(Paragraph(
            "Este relatório apresenta os resultados de uma investigação OSINT automatizada. "
            "Os dados foram coletados de fontes públicas. Resultados automatizados devem ser "
            "validados por um analista antes de qualquer uso formal.",
            styles["body"],
        ))

        return elements

    def _build_tool_results(
        self,
        executions: list[ToolExecution],
        findings: list[FindingSchema],
        styles: dict,
    ) -> list:
        elements = [Paragraph("Resultados por Ferramenta", styles["heading1"])]
        elements.append(HRFlowable(width="100%", thickness=1, color=_COLOR_GREY))

        findings_by_tool: dict[str, list[FindingSchema]] = {}
        for f in findings:
            findings_by_tool.setdefault(f.source, []).append(f)

        for exec_ in executions:
            elements.append(Spacer(1, 0.5 * cm))
            elements.append(Paragraph(exec_.tool_name.title(), styles["heading2"]))

            info_rows = [
                ["Status", exec_.status],
                ["Código de retorno", str(exec_.return_code) if exec_.return_code is not None else "—"],
                ["Duração", f"{exec_.execution_time:.1f}s" if exec_.execution_time else "—"],
                ["Achados", str(len(findings_by_tool.get(exec_.tool_name, [])))],
            ]

            if exec_.error_message:
                info_rows.append(["Erro", exec_.error_message[:200]])

            t = Table(info_rows, colWidths=[5 * cm, 11 * cm])
            t.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (0, -1), _COLOR_LIGHT),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
                ("PADDING", (0, 0), (-1, -1), 4),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
            ]))
            elements.append(t)

            tool_findings = findings_by_tool.get(exec_.tool_name, [])
            if tool_findings:
                elements.append(Spacer(1, 0.2 * cm))
                elements.append(Paragraph("Achados:", styles["body"]))
                rows = [["Tipo", "Valor", "Status", "Confiança"]]
                for f in tool_findings[:50]:  # Limitar exibição
                    rows.append([f.finding_type, f.value[:60], f.status, f.confidence])
                ft = Table(rows, colWidths=[4 * cm, 8 * cm, 2.5 * cm, 2 * cm])
                ft.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), _COLOR_SECONDARY),
                    ("TEXTCOLOR", (0, 0), (-1, 0), _COLOR_WHITE),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.3, colors.lightgrey),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("PADDING", (0, 0), (-1, -1), 3),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, _COLOR_LIGHT]),
                ]))
                elements.append(ft)

        return elements

    def _build_consolidated_findings(
        self, findings: list[FindingSchema], styles: dict
    ) -> list:
        elements = [Paragraph("Achados Consolidados", styles["heading1"])]
        elements.append(HRFlowable(width="100%", thickness=1, color=_COLOR_GREY))
        elements.append(Spacer(1, 0.3 * cm))

        if not findings:
            elements.append(Paragraph("Nenhum achado encontrado.", styles["body"]))
            return elements

        rows = [["Tipo", "Valor", "Fonte", "Status", "Confiança"]]
        for f in findings:
            rows.append([
                f.finding_type,
                f.value[:50],
                f.source,
                f.status,
                f.confidence,
            ])

        t = Table(rows, colWidths=[3.5 * cm, 7 * cm, 3 * cm, 2.5 * cm, 2.5 * cm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), _COLOR_PRIMARY),
            ("TEXTCOLOR", (0, 0), (-1, 0), _COLOR_WHITE),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.3, colors.lightgrey),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("PADDING", (0, 0), (-1, -1), 4),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, _COLOR_LIGHT]),
        ]))
        elements.append(t)
        return elements

    def _build_limitations(self, styles: dict) -> list:
        elements = [Paragraph("Limitações e Aviso Legal", styles["heading1"])]
        elements.append(HRFlowable(width="100%", thickness=1, color=_COLOR_GREY))
        elements.append(Spacer(1, 0.3 * cm))

        limitations = [
            "Os dados apresentados neste relatório provêm exclusivamente de fontes públicas.",
            "Resultados automatizados podem conter falsos positivos e devem ser validados por um analista.",
            "A possível existência de uma conta em uma plataforma não comprova propriedade nem identidade.",
            "Este relatório não deve ser utilizado isoladamente como prova em processos legais.",
            "O OSINT Fusion é destinado exclusivamente a investigações autorizadas e atividades legítimas.",
            "O usuário é responsável pelo cumprimento das leis e termos de uso das fontes consultadas.",
        ]

        for item in limitations:
            elements.append(Paragraph(f"• {item}", styles["limitation"]))

        return elements

    def _build_technical_info(
        self,
        inv: Investigation,
        executions: list[ToolExecution],
        report_path: Path,
        styles: dict,
    ) -> list:
        elements = [Paragraph("Informações Técnicas", styles["heading1"])]
        elements.append(HRFlowable(width="100%", thickness=1, color=_COLOR_GREY))
        elements.append(Spacer(1, 0.3 * cm))

        rows = [
            ["ID da Investigação", inv.id],
            ["Data de coleta", _fmt_dt(inv.started_at)],
            ["Ferramentas executadas", str(len(executions))],
            ["Diretório de resultados", str(inv.result_directory or "—")],
            ["Arquivo do relatório", report_path.name],
            ["Gerado em", datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")],
        ]

        for exec_ in executions:
            rows.append([
                f"  {exec_.tool_name} — versão",
                "Verificar na tela de ferramentas",
            ])

        t = Table(rows, colWidths=[8 * cm, 8 * cm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), _COLOR_LIGHT),
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
            ("PADDING", (0, 0), (-1, -1), 5),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
        ]))
        elements.append(t)
        return elements

    @staticmethod
    def _add_footer(canvas, doc) -> None:
        """Adiciona rodapé a cada página."""
        canvas.saveState()
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(_COLOR_GREY)
        footer_text = (
            "Documento gerado pelo OSINT Fusion. "
            "Uso restrito a investigações autorizadas e fontes públicas."
        )
        canvas.drawCentredString(A4[0] / 2, 1 * cm, footer_text)
        page_num = f"Página {doc.page}"
        canvas.drawRightString(A4[0] - 2 * cm, 1 * cm, page_num)
        canvas.restoreState()

    @staticmethod
    def _hash_file(path: Path) -> str:
        h = hashlib.sha256()
        with path.open("rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(chunk)
        return h.hexdigest()


# ── Utilitários ───────────────────────────────────────────────────────────────

def _fmt_dt(dt: Optional[datetime]) -> str:
    if dt:
        return dt.strftime("%Y-%m-%d %H:%M:%S UTC")
    return "—"
