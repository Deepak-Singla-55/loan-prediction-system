import logging
from functools import lru_cache

import joblib
import pandas as pd
from django.conf import settings

logger = logging.getLogger(__name__)

ML_FIELDS = (
    "no_of_dependents", "education", "self_employed", "income_annum", "loan_amount",
    "loan_term", "cibil_score", "residential_assets_value", "commercial_assets_value",
    "luxury_assets_value", "bank_asset_value",
)


@lru_cache(maxsize=1)
def load_model():
    return joblib.load(settings.BASE_DIR / "ml_model" / "loan_model.pkl")


def prediction_for(application):
    model = load_model()
    values = {field: float(getattr(application, field)) for field in ML_FIELDS if field not in {"education", "self_employed"}}
    values["education"] = int(application.education == "Graduate")
    values["self_employed"] = int(application.self_employed == "Yes")
    features = list(model.feature_names_in_)
    if set(features) != set(values):
        raise ValueError("The model feature schema is incompatible.")
    frame = pd.DataFrame([values], columns=features)
    approved_class = next(label for label in model.classes_ if label in (1, "Approved"))
    approved_index = list(model.classes_).index(approved_class)
    prediction = "Approved" if model.predict(frame)[0] == approved_class else "Rejected"
    return prediction, float(model.predict_proba(frame)[0][approved_index])


def predict_loan(application):
    return prediction_for(application)[0]


def refresh_prediction(application, changed_fields=()):
    if not application._state.adding and not set(ML_FIELDS).intersection(changed_fields):
        return
    try:
        application.prediction, application.approval_probability = prediction_for(application)
    except Exception:
        # Preserve submissions during model outages without inventing a result.
        logger.exception("Loan prediction unavailable")
        application.prediction = "Pending"
        application.approval_probability = None

