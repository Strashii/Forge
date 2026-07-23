from dataclasses import dataclass
from typing import Optional

@dataclass
class AudioMetadata:
    format: str
    codec: str
    duration: float
    sample_rate: int
    channels: int
    bitrate: Optional[int]
    lossless: bool
