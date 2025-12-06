# tests/unit/test_content_builder.py
from unittest.mock import patch

from src import config
from src.content_builder import CONTENT_BUILDERS


def test_wifi_builder_not_available_by_default():
    """WiFi builder should not be available in free version."""
    from src.content_builder import has_builder
    assert not has_builder(config.QR_TYPE_WIFI)


def test_vcard_builder_not_available_by_default():
    """vCard builder should not be available in free version."""
    from src.content_builder import has_builder
    assert not has_builder(config.QR_TYPE_VCARD)


def test_dynamic_builder_registration():
    """Test that builders can be registered dynamically."""
    from src.content_builder import register_builder, get_builder, has_builder
    
    # Create a dummy builder
    class DummyBuilder:
        def build(self, data):
            return "dummy_content"
    
    # Register it
    register_builder("test_type", DummyBuilder())
    
    # Verify it's available
    assert has_builder("test_type")
    builder = get_builder("test_type")
    assert builder is not None
    assert builder.build({}) == "dummy_content"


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
