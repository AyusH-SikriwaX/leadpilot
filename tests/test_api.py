import os
import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import patch

import jwt
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.base import Base
from app.main import create_app
from app.models import LeadDB, UserDB


# --------------------------------------------------
# SHARED TEST SETUP
# --------------------------------------------------

class BaseTestCase(unittest.TestCase):

    def setUp(self):
        self.env_patcher = patch.dict(
            os.environ,
            {"SECRET_KEY": "test-secret-key-for-authentication"}
        )
        self.env_patcher.start()

        self.test_engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool
        )

        Base.metadata.create_all(bind=self.test_engine)

        self.TestingSessionLocal = sessionmaker(
            bind=self.test_engine,
            autoflush=False,
            autocommit=False
        )

        self.app = create_app(session_factory=self.TestingSessionLocal)
        self.client = TestClient(self.app)

    def tearDown(self):
        self.client.close()
        self.test_engine.dispose()
        self.env_patcher.stop()

    def register_and_login(
        self,
        email="test@example.com",
        password="TestPassword123"
    ):
        register_response = self.client.post(
            "/auth/register",
            json={"email": email, "password": password}
        )
        self.assertEqual(register_response.status_code, 201)

        login_response = self.client.post(
            "/auth/login",
            json={"email": email, "password": password}
        )
        self.assertEqual(login_response.status_code, 200)

        token = login_response.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}


# --------------------------------------------------
# APPLICATION / DATABASE ISOLATION TESTS
# --------------------------------------------------

class TestApplicationIsolation(BaseTestCase):

    def test_each_app_has_isolated_database(self):
        engine_one = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool
        )
        engine_two = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool
        )

        Base.metadata.create_all(bind=engine_one)
        Base.metadata.create_all(bind=engine_two)

        SessionOne = sessionmaker(bind=engine_one)
        SessionTwo = sessionmaker(bind=engine_two)

        client_one = TestClient(create_app(SessionOne))
        client_two = TestClient(create_app(SessionTwo))

        try:
            register_one = client_one.post(
                "/auth/register",
                json={
                    "email": "one@example.com",
                    "password": "Password123"
                }
            )
            self.assertEqual(register_one.status_code, 201)

            login_one = client_one.post(
                "/auth/login",
                json={
                    "email": "one@example.com",
                    "password": "Password123"
                }
            )
            headers_one = {
                "Authorization": f"Bearer {login_one.json()['access_token']}"
            }

            create_response = client_one.post(
                "/leads",
                json={"company_name": "Database One"},
                headers=headers_one
            )
            self.assertEqual(create_response.status_code, 201)

            # The second application has a separate, empty database.
            unauthenticated_response = client_two.get("/leads")
            self.assertEqual(unauthenticated_response.status_code, 401)

            register_two = client_two.post(
                "/auth/register",
                json={
                    "email": "two@example.com",
                    "password": "Password123"
                }
            )
            self.assertEqual(register_two.status_code, 201)

            login_two = client_two.post(
                "/auth/login",
                json={
                    "email": "two@example.com",
                    "password": "Password123"
                }
            )
            headers_two = {
                "Authorization": f"Bearer {login_two.json()['access_token']}"
            }

            leads_response = client_two.get(
                "/leads",
                headers=headers_two
            )
            self.assertEqual(leads_response.status_code, 200)
            self.assertEqual(leads_response.json(), [])

        finally:
            client_one.close()
            client_two.close()
            engine_one.dispose()
            engine_two.dispose()


# --------------------------------------------------
# AUTHENTICATION TESTS
# --------------------------------------------------

