from enum import Enum, auto
from dataclasses import dataclass
from typing import Optional

class OptimizationStrategy(Enum):
    WEBP = auto()
    PNG_LOSSLESS = auto()
    PNG_QUANT_CONSERVATIVE = auto()
    PNG_QUANT_AGGRESSIVE = auto()
    JPG = auto()
    OGG_VORBIS_CONSERVATIVE = auto()
    OGG_VORBIS_BALANCED = auto()
    OGG_VORBIS_AGGRESSIVE = auto()
    MP3_REENCODE = auto()
    PRESERVE = auto()

@dataclass
class StrategyResult:
    strategy: OptimizationStrategy
    asset_path: str
    original_size_bytes: int
    final_size_bytes: int
    duration_ms: float
    error_message: Optional[str] = None
    is_valid: bool = False
