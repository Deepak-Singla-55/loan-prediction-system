# Loan Prediction and Analysis System

A web application developed using Django and Machine Learning to predict loan approval based on the applicant's financial details. The system also provides an EMI calculator, loan analysis and application management.

## Features

- Loan approval prediction using Machine Learning
- Different loan categories
- Loan approval probability
- EMI calculator
- User registration and login
- Loan application history
- Analytics dashboard
- Machine Learning model comparison
- Downloadable PDF reports
- REST API for CRUD operations
- Django admin panel

## Technologies Used

- Python
- Django
- Django REST Framework
- HTML, CSS and JavaScript
- SQLite
- Pandas and NumPy
- Matplotlib and Seaborn
- Scikit-learn
- Joblib

## Machine Learning Algorithms

- Logistic Regression
- Decision Tree
- Random Forest

The system uses a trained Random Forest model to predict loan approval.

## Project Structure

    loan_prediction/
    ├── loanproject/
    ├── loans/
    ├── dataset/
    ├── ml_model/
    ├── templates/
    ├── static/
    ├── manage.py
    └── requirements.txt

## Installation

1. Clone the repository.
2. Open the project folder.
3. Create a virtual environment.

    python -m venv venv

4. Activate the virtual environment.

    .\venv\Scripts\activate

5. Install the required libraries.

    pip install -r requirements.txt

6. Apply database migrations.

    python manage.py migrate

7. Run the Django server.

    python manage.py runserver

Open http://127.0.0.1:8000/ in your browser.

## REST API

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /api/loans/ | View applications |
| POST | /api/loans/ | Create application |
| GET | /api/loans/id/ | View single application |
| PUT | /api/loans/id/ | Update application |
| PATCH | /api/loans/id/ | Partial update |
| DELETE | /api/loans/id/ | Delete application |

## Dataset

[Loan Approval Prediction Dataset - Kaggle](https://www.kaggle.com/datasets/architsharma01/loan-approval-prediction-dataset)

## Future Improvements

- Category-specific loan prediction
- Improved model accuracy and probability calibration
- Integration with PostgreSQL
- Cloud deployment

## Note

This project is developed for learning and demonstration purposes. Predictions do not represent actual bank loan approval.

## Author

Deepak Singla

