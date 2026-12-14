from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from threading import Barrier
from unittest.mock import patch
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.db import close_old_connections, connections
from django.test import TransactionTestCase, override_settings, skipUnlessDBFeature
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from apps.professionals.models import AvailabilitySchedule, SchedulingPreferences

from .bookings import apply_verified_payment
from .models import CareRelationship, Consultation, ConsultationEvent, Patient, PaymentReceipt
from .test_care import professional


@override_settings(PAYPAL_SANDBOX_CLIENT_ID="")
class BookingTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="booking-patient")
        self.patient = Patient.objects.create(
            account=self.user, full_name="Paciente sintético", birth_date="1990-01-01",
            cpf_digest="a" * 64, phone="+5511999990000",
        )
        self.professional = professional("booking-professional")
        self.link = CareRelationship.objects.create(
            patient=self.patient, professional=self.professional, status="active",
            activated_at=timezone.now(),
        )
        day = timezone.localdate() + timedelta(days=3)
        self.start = datetime.combine(day, datetime.min.time(), ZoneInfo("America/Sao_Paulo"))
        self.start += timedelta(hours=10)
        SchedulingPreferences.objects.create(
            professional=self.professional, session_duration_minutes=50, break_minutes=15,
        )
        AvailabilitySchedule.objects.create(professional=self.professional, exceptions=[{
            "date": day.isoformat(), "windows": [{"start": "10:00", "end": "18:00"}],
        }])
        self.url = "/api/v1/me/consultations/"
        self.client.force_authenticate(self.user)

    def reserve(self, **extra):
        return self.client.post(self.url, {
            "professional": self.professional.pk, "starts_at": self.start.isoformat(),
            "policy_version": "2026-12-08", **extra,
        }, format="json")

    def test_reservation_is_not_a_paid_consultation_and_retry_does_not_extend_it(self):
        response = self.reserve()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["status"], "reserved")
        self.assertEqual(response.data["payment_status"], "not_configured")
        self.assertEqual(response.data["amount_cents"], 10000)
        self.assertEqual(response.data["professional_cents"], 4000)
        retry = self.reserve()
        self.assertEqual(retry.status_code, 200)
        self.assertEqual(retry.data["id"], response.data["id"])
        self.assertEqual(retry.data["expires_at"], response.data["expires_at"])
        pk = response.data["id"]
        for action in ("checkout", "room"):
            result = self.client.post(f"{self.url}{pk}/{action}/", {}, format="json")
            self.assertIn(result.status_code, (409, 503))
        self.assertEqual(self.client.patch(f"{self.url}{pk}/", {
            "status": "confirmed",
        }).status_code, 405)

    def test_booked_slot_disappears_from_public_calendar_and_reappears_on_cancel(self):
        response = self.reserve()
        self.assertEqual(response.status_code, 201)
        date = self.start.date().isoformat()
        url = f"/api/v1/professionals/{self.professional.pk}/availability/?start={date}&end={date}"
        slots = self.client.get(url).data["days"][0]["slots"]
        self.assertNotIn(self.start.isoformat(), [item["starts_at"] for item in slots])
        result = self.client.post(f"{self.url}{response.data['id']}/cancel/", {"revision": 1})
        self.assertEqual(result.status_code, 200, result.data)
        self.assertEqual(result.data["status"], "cancelled")
        slots = self.client.get(url).data["days"][0]["slots"]
        self.assertIn(self.start.isoformat(), [item["starts_at"] for item in slots])

    def test_first_paid_visit_does_not_grant_clinical_access(self):
        self.link.delete()
        row = self.paid()
        self.assertFalse(CareRelationship.objects.exists())
        self.client.force_authenticate(self.professional.user)
        self.assertEqual(self.client.get(self.url).data["results"][0]["id"], row.pk)

    def test_legacy_reservation_still_blocks_capacity_and_is_reused(self):
        pk = self.reserve().data["id"]
        Consultation.objects.filter(pk=pk).update(
            relationship=self.link, direct_patient=None, direct_professional=None,
        )
        self.assertEqual(self.reserve().data["id"], pk)
        self.assertEqual(self.client.get(self.url).data["count"], 1)

    def test_incomplete_registration_blocks_checkout(self):
        self.patient.cpf_digest = None
        self.patient.save()
        self.assertEqual(self.reserve().status_code, 400)
        self.assertFalse(Consultation.objects.exists())

    def test_professional_closure_blocks_first_booking_and_late_confirmation(self):
        row = Consultation.objects.get(pk=self.reserve().data["id"])
        self.link.status = "closed"
        self.link.closed_at = timezone.now()
        self.link.closure_reason = "professional_decision"
        self.link.save()
        self.assertEqual(self.reserve().status_code, 409)
        receipt = apply_verified_payment(
            checkout_reference=row.checkout_reference, provider="synthetic-test",
            payment_id="blocked", amount_cents=10000, currency="BRL", paid_at=timezone.now(),
        )
        self.assertEqual(receipt.result, "review")
        self.client.force_authenticate(self.professional.user)
        self.assertEqual(self.client.get(self.url).data["count"], 0)

    def test_pending_relationship_does_not_block_or_allow_financial_injection(self):
        self.link.status = "pending"
        self.link.activated_at = None
        self.link.save()
        self.assertEqual(self.reserve().status_code, 201)
        for field in ("amount_cents", "status", "patient", "professional_cents"):
            self.assertEqual(self.reserve(**{field: 1}).status_code, 400)
        self.assertEqual(self.reserve(policy_version="unapproved").status_code, 400)
        self.assertEqual(self.reserve(starts_at=(self.start + timedelta(minutes=1)).isoformat())
                         .status_code, 409)

    def test_other_users_and_staff_do_not_get_participant_access(self):
        response = self.reserve()
        self.assertEqual(response.status_code, 201)
        pk = response.data["id"]
        for role in ("patient", "guardian", "professional"):
            other = get_user_model().objects.create_user(
                username=f"outsider-{role}", role=role, is_staff=True,
            )
            self.client.force_authenticate(other)
            self.assertIn(self.client.get(f"{self.url}{pk}/").status_code, (403, 404))
            for action in ("cancel", "checkout", "room"):
                self.assertIn(self.client.post(f"{self.url}{pk}/{action}/", {}).status_code,
                              (403, 404))
        self.client.force_authenticate(self.professional.user)
        data = self.client.get(self.url).data
        self.assertEqual(data["count"], 0)
        self.assertEqual(self.client.get(f"{self.url}{pk}/").status_code, 404)

    @override_settings(BOOKINGS_ENABLED=False)
    def test_unfinished_module_is_blocked_on_hosted_environment(self):
        self.assertEqual(self.reserve().status_code, 503)

    def test_anonymous_and_csrf_are_not_bypassed(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.reserve().status_code, 403)
        from rest_framework.test import APIClient
        client = APIClient(enforce_csrf_checks=True)
        client.force_login(self.user)
        self.assertEqual(client.post(self.url, {}).status_code, 403)

    def paid(self):
        response = self.reserve()
        self.assertEqual(response.status_code, 201)
        row = Consultation.objects.get(pk=response.data["id"])
        receipt = apply_verified_payment(
            checkout_reference=row.checkout_reference, provider="synthetic-test",
            payment_id=f"synthetic-{row.pk}", amount_cents=10000, currency="BRL",
            paid_at=timezone.now(),
        )
        self.assertEqual(receipt.result, "confirmed")
        row.refresh_from_db()
        return row

    def test_verified_receipt_confirms_both_agendas_and_duplicate_is_noop(self):
        row = self.paid()
        receipt = PaymentReceipt.objects.get()
        count = ConsultationEvent.objects.count()
        duplicate = apply_verified_payment(
            checkout_reference=row.checkout_reference, provider=receipt.provider,
            payment_id=receipt.payment_id, amount_cents=10000, currency="BRL",
            paid_at=receipt.paid_at,
        )
        self.assertEqual(duplicate.pk, receipt.pk)
        self.assertEqual(ConsultationEvent.objects.count(), count)
        for user in (self.user, self.professional.user):
            self.client.force_authenticate(user)
            data = self.client.get(self.url).data["results"][0]
            self.assertEqual(data["status"], "confirmed")
            self.assertEqual(data["payment_status"], "paid")
            self.assertEqual(self.client.post(f"{self.url}{row.pk}/room/", {}).status_code, 503)

    def test_amount_mismatch_goes_to_review_not_confirmation(self):
        response = self.reserve()
        row = Consultation.objects.get(pk=response.data["id"])
        receipt = apply_verified_payment(
            checkout_reference=row.checkout_reference, provider="synthetic-test",
            payment_id="wrong-amount", amount_cents=9999, currency="BRL", paid_at=timezone.now(),
        )
        self.assertEqual(receipt.result, "review")
        row.refresh_from_db()
        self.assertEqual(row.status, "cancelled")
        self.assertEqual(row.payment_status, "review")

    def test_payment_after_expiration_never_confirms(self):
        response = self.reserve()
        row = Consultation.objects.get(pk=response.data["id"])
        Consultation.objects.filter(pk=row.pk).update(
            expires_at=timezone.now() - timedelta(seconds=1),
        )
        receipt = apply_verified_payment(
            checkout_reference=row.checkout_reference, provider="synthetic-test",
            payment_id="late", amount_cents=10000, currency="BRL", paid_at=timezone.now(),
        )
        self.assertEqual(receipt.result, "review")
        self.assertTrue(Consultation.objects.get(pk=row.pk).needs_review)

    def test_notification_delayed_but_payment_in_time_can_confirm_if_slot_still_free(self):
        response = self.reserve()
        row = Consultation.objects.get(pk=response.data["id"])
        paid_at = timezone.now()
        with patch("django.utils.timezone.now", return_value=row.expires_at + timedelta(seconds=1)):
            receipt = apply_verified_payment(
                checkout_reference=row.checkout_reference, provider="synthetic-test",
                payment_id="delayed-notification", amount_cents=10000,
                currency="BRL", paid_at=paid_at,
            )
        self.assertEqual(receipt.result, "confirmed")

    def test_expired_reservation_is_free_but_delayed_payment_cannot_steal_new_hold(self):
        response = self.reserve()
        row = Consultation.objects.get(pk=response.data["id"])
        paid_at = timezone.now()
        with patch("django.utils.timezone.now", return_value=row.expires_at + timedelta(seconds=1)):
            self.assertEqual(self.client.get(self.url).data["results"][0]["status"], "expired")
            new = self.reserve()
            self.assertEqual(new.status_code, 201)
            self.assertNotEqual(new.data["id"], row.pk)
            receipt = apply_verified_payment(
                checkout_reference=row.checkout_reference, provider="synthetic-test",
                payment_id="delayed-taken", amount_cents=10000, currency="BRL", paid_at=paid_at,
            )
            self.assertEqual(receipt.result, "review")
            self.assertEqual(Consultation.objects.get(pk=new.data["id"]).status, "reserved")

    def test_cancel_paid_consultation_requests_refund_not_refunded(self):
        row = self.paid()
        result = self.client.post(f"{self.url}{row.pk}/cancel/", {"revision": row.revision})
        self.assertEqual(result.status_code, 200, result.data)
        self.assertEqual(result.data["status"], "cancelled")
        self.assertEqual(result.data["payment_status"], "refund_requested")
        self.assertEqual(self.client.post(f"{self.url}{row.pk}/cancel/", {
            "revision": row.revision,
        }).status_code, 409)

    def test_late_cancellation_retains_consultation_for_administrative_review(self):
        row = self.paid()
        with patch("django.utils.timezone.now", return_value=row.starts_at - timedelta(hours=23)):
            result = self.client.post(f"{self.url}{row.pk}/cancel/", {"revision": row.revision})
        self.assertEqual(result.status_code, 200, result.data)
        self.assertEqual(result.data["status"], "confirmed")
        self.assertTrue(result.data["needs_review"])
        self.assertEqual(result.data["payment_status"], "paid")

    def test_reschedule_preserves_payment_and_audits_original_time(self):
        row = self.paid()
        target = self.start + timedelta(minutes=65)
        result = self.client.post(f"{self.url}{row.pk}/reschedule/", {
            "revision": row.revision, "starts_at": target.isoformat(),
        })
        self.assertEqual(result.status_code, 200, result.data)
        self.assertEqual(result.data["payment_status"], "paid")
        self.assertEqual(Consultation.objects.get(pk=row.pk).starts_at, target)
        self.assertEqual(row.events.get(kind="rescheduled_from").starts_at, self.start)
        self.assertEqual(row.receipts.count(), 1)

    def test_failed_reschedule_leaves_original_untouched(self):
        row = self.paid()
        result = self.client.post(f"{self.url}{row.pk}/reschedule/", {
            "revision": row.revision,
            "starts_at": (self.start + timedelta(minutes=1)).isoformat(),
        })
        self.assertEqual(result.status_code, 409)
        row.refresh_from_db()
        self.assertEqual(row.starts_at, self.start)
        self.assertEqual(row.revision, 2)
        self.assertFalse(row.events.filter(kind="rescheduled_from").exists())

    def test_explicit_outcome_only_professional_after_end_and_no_auto_completion(self):
        row = self.paid()
        url = f"{self.url}{row.pk}/outcome/"
        payload = {"revision": row.revision, "outcome": "patient_absent"}
        self.assertEqual(self.client.post(url, payload).status_code, 403)
        self.client.force_authenticate(self.professional.user)
        self.assertEqual(self.client.post(url, payload).status_code, 409)
        with patch("django.utils.timezone.now", return_value=row.ends_at + timedelta(seconds=1)):
            self.assertEqual(self.client.get(self.url).data["results"][0]["status"], "confirmed")
            result = self.client.post(url, payload)
        self.assertEqual(result.status_code, 200, result.data)
        self.assertEqual(result.data["status"], "patient_absent")
        self.assertTrue(result.data["needs_review"])

    def test_public_overlap_includes_break_after_preferences_change(self):
        self.paid()
        AvailabilitySchedule.objects.filter(professional=self.professional).update(exceptions=[{
            "date": self.start.date().isoformat(),
            "windows": [{"start": "09:30", "end": "18:00"}],
        }])
        # A nova grade tem 10:35, mas o bloco contratado anterior termina às 11:05.
        target = self.start + timedelta(minutes=35)
        self.assertEqual(self.reserve(starts_at=target.isoformat()).status_code, 409)
        date = self.start.date().isoformat()
        data = self.client.get(
            f"/api/v1/professionals/{self.professional.pk}/availability/?start={date}&end={date}",
        ).data
        self.assertNotIn(target.isoformat(), [s["starts_at"] for s in data["days"][0]["slots"]])

    def test_cancel_at_exact_24_hours_is_free(self):
        row = self.paid()
        with patch("django.utils.timezone.now", return_value=row.starts_at - timedelta(hours=24)):
            response = self.client.post(f"{self.url}{row.pk}/cancel/", {"revision": row.revision})
        self.assertEqual(response.data["payment_status"], "refund_requested")
        self.assertEqual(response.data["status"], "cancelled")

    def test_professional_can_cancel_late_with_refund_requested(self):
        row = self.paid()
        self.client.force_authenticate(self.professional.user)
        with patch("django.utils.timezone.now", return_value=row.starts_at - timedelta(hours=1)):
            response = self.client.post(f"{self.url}{row.pk}/cancel/", {"revision": row.revision})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "cancelled")
        self.assertEqual(response.data["payment_status"], "refund_requested")

    def test_professional_absence_requests_refund_not_professional_payment(self):
        row = self.paid()
        self.client.force_authenticate(self.professional.user)
        with patch("django.utils.timezone.now", return_value=row.ends_at + timedelta(seconds=1)):
            result = self.client.post(f"{self.url}{row.pk}/outcome/", {
                "revision": row.revision, "outcome": "professional_absent",
            })
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.data["payment_status"], "refund_requested")
        self.assertEqual(result.data["status"], "professional_absent")

    def test_no_public_confirmation_endpoint_and_receipt_mismatch_is_rejected(self):
        row = self.paid()
        self.assertEqual(self.client.post(f"{self.url}{row.pk}/confirm/", {}).status_code, 404)
        from .care_views import Conflict
        receipt = PaymentReceipt.objects.get()
        with self.assertRaises(Conflict):
            apply_verified_payment(
                checkout_reference=row.checkout_reference, provider=receipt.provider,
                payment_id=receipt.payment_id, amount_cents=1, currency="BRL",
                paid_at=receipt.paid_at,
            )
        self.assertEqual(PaymentReceipt.objects.count(), 1)

    def test_new_receipt_for_already_confirmed_consultation_needs_review(self):
        row = self.paid()
        receipt = apply_verified_payment(
            checkout_reference=row.checkout_reference, provider="synthetic-test",
            payment_id="extra-payment", amount_cents=10000, currency="BRL", paid_at=timezone.now(),
        )
        self.assertEqual(receipt.result, "review")
        row.refresh_from_db()
        self.assertTrue(row.needs_review)
        self.assertEqual(row.status, "confirmed")
        self.assertEqual(row.payment_status, "paid")

    def test_room_rechecks_professional_eligibility_even_after_payment(self):
        row = self.paid()
        self.professional.review_status = "suspended"
        self.professional.save()
        self.assertEqual(self.client.post(f"{self.url}{row.pk}/room/", {}).status_code, 404)


class BookingConcurrencyTests(TransactionTestCase):
    client_class = APIClient
    setUp = BookingTests.setUp

    @skipUnlessDBFeature("has_select_for_update")
    def test_two_patients_cannot_reserve_same_slot(self):
        other = get_user_model().objects.create_user(username="booking-race-other")
        patient = Patient.objects.create(
            account=other, full_name="Outro paciente sintético", birth_date="1990-01-01",
            cpf_digest="b" * 64, phone="+5511999990001",
        )
        CareRelationship.objects.create(
            patient=patient, professional=self.professional, status="active",
            activated_at=timezone.now(),
        )
        barrier = Barrier(2)

        def attempt(user):
            close_old_connections()
            try:
                client = APIClient()
                client.force_authenticate(user)
                barrier.wait(timeout=10)
                return client.post(self.url, {
                    "professional": self.professional.pk, "starts_at": self.start.isoformat(),
                    "policy_version": "2026-12-08",
                }).status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(attempt, [self.user, other]))
        self.assertEqual(sorted(results), [201, 409])
        self.assertEqual(Consultation.objects.count(), 1)
