import json
from enum import Enum
from dataclasses import dataclass, field, asdict
from typing import Dict, Any, List, Optional
from pathlib import Path

class OperationStatus(Enum):
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"

class WorthwhileScore(Enum):
    HIGH = "HIGH"
    MODERATE = "MODERATE"
    LOW = "LOW"
    UNKNOWN = "UNKNOWN"

@dataclass
class OptimizationEstimate:
    current_size_bytes: int
    estimated_final_size_min: int
    estimated_final_size_max: int
    estimated_savings_min: int
    estimated_savings_max: int
    estimated_time_sec_min: float
    estimated_time_sec_max: float
    
    total_assets: int
    assets_worth_optimizing: int
    assets_skipped: int
    
    worthwhile_score: WorthwhileScore
    
    image_savings_min: int = 0
    image_savings_max: int = 0
    audio_savings_min: int = 0
    audio_savings_max: int = 0

@dataclass
class OptimizationOperationResult:
    asset_path: Path
    status: OperationStatus
    original_size_bytes: int
    final_size_bytes: int
    duration_ms: float
    error_message: Optional[str] = None
    reason_skipped: Optional[str] = None
    strategy_used: str = ""

@dataclass
class OptimizationProgress:
    processed: int
    total: int
    optimized: int = 0
    preserved: int = 0
    already_processed: int = 0
    no_meaningful_savings: int = 0
    skipped_larger: int = 0
    requires_review: int = 0
    unsupported: int = 0
    failed: int = 0
    bytes_saved: int = 0
    current_file: str = ""
    image_stats: Dict[str, int] = field(default_factory=dict)
    audio_stats: Dict[str, int] = field(default_factory=dict)

    @property
    def percentage_complete(self) -> float:
        return (self.processed / self.total) * 100 if self.total > 0 else 0

@dataclass
class OptimizationResult:
    project_name: str
    intent: Dict[str, Any]
    profile: Dict[str, Any]
    
    original_size_bytes: int
    final_size_bytes: int
    bytes_saved: int
    percentage_saved: float
    
    files_processed: int
    files_optimized: int
    duration_seconds: float
    integrity_status: str
    files_skipped_already_processed: int = 0
    files_skipped_no_meaningful_savings: int = 0
    files_skipped_larger: int = 0
    files_skipped_unsupported: int = 0
    files_failed: int = 0
    files_requiring_review: int = 0
    staged_project_path: Optional[str] = None
    
    references_rewritten: int = 0
    assets_protected: int = 0
    reference_integrity_status: str = "PASS"
    
    image_stats: Dict[str, int] = field(default_factory=dict)
    audio_stats: Dict[str, int] = field(default_factory=dict)
    
    strategies_used: Dict[str, int] = field(default_factory=dict)
    
    def to_json(self) -> str:
        data = asdict(self)
        return json.dumps(data, indent=4)