class TestAuthentication(BaseTestCase):

    def register_user(
        self,
        email="test@example.com",
        password="TestPassword123"
    ):
        return self.client.post(
            "/auth/register",
            json={"email": email, "password": password}
        )

    def login_user(
        self,
        email="test@example.com",
        password="TestPassword123"
    ):
        return self.client.post(
            "/auth/login",
            json={"email": email, "password": password}
        )

    def test_user_registration_successful(self):
        response = self.register_user()

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["email"], "test@example.com")
        self.assertEqual(response.json()["id"], 1)
        self.assertNotIn("hashed_password", response.json())

    def test_duplicate_email_registration_rejected(self):
        self.register_user()
        response = self.register_user()
        self.assertEqual(response.status_code, 409)

    def test_password_is_stored_as_hash(self):
        self.register_user()

        with self.TestingSessionLocal() as db:
            user = db.scalar(
                select(UserDB).where(UserDB.email == "test@example.com")
            )
            self.assertIsNotNone(user)
            self.assertNotEqual(user.hashed_password, "TestPassword123")

    def test_login_with_correct_credentials(self):
        self.register_user()
        response = self.login_user()

        self.assertEqual(response.status_code, 200)
        self.assertIn("access_token", response.json())
        self.assertEqual(response.json()["token_type"], "bearer")

    def test_login_with_incorrect_password_rejected(self):
        self.register_user()
        response = self.login_user(password="WrongPassword123")
        self.assertEqual(response.status_code, 401)

    def test_current_user_with_valid_token(self):
        self.register_user()
        token = self.login_user().json()["access_token"]

        response = self.client.get(
            "/users/me",
            headers={"Authorization": f"Bearer {token}"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["email"], "test@example.com")

    def test_current_user_without_token_rejected(self):
        response = self.client.get("/users/me")
        self.assertEqual(response.status_code, 401)

    def test_current_user_with_invalid_token_rejected(self):
        response = self.client.get(
            "/users/me",
            headers={"Authorization": "Bearer invalid.token.value"}
        )
        self.assertEqual(response.status_code, 401)

    def test_current_user_with_expired_token_rejected(self):
        expired_payload = {
            "sub": "1",
            "exp": datetime.now(timezone.utc) - timedelta(minutes=5)
        }
        expired_token = jwt.encode(
            expired_payload,
            "test-secret-key-for-authentication",
            algorithm="HS256"
        )

        response = self.client.get(
            "/users/me",
            headers={"Authorization": f"Bearer {expired_token}"}
        )
        self.assertEqual(response.status_code, 401)


# --------------------------------------------------
# LEAD CRUD AND AUTHORIZATION TESTS
# --------------------------------------------------

class TestLeadCRUD(BaseTestCase):

    def setUp(self):
        super().setUp()
        self.auth_headers = self.register_and_login()

    def create_lead(self, company_name="Acme Technologies", headers=None):
        return self.client.post(
            "/leads",
            json={
                "company_name": company_name,
                "website": "https://acme.com",
                "industry": "Technology",
                "contact_name": "John Doe",
                "email": "john@acme.com",
                "status": "new"
            },
            headers=headers or self.auth_headers
        )

    def test_create_lead_successfully(self):
        response = self.create_lead()

        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertEqual(data["company_name"], "Acme Technologies")
        self.assertEqual(data["industry"], "Technology")
        self.assertEqual(data["status"], "new")
        self.assertEqual(data["user_id"], 1)
        self.assertIn("created_at", data)
        self.assertIn("updated_at", data)

    def test_create_lead_rejects_invalid_email(self):
        response = self.client.post(
            "/leads",
            json={"company_name": "Acme", "email": "invalid-email"},
            headers=self.auth_headers
        )
        self.assertEqual(response.status_code, 422)

    def test_create_lead_rejects_invalid_status(self):
        response = self.client.post(
            "/leads",
            json={"company_name": "Acme", "status": "invalid"},
            headers=self.auth_headers
        )
        self.assertEqual(response.status_code, 422)

    def test_create_lead_rejects_extra_fields(self):
        response = self.client.post(
            "/leads",
            json={"company_name": "Acme", "user_id": 2},
            headers=self.auth_headers
        )
        self.assertEqual(response.status_code, 422)

    def test_create_lead_rejects_whitespace_company_name(self):
        response = self.client.post(
            "/leads",
            json={"company_name": "   "},
            headers=self.auth_headers
        )
        self.assertEqual(response.status_code, 422)

    def test_list_leads(self):
        self.create_lead("Acme Technologies")
        self.create_lead("Beta Solutions")

        response = self.client.get("/leads", headers=self.auth_headers)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 2)

    def test_filter_leads_by_status(self):
        self.create_lead("Acme Technologies")
        self.client.post(
            "/leads",
            json={"company_name": "Beta Solutions", "status": "qualified"},
            headers=self.auth_headers
        )

        response = self.client.get(
            "/leads?status=qualified",
            headers=self.auth_headers
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 1)
        self.assertEqual(response.json()[0]["company_name"], "Beta Solutions")

    def test_search_leads_by_company_name(self):
        self.create_lead("Acme Technologies")
        self.create_lead("Beta Solutions")

        response = self.client.get(
            "/leads?search=Acme",
            headers=self.auth_headers
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 1)
        self.assertEqual(response.json()[0]["company_name"], "Acme Technologies")

    def test_paginate_leads(self):
        self.create_lead("Company One")
        self.create_lead("Company Two")
        self.create_lead("Company Three")

        response = self.client.get(
            "/leads?skip=0&limit=2",
            headers=self.auth_headers
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 2)

    def test_get_lead_by_id(self):
        lead_id = self.create_lead().json()["id"]
        response = self.client.get(
            f"/leads/{lead_id}",
            headers=self.auth_headers
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["id"], lead_id)

    def test_update_lead_partially(self):
        lead_id = self.create_lead().json()["id"]
        response = self.client.patch(
            f"/leads/{lead_id}",
            json={"status": "qualified"},
            headers=self.auth_headers
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "qualified")
        self.assertEqual(response.json()["company_name"], "Acme Technologies")

    def test_update_lead_rejects_invalid_status(self):
        lead_id = self.create_lead().json()["id"]
        response = self.client.patch(
            f"/leads/{lead_id}",
            json={"status": "invalid"},
            headers=self.auth_headers
        )
        self.assertEqual(response.status_code, 422)

    def test_update_lead_rejects_empty_payload(self):
        lead_id = self.create_lead().json()["id"]
        response = self.client.patch(
            f"/leads/{lead_id}",
            json={},
            headers=self.auth_headers
        )
        self.assertEqual(response.status_code, 422)

    def test_update_lead_rejects_null_company_name(self):
        lead_id = self.create_lead().json()["id"]
        response = self.client.patch(
            f"/leads/{lead_id}",
            json={"company_name": None},
            headers=self.auth_headers
        )
        self.assertEqual(response.status_code, 422)

    def test_delete_lead(self):
        lead_id = self.create_lead().json()["id"]
        response = self.client.delete(
            f"/leads/{lead_id}",
            headers=self.auth_headers
        )

        self.assertEqual(response.status_code, 204)

        get_response = self.client.get(
            f"/leads/{lead_id}",
            headers=self.auth_headers
        )
        self.assertEqual(get_response.status_code, 404)

    def test_lead_not_found(self):
        response = self.client.get("/leads/999", headers=self.auth_headers)
        self.assertEqual(response.status_code, 404)

    def test_leads_require_authentication(self):
        response = self.client.get("/leads")
        self.assertEqual(response.status_code, 401)

    def test_users_can_only_see_their_own_leads(self):
        user_b_headers = self.register_and_login(email="userb@example.com")
        self.create_lead("User A Company")

        self.client.post(
            "/leads",
            json={"company_name": "User B Company"},
            headers=user_b_headers
        )

        response_a = self.client.get("/leads", headers=self.auth_headers)
        response_b = self.client.get("/leads", headers=user_b_headers)

        self.assertEqual(response_a.status_code, 200)
        self.assertEqual(response_b.status_code, 200)
        self.assertEqual(
            [lead["company_name"] for lead in response_a.json()],
            ["User A Company"]
        )
        self.assertEqual(
            [lead["company_name"] for lead in response_b.json()],
            ["User B Company"]
        )

    def test_user_cannot_access_another_users_lead(self):
        user_b_headers = self.register_and_login(email="userb@example.com")
        lead_id = self.create_lead().json()["id"]

        response = self.client.get(
            f"/leads/{lead_id}",
            headers=user_b_headers
        )
        self.assertEqual(response.status_code, 404)

    def test_user_cannot_update_another_users_lead(self):
        user_b_headers = self.register_and_login(email="userb@example.com")
        lead_id = self.create_lead().json()["id"]

        response = self.client.patch(
            f"/leads/{lead_id}",
            json={"company_name": "Unauthorized Update"},
            headers=user_b_headers
        )
        self.assertEqual(response.status_code, 404)

    def test_user_cannot_delete_another_users_lead(self):
        user_b_headers = self.register_and_login(email="userb@example.com")
        lead_id = self.create_lead().json()["id"]

        response = self.client.delete(
            f"/leads/{lead_id}",
            headers=user_b_headers
        )
        self.assertEqual(response.status_code, 404)

    def test_lead_pagination_rejects_invalid_limits(self):
        response = self.client.get(
            "/leads?limit=101",
            headers=self.auth_headers
        )
        self.assertEqual(response.status_code, 422)


