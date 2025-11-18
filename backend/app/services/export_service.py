from typing import List, Dict, Any, Optional
from datetime import date, datetime
from pathlib import Path
import json
import os

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    Image, PageBreak
)
from reportlab.graphics.shapes import Drawing
from reportlab.graphics.charts.linecharts import HorizontalLineChart
from reportlab.graphics.charts.barcharts import VerticalBarChart
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.chart import LineChart, BarChart, Reference
from openpyxl.utils import get_column_letter
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.report import Report


class ExportService:
    """Service for exporting reports to PDF and Excel"""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.export_dir = Path(settings.EXPORT_DIR)
        self.export_dir.mkdir(parents=True, exist_ok=True)

    async def generate_pdf_report(
        self,
        report: Report,
        data: Dict[str, Any]
    ) -> str:
        """Generate a PDF report"""
        filename = f"report_{report.id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        filepath = self.export_dir / filename

        doc = SimpleDocTemplate(
            str(filepath),
            pagesize=letter,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=72
        )

        styles = getSampleStyleSheet()
        styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            spaceAfter=30,
            textColor=colors.HexColor('#2563eb')
        ))
        styles.add(ParagraphStyle(
            name='SectionTitle',
            parent=styles['Heading2'],
            fontSize=16,
            spaceBefore=20,
            spaceAfter=10,
            textColor=colors.HexColor('#1f2937')
        ))

        story = []

        # Title
        story.append(Paragraph(report.title, styles['CustomTitle']))
        story.append(Paragraph(
            f"Report Period: {report.start_date.strftime('%B %d, %Y')} - {report.end_date.strftime('%B %d, %Y')}",
            styles['Normal']
        ))
        story.append(Spacer(1, 20))

        # Executive Summary
        if data.get("overview"):
            story.append(Paragraph("Executive Summary", styles['SectionTitle']))
            overview = data["overview"]
            summary_data = [
                ["Metric", "Value", "Change"],
                ["Total Views", f"{overview.get('total_views', 0):,}", f"{overview.get('views_change', 0):+.1f}%"],
                ["Subscribers", f"{overview.get('total_subscribers', 0):,}", f"{overview.get('subscribers_change', 0):+.1f}%"],
                ["Engagement Rate", f"{overview.get('engagement_rate', 0):.2f}%", f"{overview.get('engagement_change', 0):+.1f}%"],
                ["Watch Time", f"{overview.get('watch_time_hours', 0):,.0f} hrs", ""]
            ]
            table = Table(summary_data, colWidths=[2.5*inch, 2*inch, 1.5*inch])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2563eb')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f3f4f6')),
                ('TEXTCOLOR', (0, 1), (-1, -1), colors.black),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 10),
                ('GRID', (0, 0), (-1, -1), 1, colors.white),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f9fafb')])
            ]))
            story.append(table)
            story.append(Spacer(1, 20))

        # Performance Chart
        if data.get("overview") and data["overview"].get("dates"):
            story.append(Paragraph("Performance Trend", styles['SectionTitle']))
            chart = self._create_line_chart(
                data["overview"]["dates"],
                data["overview"]["daily_views"],
                "Daily Views"
            )
            story.append(chart)
            story.append(Spacer(1, 20))

        # Top Content
        if data.get("top_content"):
            story.append(Paragraph("Top Performing Content", styles['SectionTitle']))
            content_data = [["Title", "Views", "Engagement"]]
            for content in data["top_content"][:10]:
                content_data.append([
                    content["title"][:40] + "..." if len(content["title"]) > 40 else content["title"],
                    f"{content['view_count']:,}",
                    f"{content['engagement_rate']:.2f}%"
                ])
            table = Table(content_data, colWidths=[3.5*inch, 1.25*inch, 1.25*inch])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2563eb')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey)
            ]))
            story.append(table)
            story.append(Spacer(1, 20))

        # AI Insights
        if data.get("ai_insights"):
            story.append(PageBreak())
            story.append(Paragraph("AI-Generated Insights", styles['SectionTitle']))
            for insight in data["ai_insights"][:5]:
                story.append(Paragraph(
                    f"<b>{insight['title']}</b>",
                    styles['Normal']
                ))
                story.append(Paragraph(insight['description'], styles['Normal']))
                if insight.get("ai_recommendation"):
                    story.append(Paragraph(
                        f"<i>Recommendation: {insight['ai_recommendation']}</i>",
                        styles['Normal']
                    ))
                story.append(Spacer(1, 10))

        # Recommendations
        if data.get("recommendations"):
            story.append(Paragraph("Recommendations", styles['SectionTitle']))
            for i, rec in enumerate(data["recommendations"], 1):
                story.append(Paragraph(
                    f"{i}. {rec}",
                    styles['Normal']
                ))
            story.append(Spacer(1, 20))

        # Footer
        story.append(Spacer(1, 30))
        story.append(Paragraph(
            f"Generated on {datetime.now().strftime('%B %d, %Y at %I:%M %p')}",
            styles['Normal']
        ))

        doc.build(story)

        return str(filepath)

    async def generate_excel_report(
        self,
        report: Report,
        data: Dict[str, Any]
    ) -> str:
        """Generate an Excel report"""
        filename = f"report_{report.id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        filepath = self.export_dir / filename

        wb = Workbook()

        # Overview sheet
        ws_overview = wb.active
        ws_overview.title = "Overview"
        self._style_overview_sheet(ws_overview, report, data.get("overview", {}))

        # Daily metrics sheet
        if data.get("overview") and data["overview"].get("dates"):
            ws_daily = wb.create_sheet("Daily Metrics")
            self._create_daily_metrics_sheet(ws_daily, data["overview"])

        # Content performance sheet
        if data.get("top_content"):
            ws_content = wb.create_sheet("Content Performance")
            self._create_content_sheet(ws_content, data["top_content"])

        # Insights sheet
        if data.get("ai_insights"):
            ws_insights = wb.create_sheet("AI Insights")
            self._create_insights_sheet(ws_insights, data["ai_insights"])

        # Demographics sheet
        if data.get("demographics"):
            ws_demo = wb.create_sheet("Demographics")
            self._create_demographics_sheet(ws_demo, data["demographics"])

        wb.save(filepath)

        return str(filepath)

    def _create_line_chart(
        self,
        labels: List[str],
        values: List[int],
        title: str
    ) -> Drawing:
        """Create a line chart for PDF"""
        drawing = Drawing(500, 200)
        chart = HorizontalLineChart()
        chart.x = 50
        chart.y = 50
        chart.height = 125
        chart.width = 400
        chart.data = [values]
        chart.categoryAxis.categoryNames = labels
        chart.categoryAxis.labels.boxAnchor = 'ne'
        chart.categoryAxis.labels.dx = -5
        chart.categoryAxis.labels.dy = -2
        chart.categoryAxis.labels.angle = 45
        chart.categoryAxis.labels.fontSize = 6
        chart.valueAxis.valueMin = 0
        chart.lines[0].strokeColor = colors.HexColor('#2563eb')
        chart.lines[0].strokeWidth = 2
        drawing.add(chart)
        return drawing

    def _style_overview_sheet(
        self,
        ws,
        report: Report,
        overview: Dict[str, Any]
    ) -> None:
        """Style the overview sheet"""
        # Title
        ws['A1'] = report.title
        ws['A1'].font = Font(size=20, bold=True, color='2563eb')
        ws.merge_cells('A1:D1')

        # Date range
        ws['A2'] = f"Period: {report.start_date.strftime('%Y-%m-%d')} to {report.end_date.strftime('%Y-%m-%d')}"
        ws.merge_cells('A2:D2')

        # Metrics
        header_fill = PatternFill(start_color='2563eb', end_color='2563eb', fill_type='solid')
        header_font = Font(color='FFFFFF', bold=True)

        metrics = [
            ("Metric", "Value", "Change", "Status"),
            ("Total Views", overview.get("total_views", 0), f"{overview.get('views_change', 0):+.1f}%", ""),
            ("Subscribers", overview.get("total_subscribers", 0), f"{overview.get('subscribers_change', 0):+.1f}%", ""),
            ("Engagement Rate", f"{overview.get('engagement_rate', 0):.2f}%", f"{overview.get('engagement_change', 0):+.1f}%", ""),
            ("Watch Time (hrs)", overview.get("watch_time_hours", 0), "", "")
        ]

        for row_idx, row_data in enumerate(metrics, start=4):
            for col_idx, value in enumerate(row_data, start=1):
                cell = ws.cell(row=row_idx, column=col_idx, value=value)
                if row_idx == 4:
                    cell.fill = header_fill
                    cell.font = header_font
                cell.alignment = Alignment(horizontal='center')

        # Adjust column widths
        ws.column_dimensions['A'].width = 20
        ws.column_dimensions['B'].width = 15
        ws.column_dimensions['C'].width = 15
        ws.column_dimensions['D'].width = 15

    def _create_daily_metrics_sheet(self, ws, overview: Dict[str, Any]) -> None:
        """Create daily metrics sheet with charts"""
        headers = ["Date", "Views", "Subscribers", "Engagement"]
        for col, header in enumerate(headers, start=1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = Font(bold=True)
            cell.fill = PatternFill(start_color='2563eb', end_color='2563eb', fill_type='solid')
            cell.font = Font(color='FFFFFF', bold=True)

        dates = overview.get("dates", [])
        views = overview.get("daily_views", [])
        subs = overview.get("daily_subscribers", [])
        engagement = overview.get("daily_engagement", [])

        for i, date in enumerate(dates):
            ws.cell(row=i+2, column=1, value=date)
            ws.cell(row=i+2, column=2, value=views[i] if i < len(views) else 0)
            ws.cell(row=i+2, column=3, value=subs[i] if i < len(subs) else 0)
            ws.cell(row=i+2, column=4, value=engagement[i] if i < len(engagement) else 0)

        # Add chart
        if dates:
            chart = LineChart()
            chart.title = "Daily Performance"
            chart.y_axis.title = "Count"
            chart.x_axis.title = "Date"

            data = Reference(ws, min_col=2, min_row=1, max_col=4, max_row=len(dates)+1)
            cats = Reference(ws, min_col=1, min_row=2, max_row=len(dates)+1)

            chart.add_data(data, titles_from_data=True)
            chart.set_categories(cats)
            ws.add_chart(chart, "F2")

    def _create_content_sheet(self, ws, content: List[Dict[str, Any]]) -> None:
        """Create content performance sheet"""
        headers = ["Title", "Views", "Likes", "Comments", "Shares", "Engagement Rate"]
        for col, header in enumerate(headers, start=1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = Font(bold=True, color='FFFFFF')
            cell.fill = PatternFill(start_color='2563eb', end_color='2563eb', fill_type='solid')

        for row_idx, item in enumerate(content, start=2):
            ws.cell(row=row_idx, column=1, value=item.get("title", ""))
            ws.cell(row=row_idx, column=2, value=item.get("view_count", 0))
            ws.cell(row=row_idx, column=3, value=item.get("like_count", 0))
            ws.cell(row=row_idx, column=4, value=item.get("comment_count", 0))
            ws.cell(row=row_idx, column=5, value=item.get("share_count", 0))
            ws.cell(row=row_idx, column=6, value=f"{item.get('engagement_rate', 0):.2f}%")

        # Adjust column widths
        ws.column_dimensions['A'].width = 40
        for col in range(2, 7):
            ws.column_dimensions[get_column_letter(col)].width = 15

    def _create_insights_sheet(self, ws, insights: List[Dict[str, Any]]) -> None:
        """Create AI insights sheet"""
        headers = ["Type", "Title", "Description", "Priority", "Recommendation"]
        for col, header in enumerate(headers, start=1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = Font(bold=True, color='FFFFFF')
            cell.fill = PatternFill(start_color='2563eb', end_color='2563eb', fill_type='solid')

        for row_idx, insight in enumerate(insights, start=2):
            ws.cell(row=row_idx, column=1, value=str(insight.get("type", "")))
            ws.cell(row=row_idx, column=2, value=insight.get("title", ""))
            ws.cell(row=row_idx, column=3, value=insight.get("description", ""))
            ws.cell(row=row_idx, column=4, value=insight.get("priority", 5))
            ws.cell(row=row_idx, column=5, value=insight.get("ai_recommendation", ""))

        # Adjust column widths
        ws.column_dimensions['A'].width = 15
        ws.column_dimensions['B'].width = 30
        ws.column_dimensions['C'].width = 50
        ws.column_dimensions['D'].width = 10
        ws.column_dimensions['E'].width = 50

    def _create_demographics_sheet(self, ws, demographics: Dict[str, Any]) -> None:
        """Create demographics sheet"""
        row = 1

        # Age groups
        ws.cell(row=row, column=1, value="Age Groups")
        ws.cell(row=row, column=1).font = Font(bold=True, size=14)
        row += 1

        for age, pct in demographics.get("age_groups", {}).items():
            ws.cell(row=row, column=1, value=age)
            ws.cell(row=row, column=2, value=f"{pct}%")
            row += 1

        row += 1

        # Gender
        ws.cell(row=row, column=1, value="Gender Distribution")
        ws.cell(row=row, column=1).font = Font(bold=True, size=14)
        row += 1

        for gender, pct in demographics.get("gender_distribution", {}).items():
            ws.cell(row=row, column=1, value=gender)
            ws.cell(row=row, column=2, value=f"{pct}%")
            row += 1

        row += 1

        # Top Countries
        ws.cell(row=row, column=1, value="Top Countries")
        ws.cell(row=row, column=1).font = Font(bold=True, size=14)
        row += 1

        for country, pct in demographics.get("top_countries", {}).items():
            ws.cell(row=row, column=1, value=country)
            ws.cell(row=row, column=2, value=f"{pct}%")
            row += 1
