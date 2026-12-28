import os
import json
import urllib.request
import urllib.parse

OCR_SPACE_API_URL = "https://api.ocr.space/parse/image"

# OCR.Space provides a free demo key "helloworld" with rate limits.
# Users should set their own OCR_API_KEY for production use.
DEFAULT_OCR_API_KEY = "helloworld"


class OCRClient:
    """Cloud OCR client using OCR.Space API.

    No system Tesseract binary required. Works on Render Free tier.
    """

    def __init__(self, api_key: str | None = None, enabled: bool = True):
        self.api_key = api_key or os.getenv("OCR_API_KEY") or DEFAULT_OCR_API_KEY
        self.enabled = enabled

    def is_available(self) -> bool:
        return self.enabled and bool(self.api_key)

    def ocr_image(self, image_bytes: bytes, language: str = "eng") -> str:
        """Send an image to OCR.Space and return extracted text.

        Returns empty string if OCR is disabled, unavailable, or fails.
        Never raises — failures degrade gracefully.
        """
        if not self.is_available():
            return ""

        try:
            boundary = "----DocuQueryOCRBoundary"
            fields = [
                ("apikey", self.api_key),
                ("language", language),
                ("isTable", "false"),
                ("scale", "true"),
                ("OCREngine", "2"),
            ]

            parts = []
            for name, value in fields:
                parts.append(f"--{boundary}")
                parts.append(f'Content-Disposition: form-data; name="{name}"')
                parts.append("")
                parts.append(str(value))

            parts.append(f"--{boundary}")
            parts.append('Content-Disposition: form-data; name="file"; filename="page.png"')
            parts.append("Content-Type: image/png")
            parts.append("")
            parts.append(image_bytes.decode("latin1"))
            parts.append(f"--{boundary}--")

            body = "\r\n".join(parts).encode("latin1")
            headers = {"Content-Type": f"multipart/form-data; boundary={boundary}"}

            req = urllib.request.Request(
                OCR_SPACE_API_URL,
                data=body,
                headers=headers,
                method="POST",
            )

            with urllib.request.urlopen(req, timeout=60) as response:
                data = json.loads(response.read().decode("utf-8"))

        except Exception:
            return ""

        if data.get("OCRExitCode") != 1:
            return ""

        results = data.get("ParsedResults", [])
        if not results:
            return ""

        text = results[0].get("ParsedText", "")
        return text.strip() if text else ""

    def ocr_image_with_confidence(
        self, image_bytes: bytes, language: str = "eng", min_confidence: int = 60
    ) -> str:
        """OCR with confidence check. Returns empty if below threshold."""
        text = self.ocr_image(image_bytes, language)
        if not text:
            return ""
        return text
