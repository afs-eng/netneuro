from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import IntegrityError, close_old_connections, connection, connections, transaction
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase, skipUnlessDBFeature
from django.urls import reverse
from rest_framework.test import APIClient, APITestCase


class EmailAuthTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.client = APIClient(enforce_csrf_checks=True)
        self.payload = {
            "first_name": "Pessoa", "last_name": "Fictícia",
            "email": "pessoa@example.invalid", "password": "Senha-ficticia-482!",
            "role": "patient",
        }

    def csrf(self):
        response = self.client.get(reverse("auth-csrf"))
        return {"HTTP_X_CSRFTOKEN": response.data["csrfToken"]}

    def register(self, **changes):
        return self.client.post(reverse("auth-register"), {
            **self.payload, **changes,
        }, format="json", **self.csrf())

    def login(self, **changes):
        return self.client.post(reverse("auth-login"), {
            "email": self.payload["email"], "password": self.payload["password"], **changes,
        }, format="json", **self.csrf())

    def test_registration_needs_no_username_and_names_can_repeat(self):
        self.assertEqual(self.register().status_code, 201)
        self.assertEqual(self.register(email="outra@example.invalid").status_code, 201)
        users = get_user_model().objects.all()
        self.assertEqual(users.count(), 2)
        self.assertEqual(len(set(users.values_list("username", flat=True))), 2)
        for user in users:
            self.assertTrue(user.username)
            self.assertTrue(user.check_password(self.payload["password"]))
        self.assertEqual(self.client.get(reverse("current-user")).status_code, 403)

    def test_single_adult_registration_and_duplicate_rollback(self):
        patient = {"cpf": "529.982.247-25", "phone": "(11) 99999-0000", "birth_date": "1990-01-01"}
        result = self.register(patient=patient)
        self.assertEqual(result.status_code, 201, result.data)
        profile = get_user_model().objects.get().patient_profile
        self.assertEqual(profile.full_name, "Pessoa Fictícia")
        self.assertEqual(profile.phone, "+5511999990000")
        self.assertEqual(len(profile.cpf_digest), 64)
        self.assertNotIn("patient", result.data)
        self.assertEqual(self.register(email="other@example.invalid", patient={
            **patient, "cpf": "52998224725",
        }).status_code, 400)
        self.assertEqual(get_user_model().objects.count(), 1)

    def test_old_account_can_complete_registration_only_once(self):
        self.register()
        self.login()
        url = "/api/v1/me/patient/"
        data = {"cpf": "52998224725", "phone": "11999990000", "birth_date": "1990-01-01"}
        for invalid in ({"cpf": "00000000000"}, {"birth_date": "2025-01-01"}, {"phone": "123"}):
            result = self.client.patch(url, {**data, **invalid}, format="json", **self.csrf())
            self.assertEqual(result.status_code, 400)
        result = self.client.patch(url, data, format="json", **self.csrf())
        self.assertTrue(result.data["registration_complete"])
        self.assertNotIn("phone", result.data)
        self.assertNotIn("cpf_digest", result.data)
        retry = self.client.patch(url, data, format="json", **self.csrf())
        self.assertEqual(retry.status_code, 409)

    def test_email_is_unique_ignoring_case_and_surrounding_spaces(self):
        self.assertEqual(self.register(email=" Pessoa@Example.invalid ").status_code, 201)
        self.assertEqual(self.register(email="PESSOA@example.invalid").status_code, 400)
        self.assertEqual(get_user_model().objects.count(), 1)

    def test_email_login_rotation_reload_logout_and_private_output(self):
        self.assertEqual(self.register().status_code, 201)
        old = self.csrf()["HTTP_X_CSRFTOKEN"]
        response = self.client.post(reverse("auth-login"), {
            "email": " PESSOA@EXAMPLE.INVALID ", "password": self.payload["password"],
        }, format="json", HTTP_X_CSRFTOKEN=old)
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("username", response.data)
        self.assertNotIn("password", response.data)
        self.assertNotIn("is_staff", response.data)
        self.assertEqual(self.client.get(reverse("current-user")).data["email"],
                         self.payload["email"])
        self.assertEqual(self.client.post(reverse("auth-logout"), {}, format="json",
                                         HTTP_X_CSRFTOKEN=old).status_code, 403)
        self.assertEqual(self.client.post(reverse("auth-logout"), {}, format="json",
                                         **self.csrf()).status_code, 204)

    def test_invalid_unknown_and_inactive_use_the_same_generic_error(self):
        self.assertEqual(self.register().status_code, 201)
        wrong = self.login(password="incorreta")
        unknown = self.login(email="naoexiste@example.invalid")
        user = get_user_model().objects.get()
        user.is_active = False
        user.save()
        inactive = self.login()
        for response in (wrong, unknown, inactive):
            self.assertEqual(response.status_code, 400)
            self.assertEqual(response.data, {"detail": "E-mail ou senha inválidos."})

    def test_existing_username_and_password_remain_unchanged(self):
        user = get_user_model().objects.create_user(
            username="legacy-synthetic", email="Legacy@Example.invalid",
            password=self.payload["password"], first_name="Legado",
        )
        original_hash = user.password
        self.assertEqual(self.login(email="legacy@example.invalid").status_code, 200)
        user.refresh_from_db()
        self.assertEqual(user.username, "legacy-synthetic")
        self.assertEqual(user.password, original_hash)
        self.assertEqual(user.first_name, "Legado")

    def test_login_rejects_ambiguous_identifier_and_csrf_is_required(self):
        self.assertEqual(self.login(username="outro").status_code, 400)
        self.assertEqual(self.client.post(reverse("auth-login"), {
            "email": self.payload["email"], "password": self.payload["password"],
        }, format="json").status_code, 403)
        self.assertEqual(self.login(email="invalid").status_code, 400)

    def test_professional_registration_without_username_remains_pending(self):
        response = self.register(role="professional", crp="00/999992", specialty="Teste",
                                 approach="Teste sintético")
        self.assertEqual(response.status_code, 201)
        from apps.professionals.models import Professional
        self.assertEqual(Professional.objects.get().review_status, "pending")


