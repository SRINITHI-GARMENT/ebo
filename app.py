from flask import Flask, render_template, request, redirect
import pandas as pd
from supabase import create_client

app = Flask(__name__)

# 🔴 UPDATE THESE
SUPABASE_URL = "https://oqgtwprtlkzxryypdnon.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9xZ3R3cHJ0bGt6eHJ5eXBkbm9uIiwicm9sZSI6ImFub24iLCJpYXQiOjE3Nzc2OTAwOTEsImV4cCI6MjA5MzI2NjA5MX0.rQsNAo3H9nz49WyeZhn7BQslHWyinZkkzI2GnNYuE4o"
TABLE = "stock"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

actual_df = None

# ───────── LOAD BASE DATA ─────────
def load_base():
    res = supabase.table(TABLE).select("*").execute()
    df = pd.DataFrame(res.data)
    if df.empty:
        return pd.DataFrame(columns=["ebo","product","color","size","base_qty"])
    df["base_qty"] = pd.to_numeric(df["base_qty"], errors="coerce").fillna(0)
    return df

# ───────── DASHBOARD ─────────
@app.route('/')
def dashboard():
    df = load_base()
    return render_template("dashboard.html",
        ebo=df["ebo"].nunique(),
        product=df["product"].nunique(),
        base=int(df["base_qty"].sum())
    )

# ───────── UPLOAD BASE ─────────
@app.route('/upload-base', methods=['POST'])
def upload_base():
    file = request.files['file']
    df = pd.read_excel(file)

    df.columns = [c.lower().strip() for c in df.columns]
    df = df.rename(columns={"actual_qty":"base_qty"})

    records = df.to_dict("records")

    supabase.table(TABLE).delete().neq("ebo","").execute()

    for i in range(0, len(records), 500):
        supabase.table(TABLE).insert(records[i:i+500]).execute()

    return redirect('/base')

# ───────── BASE PAGE ─────────
@app.route('/base')
def base():
    df = load_base()
    return render_template("base.html", data=df.to_dict("records"))

# ───────── UPLOAD ACTUAL ─────────
@app.route('/upload-actual', methods=['POST'])
def upload_actual():
    global actual_df
    file = request.files['file']
    actual_df = pd.read_excel(file)

    actual_df.columns = [c.lower().strip() for c in actual_df.columns]
    actual_df = actual_df.rename(columns={"actual qty":"actual_qty"})

    return redirect('/ebo')

# ───────── EBO REPORT ─────────
@app.route('/ebo')
def ebo():
    global actual_df
    df = load_base()

    if actual_df is None:
        return render_template("ebo.html", data=[])

    merged = df.merge(actual_df, on=["ebo","product","color","size"], how="left")
    merged["actual_qty"] = merged["actual_qty"].fillna(0)
    merged["required"] = merged["base_qty"] - merged["actual_qty"]

    return render_template("ebo.html", data=merged.to_dict("records"))

# ───────── PRODUCT REPORT ─────────
@app.route('/product')
def product():
    global actual_df
    df = load_base()

    if actual_df is None:
        return render_template("product.html", data=[])

    merged = df.merge(actual_df, on=["ebo","product","color","size"], how="left")
    merged["actual_qty"] = merged["actual_qty"].fillna(0)
    merged["required"] = merged["base_qty"] - merged["actual_qty"]

    return render_template("product.html", data=merged.to_dict("records"))

# ───────── EXCESS REPORT ─────────
@app.route('/excess')
def excess():
    global actual_df
    df = load_base()

    if actual_df is None:
        return render_template("excess.html", data=[])

    merged = df.merge(actual_df, on=["ebo","product","color","size"], how="left")
    merged["actual_qty"] = merged["actual_qty"].fillna(0)
    merged["excess_qty"] = merged["actual_qty"] - merged["base_qty"]

    result = merged[merged["excess_qty"] > 0]

    return render_template("excess.html", data=result.to_dict("records"))

if __name__ == "__main__":
    app.run(debug=True)