# --------------------------------------------------
# LEAD BACKGROUND PROCESSING TESTS
# --------------------------------------------------

class TestLeadProcessing(BaseTestCase):

    def setUp(self):
        super().setUp()
        self.auth_headers = self.register_and_login()

    def create_lead(self, website="https://example.com", headers=None):
        return self.client.post(
            "/leads",
            json={
                "company_name": "Example Technologies",
                "website": website
            },
            headers=headers or self.auth_headers
        )

    def get_lead_from_database(self, lead_id):
        with self.TestingSessionLocal() as db:
            return db.get(LeadDB, lead_id)

    def test_trigger_processing_successfully(self):
        lead_id = self.create_lead().json()["id"]

        with patch(
            "app.routers.leads.process_lead.delay",
            return_value=SimpleNamespace(id="test-task-123")
        ) as mock_task:
            response = self.client.post(
                f"/leads/{lead_id}/process",
                headers=self.auth_headers
            )

        self.assertEqual(response.status_code, 202)
        data = response.json()
        self.assertEqual(data["lead_id"], lead_id)
        self.assertEqual(data["processing_status"], "queued")
        self.assertEqual(data["celery_task_id"], "test-task-123")
        mock_task.assert_called_once()

        lead = self.get_lead_from_database(lead_id)
        self.assertEqual(lead.processing_status, "queued")
        self.assertEqual(lead.celery_task_id, "test-task-123")

    def test_processing_requires_authentication(self):
        lead_id = self.create_lead().json()["id"]
        response = self.client.post(f"/leads/{lead_id}/process")
        self.assertEqual(response.status_code, 401)

    def test_processing_rejects_missing_lead(self):
        response = self.client.post(
            "/leads/999/process",
            headers=self.auth_headers
        )
        self.assertEqual(response.status_code, 404)

    def test_processing_rejects_lead_without_website(self):
        lead_id = self.create_lead(website=None).json()["id"]
        response = self.client.post(
            f"/leads/{lead_id}/process",
            headers=self.auth_headers
        )
        self.assertEqual(response.status_code, 422)

    def test_processing_prevents_duplicate_queued_tasks(self):
        lead_id = self.create_lead().json()["id"]

        with self.TestingSessionLocal() as db:
            lead = db.get(LeadDB, lead_id)
            lead.processing_status = "queued"
            db.commit()

        with patch("app.routers.leads.process_lead.delay") as mock_task:
            response = self.client.post(
                f"/leads/{lead_id}/process",
                headers=self.auth_headers
            )

        self.assertEqual(response.status_code, 409)
        mock_task.assert_not_called()

    def test_processing_prevents_duplicate_running_tasks(self):
        lead_id = self.create_lead().json()["id"]

        with self.TestingSessionLocal() as db:
            lead = db.get(LeadDB, lead_id)
            lead.processing_status = "processing"
            db.commit()

        response = self.client.post(
            f"/leads/{lead_id}/process",
            headers=self.auth_headers
        )
        self.assertEqual(response.status_code, 409)

    def test_processing_rejects_another_users_lead(self):
        lead_id = self.create_lead().json()["id"]
        user_b_headers = self.register_and_login(email="userb@example.com")

        response = self.client.post(
            f"/leads/{lead_id}/process",
            headers=user_b_headers
        )
        self.assertEqual(response.status_code, 404)

    def test_processing_submission_failure_is_recorded(self):
        lead_id = self.create_lead().json()["id"]

        with patch(
            "app.routers.leads.process_lead.delay",
            side_effect=RuntimeError("Redis unavailable")
        ):
            response = self.client.post(
                f"/leads/{lead_id}/process",
                headers=self.auth_headers
            )

        self.assertEqual(response.status_code, 503)
        lead = self.get_lead_from_database(lead_id)
        self.assertEqual(lead.processing_status, "failed")
        self.assertIn("Redis unavailable", lead.processing_error)

    def test_get_processing_status_initially_not_started(self):
        lead_id = self.create_lead().json()["id"]
        response = self.client.get(
            f"/leads/{lead_id}/processing-status",
            headers=self.auth_headers
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["lead_id"], lead_id)
        self.assertEqual(data["processing_status"], "not_started")
        self.assertIsNone(data["celery_task_id"])
        self.assertIsNone(data["processing_error"])
        self.assertIsNone(data["processed_at"])

    def test_get_processing_status_after_queueing(self):
        lead_id = self.create_lead().json()["id"]

        with patch(
            "app.routers.leads.process_lead.delay",
            return_value=SimpleNamespace(id="test-task-456")
        ):
            self.client.post(
                f"/leads/{lead_id}/process",
                headers=self.auth_headers
            )

        response = self.client.get(
            f"/leads/{lead_id}/processing-status",
            headers=self.auth_headers
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["processing_status"], "queued")
        self.assertEqual(response.json()["celery_task_id"], "test-task-456")

    def test_get_processing_status_requires_authentication(self):
        lead_id = self.create_lead().json()["id"]
        response = self.client.get(
            f"/leads/{lead_id}/processing-status"
        )
        self.assertEqual(response.status_code, 401)

    def test_get_processing_status_rejects_missing_lead(self):
        response = self.client.get(
            "/leads/999/processing-status",
            headers=self.auth_headers
        )
        self.assertEqual(response.status_code, 404)

    def test_user_cannot_check_another_users_processing_status(self):
        lead_id = self.create_lead().json()["id"]
        user_b_headers = self.register_and_login(email="userb@example.com")

        response = self.client.get(
            f"/leads/{lead_id}/processing-status",
            headers=user_b_headers
        )
        self.assertEqual(response.status_code, 404)


