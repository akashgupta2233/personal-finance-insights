import csv
import io
import json
from collections import defaultdict
from datetime import date, datetime

from flask import (
    abort,
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    Response,
    send_file,
    url_for,
)
from flask_login import current_user, login_required
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

from app.db import execute, fetch_all, fetch_one


finance_bp = Blueprint("finance", __name__)


@finance_bp.route("/")
def index():
    return redirect(url_for("finance.dashboard"))


@finance_bp.route("/dashboard")
@login_required
def dashboard():
    transactions = _get_transactions(current_user.id)
    months = _recent_months(6)
    monthly_summary = _compute_monthly_summary(transactions, months)
    trend_labels = [datetime.strptime(m, "%Y-%m").strftime("%b %Y") for m in months]
    income_data = [monthly_summary[m]["income"] for m in months]
    expense_data = [monthly_summary[m]["expense"] for m in months]
    category_totals = _compute_category_totals(transactions)
    current_month = months[-1]
    monthly_expense = monthly_summary[current_month]["expense"]
    budget_limit = current_user.budget_limit or 0
    budget_alert = budget_limit > 0 and monthly_expense > budget_limit
    forecast = _forecast_expense(monthly_summary, months)
    return render_template(
        "dashboard.html",
        trend_labels=json.dumps(trend_labels),
        income_data=json.dumps(income_data),
        expense_data=json.dumps(expense_data),
        category_labels=json.dumps(list(category_totals.keys())),
        category_values=json.dumps(list(category_totals.values())),
        monthly_income=sum(income_data),
        monthly_expense=monthly_expense,
        budget_alert=budget_alert,
        budget_limit=budget_limit,
        forecast=forecast,
        category_totals=category_totals,
    )


@finance_bp.route("/transactions")
@login_required
def transactions():
    transactions = _get_transactions(current_user.id)
    default_date = date.today().isoformat()
    return render_template("transactions.html", transactions=transactions, default_date=default_date)


