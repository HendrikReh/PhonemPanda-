"""App configuration via environment variables."""

import os
from dataclasses import dataclass


@dataclass
class Settings:
    azure_speech_key: str = os.environ.get("AZURE_SPEECH_KEY", "")
    azure_speech_region: str = os.environ.get("AZURE_SPEECH_REGION", "westeurope")


settings = Settings()
