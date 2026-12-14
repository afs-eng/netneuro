from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework.test import APITestCase

from . import test_bookings


@override_settings(DEBUG=False, NETNEURO_HOMOLOGATION=True, BOOKINGS_ENABLED=True,
                   CLINICAL_DRAFTS_ENABLED=False)
class HostedSandboxTests(APITestCase):
    setUp = test_bookings.BookingTests.setUp
    reserve = test_bookings.BookingTests.reserve

    def test_new_accounts_can_book_without_prior_relationship_or_id_list(self):
        self.link.delete()
        response = self.reserve()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["status"], "reserved")
        self.assertEqual(self.client.get(self.url).data["count"], 1)
        self.client.force_authenticate(self.professional.user)
        self.assertEqual(self.client.get(self.url).data["count"], 0)
        self.assertEqual(self.reserve().status_code, 403)

    def test_other_accounts_cannot_read_another_patients_booking(self):
        pk = self.reserve().data["id"]
        user = get_user_model().objects.create_user(username="other", is_staff=True)
        self.client.force_authenticate(user)
        self.assertEqual(self.client.get(self.url).data["count"], 0)
        self.assertEqual(self.client.get(f"{self.url}{pk}/").status_code, 404)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_suspended_professional_cannot_receive_new_bookings(self):
        self.professional.review_status = "suspended"
        self.professional.save()
        self.assertEqual(self.reserve().status_code, 404)

    def test_clinical_endpoint_stays_blocked_and_opt_out_disables_booking(self):
        self.client.force_authenticate(self.professional.user)
        response = self.client.get(
            f"/api/v1/me/professional/care-relationships/{self.link.pk}/records/",
        )
        self.assertEqual(response.status_code, 404)
        with override_settings(NETNEURO_HOMOLOGATION=False, BOOKINGS_ENABLED=False):
            self.assertEqual(self.client.get(self.url).status_code, 503)
