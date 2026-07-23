from abc import ABC, abstractmethod
from pathlib import Path
from renpyforge.models.asset import Asset

class BaseValidator(ABC):
    @abstractmethod
    def validate(self, original_asset: Asset, optimized_path: Path) -> bool:
        """Return True if the optimized file is valid."""
        pass
