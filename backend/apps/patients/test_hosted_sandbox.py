from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework.test import APITestCase

from . import test_bookings


class HostedSandboxTests(APITestCase):
    setUp = test_bookings.BookingTests.setUp
    reserve = test_bookings.BookingTests.reserve

    def hosted(self, ids):
        return override_settings(
            DEBUG=False, NETNEURO_HOMOLOGATION=True, BOOKINGS_ENABLED=True,
            CLINICAL_DRAFTS_ENABLED=False, SANDBOX_TEST_USER_IDS=frozenset(ids),
        )

    def test_only_authorized_synthetic_participants_can_reserve(self):
        with self.hosted([self.user.pk]):
            self.assertEqual(self.reserve().status_code, 403)
        with self.hosted([self.user.pk, self.professional.user_id]):
            response = self.reserve()
            self.assertEqual(response.status_code, 201)
            self.assertEqual(response.data["status"], "reserved")
            self.assertEqual(self.client.get(self.url).status_code, 200)
            self.client.force_authenticate(self.professional.user)
            self.assertEqual(self.client.get(self.url).data["count"], 0)

    def test_staff_and_new_accounts_are_not_authorized_implicitly(self):
        user = get_user_model().objects.create_user(username="not-a-tester", is_staff=True)
        with self.hosted([self.user.pk, self.professional.user_id]):
            self.client.force_authenticate(user)
            self.assertEqual(self.client.get(self.url).status_code, 403)
            self.assertEqual(self.reserve().status_code, 403)

    def test_clinical_endpoint_stays_blocked_and_opt_out_disables_booking(self):
        with self.hosted([self.user.pk, self.professional.user_id]):
            self.client.force_authenticate(self.professional.user)
            response = self.client.get(
                f"/api/v1/me/professional/care-relationships/{self.link.pk}/records/",
            )
            self.assertEqual(response.status_code, 404)
        with override_settings(DEBUG=False, BOOKINGS_ENABLED=False):
            self.assertEqual(self.client.get(self.url).status_code, 503)
