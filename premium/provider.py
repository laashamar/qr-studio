# .premium/provider.py
from typing import Any

import segno


class PremiumProviderImpl:
    """
    Implementation of the PremiumProvider protocol for the .premium package.
    Handles logic that must be kept out of the public repo.
    """

    def generate_premium_qr(self, content: str, error_level: str) -> Any:
        # Allows creating Q/H error level codes
        return segno.make(content, error=error_level)

    def save_premium_file(
        self,
        qr_object: Any,
        file_path: str,
        scale: int,
        border: int,
        dark: str,
        light: str,
    ) -> None:
        # Handles SVG saving (or potentially PDF/EPS in future)
        # Segno uses the file extension (kind) automatically when saving to filename
        qr_object.save(file_path, scale=scale, border=border, dark=dark, light=light)
