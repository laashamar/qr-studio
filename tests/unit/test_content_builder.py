# tests/unit/test_content_builder.py
from unittest.mock import patch

from src import config
from src.content_builder import CONTENT_BUILDERS


def test_wifi_builder_uses_helpers():
    builder = CONTENT_BUILDERS[config.QR_TYPE_WIFI]
    data = {"ssid": "MyWifi", "password": "123", "encryption": "WPA"}
    with patch(
        "src.content_builder.helpers.make_wifi_data",
        return_value="WIFI:S:MyWifi;T:WPA;P:123;;",
    ) as mock_wifi:
        content = builder.build(data)
        assert content.startswith("WIFI:")
        mock_wifi.assert_called_once_with(ssid="MyWifi", password="123", security="WPA")


def test_vcard_builder_uses_helpers():
    builder = CONTENT_BUILDERS[config.QR_TYPE_VCARD]
    data = {"name": "Ada", "email": "a@b.com", "phone": "123"}
    with patch(
        "src.content_builder.helpers.make_vcard_data", return_value="VCARD:DUMMY"
    ) as mock_vc:
        content = builder.build(data)
        assert content == "VCARD:DUMMY"
        mock_vc.assert_called_once()


def test_email_builder_happy_path():
    builder = CONTENT_BUILDERS[config.QR_TYPE_EMAIL]
    data = {"email": "a@b.com", "subject": "S", "body": "B"}
    with patch(
        "src.content_builder.helpers.make_make_email_data",
        return_value="MAIL:OK",
    ) as mock_email:
        content = builder.build(data)
        assert content == "MAIL:OK"
        mock_email.assert_called_once()


def test_email_builder_fallback_on_attribute_error():
    builder = CONTENT_BUILDERS[config.QR_TYPE_EMAIL]
    data = {"email": "a@b.com", "subject": "S", "body": "B"}
    with patch(
        "src.content_builder.helpers.make_make_email_data",
        side_effect=AttributeError(),
    ):
        content = builder.build(data)
        assert content == "mailto:a@b.com"


def test_phone_builder_tel_uri():
    builder = CONTENT_BUILDERS[config.QR_TYPE_PHONE]
    content = builder.build({"phone": "555"})
    assert content == "tel:555"


def test_sms_builder_sms_uri():
    builder = CONTENT_BUILDERS[config.QR_TYPE_SMS]
    content = builder.build({"phone": "555", "message": "hi"})
    assert content == "sms:555?body=hi"
