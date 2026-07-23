from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import List

from renpyforge.models.reference import Reference

class AssetCategory(Enum):
    IMAGE = "IMAGE"
    AUDIO = "AUDIO"
    VIDEO = "VIDEO"
    SCRIPT = "SCRIPT"
    UNKNOWN = "UNKNOWN"

class AssetUsage(Enum):
    IMAGE = "IMAGE"
    AUDIO = "AUDIO"
    VIDEO = "VIDEO"
    UNKNOWN = "UNKNOWN"

class OptimizationSafety(Enum):
    SAFE_TO_OPTIMIZE = "SAFE_TO_OPTIMIZE"
    REQUIRES_REVIEW = "REQUIRES_REVIEW"
    UNSAFE_TO_MODIFY = "UNSAFE_TO_MODIFY"
    DO_NOT_DELETE = "DO_NOT_DELETE"
    UNKNOWN = "UNKNOWN"

class Confidence(Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    UNKNOWN = "UNKNOWN"

@dataclass
class Asset:
    path: Path
    relative_path: str
    category: AssetCategory
    format: str
    size_bytes: int
    references: List[Reference] = field(default_factory=list)
    usage: AssetUsage = AssetUsage.UNKNOWN
    optimization_safety: OptimizationSafety = OptimizationSafety.UNKNOWN
    confidence: Confidence = Confidence.UNKNOWN
