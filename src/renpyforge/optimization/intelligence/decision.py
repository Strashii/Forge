from enum import Enum
from dataclasses import dataclass

class OptimizationDecision(Enum):
    OPTIMIZE = "optimize"
    SKIP_ALREADY_PROCESSED = "skip_already_processed"
    SKIP_NO_MEANINGFUL_SAVINGS = "skip_no_meaningful_savings"
    SKIP_OPTIMIZED_VERSION_LARGER = "skip_optimized_version_larger"
    SKIP_UNSUPPORTED = "skip_unsupported"
    SKIP_REQUIRES_REVIEW = "skip_requires_review"
    FAILED = "failed"

@dataclass
class IntelligenceDecision:
    decision: OptimizationDecision
    reason: str
