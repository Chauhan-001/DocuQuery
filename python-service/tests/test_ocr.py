
import json
from unittest.mock import patch, MagicMock

from ocr_api import OCRClient


class _FakeResponse:
    def __init__(self, data):
        self._data = data

    def read(self):
        return json.dumps(self._data).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def test_ocr_client_returns_text_on_success():
    client = OCRClient(api_key="test-key", enabled=True)

    fake_response = _FakeResponse({
        "OCRExitCode": 1,
        "ParsedResults": [{"ParsedText": "Hello world from OCR"}],
    })

    with patch("urllib.request.urlopen", return_value=fake_response):
        text = client.ocr_image(b"fake-image-bytes")
        assert text == "Hello world from OCR"


def test_ocr_client_returns_empty_when_disabled():
    client = OCRClient(api_key="test-key", enabled=False)
    text = client.ocr_image(b"fake-image-bytes")
    assert text == ""


def test_ocr_client_returns_empty_when_no_api_key():
    client = OCRClient(api_key=None, enabled=True)
    text = client.ocr_image(b"fake-image-bytes")
    assert text == ""


def test_ocr_client_returns_empty_on_api_failure():
    client = OCRClient(api_key="test-key", enabled=True)

    with patch("urllib.request.urlopen", side_effect=Exception("Network error")):
        text = client.ocr_image(b"fake-image-bytes")
        assert text == ""


def test_ocr_client_returns_empty_on_bad_exit_code():
    client = OCRClient(api_key="test-key", enabled=True)

    fake_response = _FakeResponse({"OCRExitCode": 0, "ErrorMessage": "Internal error"})

    with patch("urllib.request.urlopen", return_value=fake_response):
        text = client.ocr_image(b"fake-image-bytes")
        assert text == ""


if __name__ == "__main__":
    test_ocr_client_returns_text_on_success()
    print("OCR success test passed")

    test_ocr_client_returns_empty_when_disabled()
    print("OCR disabled test passed")

    test_ocr_client_returns_empty_when_no_api_key()
    print("OCR no key test passed")

    test_ocr_client_returns_empty_on_api_failure()
    print("OCR failure test passed")

    test_ocr_client_returns_empty_on_bad_exit_code()
    print("OCR bad exit code test passed")

    print("All OCR tests passed")
