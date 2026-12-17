"""
Generates a working baseline scikit-learn model package at
model/fraud_detection_model.pkl so the app can run single & batch
predictions immediately. Replace model/fraud_detection_model.pkl with
your Colab-trained model package whenever ready.
"""

from pathlib import Path
import joblib
import numpy as np
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler

FEATURES = ["Time"] + [f"V{i}" for i in range(1, 29)] + ["Amount"]


def main():
    rng = np.random.default_rng(42)
    n_legit = 800
    n_fraud = 200

    # Synthetic baseline distributions matching 30 credit-card features
    X_legit = np.column_stack([
        rng.uniform(0, 172800, size=n_legit),
        rng.normal(0.0, 1.0, size=(n_legit, 28)),
        rng.exponential(65.0, size=n_legit),
    ])
    X_fraud = np.column_stack([
        rng.uniform(0, 172800, size=n_fraud),
        rng.normal(1.8, 1.4, size=(n_fraud, 28)),
        rng.exponential(350.0, size=n_fraud) + 120.0,
    ])

    X = np.vstack([X_legit, X_fraud])
    y = np.array([0] * n_legit + [1] * n_fraud)

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    model = MLPClassifier(
        hidden_layer_sizes=(64, 32),
        activation="relu",
        solver="adam",
        max_iter=300,
        random_state=42,
    )
    model.fit(X_scaled, y)

    out_path = Path(__file__).resolve().parent / "fraud_detection_model.pkl"
    joblib.dump({"model": model, "scaler": scaler, "features": FEATURES}, out_path)
    print(f"Saved baseline model package to: {out_path}")


if __name__ == "__main__":
    main()
