import os
import pandas as pd
import joblib
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
csv_path = os.path.join(BASE_DIR, 'customer.csv')
model_path = os.path.join(BASE_DIR, 'kmeans_model.pkl')
scaler_path = os.path.join(BASE_DIR, 'scaler.pkl')

print("Loading dataset...")
df = pd.read_csv(csv_path)

# Feature selection
X = df[['Age', 'Annual_Income', 'Spending_Score']]

# Scale features
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

# Train K-Means model (4 clusters)
kmeans = KMeans(n_clusters=4, random_state=42)
kmeans.fit(X_scaled)

# Save model and scaler
joblib.dump(kmeans, model_path)
joblib.dump(scaler, scaler_path)

print(f"Model saved at: {model_path}")
print(f"Scaler saved at: {scaler_path}")
print("==========================================")
print("SUCCESS: Model and Scaler trained successfully!")
print("==========================================")