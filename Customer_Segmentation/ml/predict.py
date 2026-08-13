import os
import joblib
import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
model_path = os.path.join(BASE_DIR, 'kmeans_model.pkl')
scaler_path = os.path.join(BASE_DIR, 'scaler.pkl')

model = joblib.load(model_path)
scaler = joblib.load(scaler_path)

SEGMENT_MAP = {
    0: "Low Income / High Spender (Target)",
    1: "High Income / High Spender (High Value)",
    2: "Low Income / Low Spender (Budget)",
    3: "High Income / Low Spender (Dormant)"
}

def predict_segment(age, income, score):
    data = pd.DataFrame([[age, income, score]], columns=['Age', 'Annual_Income', 'Spending_Score'])
    data_scaled = scaler.transform(data)
    cluster_id = int(model.predict(data_scaled)[0])
    return SEGMENT_MAP.get(cluster_id, "Unknown Segment")

def predict_dataframe(df):
    X = df[['Age', 'Annual_Income', 'Spending_Score']]
    X_scaled = scaler.transform(X)
    df['Cluster_ID'] = model.predict(X_scaled)
    df['Segment'] = df['Cluster_ID'].map(SEGMENT_MAP)
    return df