# Copyright (c) 2026, Frappe Technologies Pvt. Ltd. and Contributors
# See license.txt

from unittest.mock import MagicMock, patch

import frappe
from frappe.tests import UnitTestCase

from whatsapp.whatsapp.api.whatsapp import WhatsApp

TOKEN = "test-token"


def _client() -> WhatsApp:
	return WhatsApp(
		frappe._dict(
			business_id="b1",
			app_id="a1",
			access_token=TOKEN,
			phone_number_id="p1",
			base_url="https://graph.facebook.com",
		)
	)


def _response(body: dict | None = None, content: bytes = b"") -> MagicMock:
	response = MagicMock(status_code=200, content=content)
	response.json.return_value = body
	return response


@patch("whatsapp.whatsapp.api.utils.log")
class TestWhatsAppClient(UnitTestCase):
	def test_download_media_follows_meta_url(self, _log):
		meta = _response({"url": "https://lookaside/x", "mime_type": "image/jpeg", "file_size": 3})
		with (
			patch("requests.request", return_value=meta) as request,
			patch("requests.get", return_value=_response(content=b"abc")) as get,
		):
			self.assertEqual(_client().download_media("m1"), (b"abc", "image/jpeg"))
		self.assertEqual(request.call_args.args[:2], ("GET", "https://graph.facebook.com/v26.0/m1"))
		self.assertEqual(get.call_args.args[0], "https://lookaside/x")
		self.assertEqual(get.call_args.kwargs["headers"], {"Authorization": f"Bearer {TOKEN}"})

	def test_download_media_rejects_large_files(self, _log):
		meta = _response(
			{"url": "https://lookaside/x", "mime_type": "video/mp4", "file_size": 21 * 1024 * 1024}
		)
		with patch("requests.request", return_value=meta), patch("requests.get") as get:
			with self.assertRaises(ValueError):
				_client().download_media("m1")
		get.assert_not_called()

	def test_mark_as_read_with_typing(self, _log):
		with patch("requests.request", return_value=_response({"success": True})) as request:
			_client().mark_as_read("wamid.1", typing=True)
		self.assertEqual(request.call_args.kwargs["json"]["typing_indicator"], {"type": "text"})

	def test_mark_as_read_default_has_no_typing(self, _log):
		with patch("requests.request", return_value=_response({"success": True})) as request:
			_client().mark_as_read("wamid.1")
		self.assertNotIn("typing_indicator", request.call_args.kwargs["json"])
