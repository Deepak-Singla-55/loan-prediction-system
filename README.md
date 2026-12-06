# Loan Prediction and Analysis System

This Django-based B.Tech CSE project lets users submit sample loan applications, view machine-learning approval estimates, and calculate monthly instalments.

## Features

- Eight loan categories, a guided application form, prediction results, PDF reports, and searchable application history.
- Account registration, sign-in, POST-only sign-out, password changes, and scoped application access.
- A reducing-balance EMI calculator with interactive charts, zero-interest support, monthly balances, and CSV export.
- Staff-only analytics derived from stored applications, a separate offline ML performance dashboard, and Django admin.
- Session- and Basic-authenticated REST endpoints for application CRUD.

## Stack and layout

The project uses Python 3.14, Django, Django REST Framework, SQLite, pandas, NumPy, scikit-learn, joblib, Matplotlib, Seaborn, and HTML/CSS/JavaScript. The charts and EMI calculator run locally in the browser with no CDN dependency. Matplotlib's PDF backend creates downloadable reports.

| Path | Purpose |
| --- | --- |
| `loanproject/` | Environment configuration, URL routing, ASGI and WSGI |
| `loans/` | Models, form validation, views, permissions, reports, analytics, API, admin and tests |
| `templates/`, `static/` | Django HTML templates, shared styles and frontend scripts |
| `dataset/` | Source and cleaned educational data |
| `ml_model/` | Trusted original model, exploratory data analysis, offline evaluation and saved metrics |

## Run locally

Use the existing Windows virtual environment:

