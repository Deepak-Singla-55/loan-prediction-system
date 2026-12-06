from pathlib import Path
from shutil import which
from subprocess import run
from unittest.mock import patch
from uuid import uuid4

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from rest_framework.test import APIClient

from .models import LoanApplication
from .predict import ML_FIELDS, prediction_for


def application_data(**overrides):
    return {
        "applicant_name": "Sample Applicant", "loan_type": "home", "no_of_dependents": 2,
        "education": "Graduate", "self_employed": "No", "income_annum": "9600000.00",
        "loan_amount": "29900000.00", "loan_term": 12, "cibil_score": 778,
        "residential_assets_value": "2400000", "commercial_assets_value": "17600000",
        "luxury_assets_value": "22700000", "bank_asset_value": "8000000", **overrides,
    }


class AuthenticationTests(TestCase):
    def test_registration_login_and_post_logout(self):
        password = "Lamp-Bicycle-Quartz-548!"
        response = self.client.post(reverse("register"), {
            "username": "student", "password1": password, "password2": password,
        })
        self.assertRedirects(response, reverse("profile"))
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)
        self.assertRedirects(self.client.post(reverse("logout")), reverse("home"))
        self.assertEqual(self.client.post(reverse("login"), {"username": "student", "password": "bad"}).status_code, 200)
        self.assertRedirects(self.client.post(reverse("login"), {"username": "student", "password": password}), reverse("all_applications"))
        replacement = "Sunset-River-Window-749!"
        self.assertRedirects(self.client.post(reverse("password_change"), {
            "old_password": password, "new_password1": replacement, "new_password2": replacement,
        }), reverse("profile"))
        self.assertTrue(get_user_model().objects.get(username="student").check_password(replacement))

    def test_registration_rejects_weak_password(self):
        response = self.client.post(reverse("register"), {"username": "student", "password1": "123", "password2": "123"})
        self.assertContains(response, "too short")
        self.assertFalse(get_user_model().objects.filter(username="student").exists())

    def test_logged_out_application_and_csrf_protection(self):
        self.assertRedirects(self.client.get(reverse("apply_loan") + "?loan_type=home"),
                             reverse("login") + "?next=/apply/%3Floan_type%3Dhome")
        csrf_client = Client(enforce_csrf_checks=True)
        user = get_user_model().objects.create_user("csrf-user")
        csrf_client.force_login(user)
        self.assertEqual(csrf_client.post(reverse("apply_loan"), application_data()).status_code, 403)
        self.assertEqual(csrf_client.post(reverse("loan_api"), application_data(), content_type="application/json").status_code, 403)


class ApplicationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.owner = users.create_user("student")
        cls.other = users.create_user("other")
        cls.staff = users.create_user("staff", is_staff=True)

    def setUp(self):
        self.client.force_login(self.owner)

    def test_application_flow_uses_original_model_and_handles_duplicate(self):
        form_page = self.client.get(reverse("apply_loan") + "?loan_type=education")
        form = form_page.context["form"]
        self.assertEqual(form["loan_type"].value(), "education")
        data = application_data(loan_type="gold", submission_token=str(form["submission_token"].value()))
        first = self.client.post(reverse("apply_loan"), data)
        application = LoanApplication.objects.get()
        url = reverse("prediction_result", args=[application.pk])
        self.assertRedirects(first, url)
        self.assertRedirects(self.client.post(reverse("apply_loan"), data), url)
        self.assertEqual(LoanApplication.objects.count(), 1)
        self.assertEqual(application.owner, self.owner)
        self.assertEqual(application.loan_type, "gold")
        self.assertIn(application.prediction, {"Approved", "Rejected"})
        self.assertTrue(0 <= application.approval_probability <= 1)
        self.assertContains(self.client.get(url), "Model-estimated approval probability")
        self.assertContains(self.client.get(url), '<progress id="approval-probability"', html=False)
        self.assertContains(self.client.get(url), "#amount=29900000.00")

    def test_model_probability_uses_classes_and_keeps_category_out(self):
        class ReversedModel:
            feature_names_in_ = ML_FIELDS
            classes_ = [1, 0]

            def predict(self, frame):
                if tuple(frame.columns) != ML_FIELDS:
                    raise AssertionError("Unexpected model features")
                return [0]

            def predict_proba(self, frame):
                return [[.23, .77]]

        with patch("loans.predict.load_model", return_value=ReversedModel()):
            self.assertEqual(prediction_for(LoanApplication(**application_data())), ("Rejected", .23))

    def test_validation_matches_web_and_api(self):
        data = application_data(income_annum="0", loan_amount="-1", loan_term=0, cibil_score=901,
                                no_of_dependents=-1, bank_asset_value="-1", education="unknown",
                                self_employed="Unknown", loan_type="invalid")
        response = self.client.post(reverse("apply_loan"), {**data, "submission_token": str(uuid4())})
        api = APIClient()
        api.force_authenticate(self.owner)
        api_response = api.post(reverse("loan_api"), data, format="json")
        self.assertEqual(api_response.status_code, 400)
        names = {"income_annum", "loan_amount", "loan_term", "cibil_score", "no_of_dependents",
                 "bank_asset_value", "education", "self_employed", "loan_type"}
        self.assertEqual(set(response.context["form"].errors), names)
        self.assertEqual(set(api_response.data), names)
        self.assertFalse(LoanApplication.objects.exists())

    def test_permissions_history_and_pdf(self):
        owned = LoanApplication.objects.create(owner=self.owner, **application_data())
        legacy = LoanApplication.objects.create(**application_data(applicant_name="Legacy example"))
        response = self.client.get(reverse("all_applications"))
        self.assertContains(response, owned.applicant_name)
        self.assertContains(response, reverse("download_report", args=[owned.pk]))
        self.assertNotContains(response, legacy.applicant_name)
        self.assertNotContains(response, reverse("download_report", args=[legacy.pk]))
        self.assertNotContains(self.client.get(reverse("all_applications"), {"q": "unmatched"}), owned.applicant_name)
        report_url = reverse("download_report", args=[owned.pk])
        response = self.client.get(report_url)
        self.assertEqual(response.headers["Content-Type"], "application/pdf")
        self.assertIn(f"loansense-{owned.pk}.pdf", response.headers["Content-Disposition"])
        self.assertTrue(b"".join(response.streaming_content).startswith(b"%PDF"))
        for user, record in [(self.owner, legacy), (self.other, owned)]:
            self.client.force_login(user)
            for route in ["download_report", "prediction_result", "edit_application", "delete_application"]:
                url = reverse(route, args=[record.pk])
                self.assertEqual(self.client.get(url).status_code, 404)
            self.assertEqual(self.client.post(reverse("delete_application", args=[record.pk])).status_code, 404)
        self.client.force_login(self.staff)
        self.assertContains(self.client.get(reverse("prediction_result", args=[legacy.pk])), legacy.applicant_name)
        self.assertEqual(self.client.get(reverse("download_report", args=[legacy.pk])).status_code, 200)

    def test_web_edit_repredicts_and_delete_requires_post(self):
        owned = LoanApplication.objects.create(owner=self.owner, **application_data())
        url = reverse("edit_application", args=[owned.pk])
        with patch("loans.predict.prediction_for", return_value=("Rejected", .22)) as prediction:
            self.assertEqual(self.client.post(url, application_data(cibil_score=330)).status_code, 302)
            prediction.assert_called_once()
        owned.refresh_from_db()
        self.assertEqual((owned.cibil_score, owned.prediction, owned.approval_probability), (330, "Rejected", .22))
        delete = reverse("delete_application", args=[owned.pk])
        self.assertEqual(self.client.get(delete).status_code, 200)
        self.assertTrue(LoanApplication.objects.filter(pk=owned.pk).exists())
        self.assertRedirects(self.client.post(delete), reverse("all_applications"))
        self.assertFalse(LoanApplication.objects.filter(pk=owned.pk).exists())

    def test_staff_admin_edit_regenerates_prediction(self):
        self.staff.is_superuser = True
        self.staff.save(update_fields=["is_superuser"])
        self.client.force_login(self.staff)
        owned = LoanApplication.objects.create(owner=self.owner, **application_data())
        url = reverse("admin:loans_loanapplication_change", args=[owned.pk])
        with patch("loans.predict.prediction_for", return_value=("Approved", .75)) as prediction:
            response = self.client.post(url, application_data(
                cibil_score=820, owner=self.owner.pk, prediction="Rejected", approval_probability=0,
                _save="Save",
            ))
            self.assertEqual(response.status_code, 302)
            prediction.assert_called_once()
        owned.refresh_from_db()
        self.assertEqual((owned.cibil_score, owned.prediction, owned.approval_probability), (820, "Approved", .75))

    def test_api_crud_permissions_and_readonly_fields(self):
        api = APIClient()
        url = reverse("loan_api")
        self.assertIn(api.get(url).status_code, (401, 403))
        api.force_authenticate(self.owner)
        headers = {"Idempotency-Key": str(uuid4())}
        with patch("loans.predict.prediction_for", return_value=("Approved", .8)):
            response = api.post(url, application_data(owner=self.other.pk, prediction="Rejected", approval_probability=0),
                                format="json", headers=headers)
            self.assertEqual(response.status_code, 201)
            self.assertEqual(response.data["owner"], self.owner.pk)
            self.assertEqual((response.data["prediction"], response.data["approval_probability"]), ("Approved", .8))
            self.assertEqual(api.post(url, application_data(), format="json", headers=headers).status_code, 400)
        legacy = LoanApplication.objects.create(**application_data())
        detail = reverse("loan_detail_api", args=[response.data["id"]])
        self.assertEqual(api.get(detail).status_code, 200)
        self.assertEqual(len(api.get(url).data), 1)
        with patch("loans.predict.prediction_for", return_value=("Rejected", .21)) as prediction:
            self.assertEqual(api.patch(detail, {"loan_type": "gold", "owner": self.other.pk}, format="json").status_code, 200)
            prediction.assert_not_called()
            self.assertEqual(api.put(detail, {"loan_type": "gold"}, format="json").status_code, 400)
            updated = api.put(detail, application_data(cibil_score=350), format="json")
            self.assertEqual(updated.status_code, 200)
            self.assertEqual((updated.data["prediction"], updated.data["approval_probability"]), ("Rejected", .21))
        api.force_authenticate(self.other)
        for method in (api.get, api.delete):
            self.assertEqual(method(detail).status_code, 404)
        self.assertEqual(api.patch(detail, {"cibil_score": 600}, format="json").status_code, 404)
        self.assertEqual(api.get(reverse("loan_detail_api", args=[legacy.pk])).status_code, 404)
        api.force_authenticate(self.staff)
        self.assertEqual(len(api.get(url).data), 2)
        self.assertEqual(api.delete(detail).status_code, 204)
        self.assertEqual(api.get(detail).status_code, 404)

    def test_dashboard_aggregation_and_filters(self):
        url = reverse("analytics")
        self.assertEqual(self.client.get(url).status_code, 403)
        self.client.force_login(self.staff)
        self.assertContains(self.client.get(url), "No applications match")
        LoanApplication.objects.create(prediction="Approved", approval_probability=.92,
                                       **application_data(loan_amount="100", cibil_score=800))
        LoanApplication.objects.create(prediction="Rejected", approval_probability=.20,
                                       **application_data(loan_amount="300", cibil_score=400, loan_type="education"))
        LoanApplication.objects.create(**application_data(loan_amount="200", cibil_score=600))
        response = self.client.get(url)
        summary = response.context["summary"]
        self.assertEqual((summary["total"], summary["approved"], summary["rejected"], summary["pending"]), (3, 1, 1, 1))
        self.assertEqual((summary["approval_rate"], summary["average_amount"], summary["average_cibil"], summary["total_amount"]),
                         (50, 200, 600, 600))
        self.assertEqual(len(response.context["charts"]), 8)
        filtered = self.client.get(url, {"loan_type": "education", "status": "Rejected"})
        self.assertEqual(filtered.context["summary"]["total"], 1)
        self.assertEqual(filtered.context["summary"]["approval_rate"], 0)
        invalid_date = self.client.get(url, {"start": "2030-01-01", "end": "2029-01-01"})
        self.assertContains(invalid_date, "end date on or after")

    @override_settings(DEBUG=False)
    def test_custom_errors_are_rendered(self):
        self.assertContains(self.client.get("/missing/"), "Page unavailable", status_code=404)
        self.assertContains(self.client.get(reverse("analytics")), "Access denied", status_code=403)


