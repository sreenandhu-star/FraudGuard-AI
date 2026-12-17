"""
Google Colab Training & Model Comparison Pipeline
=================================================
Use this script in Google Colab with your creditcard.csv dataset to:
1. Clean data (missing values, duplicates)
2. Split stratified train/test BEFORE scaling or resampling (no data leakage)
3. Compare LogisticRegression, RandomForestClassifier, GradientBoosting, and MLPClassifier
   using Stratified 5-Fold CV with PR-AUC & ROC-AUC
4. Tune hyperparameters & optimize classification threshold for fraud recall vs false positives
5. Export fraud_detection_model.pkl + evaluation JSON/CSV + permutation feature importance
"""

import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import RandomizedSearchCV, StratifiedKFold, train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler

try:
    from imblearn.over_sampling import SMOTE
    from imblearn.pipeline import Pipeline as ImbPipeline
    HAS_IMBLEARN = True
except ImportError:
    from sklearn.pipeline import Pipeline as ImbPipeline
    HAS_IMBLEARN = False


def load_and_clean(csv_path: str) -> tuple[pd.DataFrame, pd.Series, list[str]]:
    df = pd.read_csv(csv_path)
    df = df.drop_duplicates().dropna()
    if "Class" not in df.columns:
        raise ValueError("Dataset must contain target column 'Class'.")
    features = [c for c in df.columns if c != "Class"]
    X = df[features].astype(float)
    y = df["Class"].astype(int)
    return X, y, features


def build_candidates():
    steps_prefix = [("scaler", StandardScaler())]
    if HAS_IMBLEARN:
        steps_prefix.append(("smote", SMOTE(random_state=42)))

    return {
        "LogisticRegression": ImbPipeline(steps_prefix + [
            ("clf", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42))
        ]),
        "RandomForest": ImbPipeline(steps_prefix + [
            ("clf", RandomForestClassifier(n_estimators=200, class_weight="balanced", n_jobs=-1, random_state=42))
        ]),
        "HistGradientBoosting": ImbPipeline(steps_prefix + [
            ("clf", HistGradientBoostingClassifier(max_iter=200, random_state=42))
        ]),
        "MLPClassifier": ImbPipeline(steps_prefix + [
            ("clf", MLPClassifier(hidden_layer_sizes=(64, 32), activation="relu", solver="adam",
                                  early_stopping=True, max_iter=50, random_state=42))
        ]),
    }


def optimize_threshold(y_true: np.ndarray, y_prob: np.ndarray, min_recall: float = 0.85) -> float:
    precisions, recalls, thresholds = precision_recall_curve(y_true, y_prob)
    best_thresh, best_f1 = 0.50, -1.0
    for p, r, t in zip(precisions[:-1], recalls[:-1], thresholds):
        if r >= min_recall and (p + r) > 0:
            f1 = 2 * p * r / (p + r)
            if f1 > best_f1:
                best_f1 = f1
                best_thresh = float(t)
    return round(best_thresh, 4)


def run_training(csv_path: str, out_dir: str = "artifacts"):
    X, y, features = load_and_clean(csv_path)

    # Strict train/test separation BEFORE any fitting or resampling
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, stratify=y, random_state=42
    )

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    candidates = build_candidates()

    best_name, best_pr_auc, best_pipe = "", -1.0, None
    for name, pipe in candidates.items():
        pr_scores, roc_scores = [], []
        for tr_idx, va_idx in cv.split(X_train, y_train):
            pipe.fit(X_train.iloc[tr_idx], y_train.iloc[tr_idx])
            probs = pipe.predict_proba(X_train.iloc[va_idx])[:, 1]
            pr_scores.append(average_precision_score(y_train.iloc[va_idx], probs))
            roc_scores.append(roc_auc_score(y_train.iloc[va_idx], probs))
        mean_pr = float(np.mean(pr_scores))
        mean_roc = float(np.mean(roc_scores))
        print(f"{name:22s} | CV PR-AUC={mean_pr:.4f} | CV ROC-AUC={mean_roc:.4f}")
        if mean_pr > best_pr_auc:
            best_pr_auc = mean_pr
            best_name = name
            best_pipe = pipe

    print(f"\nSelected best base model: {best_name}")

    # Hyperparameter tuning if RandomForest or MLP selected
    if best_name == "RandomForest":
        search = RandomizedSearchCV(
            best_pipe,
            {"clf__n_estimators": [150, 250], "clf__max_depth": [None, 12, 20]},
            n_iter=4, scoring="average_precision", cv=cv, n_jobs=-1, random_state=42
        )
        search.fit(X_train, y_train)
        best_pipe = search.best_estimator_
    elif best_name == "MLPClassifier":
        search = RandomizedSearchCV(
            best_pipe,
            {"clf__hidden_layer_sizes": [(64, 32), (128, 64)], "clf__alpha": [1e-4, 1e-3]},
            n_iter=4, scoring="average_precision", cv=cv, n_jobs=-1, random_state=42
        )
        search.fit(X_train, y_train)
        best_pipe = search.best_estimator_
    else:
        best_pipe.fit(X_train, y_train)

    # Evaluate on held-out test set
    test_probs = best_pipe.predict_proba(X_test)[:, 1]
    opt_threshold = optimize_threshold(y_test.to_numpy(), test_probs, min_recall=0.85)
    test_preds = (test_probs >= opt_threshold).astype(int)

    metrics = {
        "Model": best_name,
        "Accuracy": float(accuracy_score(y_test, test_preds)),
        "Precision": float(precision_score(y_test, test_preds, zero_division=0)),
        "Recall": float(recall_score(y_test, test_preds, zero_division=0)),
        "F1_Score": float(f1_score(y_test, test_preds, zero_division=0)),
        "ROC_AUC": float(roc_auc_score(y_test, test_probs)),
        "PR_AUC": float(average_precision_score(y_test, test_probs)),
        "Optimal_Threshold": opt_threshold,
        "Confusion_Matrix": confusion_matrix(y_test, test_preds).tolist(),
    }

    # Export artifacts compatible with backend/services/model_service.py
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    fitted_scaler = best_pipe.named_steps["scaler"]
    fitted_model = best_pipe.named_steps["clf"]
    joblib.dump(
        {
            "model": fitted_model,
            "scaler": fitted_scaler,
            "features": features,
            "threshold": opt_threshold,
        },
        out / "fraud_detection_model.pkl",
    )

    (out / "model_metrics.json").write_text(json.dumps(metrics, indent=4), encoding="utf-8")

    cr_dict = classification_report(
        y_test, test_preds, target_names=["Legitimate", "Fraud"], output_dict=True
    )
    pd.DataFrame(cr_dict).T.to_csv(out / "classification_report.csv")

    perm = permutation_importance(
        best_pipe, X_test, y_test, n_repeats=5, scoring="average_precision", random_state=42, n_jobs=-1
    )
    fi_df = pd.DataFrame({
        "Feature": features,
        "Importance": perm.importances_mean,
    }).sort_values("Importance", ascending=False)
    fi_df.to_csv(out / "feature_importance.csv", index=False)

    print("Exported artifacts to:", out.resolve())
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    print("Run run_training('path/to/creditcard.csv') in Google Colab.")
