import io
import json
import os
import uuid
from datetime import datetime

import pandas as pd
from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    send_file,
    session,
    url_for,
)
from mlxtend.frequent_patterns import apriori, association_rules


BASE_DIR = os.path.abspath(os.path.dirname(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
ALLOWED_EXTENSIONS = {"csv"}
MAX_CONTENT_LENGTH = 16 * 1024 * 1024

REQUIRED_COLUMNS = ["InvoiceNo", "Product", "Quantity", "CustomerID"]

app = Flask(__name__)
app.config["SECRET_KEY"] = "retail-customer-pattern-analysis"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

analysis_store = {}


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def normalize_columns(columns) -> list[str]:
    return [str(column).strip() for column in columns]


def clean_retail_data(dataframe: pd.DataFrame) -> pd.DataFrame:
    df = dataframe.copy()
    df.columns = normalize_columns(df.columns)

    missing_columns = set(REQUIRED_COLUMNS) - set(df.columns)
    if missing_columns:
        raise ValueError(
            f"CSV is missing required columns: {', '.join(sorted(missing_columns))}"
        )

    df = df[list(REQUIRED_COLUMNS)].copy()
    df["Product"] = df["Product"].astype(str).str.strip()
    df["InvoiceNo"] = df["InvoiceNo"].astype(str).str.strip()
    df["CustomerID"] = df["CustomerID"].astype(str).str.strip()
    df["Quantity"] = pd.to_numeric(df["Quantity"], errors="coerce")

    df = df.dropna(subset=["InvoiceNo", "Product", "Quantity", "CustomerID"])
    df = df[df["Product"] != ""]
    df = df[df["Quantity"] > 0]
    df = df.drop_duplicates()

    if df.empty:
        raise ValueError("No valid transactions remain after cleaning the dataset.")

    return df


def build_basket(df: pd.DataFrame) -> pd.DataFrame:
    basket = (
        df.assign(Present=1)
        .pivot_table(
            index="InvoiceNo",
            columns="Product",
            values="Present",
            aggfunc="max",
            fill_value=0,
        )
        .astype(bool)
    )

    if basket.empty:
        raise ValueError("Unable to generate basket data from the uploaded file.")

    return basket


def generate_insights(
    cleaned_df: pd.DataFrame,
    product_frequency: pd.DataFrame,
    rules_df: pd.DataFrame,
) -> list[str]:
    insights = []
    top_product = product_frequency.iloc[0]
    insights.append(
        f"Most frequently purchased product is {top_product['Product']} with "
        f"{int(top_product['PurchaseCount'])} purchases."
    )

    top_customer = (
        cleaned_df.groupby("CustomerID")["InvoiceNo"]
        .nunique()
        .sort_values(ascending=False)
        .reset_index(name="Orders")
        .iloc[0]
    )
    insights.append(
        f"Customer {top_customer['CustomerID']} placed the highest number of orders "
        f"({int(top_customer['Orders'])} invoices)."
    )

    if not rules_df.empty:
        best_rule = rules_df.sort_values(
            by=["lift", "confidence", "support"], ascending=False
        ).iloc[0]
        insights.append(
            f"Customers who buy {best_rule['antecedents']} also tend to buy "
            f"{best_rule['consequents']} "
            f"(confidence {best_rule['confidence']:.2f}, lift {best_rule['lift']:.2f})."
        )

        strongest_support = rules_df.sort_values(
            by=["support", "confidence"], ascending=False
        ).iloc[0]
        insights.append(
            f"The strongest high-volume bundle is {strongest_support['antecedents']} -> "
            f"{strongest_support['consequents']} with support {strongest_support['support']:.2f}."
        )
    else:
        insights.append(
            "No association rules were generated at the current threshold, so try a lower support value."
        )

    return insights


def serialize_dataframe(df: pd.DataFrame) -> list[dict]:
    return json.loads(df.to_json(orient="records"))


def analyze_transactions(df: pd.DataFrame, min_support: float) -> dict:
    product_frequency = (
        df.groupby("Product")["Quantity"]
        .sum()
        .sort_values(ascending=False)
        .reset_index(name="PurchaseCount")
    )

    top_products = product_frequency.head(10).copy()
    basket = build_basket(df)
    frequent_itemsets = apriori(basket, min_support=min_support, use_colnames=True)
    frequent_itemsets["itemset_size"] = frequent_itemsets["itemsets"].apply(len)

    if frequent_itemsets.empty:
        rules_df = pd.DataFrame(
            columns=[
                "antecedents",
                "consequents",
                "support",
                "confidence",
                "lift",
            ]
        )
    else:
        rules_df = association_rules(
            frequent_itemsets, metric="confidence", min_threshold=0.2
        )
        if rules_df.empty:
            rules_df = pd.DataFrame(
                columns=[
                    "antecedents",
                    "consequents",
                    "support",
                    "confidence",
                    "lift",
                ]
            )
        else:
            rules_df = rules_df[
                ["antecedents", "consequents", "support", "confidence", "lift"]
            ].copy()
            rules_df["antecedents"] = rules_df["antecedents"].apply(
                lambda items: ", ".join(sorted(list(items)))
            )
            rules_df["consequents"] = rules_df["consequents"].apply(
                lambda items: ", ".join(sorted(list(items)))
            )
            rules_df = rules_df.sort_values(
                by=["lift", "confidence", "support"], ascending=False
            )

    insights = generate_insights(df, product_frequency, rules_df)

    return {
        "summary": {
            "transactions": int(df["InvoiceNo"].nunique()),
            "products": int(df["Product"].nunique()),
            "customers": int(df["CustomerID"].nunique()),
            "records": int(len(df)),
            "min_support": min_support,
            "generated_at": datetime.now().strftime("%d %b %Y, %I:%M %p"),
        },
        "product_frequency": serialize_dataframe(product_frequency),
        "top_products": serialize_dataframe(top_products),
        "association_rules": serialize_dataframe(rules_df.round(4)),
        "insights": insights,
    }


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/upload")
def upload():
    return render_template("upload.html")


@app.route("/analyze", methods=["POST"])
def analyze():
    uploaded_file = request.files.get("dataset")
    min_support = request.form.get("min_support", "0.02").strip()

    if not uploaded_file or uploaded_file.filename == "":
        flash("Please choose a CSV file before starting the analysis.", "error")
        return redirect(url_for("upload"))

    if not allowed_file(uploaded_file.filename):
        flash("Invalid file format. Please upload a CSV file.", "error")
        return redirect(url_for("upload"))

    try:
        min_support_value = float(min_support)
        if min_support_value <= 0 or min_support_value > 1:
            raise ValueError
    except ValueError:
        flash("Support threshold must be a number between 0 and 1.", "error")
        return redirect(url_for("upload"))

    saved_filename = f"{uuid.uuid4().hex}_{uploaded_file.filename}"
    saved_path = os.path.join(app.config["UPLOAD_FOLDER"], saved_filename)
    uploaded_file.save(saved_path)

    try:
        raw_df = pd.read_csv(saved_path)
        cleaned_df = clean_retail_data(raw_df)
        analysis_results = analyze_transactions(cleaned_df, min_support_value)
    except Exception as exc:
        if os.path.exists(saved_path):
            os.remove(saved_path)
        flash(f"Analysis failed: {exc}", "error")
        return redirect(url_for("upload"))

    analysis_id = uuid.uuid4().hex
    analysis_store[analysis_id] = {
        "filename": uploaded_file.filename,
        "uploaded_path": saved_path,
        "results": analysis_results,
    }
    session["analysis_id"] = analysis_id

    return redirect(url_for("dashboard"))


@app.route("/dashboard")
def dashboard():
    analysis_id = session.get("analysis_id")
    if not analysis_id or analysis_id not in analysis_store:
        flash("Upload a dataset to view the dashboard.", "error")
        return redirect(url_for("upload"))

    analysis_entry = analysis_store[analysis_id]
    results = analysis_entry["results"]
    rules = results["association_rules"]
    product_filter_raw = request.args.get("product", "").strip()
    product_filter = product_filter_raw.lower()
    support_filter = request.args.get(
        "support", str(results["summary"]["min_support"])
    ).strip()

    try:
        support_threshold = float(support_filter)
    except ValueError:
        support_threshold = results["summary"]["min_support"]

    filtered_rules = [
        rule
        for rule in rules
        if rule["support"] >= support_threshold
        and (
            not product_filter
            or product_filter in rule["antecedents"].lower()
            or product_filter in rule["consequents"].lower()
        )
    ]

    return render_template(
        "dashboard.html",
        filename=analysis_entry["filename"],
        summary=results["summary"],
        top_products=results["top_products"],
        product_frequency=results["product_frequency"],
        association_rules=filtered_rules,
        all_rules=results["association_rules"],
        insights=results["insights"],
        product_filter=product_filter_raw,
        support_filter=support_threshold,
    )


@app.errorhandler(413)
def file_too_large(_error):
    flash("Uploaded file is too large. Please upload a CSV under 16 MB.", "error")
    return redirect(url_for("upload"))


@app.route("/download/<report_name>")
def download_report(report_name):
    analysis_id = session.get("analysis_id")
    if not analysis_id or analysis_id not in analysis_store:
        flash("There is no analysis available to download.", "error")
        return redirect(url_for("upload"))

    results = analysis_store[analysis_id]["results"]
    filename_map = {
        "products": ("product_frequency_report.csv", results["product_frequency"]),
        "rules": ("association_rules_report.csv", results["association_rules"]),
    }

    if report_name not in filename_map:
        flash("Requested report is not available.", "error")
        return redirect(url_for("dashboard"))

    filename, records = filename_map[report_name]
    buffer = io.StringIO()
    pd.DataFrame(records).to_csv(buffer, index=False)
    memory_file = io.BytesIO(buffer.getvalue().encode("utf-8"))
    memory_file.seek(0)

    return send_file(
        memory_file,
        mimetype="text/csv",
        as_attachment=True,
        download_name=filename,
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5050))
    app.run(debug=True, host="127.0.0.1", port=port)
