from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import IntegrityError, close_old_connections, connections, transaction
from django.test import TransactionTestCase, override_settings, skipUnlessDBFeature
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from .models import CareRelationship, ClinicalAddendum, ClinicalDraft, ClinicalDraftEvent, Patient
from .test_care import professional


def active_link():
    owner = get_user_model().objects.create_user(username="synthetic-record-patient")
    patient = Patient.objects.create(
        account=owner, full_name="Paciente sintético", birth_date="1990-01-01",
    )
    profile = professional("synthetic-record-professional")
    return CareRelationship.objects.create(
        patient=patient, professional=profile, status="active", activated_at=timezone.now(),
    )


@override_settings(CLINICAL_DRAFTS_ENABLED=True)
class ClinicalDraftTests(APITestCase):
    def setUp(self):
        self.link = active_link()
        self.client.force_authenticate(self.link.professional.user)
        self.url = f"/api/v1/me/professional/care-relationships/{self.link.pk}/records/"
        self.payload = {
            "kind": "anamnesis", "occurred_on": "2026-01-01",
            "demand": "Demanda sintética", "objectives": "Objetivo sintético",
            "content": "Texto exclusivamente fictício.",
        }

    def create_draft(self):
        response = self.client.post(self.url, self.payload)
        self.assertEqual(response.status_code, 201, response.data)
        return response.data

    def test_create_list_read_update_and_audit_without_content(self):
        result = self.create_draft()
        self.assertEqual(result["status"], "draft")
        self.assertEqual(result["revision"], 1)
        self.assertEqual(result["author"], self.link.professional.user_id)
        response = self.client.get(self.url)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["relationship"]["patient_name"], "Paciente sintético")
        self.assertTrue(response.data["relationship"]["can_write"])
        self.assertNotIn("content", response.data["results"][0])
        self.assertIn("no-store", response["Cache-Control"])
        detail = f"{self.url}{result['id']}/"
        self.assertEqual(self.client.get(detail).data["content"], self.payload["content"])
        response = self.client.patch(detail, {
            "revision": 1, "occurred_on": "2026-01-01", "demand": "Demanda revisada",
            "objectives": "Objetivo sintético", "content": "Rascunho atualizado.",
        })
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["revision"], 2)
        self.assertEqual(ClinicalDraft.objects.get().content, "Rascunho atualizado.")
        self.assertEqual(list(ClinicalDraftEvent.objects.order_by("pk").values_list(
            "kind", flat=True,
        )), ["created", "listed", "read", "updated"])
        self.assertEqual(ClinicalDraftEvent.objects.filter(kind="updated").get().revision, 2)
        field_names = {field.name for field in ClinicalDraftEvent._meta.fields}
        self.assertFalse({"content", "demand", "objectives"} & field_names)

    def test_stale_update_returns_conflict_without_other_version_content(self):
        result = self.create_draft()
        detail = f"{self.url}{result['id']}/"
        payload = {key: value for key, value in self.payload.items() if key != "kind"}
        self.assertEqual(self.client.patch(detail, {**payload, "revision": 1}).status_code, 200)
        response = self.client.patch(detail, {**payload, "revision": 1})
        self.assertEqual(response.status_code, 409)
        self.assertNotIn(self.payload["content"], str(response.data))
        self.assertEqual(ClinicalDraft.objects.get().revision, 2)
        self.assertEqual(ClinicalDraftEvent.objects.filter(kind="updated").count(), 1)

    def test_forbidden_fields_and_methods_no_direct_status_change_or_delete(self):
        for field in ("author", "relationship", "status", "revision", "finalized_at"):
            with self.subTest(field=field):
                self.assertEqual(self.client.post(
                    self.url, {**self.payload, field: 1},
                ).status_code, 400)
        result = self.create_draft()
        detail = f"{self.url}{result['id']}/"
        for method in ("delete", "put", "post"):
            self.assertEqual(getattr(self.client, method)(detail, {}).status_code, 405)
        self.assertEqual(self.client.patch(detail, {
            "revision": 1, "kind": "evolution",
        }).status_code, 400)
        self.assertEqual(self.client.patch(detail, {"content": "Sem versão"}).status_code, 400)
        self.assertEqual(ClinicalDraft.objects.get().revision, 1)

    def test_empty_future_oversized_or_invalid_payload_rejected(self):
        future = (timezone.localdate() + timedelta(days=1)).isoformat()
        for data in (
            {**self.payload, "kind": "invented"},
            {**self.payload, "occurred_on": future},
            {**self.payload, "content": "x" * 20001},
            {**self.payload, "demand": "", "objectives": "", "content": "  "},
        ):
            with self.subTest(keys=list(data)):
                self.assertEqual(self.client.post(self.url, data).status_code, 400)
        self.assertFalse(ClinicalDraft.objects.exists())

    def test_isolation_even_superuser_and_same_patient_other_professional(self):
        result = self.create_draft()
        outsider = professional("synthetic-record-outsider")
        outsider.user.is_staff = True
        outsider.user.is_superuser = True
        outsider.user.save()
        other_link = CareRelationship.objects.create(
            patient=self.link.patient, professional=outsider,
            status="active", activated_at=timezone.now(),
        )
        self.client.force_authenticate(outsider.user)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertEqual(self.client.post(self.url, self.payload).status_code, 404)
        self.assertEqual(self.client.get(f"{self.url}{result['id']}/").status_code, 404)
        own_url = f"/api/v1/me/professional/care-relationships/{other_link.pk}/records/"
        self.assertEqual(self.client.get(own_url).data["count"], 0)
        self.assertEqual(self.client.get(f"{own_url}{result['id']}/").status_code, 404)
        self.assertEqual(self.client.patch(f"{own_url}{result['id']}/", {
            "revision": 1, "content": "Não autorizado",
        }).status_code, 404)
        self.assertEqual(ClinicalDraft.objects.get().revision, 1)

    def test_patient_guardian_administrator_and_anonymous_denied(self):
        result = self.create_draft()
        for user in (
            None, self.link.patient.account,
            get_user_model().objects.create_user(
                username="synthetic-record-guardian", role="guardian",
            ),
            get_user_model().objects.create_user(username="synthetic-record-admin", is_staff=True,
                                                 is_superuser=True),
        ):
            self.client.force_authenticate(user)
            self.assertEqual(self.client.get(self.url).status_code, 403)
            self.assertEqual(self.client.post(self.url, self.payload).status_code, 403)
            self.assertEqual(self.client.get(f"{self.url}{result['id']}/").status_code, 403)

    def test_pending_withdrawn_or_suspended_cannot_open_records(self):
        for status in ("pending", "withdrawn"):
            self.link.status = status
            self.link.activated_at = None
            self.link.save()
            self.assertEqual(self.client.get(self.url).status_code, 404)
            self.assertEqual(self.client.post(self.url, self.payload).status_code, 404)
        self.link.status = "active"
        self.link.activated_at = timezone.now()
        self.link.save()
        self.link.professional.review_status = "suspended"
        self.link.professional.save()
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_closed_relationship_is_read_only(self):
        result = self.create_draft()
        self.link.status = "closed"
        self.link.closed_at = timezone.now()
        self.link.closure_reason = "professional_decision"
        self.link.save()
        self.assertFalse(self.client.get(self.url).data["relationship"]["can_write"])
        self.assertEqual(self.client.get(f"{self.url}{result['id']}/").status_code, 200)
        self.assertEqual(self.client.post(self.url, self.payload).status_code, 409)
        self.assertEqual(self.client.patch(f"{self.url}{result['id']}/", {
            "revision": 1, "content": "Não deve salvar",
        }).status_code, 409)
        self.assertEqual(ClinicalDraft.objects.get().revision, 1)

    def test_minor_and_inactive_patient_cannot_be_promoted_by_direct_link(self):
        self.link.patient.birth_date = "2015-01-01"
        self.link.patient.save()
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.assertEqual(self.client.post(self.url, self.payload).status_code, 403)
        self.link.patient.birth_date = "1990-01-01"
        self.link.patient.save()
        self.link.patient.account.is_active = False
        self.link.patient.account.save()
        self.assertEqual(self.client.post(self.url, self.payload).status_code, 403)

    def test_csrf_and_disabled_production_capability(self):
        client = APIClient(enforce_csrf_checks=True)
        client.force_login(self.link.professional.user)
        self.assertEqual(client.post(self.url, self.payload).status_code, 403)
        token = client.get("/api/v1/auth/csrf/").data["csrfToken"]
        self.assertEqual(client.post(
            self.url, self.payload, HTTP_X_CSRFTOKEN=token,
        ).status_code, 201)
        with override_settings(CLINICAL_DRAFTS_ENABLED=False):
            self.assertEqual(self.client.get(self.url).status_code, 404)
            self.assertEqual(self.client.post(self.url, self.payload).status_code, 404)

    def test_audit_failure_rolls_back_content_and_revision(self):
        result = self.create_draft()
        with patch("apps.patients.record_views.ClinicalDraftEvent.objects.create",
                   side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                self.client.patch(f"{self.url}{result['id']}/", {
                    **{key: value for key, value in self.payload.items() if key != "kind"},
                    "revision": 1, "content": "Texto não confirmado",
                })
        self.assertEqual(ClinicalDraft.objects.get().revision, 1)
        self.assertEqual(ClinicalDraft.objects.get().content, self.payload["content"])

    def test_read_audit_failure_does_not_return_clinical_content(self):
        result = self.create_draft()
        self.client.raise_request_exception = False
        with patch("apps.patients.record_views.ClinicalDraftEvent.objects.create",
                   side_effect=RuntimeError("synthetic-audit-failure")):
            response = self.client.get(f"{self.url}{result['id']}/")
        self.assertEqual(response.status_code, 500)
        self.assertNotContains(response, self.payload["content"], status_code=500)

    def test_finalize_preserves_original_identity_and_rejects_edit_delete_repeat(self):
        result = self.create_draft()
        detail = f"{self.url}{result['id']}/"
        response = self.client.post(f"{detail}finalize/", {"revision": 1, "confirm": True})
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["status"], "finalized")
        self.assertEqual(response.data["revision"], 2)
        self.assertEqual(response.data["finalized_by"], self.link.professional.user_id)
        self.assertIsNotNone(response.data["finalized_at"])
        self.assertEqual(response.data["patient_name_at_finalization"], "Paciente sintético")
        self.assertEqual(response.data["content"], self.payload["content"])
        self.assertEqual(response.data["occurred_on"], self.payload["occurred_on"])
        self.assertEqual(self.client.post(f"{detail}finalize/", {
            "revision": 2, "confirm": True,
        }).status_code, 409)
        self.assertEqual(self.client.patch(detail, {
            **{k: v for k, v in self.payload.items() if k != "kind"},
            "revision": 2, "content": "Tentativa de sobrescrita",
        }).status_code, 409)
        self.assertEqual(self.client.delete(detail).status_code, 405)
        self.link.patient.full_name = "Nome sintético posteriormente corrigido"
        self.link.patient.save()
        self.assertEqual(self.client.get(detail).data["patient_name_at_finalization"],
                         "Paciente sintético")
        self.assertEqual(ClinicalDraftEvent.objects.filter(kind="finalized").count(), 1)

    def test_finalize_requires_saved_revision_confirmation_and_complete_fields(self):
        result = self.create_draft()
        action = f"{self.url}{result['id']}/finalize/"
        for payload in ({}, {"revision": 1}, {"revision": 1, "confirm": False},
                        {"revision": 1, "confirm": True, "content": "Injeção"}):
            self.assertEqual(self.client.post(action, payload).status_code, 400)
        self.assertEqual(self.client.post(action, {
            "revision": 9, "confirm": True,
        }).status_code, 409)
        ClinicalDraft.objects.filter(pk=result["id"]).update(objectives="")
        self.assertEqual(self.client.post(action, {
            "revision": 1, "confirm": True,
        }).status_code, 400)
        self.assertEqual(ClinicalDraft.objects.get().status, "draft")

    def test_addenda_append_with_reason_revision_and_audit_no_rewrite(self):
        result = self.create_draft()
        detail = f"{self.url}{result['id']}/"
        self.assertEqual(self.client.post(f"{detail}finalize/", {
            "revision": 1, "confirm": True,
        }).status_code, 200)
        original = self.client.get(detail).data
        payload = {"revision": 2, "reason": "Correção sintética justificada",
                   "content": "Complemento sintético, preservando original", "confirm": True}
        response = self.client.post(f"{detail}addenda/", payload)
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["revision"], 3)
        self.assertEqual(response.data["author"], self.link.professional.user_id)
        self.assertEqual(response.data["reason"], payload["reason"])
        self.assertEqual(self.client.post(f"{detail}addenda/", payload).status_code, 409)
        after = self.client.get(detail).data
        for key in ("content", "demand", "objectives", "occurred_on", "updated_at",
                    "finalized_at", "finalized_by", "patient_name_at_finalization"):
            self.assertEqual(after[key], original[key], key)
        listing = self.client.get(f"{detail}addenda/")
        self.assertEqual(listing.data["count"], 1)
        self.assertEqual(listing.data["results"][0]["content"], payload["content"])
        self.assertIn("no-store", listing["Cache-Control"])
        for method in ("put", "patch", "delete"):
            self.assertEqual(getattr(self.client, method)(f"{detail}addenda/", {}).status_code,
                             405)
        self.assertEqual(ClinicalDraftEvent.objects.filter(kind="amended").count(), 1)
        self.assertEqual(ClinicalDraftEvent.objects.filter(kind="addenda_read").count(), 1)

    def test_addendum_requires_finalized_record_nonblank_reason_and_content(self):
        result = self.create_draft()
        detail = f"{self.url}{result['id']}/"
        payload = {"revision": 1, "reason": "Correção sintética", "content": "Texto sintético",
                   "confirm": True}
        self.assertEqual(self.client.post(f"{detail}addenda/", payload).status_code, 409)
        self.client.post(f"{detail}finalize/", {"revision": 1, "confirm": True})
        payload["revision"] = 2
        for field, value in (("reason", "  "), ("content", ""), ("confirm", False),
                             ("reason", "x" * 2001), ("content", "x" * 20001),
                             ("author", 1), ("created_at", "2020-01-01")):
            self.assertEqual(self.client.post(f"{detail}addenda/", {
                **payload, field: value,
            }).status_code, 400)
        self.assertEqual(ClinicalDraft.objects.get().revision, 2)

    def test_new_actions_keep_authorization_closed_history_and_production_gate(self):
        result = self.create_draft()
        detail = f"{self.url}{result['id']}/"
        self.client.post(f"{detail}finalize/", {"revision": 1, "confirm": True})
        final_payload = {"revision": 2, "confirm": True}
        amend_payload = {**final_payload, "reason": "Correção", "content": "Sintético"}
        outsider = professional("synthetic-final-outsider")
        outsider.user.is_staff = outsider.user.is_superuser = True
        outsider.user.save()
        for user, expected in ((None, 403), (self.link.patient.account, 403),
                               (outsider.user, 404)):
            self.client.force_authenticate(user)
            self.assertEqual(self.client.post(f"{detail}finalize/", final_payload).status_code,
                             expected)
            self.assertEqual(self.client.post(f"{detail}addenda/", amend_payload).status_code,
                             expected)
            self.assertEqual(self.client.get(f"{detail}addenda/").status_code, expected)
        self.client.force_authenticate(self.link.professional.user)
        self.link.status = "closed"
        self.link.closed_at = timezone.now()
        self.link.closure_reason = "professional_decision"
        self.link.save()
        self.assertEqual(self.client.get(detail).status_code, 200)
        self.assertEqual(self.client.get(f"{detail}addenda/").status_code, 200)
        self.assertEqual(self.client.post(f"{detail}addenda/", amend_payload).status_code, 409)
        self.assertEqual(self.client.post(f"{detail}finalize/", final_payload).status_code, 409)
        with override_settings(CLINICAL_DRAFTS_ENABLED=False):
            self.assertEqual(self.client.get(f"{detail}addenda/").status_code, 404)
            self.assertEqual(self.client.post(f"{detail}finalize/", final_payload).status_code,
                             404)

    def test_finalize_and_addendum_rollback_if_audit_fails(self):
        result = self.create_draft()
        detail = f"{self.url}{result['id']}/"
        with patch("apps.patients.record_views.ClinicalDraftEvent.objects.create",
                   side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                self.client.post(f"{detail}finalize/", {"revision": 1, "confirm": True})
        self.assertEqual(ClinicalDraft.objects.get().status, "draft")
        self.assertEqual(ClinicalDraft.objects.get().revision, 1)
        self.client.post(f"{detail}finalize/", {"revision": 1, "confirm": True})
        with patch("apps.patients.record_views.ClinicalDraftEvent.objects.create",
                   side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                self.client.post(f"{detail}addenda/", {
                    "revision": 2, "confirm": True, "reason": "Correção", "content": "Sintético",
                })
        record = ClinicalDraft.objects.get()
        self.assertEqual(record.revision, 2)
        self.assertEqual(record.addenda.count(), 0)

    def test_finalization_consistency_database_constraint(self):
        result = self.create_draft()
        for update in ({"status": "finalized"}, {"finalized_at": timezone.now()},
                       {"status": "invalid"}):
            with self.assertRaises(IntegrityError), transaction.atomic():
                ClinicalDraft.objects.filter(pk=result["id"]).update(**update)
        detail = f"{self.url}{result['id']}/"
        self.client.post(f"{detail}finalize/", {"revision": 1, "confirm": True})
        for update in ({"finalized_by": None}, {"finalized_at": None}, {"content": ""},
                       {"finalized_by": self.link.patient.account_id}):
            with self.assertRaises(IntegrityError), transaction.atomic():
                ClinicalDraft.objects.filter(pk=result["id"]).update(**update)

    def test_new_mutations_require_csrf_and_do_not_accept_other_methods(self):
        result = self.create_draft()
        detail = f"{self.url}{result['id']}/"
        client = APIClient(enforce_csrf_checks=True)
        client.force_login(self.link.professional.user)
        for action in ("finalize", "addenda"):
            self.assertEqual(client.post(f"{detail}{action}/", {
                "revision": 1, "confirm": True,
            }).status_code, 403)
            for method in ("patch", "put", "delete"):
                self.assertEqual(getattr(self.client, method)(
                    f"{detail}{action}/", {},
                ).status_code, 405)

    def test_addenda_paginate_and_reject_cross_record_access(self):
        result = self.create_draft()
        detail = f"{self.url}{result['id']}/"
        self.client.post(f"{detail}finalize/", {"revision": 1, "confirm": True})
        for revision in range(2, 23):
            self.assertEqual(self.client.post(f"{detail}addenda/", {
                "revision": revision, "confirm": True,
                "reason": "Complemento sintético", "content": f"Adendo sintético {revision}",
            }).status_code, 201)
        listing = self.client.get(f"{detail}addenda/").data
        self.assertEqual(listing["count"], 21)
        self.assertIsNotNone(listing["next"])
        self.assertLess(len(listing["results"]), 21)
        outsider = professional("synthetic-addenda-outsider")
        other = CareRelationship.objects.create(
            patient=self.link.patient, professional=outsider,
            status="active", activated_at=timezone.now(),
        )
        self.client.force_authenticate(outsider.user)
        url = (f"/api/v1/me/professional/care-relationships/{other.pk}/"
               f"records/{result['id']}/addenda/")
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post(url, {
            "revision": 23, "confirm": True, "reason": "Injeção", "content": "Não autorizado",
        }).status_code, 404)

    def test_new_actions_deny_suspended_professional_and_minor(self):
        result = self.create_draft()
        detail = f"{self.url}{result['id']}/"
        payload = {"revision": 1, "confirm": True}
        self.link.professional.review_status = "suspended"
        self.link.professional.save()
        self.assertEqual(self.client.post(f"{detail}finalize/", payload).status_code, 403)
        self.assertEqual(self.client.get(f"{detail}addenda/").status_code, 403)
        self.link.professional.review_status = "approved"
        self.link.professional.save()
        self.link.patient.birth_date = "2015-01-01"
        self.link.patient.save()
        self.assertEqual(self.client.post(f"{detail}finalize/", payload).status_code, 403)
        self.assertEqual(self.client.post(f"{detail}addenda/", {
            **payload, "reason": "Sintético", "content": "Sintético",
        }).status_code, 403)
        self.assertEqual(ClinicalDraft.objects.get().status, "draft")


@override_settings(CLINICAL_DRAFTS_ENABLED=True)
class ClinicalDraftConcurrencyTests(TransactionTestCase):
    def race_record_operations(self, action, *, finalized=False, race_with_update=False,
                               race_with_close=False):
        link = active_link()
        client = APIClient()
        client.force_authenticate(link.professional.user)
        base = f"/api/v1/me/professional/care-relationships/{link.pk}/records/"
        result = client.post(base, {
            "kind": "evolution", "occurred_on": "2026-01-01", "demand": "Demanda sintética",
            "objectives": "Objetivos sintéticos", "content": "Original sintético",
        }).data
        detail = f"{base}{result['id']}/"
        revision = 1
        if finalized:
            self.assertEqual(client.post(f"{detail}finalize/", {
                "revision": 1, "confirm": True,
            }).status_code, 200)
            revision = 2
        barrier = Barrier(2)

        def perform(index):
            close_old_connections()
            try:
                local = APIClient()
                local.force_authenticate(link.professional.user)
                barrier.wait(timeout=10)
                if index == 1 and race_with_close:
                    return local.post(
                        f"/api/v1/me/professional/care-relationships/{link.pk}/close/",
                        {"reason": "professional_decision"},
                    ).status_code
                if index == 1 and race_with_update:
                    return local.patch(detail, {
                        "revision": revision, "occurred_on": "2026-01-01", "demand": "Demanda",
                        "objectives": "Objetivo", "content": "Versão concorrente sintética",
                    }).status_code
                payload = {"revision": revision, "confirm": True}
                if action == "addenda":
                    payload.update(reason="Correção sintética", content=f"Complemento {index}")
                return local.post(f"{detail}{action}/", payload).status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs = [pool.submit(perform, index) for index in range(2)]
            results = [job.result(timeout=15) for job in jobs]
        if race_with_close:
            self.assertEqual(results[1], 200)
            self.assertIn(results[0], (200 if action == "finalize" else 201, 409))
            link.refresh_from_db()
            self.assertEqual(link.status, "closed")
            self.assertFalse(ClinicalDraftEvent.objects.filter(
                kind__in=["finalized", "amended"], created_at__gt=link.closed_at,
            ).exists())
            record = ClinicalDraft.objects.get(pk=result["id"])
            self.assertEqual(record.revision, revision + (results[0] != 409))
            return record
        statuses = sorted(results)
        self.assertEqual(statuses, [200 if action == "finalize" else 201, 409])
        record = ClinicalDraft.objects.get(pk=result["id"])
        self.assertEqual(record.revision, revision + 1)
        if finalized:
            self.assertEqual(record.content, "Original sintético")
            self.assertEqual(ClinicalAddendum.objects.count(), 1)
        return record

    @skipUnlessDBFeature("has_select_for_update")
    def test_only_one_concurrent_finalization(self):
        record = self.race_record_operations("finalize")
        self.assertEqual(record.status, "finalized")
        self.assertEqual(ClinicalDraftEvent.objects.filter(kind="finalized").count(), 1)

    @skipUnlessDBFeature("has_select_for_update")
    def test_finalize_racing_update_accepts_only_one_saved_revision(self):
        self.race_record_operations("finalize", race_with_update=True)

    @skipUnlessDBFeature("has_select_for_update")
    def test_only_one_concurrent_addendum_with_same_revision(self):
        self.race_record_operations("addenda", finalized=True)
        self.assertEqual(ClinicalDraftEvent.objects.filter(kind="amended").count(), 1)

    @skipUnlessDBFeature("has_select_for_update")
    def test_finalize_racing_closure(self):
        self.race_record_operations("finalize", race_with_close=True)

    @skipUnlessDBFeature("has_select_for_update")
    def test_addendum_racing_closure(self):
        self.race_record_operations("addenda", finalized=True, race_with_close=True)

    @skipUnlessDBFeature("has_select_for_update")
    def test_closure_racing_write_never_writes_after_closure(self):
        link = active_link()
        draft = ClinicalDraft.objects.create(
            relationship=link, author=link.professional.user, kind="evolution",
            occurred_on="2026-01-01", content="Texto sintético inicial",
        )
        barrier = Barrier(2)

        def perform(close):
            close_old_connections()
            try:
                client = APIClient()
                client.force_authenticate(link.professional.user)
                barrier.wait(timeout=10)
                base = f"/api/v1/me/professional/care-relationships/{link.pk}/"
                if close:
                    return client.post(f"{base}close/", {
                        "reason": "professional_decision",
                    }).status_code
                return client.patch(f"{base}records/{draft.pk}/", {
                    "revision": 1, "occurred_on": "2026-01-01", "demand": "",
                    "objectives": "", "content": "Atualização sintética",
                }).status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            close_job = pool.submit(perform, True)
            write_job = pool.submit(perform, False)
            self.assertEqual(close_job.result(timeout=15), 200)
            write_status = write_job.result(timeout=15)
        self.assertIn(write_status, (200, 409))
        link.refresh_from_db()
        draft.refresh_from_db()
        self.assertEqual(link.status, "closed")
        self.assertEqual(draft.revision, 2 if write_status == 200 else 1)
        self.assertFalse(ClinicalDraftEvent.objects.filter(created_at__gt=link.closed_at).exists())

    @skipUnlessDBFeature("has_select_for_update")
    def test_only_one_write_with_same_revision(self):
        link = active_link()
        draft = ClinicalDraft.objects.create(
            relationship=link, author=link.professional.user, kind="evolution",
            occurred_on="2026-01-01", content="Texto sintético inicial",
        )
        barrier = Barrier(2)

        def update(content):
            close_old_connections()
            try:
                client = APIClient()
                client.force_authenticate(link.professional.user)
                barrier.wait(timeout=10)
                return client.patch(
                    f"/api/v1/me/professional/care-relationships/{link.pk}/records/{draft.pk}/",
                    {"revision": 1, "occurred_on": "2026-01-01", "demand": "",
                     "objectives": "", "content": content},
                ).status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs = [pool.submit(update, text)
                    for text in ("Versão sintética A", "Versão sintética B")]
            self.assertEqual(sorted(job.result(timeout=15) for job in jobs), [200, 409])
        draft.refresh_from_db()
        self.assertEqual(draft.revision, 2)
        self.assertEqual(ClinicalDraftEvent.objects.filter(kind="updated").count(), 1)
