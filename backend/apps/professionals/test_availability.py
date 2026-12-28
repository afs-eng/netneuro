from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from threading import Barrier
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import close_old_connections, connections
from django.test import TransactionTestCase, skipUnlessDBFeature
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from .models import Professional, SchedulingPreferences


def profile_for(username="availability-owner", **extra):
    user = get_user_model().objects.create_user(username=username, role="professional")
    return Professional.objects.create(
        user=user, display_name="Agenda Fictícia", crp=f"00/{Professional.objects.count():06d}",
        specialty="Ansiedade", approach="TCC", **extra,
    )


def configuration():
    return {
        "revision": 0,
        "weekly": [{"weekday": 0, "start": "14:00", "end": "18:00"}],
        "exceptions": [],
    }


class AvailabilityTests(APITestCase):
    def setUp(self):
        self.profile = profile_for(review_status="approved", crp_verified_at=timezone.now())
        SchedulingPreferences.objects.create(
            professional=self.profile, session_duration_minutes=60, break_minutes=15,
        )
        self.private = reverse("professional-availability-self")
        self.public = reverse("professional-availability", args=[self.profile.pk])
        self.client.force_authenticate(self.profile.user)
        clock = patch("django.utils.timezone.now",
                      return_value=datetime(2030, 1, 7, 12, tzinfo=UTC))
        clock.start()
        self.addCleanup(clock.stop)

    def save(self, data=None):
        return self.client.patch(self.private, configuration() if data is None else data,
                                 format="json")

    def slots(self, date="2030-01-07"):
        response = self.client.get(self.public, {"start": date, "end": date})
        self.assertEqual(response.status_code, 200)
        self.assertIn("no-store", response["Cache-Control"])
        return response.data["days"][0]["slots"]

    def test_empty_configuration_and_public_days_without_assumed_hours(self):
        response = self.client.get(self.private)
        self.assertEqual(response.data, {"revision": 0, "weekly": [], "exceptions": []})
        self.assertIn("no-store", response["Cache-Control"])
        self.assertEqual(self.slots(), [])

    def test_save_reload_no_op_and_clear(self):
        response = self.save()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, configuration() | {"revision": 1})
        self.assertEqual(self.client.get(self.private).data, response.data)
        self.assertEqual(self.save(response.data).data["revision"], 1)
        response = self.save({"revision": 1, "weekly": [], "exceptions": []})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.slots(), [])
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.review_status, "approved")
        self.assertEqual(self.profile.revision, 1)

    def test_weekly_slots_include_duration_and_interval_inside_window(self):
        self.assertEqual(self.save().status_code, 200)
        slots = self.slots()
        self.assertEqual([slot["starts_at"] for slot in slots], [
            "2030-01-07T14:00:00-03:00", "2030-01-07T15:15:00-03:00",
            "2030-01-07T16:30:00-03:00",
        ])
        self.assertEqual(slots[0]["ends_at"], "2030-01-07T15:00:00-03:00")
        self.assertEqual(self.slots("2030-01-08"), [])
        self.assertEqual(self.slots("2030-01-14")[0]["starts_at"],
                         "2030-01-14T14:00:00-03:00")

    def test_date_exception_replaces_weekly_and_empty_windows_block_day(self):
        data = configuration() | {"exceptions": [
            {"date": "2030-01-07", "windows": []},
            {"date": "2030-01-08", "windows": [{"start": "10:00", "end": "12:30"}]},
            {"date": "2030-01-14", "windows": [{"start": "09:00", "end": "10:15"}]},
        ]}
        self.assertEqual(self.save(data).status_code, 200)
        self.assertEqual(self.slots(), [])
        self.assertEqual(len(self.slots("2030-01-08")), 2)
        self.assertEqual([slot["starts_at"] for slot in self.slots("2030-01-14")],
                         ["2030-01-14T09:00:00-03:00"])
        self.assertEqual(len(self.slots("2030-01-21")), 3)

    def test_removing_exception_restores_weekly_schedule(self):
        data = configuration() | {"exceptions": [{"date": "2030-01-07", "windows": []}]}
        self.assertEqual(self.save(data).status_code, 200)
        self.assertEqual(self.slots(), [])
        self.assertEqual(self.save(configuration() | {"revision": 1}).status_code, 200)
        self.assertEqual(len(self.slots()), 3)

    def test_elapsed_slots_are_not_returned_and_clock_uses_brasilia(self):
        data = configuration() | {"weekly": [{"weekday": 0, "start": "08:00", "end": "12:00"}]}
        self.assertEqual(self.save(data).status_code, 200)
        self.assertEqual(self.slots()[0]["starts_at"], "2030-01-07T09:15:00-03:00")
        with patch("django.utils.timezone.now", return_value=datetime(2030, 1, 8, 1, tzinfo=UTC)):
            response = self.client.get(self.public)
            self.assertEqual(response.data["start"], "2030-01-07")
            self.assertEqual(response.data["timezone"], "America/Sao_Paulo")

    def test_adjacent_windows_merge_and_short_windows_have_no_slots(self):
        data = configuration() | {"weekly": [
            {"weekday": 0, "start": "14:00", "end": "15:00"},
            {"weekday": 0, "start": "15:00", "end": "16:30"},
        ]}
        self.assertEqual(self.save(data).status_code, 200)
        self.assertEqual(len(self.slots()), 2)
        data = configuration() | {"revision": 1, "weekly": [
            {"weekday": 0, "start": "14:00", "end": "15:00"},
        ]}
        self.assertEqual(self.save(data).status_code, 200)
        self.assertEqual(self.slots(), [])

    def test_saved_one_hour_exception_is_not_a_published_slot_until_break_also_fits(self):
        data = configuration() | {'exceptions': [{
            'date': '2030-01-07', 'windows': [
                {'start': '18:00', 'end': '19:00'},
                {'start': '21:00', 'end': '22:00'},
            ],
        }]}
        self.assertEqual(self.save(data).status_code, 200)
        self.assertEqual(self.client.get(self.private).data['exceptions'], data['exceptions'])
        self.assertEqual(self.slots(), [])
        data['revision'] = 1
        data['exceptions'][0]['windows'][1]['end'] = '22:15'
        self.assertEqual(self.save(data).status_code, 200)
        self.assertEqual(self.slots(), [{
            'starts_at': '2030-01-07T21:00:00-03:00',
            'ends_at': '2030-01-07T22:00:00-03:00',
        }])

    def test_preferences_changes_recalculate_without_changing_availability_revision(self):
        self.save()
        prefs = SchedulingPreferences.objects.get(professional=self.profile)
        prefs.session_duration_minutes = 50
        prefs.break_minutes = 15
        prefs.save()
        self.assertEqual(self.slots()[1]["starts_at"], "2030-01-07T15:05:00-03:00")
        self.assertEqual(self.client.get(self.private).data["revision"], 1)
        prefs.delete()
        self.assertEqual(self.slots(), [])

    def test_invalid_shapes_overlaps_and_unknown_fields_are_rejected_atomically(self):
        invalid = [
            {"weekly": [{"weekday": 7, "start": "14:00", "end": "18:00"}]},
            {"weekly": [{"weekday": 0, "start": "18:00", "end": "14:00"}]},
            {"weekly": [{"weekday": 0, "start": "14:00", "end": "14:00"}]},
            {"weekly": [{"weekday": 0, "start": "14:00:30", "end": "18:00"}]},
            {"weekly": [{"weekday": 0, "start": "24:00", "end": "25:00"}]},
            {"weekly": [None]}, {"weekly": None},
            {"weekly": configuration()["weekly"] * 2},
            {"exceptions": [{"date": "2030-02-30", "windows": []}]},
            {"exceptions": [{"date": "2030-01-07", "windows": []}] * 2},
            {"exceptions": [{"date": "2030-01-07", "windows": [
                {"start": "14:00", "end": "16:00"}, {"start": "15:00", "end": "17:00"},
            ]}]},
            {"exceptions": [{"date": "2030-01-07", "windows": [], "patient": "forbidden"}]},
            {"weekly": [{"weekday": 0, "start": "14:00", "end": "18:00", "user": 1}]},
            {"user": 1}, {"review_status": "approved"}, {"revision": -1},
        ]
        for fields in invalid:
            with self.subTest(fields=fields):
                self.assertEqual(self.save(configuration() | fields).status_code, 400)
        for missing in ("weekly", "exceptions", "revision"):
            self.assertEqual(self.save({k: v for k, v in configuration().items()
                                        if k != missing}).status_code, 400)
        self.assertEqual(self.client.get(self.private).data["revision"], 0)

    def test_request_limits_and_date_range_validation(self):
        for params in ({"start": "invalid"}, {"start": "2030-01-06"},
                       {"start": "2030-01-08", "end": "2030-01-07"},
                       {"start": "2030-01-07", "end": "2030-03-01"},
                       {"start": "2031-01-01"}):
            self.assertEqual(self.client.get(self.public, params).status_code, 400)
        self.assertEqual(self.save(configuration() | {
            "weekly": configuration()["weekly"] * 29,
        }).status_code, 400)
        self.assertEqual(self.save(configuration() | {
            "exceptions": [{"date": "2030-01-07", "windows": []}] * 91,
        }).status_code, 400)

    def test_stale_configuration_is_not_overwritten(self):
        self.assertEqual(self.save().status_code, 200)
        self.assertEqual(self.save(configuration() | {"weekly": []}).status_code, 409)
        self.assertEqual(len(self.slots()), 3)

    def test_ownership_permissions_suspension_and_unpublished_profiles(self):
        other = profile_for("availability-other")
        self.assertEqual(self.client.patch(f"{self.private}?professional={other.pk}",
                                          configuration(), format="json").status_code, 200)
        self.client.force_authenticate(other.user)
        self.assertEqual(self.client.get(self.private).data["revision"], 0)
        self.assertEqual(self.client.get(reverse("professional-availability", args=[other.pk]))
                         .status_code, 404)
        self.client.force_authenticate(self.profile.user)
        self.profile.review_status = "suspended"
        self.profile.save()
        self.assertEqual(self.client.get(self.private).status_code, 200)
        self.assertEqual(self.save().status_code, 403)
        self.assertEqual(self.client.get(self.public).status_code, 404)
        self.client.force_authenticate(user=None)
        self.assertEqual(self.client.get(self.private).status_code, 403)
        self.assertEqual(self.save().status_code, 403)
        patient = get_user_model().objects.create_user(
            username="availability-patient", is_staff=True
        )
        self.client.force_authenticate(patient)
        self.assertEqual(self.save().status_code, 403)

    def test_csrf_and_public_response_contains_only_slots_not_configuration_or_people(self):
        client = APIClient(enforce_csrf_checks=True)
        client.force_login(self.profile.user)
        denied = client.patch(self.private, configuration(), format="json")
        self.assertEqual(denied.status_code, 403)
        token = client.get(reverse("auth-csrf")).data["csrfToken"]
        self.assertEqual(client.patch(self.private, configuration(), format="json",
                                      HTTP_X_CSRFTOKEN=token).status_code, 200)
        self.client.force_authenticate(user=None)
        response = self.client.get(self.public)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(set(response.data), {"timezone", "start", "end", "days"})
        self.assertEqual(set(response.data["days"][0]), {"date", "slots"})
        self.assertEqual(set(response.data["days"][0]["slots"][0]), {"starts_at", "ends_at"})

    def test_inactive_wrong_role_and_missing_profiles_do_not_gain_access(self):
        self.profile.user.is_active = False
        self.profile.user.save()
        self.client.force_authenticate(user=None)
        self.client.force_login(self.profile.user)
        self.assertEqual(self.client.get(self.private).status_code, 403)
        self.assertEqual(self.client.get(self.public).status_code, 404)
        self.profile.user.is_active = True
        self.profile.user.role = "patient"
        self.profile.user.save()
        self.assertEqual(self.client.get(self.public).status_code, 404)
        missing = get_user_model().objects.create_user(
            username="availability-missing", role="professional"
        )
        self.client.force_authenticate(missing)
        self.assertEqual(self.save().status_code, 404)
        self.assertEqual(self.client.get(self.private).status_code, 404)

    def test_pending_can_configure_and_public_endpoint_remains_read_only(self):
        self.profile.review_status = "pending"
        self.profile.save()
        self.assertEqual(self.save().status_code, 200)
        self.assertEqual(self.client.get(self.public).status_code, 404)
        for method in ("post", "put", "delete"):
            self.assertEqual(getattr(self.client, method)(self.private).status_code, 405)
        self.profile.review_status = "approved"
        self.profile.save()
        for method in ("post", "put", "patch", "delete"):
            self.assertEqual(getattr(self.client, method)(self.public).status_code, 405)


class AvailabilityConcurrentTests(TransactionTestCase):
    @skipUnlessDBFeature("has_select_for_update")
    def test_first_configuration_is_serialized(self):
        profile = profile_for()
        ready = Barrier(2)

        def save():
            close_old_connections()
            try:
                client = APIClient()
                client.force_authenticate(profile.user)
                ready.wait(timeout=10)
                return client.patch(reverse("professional-availability-self"), configuration(),
                                    format="json").status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            first, second = pool.submit(save), pool.submit(save)
            self.assertEqual(sorted([first.result(timeout=15), second.result(timeout=15)]),
                             [200, 409])
