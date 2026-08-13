import pandas as pd
from flask import Blueprint, request, jsonify

from backend.database import get_db_connection
from ml.predict import predict_segment, predict_dataframe

api = Blueprint("api", __name__)


# =========================================================
# ADD CUSTOMER
# =========================================================
@api.route("/add-customer", methods=["POST"])
def add_customer():

    try:
        data = request.get_json(silent=True)

        if not data:
            return jsonify({
                "error": "No customer data received"
            }), 400

        name = str(data.get("name", "")).strip()

        if not name:
            return jsonify({
                "error": "Customer name is required"
            }), 400

        try:
            age = int(data.get("age"))
            income = float(data.get("income"))
            score = int(data.get("score"))
        except (TypeError, ValueError):
            return jsonify({
                "error": "Age, income and spending score must be valid numbers"
            }), 400

        if age < 18 or age > 100:
            return jsonify({
                "error": "Age must be between 18 and 100"
            }), 400

        if income < 0:
            return jsonify({
                "error": "Income cannot be negative"
            }), 400

        if score < 1 or score > 100:
            return jsonify({
                "error": "Spending score must be between 1 and 100"
            }), 400

        # ML prediction
        segment = predict_segment(
            age,
            income,
            score
        )

        # Save in database
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO customers
            (name, age, annual_income, spending_score, segment)
            VALUES (?, ?, ?, ?, ?)
        """, (
            name,
            age,
            income,
            score,
            segment
        ))

        conn.commit()

        customer_id = cursor.lastrowid

        conn.close()

        return jsonify({
            "message": "Customer added successfully",
            "id": customer_id,
            "name": name,
            "age": age,
            "annual_income": income,
            "spending_score": score,
            "segment": segment
        }), 201

    except Exception as e:

        print("ADD CUSTOMER ERROR:", e)

        return jsonify({
            "error": str(e)
        }), 500


# =========================================================
# GET CUSTOMERS
# =========================================================
@api.route("/customers", methods=["GET"])
def get_customers():

    try:

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT *
            FROM customers
            ORDER BY id DESC
        """)

        rows = cursor.fetchall()

        conn.close()

        customers = [dict(row) for row in rows]

        return jsonify(customers), 200

    except Exception as e:

        print("GET CUSTOMERS ERROR:", e)

        return jsonify({
            "error": str(e)
        }), 500


# =========================================================
# CLEAR CUSTOMERS
# =========================================================
@api.route("/clear-customers", methods=["DELETE"])
def clear_customers():

    try:

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("DELETE FROM customers")

        conn.commit()
        conn.close()

        return jsonify({
            "message": "All customer data cleared successfully"
        }), 200

    except Exception as e:

        print("CLEAR ERROR:", e)

        return jsonify({
            "error": str(e)
        }), 500


