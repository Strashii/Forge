from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from renpyforge.models.asset import Asset
from renpyforge.optimization.models import OptimizationOperationResult
from renpyforge.optimization.strategy.base import OptimizationStrategy

class BaseExecutor(ABC):
    @abstractmethod
    def execute(self, asset: Asset, profile: Dict[str, Any], strategies: Optional[List[OptimizationStrategy]] = None) -> OptimizationOperationResult:
        """Executes the optimization operation on the asset."""
        pass
