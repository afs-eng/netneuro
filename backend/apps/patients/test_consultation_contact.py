from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework.test import APITestCase

from . import test_bookings


class ConsultationContactTests(APITestCase):
    setUp = test_bookings.BookingTests.setUp
    reserve = test_bookings.BookingTests.reserve
    paid = test_bookings.BookingTests.paid

    def test_private_phone_edit_validation_and_public_exclusion(self):
        self.client.force_authenticate(self.professional.user)
        url = "/api/v1/me/professional/"
        result = self.client.patch(url, {"revision": 1, "whatsapp_phone": "+5511999990000"})
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.data["whatsapp_phone"], "+5511999990000")
        self.assertEqual(result.data["review_status"], "approved")
        self.assertEqual(result.data["revision"], 2)
        self.assertEqual(self.client.patch(url, {
            "revision": 1, "whatsapp_phone": "",
        }).status_code, 409)
        for value in ("https://example.invalid", "5511999990000", "+0012", "+123", "abc"):
            self.assertEqual(self.client.patch(url, {
                "revision": 2, "whatsapp_phone": value,
            }).status_code, 400)
        self.client.force_authenticate(None)
        public = self.client.get(f"/api/v1/professionals/{self.professional.pk}/")
        self.assertEqual(public.status_code, 200)
        self.assertNotIn("whatsapp_phone", public.data)
        self.assertNotIn("999990000", str(public.data))
        self.client.force_authenticate(self.user)
        self.assertEqual(self.client.get(url).status_code, 403)

    def test_phone_can_be_removed_and_public_edits_still_require_review(self):
        self.client.force_authenticate(self.professional.user)
        url = "/api/v1/me/professional/"
        self.professional.whatsapp_phone = "+5511999990000"
        self.professional.save()
        response = self.client.patch(url, {"revision": 1, "whatsapp_phone": ""})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["whatsapp_phone"], "")
        self.assertEqual(response.data["review_status"], "approved")
        response = self.client.patch(url, {
            "revision": 2, "bio": "Apresentação sintética", "whatsapp_phone": "+5511999990000",
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["review_status"], "pending")

    def test_contact_requires_payment_and_configured_phone(self):
        reservation = self.reserve().data
        url = f"{self.url}{reservation['id']}/contact/"
        self.assertEqual(self.client.post(url, {}).status_code, 409)
        self.client.post(f"{self.url}{reservation['id']}/cancel/", {"revision": 1})
        row = self.paid()
        url = f"{self.url}{row.pk}/contact/"
        self.assertEqual(self.client.post(url, {}).status_code, 409)
        clock = patch('apps.patients.booking_views.timezone.now', return_value=row.starts_at)
        clock.start()
        self.addCleanup(clock.stop)
        self.assertEqual(self.client.post(url, {}).status_code, 503)
        self.professional.whatsapp_phone = "+5511999990000"
        self.professional.save()
        response = self.client.post(url, {})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, {"channel": "whatsapp", "phone": "+5511999990000"})
        self.assertIn("no-store", response["Cache-Control"])
        self.assertNotIn("whatsapp_phone", self.client.get(f"{self.url}{row.pk}/").data)
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertEqual(self.client.post(url, {"phone": "+5511999990001"}).status_code, 400)
        for role in ("patient", "professional", "guardian"):
            other = get_user_model().objects.create_user(
                username=f"contact-outsider-{role}", role=role, is_staff=True,
            )
            self.client.force_authenticate(other)
            self.assertIn(self.client.post(url, {}).status_code, (403, 404))
        self.client.force_authenticate(self.professional.user)
        self.assertEqual(self.client.post(url, {}).status_code, 409)
        csrf_client = self.client_class(enforce_csrf_checks=True)
        csrf_client.force_login(self.user)
        self.assertEqual(csrf_client.post(url, {}).status_code, 403)
        self.client.force_authenticate(self.user)
        with override_settings(BOOKINGS_ENABLED=False):
            self.assertEqual(self.client.post(url, {}).status_code, 503)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.post(url, {}).status_code, 403)

    def test_patient_controls_sharing_per_visit_and_only_during_window(self):
        self.link.delete()
        row = self.paid()
        path = f"{self.url}{row.pk}/"
        consent, contact = path + 'contact-consent/', path + 'contact/'
        grant = {"revision": row.revision, "decision": "allow"}
        self.client.force_authenticate(self.professional.user)
        self.assertEqual(self.client.post(consent, grant).status_code, 403)
        self.client.force_authenticate(self.user)
        self.assertEqual(self.client.post(consent, grant).status_code, 200)
        self.client.force_authenticate(self.professional.user)
        self.assertNotIn(self.patient.phone, str(self.client.get(path).data))
        opening = row.starts_at - timedelta(minutes=10)
        with patch('apps.patients.booking_views.timezone.now') as clock:
            clock.return_value = opening - timedelta(seconds=1)
            self.assertEqual(self.client.post(contact, {}).status_code, 409)
            clock.return_value = opening
            response = self.client.post(contact, {})
            self.assertEqual(response.data, {"channel": "whatsapp", "phone": self.patient.phone})
            self.assertIn('no-store', response['Cache-Control'])
            clock.return_value = row.ends_at
            self.assertEqual(self.client.post(contact, {}).status_code, 409)
            clock.return_value = row.starts_at
            self.client.force_authenticate(self.user)
            row.refresh_from_db()
            self.assertEqual(self.client.post(consent, {
                "revision": row.revision, "decision": "revoke",
            }).status_code, 200)
            self.assertEqual(self.client.post(consent, grant).status_code, 409)
            self.client.force_authenticate(self.professional.user)
            self.assertEqual(self.client.post(contact, {}).status_code, 409)

    def test_phone_change_requires_new_consent_before_sharing(self):
        self.user.set_password('Synthetic!42')
        self.user.save()
        row = self.paid()
        path = f'{self.url}{row.pk}/'
        self.assertEqual(self.client.post(path + 'contact-consent/', {
            'revision': row.revision, 'decision': 'allow',
        }).status_code, 200)
        profile = '/api/v1/me/profile/'
        version = self.client.get(profile).data['revision']
        response = self.client.patch(profile, {
            'revision': version, 'current_password': 'Synthetic!42', 'phone': '21999990099',
        }, format='json')
        self.assertEqual(response.status_code, 200)
        self.client.force_authenticate(self.professional.user)
        detail = self.client.get(path).data
        self.assertFalse(detail['patient_contact_allowed'])
        self.assertNotIn('21999990099', str(detail))
        with patch('apps.patients.booking_views.timezone.now', return_value=row.starts_at):
            self.assertEqual(self.client.post(path + 'contact/', {}).status_code, 409)

    def test_contact_rechecks_relationship_status_and_time(self):
        row = self.paid()
        self.professional.whatsapp_phone = "+5511999990000"
        self.professional.save()
        url = f"{self.url}{row.pk}/contact/"
        with patch("apps.patients.booking_views.timezone.now",
                   return_value=row.ends_at + timedelta(seconds=1)):
            self.assertEqual(self.client.post(url, {}).status_code, 409)
        clock = patch('apps.patients.booking_views.timezone.now', return_value=row.starts_at)
        clock.start()
        self.addCleanup(clock.stop)
        row.needs_review = True
        row.save()
        self.assertEqual(self.client.post(url, {}).status_code, 409)
        row.needs_review = False
        row.save()
        self.link.status = "closed"
        self.link.closed_at = row.ends_at
        self.link.closure_reason = "professional_decision"
        self.link.save()
        self.assertEqual(self.client.post(url, {}).status_code, 409)

    def test_cancelled_consultation_and_suspended_professional_do_not_release_contact(self):
        row = self.paid()
        self.professional.whatsapp_phone = "+5511999990000"
        self.professional.review_status = "suspended"
        self.professional.save()
        url = f"{self.url}{row.pk}/contact/"
        with patch('apps.patients.booking_views.timezone.now', return_value=row.starts_at):
            self.assertEqual(self.client.post(url, {}).status_code, 404)
        self.professional.review_status = "approved"
        self.professional.save()
        response = self.client.post(f"{self.url}{row.pk}/cancel/", {"revision": row.revision})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.post(url, {}).status_code, 409)