# =========================================================
# CSV UPLOAD + OLD ADD CUSTOMER COMPATIBILITY
# =========================================================
@api.route("/upload-csv", methods=["POST"])
def upload_csv():

    try:

        # -------------------------------------------------
        # IMPORTANT:
        # If old Add Customer frontend is calling
        # /api/upload-csv without a file, try to read
        # customer data and save it.
        # -------------------------------------------------

        if "file" not in request.files:

            # Try JSON data
            data = request.get_json(silent=True)

            if data:

                name = str(
                    data.get("name", "")
                ).strip()

                try:
                    age = int(data.get("age"))
                    income = float(data.get("income"))
                    score = int(data.get("score"))
                except (TypeError, ValueError):

                    return jsonify({
                        "error": "Invalid customer values"
                    }), 400

                if not name:
                    return jsonify({
                        "error": "Customer name is required"
                    }), 400

                if age < 18 or age > 100:
                    return jsonify({
                        "error": "Age must be between 18 and 100"
                    }), 400

                if income < 0:
                    return jsonify({
                        "error": "Income cannot be negative"
                    }), 400

                if score < 1 or score > 100:
                    return jsonify({
                        "error": "Spending score must be between 1 and 100"
                    }), 400

                # Predict segment
                segment = predict_segment(
                    age,
                    income,
                    score
                )

                # Save
                conn = get_db_connection()
                cursor = conn.cursor()

                cursor.execute("""
                    INSERT INTO customers
                    (name, age, annual_income, spending_score, segment)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    name,
                    age,
                    income,
                    score,
                    segment
                ))

                conn.commit()

                customer_id = cursor.lastrowid

                conn.close()

                return jsonify({
                    "message": "Customer added successfully",
                    "id": customer_id,
                    "name": name,
                    "age": age,
                    "annual_income": income,
                    "spending_score": score,
                    "segment": segment
                }), 201

            return jsonify({
                "error": "No file uploaded"
            }), 400


        # -------------------------------------------------
        # NORMAL CSV UPLOAD
        # -------------------------------------------------

        file = request.files["file"]

        if file.filename == "":
            return jsonify({
                "error": "No file selected"
            }), 400

        if not file.filename.lower().endswith(".csv"):
            return jsonify({
                "error": "Only CSV files are allowed"
            }), 400

        df = pd.read_csv(file)

        print("CSV columns:", list(df.columns))

        # Clean column names
        df.columns = (
            df.columns
            .str.strip()
            .str.replace(" ", "_")
        )

        # -------------------------------------------------
        # Column mapping
        # -------------------------------------------------

        mapping = {}

        if "age" in df.columns and "Age" not in df.columns:
            mapping["age"] = "Age"

        if "annual_income" in df.columns:
            mapping["annual_income"] = "Annual_Income"

        if "Annual_Income_k" in df.columns:
            mapping["Annual_Income_k"] = "Annual_Income"

        if "AnnualIncome" in df.columns:
            mapping["AnnualIncome"] = "Annual_Income"

        if "spending_score" in df.columns:
            mapping["spending_score"] = "Spending_Score"

        if "SpendingScore" in df.columns:
            mapping["SpendingScore"] = "Spending_Score"

        df.rename(
            columns=mapping,
            inplace=True
        )

        required = [
            "Age",
            "Annual_Income",
            "Spending_Score"
        ]

        missing = [
            col for col in required
            if col not in df.columns
        ]

        if missing:

            return jsonify({
                "error": "Required columns missing",
                "missing_columns": missing,
                "received_columns": list(df.columns)
            }), 400

        # Convert numeric data
        df["Age"] = pd.to_numeric(
            df["Age"],
            errors="coerce"
        )

        df["Annual_Income"] = pd.to_numeric(
            df["Annual_Income"],
            errors="coerce"
        )

        df["Spending_Score"] = pd.to_numeric(
            df["Spending_Score"],
            errors="coerce"
        )

        df.dropna(
            subset=required,
            inplace=True
        )

        if df.empty:

            return jsonify({
                "error": "CSV has no valid customer records"
            }), 400

        df["Age"] = df["Age"].astype(int)

        df["Spending_Score"] = (
            df["Spending_Score"]
            .astype(int)
        )

        # Predict
        df_result = predict_dataframe(df)

        # Save to DB
        conn = get_db_connection()
        cursor = conn.cursor()

        count = 0

        for index, row in df_result.iterrows():

            if "Customer_Name" in row.index:

                customer_name = str(
                    row["Customer_Name"]
                )

            elif "Name" in row.index:

                customer_name = str(
                    row["Name"]
                )

            else:

                customer_name = (
                    f"CSV_Customer_{index + 1}"
                )

            cursor.execute("""
                INSERT INTO customers
                (name, age, annual_income, spending_score, segment)
                VALUES (?, ?, ?, ?, ?)
            """, (
                customer_name,
                int(row["Age"]),
                float(row["Annual_Income"]),
                int(row["Spending_Score"]),
                row["Segment"]
            ))

            count += 1

        conn.commit()
        conn.close()

        return jsonify({
            "message": "CSV uploaded successfully",
            "total_customers": count,
            "data": df_result.to_dict(
                orient="records"
            )
        }), 200

    except Exception as e:

        print("UPLOAD CSV ERROR:", e)

        return jsonify({
            "error": str(e)
        }), 500