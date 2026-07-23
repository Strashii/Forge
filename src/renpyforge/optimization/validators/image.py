from pathlib import Path
from PIL import Image
from renpyforge.models.asset import Asset
from .base import BaseValidator

class ImageValidator(BaseValidator):
    def validate(self, original_asset: Asset, optimized_path: Path) -> bool:
        if not optimized_path.exists():
            return False
            
        if optimized_path.stat().st_size == 0:
            return False
            
        try:
            with Image.open(optimized_path) as img:
                img.verify() # verify it's a valid image
            return True
        except Exception:
            return False