# --------------------------------------------------
# GEMINI / CELERY WORKER INTEGRATION TESTS
# --------------------------------------------------

class TestLeadWorkerProcessing(BaseTestCase):

    def setUp(self):
        super().setUp()
        self.auth_headers = self.register_and_login()

    def create_lead(self):
        response = self.client.post(
            "/leads",
            json={
                "company_name": "Example Technologies",
                "website": "https://example.com"
            },
            headers=self.auth_headers
        )

        self.assertEqual(response.status_code, 201)
        return response.json()["id"]

    def get_lead_from_database(self, lead_id):
        with self.TestingSessionLocal() as db:
            return db.get(LeadDB, lead_id)

    def test_worker_completes_successful_enrichment(self):
        from app.workers.tasks import process_lead

        lead_id = self.create_lead()

        extracted_data = {
            "website_title": "Example Technologies",
            "website_content": "We provide cloud software solutions."
        }

        enrichment_data = SimpleNamespace(
            company_summary="A cloud software company.",
            industry="Technology",
            products_services=["Cloud software"],
            target_customers=["Businesses"],
            business_model="B2B SaaS"
        )

        with (
            patch(
                "app.workers.tasks.SessionLocal",
                self.TestingSessionLocal
            ),
            patch(
                "app.workers.tasks.extract_website_content",
                return_value=extracted_data
            ),
            patch(
                "app.workers.tasks.enrich_company",
                return_value=enrichment_data
            )
        ):
            result = process_lead.run(lead_id, 1)

        self.assertEqual(result["status"], "completed")

        lead = self.get_lead_from_database(lead_id)

        self.assertEqual(lead.processing_status, "completed")
        self.assertEqual(lead.website_title, "Example Technologies")
        self.assertEqual(
            lead.website_content,
            "We provide cloud software solutions."
        )
        self.assertEqual(
            lead.company_summary,
            "A cloud software company."
        )
        self.assertEqual(lead.industry, "Technology")
        self.assertEqual(
            lead.products_services,
            ["Cloud software"]
        )
        self.assertEqual(
            lead.target_customers,
            ["Businesses"]
        )
        self.assertEqual(lead.business_model, "B2B SaaS")
        self.assertIsNotNone(lead.processed_at)

    def test_gemini_failure_preserves_extracted_content(self):
        from app.workers.tasks import process_lead

        lead_id = self.create_lead()

        extracted_data = {
            "website_title": "Example Technologies",
            "website_content": "Company website content."
        }

        with (
            patch(
                "app.workers.tasks.SessionLocal",
                self.TestingSessionLocal
            ),
            patch(
                "app.workers.tasks.extract_website_content",
                return_value=extracted_data
            ),
            patch(
                "app.workers.tasks.enrich_company",
                side_effect=RuntimeError("Gemini API unavailable")
            )
        ):
            with self.assertRaises(RuntimeError):
                process_lead.run(lead_id, 1)

        lead = self.get_lead_from_database(lead_id)

        self.assertEqual(lead.processing_status, "failed")
        self.assertIn("Gemini API unavailable", lead.processing_error)

        # Website extraction must survive Gemini failure.
        self.assertEqual(
            lead.website_title,
            "Example Technologies"
        )
        self.assertEqual(
            lead.website_content,
            "Company website content."
        )

        # Enrichment should not be marked as completed.
        self.assertIsNone(lead.company_summary)

    def test_worker_rejects_malformed_enrichment(self):
        from app.workers.tasks import process_lead

        lead_id = self.create_lead()

        extracted_data = {
            "website_title": "Example Technologies",
            "website_content": "Company website content."
        }

        with (
            patch(
                "app.workers.tasks.SessionLocal",
                self.TestingSessionLocal
            ),
            patch(
                "app.workers.tasks.extract_website_content",
                return_value=extracted_data
            ),
            patch(
                "app.workers.tasks.enrich_company",
                side_effect=ValueError("Invalid Gemini response")
            )
        ):
            with self.assertRaises(ValueError):
                process_lead.run(lead_id, 1)

        lead = self.get_lead_from_database(lead_id)

        self.assertEqual(lead.processing_status, "failed")
        self.assertIn("Invalid Gemini response", lead.processing_error)
        self.assertIsNotNone(lead.website_content)

    def test_worker_handles_missing_lead(self):
        from app.workers.tasks import process_lead

        with patch(
            "app.workers.tasks.SessionLocal",
            self.TestingSessionLocal
        ):
            result = process_lead.run(999, 1)

        self.assertEqual(result["status"], "not_found")
        self.assertEqual(result["lead_id"], 999)



if __name__ == "__main__":
    unittest.main()
