from enum import Enum
from dataclasses import dataclass
from typing import Optional

class IntentType(Enum):
    REDUCE_SIZE = "Reduce Project Size"
    PREPARE_ANDROID = "Prepare for Android"
    ANALYZE_ONLY = "Analyze Project"
    CUSTOM = "Custom"

class Aggressiveness(Enum):
    PRESERVE = "Preserve everything"
    BALANCED = "Balanced"
    MAXIMUM = "Maximum reduction"

@dataclass
class OptimizationIntent:
    type: IntentType
    aggressiveness: Optional[Aggressiveness] = None
