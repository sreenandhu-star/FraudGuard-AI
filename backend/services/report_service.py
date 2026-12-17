import html
from datetime import datetime, timedelta, timezone
from pathlib import Path
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from sqlalchemy import case, func

from backend.config import Config
from backend.extensions import db
from backend.models import Transaction


def _utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _report_filters(user_id: int, days: int | None = None, is_admin: bool = False):
    filters = []
    if not is_admin:
        filters.append(Transaction.user_id == user_id)
    if days and days > 0:
        cutoff = _utc_now() - timedelta(days=days)
        filters.append(Transaction.created_at >= cutoff)
    return filters


def generate_report(
    user_id: int,
    user_name: str,
    fmt: str = "pdf",
    days: int | None = None,
    is_admin: bool = False,
) -> dict:
    report_dir = Path(Config.REPORT_DIR)
    report_dir.mkdir(parents=True, exist_ok=True)

    filters = _report_filters(user_id, days=days, is_admin=is_admin)

    total_raw, fraud_raw, susp_raw, sum_raw = (
        db.session.query(
            func.count(Transaction.id),
            func.coalesce(func.sum(case((Transaction.risk_level == "HIGH", 1), else_=0)), 0),
            func.coalesce(func.sum(case((Transaction.risk_level == "MEDIUM", 1), else_=0)), 0),
            func.coalesce(func.sum(Transaction.transaction_amount), 0.0),
        )
        .filter(*filters)
        .one()
    )

    total = int(total_raw or 0)
    fraud_count = int(fraud_raw or 0)
    suspicious_count = int(susp_raw or 0)
    legit_count = total - fraud_count - suspicious_count
    fraud_rate = round((fraud_count / total) * 100, 2) if total else 0.0
    total_amount = round(float(sum_raw or 0.0), 2)

    stamp = _utc_now().strftime("%Y%m%d_%H%M%S")
    ext = "csv" if fmt == "csv" else "pdf"
    filename = f"u{user_id}_fraud_report_{stamp}.{ext}"
    filepath = report_dir / filename

    if ext == "csv":
        recent_rows = (
            Transaction.query.filter(*filters)
            .order_by(Transaction.created_at.desc())
            .limit(10000)
            .all()
        )
        rows = [t.to_dict() for t in recent_rows]
        cols = pd.Index([
            "transaction_id", "transaction_amount", "prediction",
            "prediction_label", "status_label", "fraud_probability",
            "confidence_pct", "risk_level", "created_at",
        ])
        df = pd.DataFrame(rows) if rows else pd.DataFrame(columns=cols)
        df.to_csv(filepath, index=False)
        included = len(rows)
    else:
        txns = (
            Transaction.query.filter(*filters)
            .order_by(Transaction.created_at.desc())
            .limit(50)
            .all()
        )
        doc = SimpleDocTemplate(str(filepath), pagesize=letter)
        styles = getSampleStyleSheet()
        elements = []

        elements.append(Paragraph("FraudGuard AI - Financial Fraud Detection Report", styles["Title"]))
        elements.append(Spacer(1, 8))
        safe_name = html.escape(user_name or "User")
        scope = "All System Transactions" if is_admin else f"User: {safe_name}"
        period = f"Last {days} days" if days else "All time"
        elements.append(
            Paragraph(
                f"Scope: {scope} | Period: {period} | Generated (UTC): {_utc_now().strftime('%Y-%m-%d %H:%M:%S')}",
                styles["Normal"],
            )
        )
        elements.append(Spacer(1, 14))

        summary_data = [
            ["Metric", "Value"],
            ["Total Transactions", f"{total:,}"],
            ["Fraudulent (High Risk)", f"{fraud_count:,}"],
            ["Suspicious (Medium Risk)", f"{suspicious_count:,}"],
            ["Legitimate (Low Risk)", f"{legit_count:,}"],
            ["High-Risk Fraud Rate", f"{fraud_rate}%"],
            ["Total Volume ($)", f"${total_amount:,.2f}"],
        ]
        summary_table = Table(summary_data, colWidths=[220, 220])
        summary_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),
            ("PADDING", (0, 0), (-1, -1), 6),
        ]))
        elements.append(summary_table)
        elements.append(Spacer(1, 18))

        elements.append(Paragraph("Recent Transactions (up to 50)", styles["Heading2"]))
        elements.append(Spacer(1, 6))

        if txns:
            rows_data = [["Transaction ID", "Amount ($)", "Status", "Prob (%)", "Risk", "Timestamp"]]
            for t in txns:
                d = t.to_dict()
                rows_data.append([
                    t.transaction_id,
                    f"{float(t.transaction_amount or 0.0):,.2f}",
                    d["status_label"],
                    f"{d['fraud_probability_pct']}%",
                    t.risk_level,
                    t.created_at.strftime("%Y-%m-%d %H:%M"),
                ])
            tx_table = Table(rows_data, colWidths=[115, 75, 70, 65, 65, 110])
            tx_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]))
            elements.append(tx_table)
        else:
            elements.append(Paragraph("No transactions found for the selected period.", styles["Normal"]))

        doc.build(elements)
        included = total

    return {
        "filename": filename,
        "format": ext.upper(),
        "size_bytes": filepath.stat().st_size,
        "transactions_included": included,
        "created_at": _utc_now().isoformat(),
    }


def list_reports(user_id: int, is_admin: bool = False) -> list[dict]:
    report_dir = Path(Config.REPORT_DIR)
    if not report_dir.exists():
        return []
    prefix = f"u{user_id}_"
    items = []
    files = [
        p for p in report_dir.iterdir()
        if p.is_file() and p.suffix.lower() in (".pdf", ".csv")
    ]
    for p in sorted(files, key=lambda x: x.stat().st_mtime, reverse=True):
        if not is_admin and not p.name.startswith(prefix):
            continue
        stat = p.stat()
        items.append({
            "filename": p.name,
            "format": p.suffix.lstrip(".").upper(),
            "size_bytes": stat.st_size,
            "created_at": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).replace(tzinfo=None).isoformat(),
        })
    return items


def resolve_report_path(filename: str, user_id: int, is_admin: bool = False) -> Path | None:
    report_dir = Path(Config.REPORT_DIR).resolve()
    safe_name = Path(filename).name
    if safe_name != filename:
        return None
    if not is_admin and not safe_name.startswith(f"u{user_id}_"):
        return None
    target = (report_dir / safe_name).resolve()
    if target.parent != report_dir or not target.is_file():
        return None
    return target
