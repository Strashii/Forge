import json
from enum import Enum
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional

class PlanState(Enum):
    DRAFT = "draft"
    REVIEW_REQUIRED = "review_required"
    READY = "ready"
    EXECUTING = "executing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class OperationType(Enum):
    OPTIMIZATION = "optimization"
    CLEANUP = "cleanup"

@dataclass
class PlanOperation:
    type: OperationType
    name: str
    description: str
    target_count: int
    review_required_count: int = 0
    do_not_modify_count: int = 0
    estimated_reduction_bytes: int = 0

@dataclass
class OptimizationPlan:
    project_name: str
    intent: Dict[str, Any]
    profile: Dict[str, Any]
    state: PlanState = PlanState.DRAFT
    operations: List[PlanOperation] = field(default_factory=list)
    total_assets: int = 0
    current_size_bytes: int = 0
    
    def get_estimated_reduction(self) -> int:
        return sum(op.estimated_reduction_bytes for op in self.operations)
    
    def to_json(self) -> str:
        data = asdict(self)
        data['state'] = self.state.value
        for op in data['operations']:
            op['type'] = op['type'].value
            
        return json.dumps(data, indent=4)
        
    @classmethod
    def from_json(cls, json_str: str) -> 'OptimizationPlan':
        data = json.loads(json_str)
        data['state'] = PlanState(data['state'])
        
        ops = []
        for op_data in data['operations']:
            op_data['type'] = OperationType(op_data['type'])
            ops.append(PlanOperation(**op_data))
        data['operations'] = ops
        
        return cls(**data)