class PublicPagesTests(TestCase):
    def test_home_emi_and_saved_performance_are_rendered(self):
        home = self.client.get(reverse("home"))
        self.assertContains(home, "<h1>Loan Prediction and Analysis System</h1>", html=True)
        for category in LoanApplication.LoanType.values:
            self.assertContains(home, f'{reverse("apply_loan")}?loan_type={category}"')
        self.assertContains(self.client.get(reverse("emi")), "Monthly amortization schedule")
        response = self.client.get(reverse("performance"))
        self.assertContains(response, "Logistic Regression")
        self.assertContains(response, "Confusion matrix")
        self.assertEqual(set(response.context["metrics"]["models"]), {"Random Forest", "Logistic Regression", "Decision Tree"})

    def test_browser_emi_calculation(self):
        node = which("node")
        if node is None:
            self.skipTest("Node.js is required to exercise the browser EMI calculation.")
        script = Path(settings.BASE_DIR) / "static" / "js" / "emi-math.js"
        run([node, "-e", """
            const assert = require('node:assert/strict');
            const emi = require(process.argv[1]);
            const fixed = emi(100000, 12, 12);
            assert.equal(fixed.payment, 888488);
            assert.equal(fixed.rows.at(-1)[4], 0);
            assert.equal(fixed.rows.reduce((sum, row) => sum + row[1], 0), fixed.total);
            assert.equal(fixed.rows.reduce((sum, row) => sum + row[2], 0), fixed.principal);
            const free = emi(1200, 0, 12);
            assert.equal(free.payment, 10000);
            assert.equal(free.interest, 0);
            assert.equal(free.total, 120000);
            assert.throws(() => emi(0, 12, 12), RangeError);
            assert.throws(() => emi(100, -5, 12), RangeError);
            assert.throws(() => emi(100, 10, 601), RangeError);
        """, str(script)], check=True)

