"""Evaluate candidate models without changing the deployed model artifact."""
import json
from pathlib import Path

import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score, roc_curve,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

BASE_DIR = Path(__file__).resolve().parent.parent
SEED = 42


def evaluate():
    data = pd.read_csv(BASE_DIR / "dataset" / "cleaned_loan_data.csv").drop_duplicates()
    data["education"] = data["education"].map({"Graduate": 1, "Not Graduate": 0})
    data["self_employed"] = data["self_employed"].map({"Yes": 1, "No": 0})
    labels = data.pop("loan_status").map({"Approved": 1, "Rejected": 0})
    if data.isna().any().any() or labels.isna().any():
        raise ValueError("Clean missing or unmapped data before evaluation.")

    x_train, x_test, y_train, y_test = train_test_split(
        data, labels, test_size=0.2, random_state=SEED, stratify=labels,
    )
    candidates = {
        "Logistic Regression": make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, random_state=SEED)),
        "Decision Tree": DecisionTreeClassifier(random_state=SEED),
        "Random Forest": RandomForestClassifier(n_estimators=100, random_state=SEED),
    }
    folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    scores = {
        name: float(cross_val_score(model, x_train, y_train, scoring="f1", cv=folds).mean())
        for name, model in candidates.items()
    }
    metrics = {
        "random_state": SEED, "dataset_size": len(data), "train_size": len(x_train), "test_size": len(x_test),
        "approved_count": int(labels.sum()), "rejected_count": int((labels == 0).sum()),
        "feature_count": len(data.columns), "selected_model": max(scores, key=lambda name: scores[name]),
        "models": {},
    }
    for name, model in candidates.items():
        model.fit(x_train, y_train)
        predicted = model.predict(x_test)
        approved_index = list(model.classes_).index(1)
        probabilities = model.predict_proba(x_test)[:, approved_index]
        fpr, tpr, _ = roc_curve(y_test, probabilities)
        metrics["models"][name] = {
            "cv_f1": scores[name], "accuracy": accuracy_score(y_test, predicted),
            "precision": precision_score(y_test, predicted, zero_division=0),
            "recall": recall_score(y_test, predicted, zero_division=0),
            "f1": f1_score(y_test, predicted, zero_division=0),
            "matrix": confusion_matrix(y_test, predicted, labels=[0, 1]).tolist(),
            "auc": roc_auc_score(y_test, probabilities), "roc": list(zip(fpr.tolist(), tpr.tolist())),
        }
    importance = zip(data.columns, candidates["Random Forest"].feature_importances_)
    metrics["feature_importance"] = dict(sorted(importance, key=lambda pair: -pair[1]))
    target = BASE_DIR / "ml_model" / "metrics.json"
    temporary = target.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    temporary.replace(target)
    print(f"Saved evaluation metrics to {target}")


if __name__ == "__main__":
    evaluate()

