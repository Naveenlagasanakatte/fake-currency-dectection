"""Professional ReportLab PDF report generation."""

from pathlib import Path
from uuid import uuid4

import cv2
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table

from app.core.config import settings
from app.database.models import Scan


def generate_report(scan: Scan) -> Path:
    reports_dir = settings.upload_dir / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    report_path = reports_dir / f"{scan.scan_id}_{uuid4().hex}.pdf"

    styles = getSampleStyleSheet()
    document = SimpleDocTemplate(
        str(report_path),
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
    )
    story = [
        Paragraph("Indian Currency Intelligence System", styles["Title"]),
        Spacer(1, 8 * mm),
        Paragraph("Experimental Visual-Screening Report", styles["Heading2"]),
        Spacer(1, 4 * mm),
    ]

    analysis = scan.analysis
    fields = [
        ("Scan ID", scan.scan_id),
        ("Original filename", scan.original_filename),
        ("Media type", scan.media_type),
        ("Timestamp", str(scan.updated_at)),
        ("Detected denomination", scan.detected_denomination),
        ("Processing status", scan.processing_status),
        ("Processing duration", (
            f"{scan.processing_duration:.3f} seconds"
            if scan.processing_duration is not None
            else "Unavailable"
        )),
        ("Overall assessment", scan.overall_result or "Unavailable"),
    ]
    story.append(Table(fields, colWidths=[42 * mm, 120 * mm]))
    story.append(Spacer(1, 6 * mm))

    if analysis:
        story.append(Paragraph("Feature Results", styles["Heading2"]))
        table_rows = [["Feature", "Status", "Avg SSIM", "Max SSIM"]]
        for feature in analysis.features:
            table_rows.append([
                feature.feature_name,
                feature.feature_status,
                f"{feature.average_ssim:.3f}" if feature.average_ssim is not None else "-",
                f"{feature.maximum_ssim:.3f}" if feature.maximum_ssim is not None else "-",
            ])
        story.append(Table(table_rows, repeatRows=1, colWidths=[55 * mm, 38 * mm, 30 * mm, 30 * mm]))
        story.append(Spacer(1, 5 * mm))

        if analysis.result_metadata:
            pages = analysis.result_metadata.get("page_results")
            frames = analysis.result_metadata.get("frame_results")
            if pages:
                story.append(Paragraph("PDF Page Results", styles["Heading2"]))
                for page in pages:
                    story.append(Paragraph(
                        f"Page {page['page_number']}: "
                        f"{page['assessment']} "
                        f"({page['passed_features']} passed checks)",
                        styles["BodyText"],
                    ))
            if frames:
                story.append(Paragraph("Video Frame Results", styles["Heading2"]))
                for frame in frames:
                    story.append(Paragraph(
                        f"{frame['timestamp_seconds']:.2f}s: "
                        f"{frame['assessment']} "
                        f"({frame['passed_features']} passed checks)",
                        styles["BodyText"],
                    ))

    story.append(Spacer(1, 8 * mm))
    story.append(Paragraph(
        "Technical Limitation",
        styles["Heading2"],
    ))
    story.append(Paragraph(
        "This application is an experimental visual-screening tool. "
        "It does not officially authenticate banknotes and its similarity "
        "scores are not calibrated authenticity probabilities.",
        styles["BodyText"],
    ))
    document.build(story)
    return report_path