@finance_bp.route("/transactions/add", methods=["POST"])
@login_required
def add_transaction():
    errors = []
    transaction_type = request.form.get("transaction_type")
    amount = request.form.get("amount")
    category = request.form.get("category")
    transaction_date = request.form.get("transaction_date")
    description = request.form.get("description", "")

    if not transaction_type or transaction_type not in {"income", "expense"}:
        errors.append("Select income or expense.")
    try:
        amount_value = float(amount)
    except (TypeError, ValueError):
        errors.append("Enter a valid numeric amount.")
    else:
        if amount_value <= 0:
            errors.append("Amount must be greater than zero.")

    try:
        parsed_date = datetime.strptime(transaction_date, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        parsed_date = date.today()

    if not category:
        errors.append("Category is required.")

    if errors:
        for message in errors:
            flash(message, "danger")
        return redirect(url_for("finance.transactions"))

    execute(
        """
        INSERT INTO Transactions
        (user_id, transaction_type, amount, category, transaction_date, description)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            current_user.id,
            transaction_type,
            amount_value,
            category,
            parsed_date,
            description[:500],
        ),
    )
    flash("Transaction saved.", "success")
    return redirect(url_for("finance.transactions"))


@finance_bp.route("/transactions/edit/<int:tx_id>", methods=["GET", "POST"])
@login_required
def edit_transaction(tx_id):
    transaction = _fetch_transaction(tx_id)
    if not transaction:
        abort(404)
    if current_user.role != "admin" and transaction["user_id"] != current_user.id:
        abort(403)

    if request.method == "POST":
        transaction_type = request.form.get("transaction_type")
        amount = request.form.get("amount")
        category = request.form.get("category")
        transaction_date = request.form.get("transaction_date")
        description = request.form.get("description", "")
        errors = []

        if transaction_type not in {"income", "expense"}:
            errors.append("Provide a valid transaction type.")
        try:
            amount_value = float(amount)
        except (TypeError, ValueError):
            errors.append("Provide a valid amount.")
        else:
            if amount_value <= 0:
                errors.append("Amount must be positive.")

        try:
            parsed_date = datetime.strptime(transaction_date, "%Y-%m-%d").date()
        except (TypeError, ValueError):
            errors.append("Enter a valid date in YYYY-MM-DD format.")

        if not category:
            errors.append("Category is required.")

        if errors:
            for message in errors:
                flash(message, "danger")
            return render_template("edit_transaction.html", transaction=transaction)

        execute(
            """
            UPDATE Transactions
            SET transaction_type = ?, amount = ?, category = ?, transaction_date = ?, description = ?
            WHERE id = ?
            """,
            (
                transaction_type,
                amount_value,
                category,
                parsed_date,
                description[:500],
                tx_id,
            ),
        )
        flash("Transaction updated.", "success")
        return redirect(url_for("finance.transactions"))

    return render_template("edit_transaction.html", transaction=transaction)


@finance_bp.route("/transactions/delete/<int:tx_id>", methods=["POST"])
@login_required
def delete_transaction(tx_id):
    transaction = _fetch_transaction(tx_id)
    if not transaction:
        abort(404)
    if current_user.role != "admin" and transaction["user_id"] != current_user.id:
        abort(403)

    execute("DELETE FROM Transactions WHERE id = ?", (tx_id,))
    flash("Transaction removed.", "info")
    return redirect(url_for("finance.transactions"))


@finance_bp.route("/export/csv")
@login_required
def export_csv():
    transactions = _get_transactions(current_user.id)
    si = io.StringIO()
    writer = csv.writer(si)
    writer.writerow(["Date", "Type", "Category", "Amount", "Description"])
    for tx in transactions:
        writer.writerow(
            [
                tx["transaction_date"],
                tx["transaction_type"],
                tx["category"],
                f"{tx['amount']:.2f}",
                tx.get("description", ""),
            ]
        )
    si.seek(0)
    return Response(
        si.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=transactions.csv"},
    )


@finance_bp.route("/export/pdf")
@login_required
def export_pdf():
    transactions = _get_transactions(current_user.id)
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=letter)
    pdf.setFont("Helvetica-Bold", 14)
    pdf.drawString(40, 750, f"Personal Finance Report - {current_user.username}")
    pdf.setFont("Helvetica", 11)
    pdf.drawString(40, 730, f"Generated on {datetime.now().strftime('%Y-%m-%d %H:%M')}" )
    y = 700
    pdf.setFont("Helvetica", 10)
    for tx in transactions[:40]:
        line = f"{tx['transaction_date']} | {tx['transaction_type']} | {tx['category']} | {tx['amount']:.2f}"
        pdf.drawString(40, y, line)
        y -= 14
        if y < 60:
            pdf.showPage()
            y = 750
    pdf.showPage()
    pdf.save()
    buffer.seek(0)
    return send_file(
        buffer,
        as_attachment=True,
        download_name="finance-report.pdf",
        mimetype="application/pdf",
    )


def _get_transactions(user_id):
    rows = fetch_all(
        """
        SELECT id, user_id, transaction_type, amount, category, transaction_date, description
        FROM Transactions
        WHERE user_id = ?
        ORDER BY transaction_date DESC
        """,
        (user_id,),
    )
    for row in rows:
        if isinstance(row.get("amount"), float):
            row["amount"] = float(row["amount"])
        elif row.get("amount") is not None:
            row["amount"] = float(row["amount"])
        row["transaction_date"] = (
            row["transaction_date"].strftime("%Y-%m-%d")
            if row.get("transaction_date")
            else ""
        )
    return rows


def _fetch_transaction(tx_id):
    transaction = fetch_one(
        """
        SELECT id, user_id, transaction_type, amount, category, transaction_date, description
        FROM Transactions
        WHERE id = ?
        """,
        (tx_id,),
    )
    if not transaction:
        return None
    if transaction.get("amount") is not None:
        transaction["amount"] = float(transaction["amount"])
    if transaction.get("transaction_date"):
        transaction["transaction_date"] = transaction["transaction_date"].strftime("%Y-%m-%d")  # type: ignore
    return transaction


def _recent_months(count):
    today = date.today()
    months = []
    for delta in range(count - 1, -1, -1):
        year = today.year
        month = today.month - delta
        while month <= 0:
            month += 12
            year -= 1
        months.append(f"{year}-{month:02d}")
    return months


def _compute_monthly_summary(transactions, months):
    summary = {month: {"income": 0.0, "expense": 0.0} for month in months}
    for tx in transactions:
        month_key = tx["transaction_date"][:7] if tx.get("transaction_date") else None
        if not month_key or month_key not in summary:
            continue
        amount = float(tx.get("amount") or 0)
        if tx["transaction_type"] == "income":
            summary[month_key]["income"] += amount
        else:
            summary[month_key]["expense"] += amount
    return summary


def _compute_category_totals(transactions):
    totals = defaultdict(float)
    for tx in transactions:
        if tx["transaction_type"] == "expense":
            totals[tx["category"]] += float(tx.get("amount") or 0)
    return dict(sorted(totals.items(), key=lambda item: item[1], reverse=True))


def _forecast_expense(summary, months):
    last_three = [summary[m]["expense"] for m in months if summary[m]["expense"] > 0]
    if not last_three:
        return 0.0
    window = last_three[-3:]
    return round(sum(window) / len(window), 2)