```powershell
.\venv\Scripts\python.exe manage.py check
.\venv\Scripts\python.exe manage.py migrate
.\venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

For a fresh checkout or virtual environment:

```powershell
py -3.14 -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe manage.py migrate
.\venv\Scripts\python.exe manage.py createsuperuser
.\venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Open [the local homepage](http://127.0.0.1:8000/) and register a test account. Use a staff or superuser account to view analytics. Admin model changes require Django's application permissions.

### Database setup and migration

SQLite is the local default. For this upgrade, the existing SQLite database was backed up using SQLite's backup API before migration. Migration `loans.0003` adds loan category, approval probability, nullable ownership and a unique optional submission token. Existing loan fields and predictions are retained. Legacy rows use the Other Loan category, retain a null probability and owner, and appear only to staff. Staff can assign an owner deliberately in admin.

Back up local databases before applying schema changes. Keep the database and backups private and outside version control. SQLite is suitable for a local demo. Set the PostgreSQL environment variables in `.env.example` when using PostgreSQL.

## Machine learning workflow

The original Random Forest artifact is used for inference. The feature order is taken from the fitted estimator, and the approved class is found in the estimator's class labels before reading its probability. The database and API store a probability from 0 to 1. Screens and reports show a percentage. Category and applicant name are excluded from prediction inputs. If inference fails, the application is saved as Pending with an unavailable probability.

Run the evaluation from the project root:

```powershell
.\venv\Scripts\python.exe ml_model/train_model.py
```

This fits and evaluates three candidates offline. The workflow removes duplicate rows, reserves a stratified 20% holdout, selects a candidate by five-fold stratified training F1, and then evaluates all three candidates once on the same holdout. Logistic Regression scaling is fitted within the pipeline for each fold. The script writes `ml_model/metrics.json` and leaves `loan_model.pkl` intact. The saved metrics characterize the offline evaluation, with no claim of independent validation of the original artifact. Model replacement is a separate deployment decision. Load only trusted pickle artifacts and retain the pinned scikit-learn version.

### Dataset and units

The supplied files match the 4,269-row [Loan Approval Prediction dataset](https://www.kaggle.com/datasets/architsharma01/loan-approval-prediction-dataset). Its CSV has no unit metadata. The application uses whole **years** for `loan_term`, consistent with [documentation containing the same first record](https://github.com/mukulkatewa/loan-approval-prediction) and [another analysis of the matching dataset](https://github.com/nadakhadim33/loan-approval-prediction). Third-party descriptions disagree about the unit, so years is an explicit interpretation. Existing values are preserved and the EMI calculator converts years to months. Monetary inputs are in INR. The model's training tenures span 2–20 years, so estimates outside that range are extrapolations.

The dataset provides no loan categories, independent lending validation, or documented representative sampling frame. Labels can reflect historical or simulated selection rules, and financial, education, and employment inputs can carry socioeconomic bias. Feature importance describes what a fitted model uses, and provides no individual explanation. Probabilities are uncalibrated educational estimates. Use the project with dummy records for demonstrations.

## REST API

| Endpoint | Methods | Successful status |
| --- | --- | --- |
| `/api/loans/` | GET, POST | 200, 201 |
| `/api/loans/<id>/` | GET, PUT, PATCH, DELETE | 200, 200, 200, 204 |

Use the DRF browsable API with a signed-in session and CSRF token, or Basic authentication with HTTPS outside local development. Normal users see only their own records. Staff can see and manage all records. Inaccessible IDs return 404; invalid requests return 400. The API ignores supplied ID, ownership, prediction, probability and application date. Use a client-generated UUID in the optional `Idempotency-Key` header and reuse it for submission retries. A duplicate key for the same account returns 400 and leaves the first record intact.

Example POST body and complete PUT body:

```json
{
  "applicant_name": "Sample Applicant",
  "loan_type": "home",
  "no_of_dependents": 2,
  "education": "Graduate",
  "self_employed": "No",
  "income_annum": "9600000.00",
  "loan_amount": "29900000.00",
  "loan_term": 12,
  "cibil_score": 778,
  "residential_assets_value": "2400000.00",
  "commercial_assets_value": "17600000.00",
  "luxury_assets_value": "22700000.00",
  "bank_asset_value": "8000000.00"
}
```

For PATCH, send only the fields being updated, for example `{"cibil_score": 760}`. Loan type values are `personal`, `home`, `gold`, `education`, `vehicle`, `business`, `property`, and `other`.

Example response shape when a prediction is unavailable. A successful inference instead returns Approved or Rejected and a numeric probability.

```json
{
  "id": 42,
  "owner": 7,
  "prediction": "Pending",
  "approval_probability": null,
  "date_applied": "2026-12-06T10:00:00+05:30",
  "applicant_name": "Sample Applicant",
  "loan_type": "home",
  "no_of_dependents": 2,
  "education": "Graduate",
  "self_employed": "No",
  "income_annum": "9600000.00",
  "loan_amount": "29900000.00",
  "loan_term": 12,
  "cibil_score": 778,
  "residential_assets_value": "2400000.00",
  "commercial_assets_value": "17600000.00",
  "luxury_assets_value": "22700000.00",
  "bank_asset_value": "8000000.00"
}
```

## Screenshots

The demo walkthrough covers the homepage, category-selected form, eligibility result, EMI calculator, application history, staff analytics and ML comparison. Capture private screens using dummy account and application data.

## Tests

```powershell
.\venv\Scripts\python.exe manage.py check
.\venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\venv\Scripts\python.exe manage.py test
```

The tests cover authentication, CSRF, shared validation, predictions and class ordering, duplicate form submissions, API CRUD, staff and owner permissions, reports, dashboard aggregation and EMI math. Install Node.js to run the JavaScript calculation test through Django's test suite. Django uses a separate test database.

## Deployment

On a Linux host with Python 3.14, install `requirements-production.txt`, set the variables in `.env.example` through the host's environment or secret manager, and generate a unique production secret key. Django reads process environment variables directly. Enable `DJANGO_TRUST_HTTPS_PROXY` only when a trusted proxy strips incoming forwarded headers and sets its own verified HTTPS header.

```bash
python -m pip install -r requirements-production.txt
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py check --deploy
gunicorn loanproject.wsgi:application
```

Serve collected assets and terminate TLS at the hosting layer or reverse proxy. Supply the trusted model artifact with the deployment. The Procfile provides the WSGI launch command for compatible hosts. Production hosting and PostgreSQL require environment-specific verification.

Enable `DJANGO_HSTS_SUBDOMAINS` and `DJANGO_HSTS_PRELOAD` only when the domain and all subdomains are intentionally covered by HTTPS and the domain owner has chosen preloading. Django's deployment check reports warnings for these opt-in settings.

## Future improvements

Independent validation, probability calibration, and bias assessment require appropriately sourced data. Category-specific estimates require a dataset with meaningful loan category labels. Larger hosted installations can benefit from database-side chart bucketing, account recovery, and audit logging.

