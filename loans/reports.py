from io import BytesIO
from textwrap import wrap

from django.http import FileResponse
from django.utils.timezone import localtime
from matplotlib.backends.backend_pdf import FigureCanvasPdf
from matplotlib.figure import Figure


def application_report(application, disclaimer):
    probability = application.approval_percent
    rows = [
        ("Application ID", str(application.pk)),
        ("Applicant", application.applicant_name),
        ("Loan category", application.get_loan_type_display()),
        ("Requested amount", f"INR {application.loan_amount:,.2f}"),
        ("Annual income", f"INR {application.income_annum:,.2f}"),
        ("CIBIL score", str(application.cibil_score)),
        ("Loan tenure", f"{application.loan_term} years"),
        ("Prediction", application.prediction),
        ("Estimated approval probability", f"{probability:.1f}%" if probability is not None else "Unavailable"),
        ("Application date", localtime(application.date_applied).strftime("%d %B %Y, %H:%M %Z")),
    ]
    figure = Figure(figsize=(8.27, 11.69))
    figure.text(.11, .91, "Loan Prediction and Analysis System", color="#20344f", fontsize=20, weight="bold")
    figure.text(.11, .865, "Loan application prediction report", color="#4e5b69", fontsize=14)
    y = .80
    for label, value in rows:
        figure.text(.11, y, label, color="#506176", fontsize=10, weight="bold")
        lines = wrap(value, width=74) or [""]
        for index, line in enumerate(lines):
            figure.text(.11, y - .022 - index * .018, line, color="#14253d", fontsize=12, parse_math=False)
        y -= .060 + (len(lines) - 1) * .018
    figure.text(.11, .115, "\n".join(wrap(disclaimer, width=80)), color="#506176", fontsize=10)
    output = BytesIO()
    FigureCanvasPdf(figure).print_pdf(output, metadata={"Title": "Loan Prediction and Analysis System Report"})
    output.seek(0)
    return FileResponse(output, as_attachment=True, filename=f"loansense-{application.pk}.pdf")