class EmailConstraintTests(TestCase):
    def test_database_protects_against_case_and_space_duplicates(self):
        User = get_user_model()
        User.objects.create_user(username="one", email="Email@Example.invalid")
        with self.assertRaises(IntegrityError), transaction.atomic():
            User.objects.create_user(username="two", email=" email@example.invalid ")

    def test_legacy_blank_emails_and_admin_username_remain_supported(self):
        User = get_user_model()
        User.objects.create_user(username="no-email-one")
        admin = User.objects.create_superuser(username="no-email-admin", password="Ficticia-482!")
        client = APIClient()
        self.assertTrue(client.login(username=admin.username, password="Ficticia-482!"))
        self.assertEqual(client.get(reverse("admin:index")).status_code, 200)


class EmailMigrationTests(TransactionTestCase):
    before = ("accounts", "0002_alter_user_role")

    def setUp(self):
        executor = MigrationExecutor(connection)
        self.latest = executor.loader.graph.leaf_nodes()
        executor.migrate([self.before])
        self.old_users = executor.loader.project_state([self.before]).apps.get_model(
            "accounts", "User",
        )

    def tearDown(self):
        # Somente fixtures próprias no banco de teste, antes de reinstalar a constraint.
        self.old_users.objects.filter(username__startswith="migration-check-").delete()
        MigrationExecutor(connection).migrate(self.latest)
        super().tearDown()

    def test_duplicate_preflight_fails_without_exposing_or_changing_accounts(self):
        for username, email in (("one", "Same@example.invalid"),
                                ("two", " same@EXAMPLE.invalid ")):
            self.old_users.objects.create(username=f"migration-check-{username}", email=email)
        original = list(self.old_users.objects.order_by("pk").values())
        with self.assertRaisesRegex(RuntimeError, "Migração bloqueada") as caught:
            MigrationExecutor(connection).migrate(self.latest)
        self.assertNotIn("example.invalid", str(caught.exception))
        self.assertEqual(list(self.old_users.objects.order_by("pk").values()), original)

    def test_valid_legacy_accounts_and_blank_emails_are_not_rewritten(self):
        for index, email in enumerate(("Mixed@Example.invalid", "", "")):
            self.old_users.objects.create(
                username=f"migration-check-{index}", email=email, first_name="Nome repetido",
                password="synthetic-hash-is-preserved",
            )
        original = list(self.old_users.objects.order_by("pk").values())
        MigrationExecutor(connection).migrate(self.latest)
        self.assertEqual(list(self.old_users.objects.order_by("pk").values()), original)


class EmailRegistrationConcurrencyTests(TransactionTestCase):
    @skipUnlessDBFeature("has_select_for_update")
    def test_concurrent_same_email_creates_one_account_only(self):
        cache.clear()
        self.addCleanup(cache.clear)
        barrier = Barrier(2)

        def register(index):
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                return APIClient().post(reverse("auth-register"), {
                    "first_name": "Nome", "last_name": "Fictício",
                    "email": "RACE@example.invalid" if index else "race@example.invalid",
                    "password": "Synthetic-strong-482!", "role": "patient",
                }, format="json").status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(register, range(2)))
        self.assertEqual(sorted(results), [201, 400])
        self.assertEqual(get_user_model().objects.count(), 1)
