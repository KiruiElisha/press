from __future__ import annotations

from unittest.mock import patch

from frappe.tests.utils import FrappeTestCase

from press.auth import is_defined_in_allowed_module

PUBLISHED = {"press.api.nergaa.mpesa_callback": ["nergaa_cloud.payments.api.mpesa_callback"]}


class TestNergaaMethods(FrappeTestCase):
	def allowed(self, method: str) -> bool:
		with patch("press.auth.frappe.get_hooks", return_value=PUBLISHED):
			return is_defined_in_allowed_module(f"/api/method/{method}")

	def test_only_the_published_names_get_through(self):
		self.assertTrue(self.allowed("press.api.nergaa.mpesa_callback"))
		self.assertFalse(self.allowed("press.api.nergaa.something_else"))
		self.assertFalse(self.allowed("nergaa_cloud.payments.api.mpesa_callback"))

	def test_an_override_elsewhere_opens_nothing(self):
		with patch("press.auth.frappe.get_hooks", return_value={"press.api.unknown.x": ["a.b"]}):
			self.assertFalse(is_defined_in_allowed_module("/api/method/press.api.unknown.x"))
