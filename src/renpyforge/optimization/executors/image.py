import time
import shutil
from typing import Dict, Any, List, Optional, Tuple
from pathlib import Path
from PIL import Image

from renpyforge.models.asset import Asset
from .base import BaseExecutor
from renpyforge.optimization.models import OptimizationOperationResult, OperationStatus
from renpyforge.optimization.intelligence.decision import OptimizationDecision
from renpyforge.optimization.intelligence.heuristics import HeuristicsAnalyzer
from renpyforge.optimization.strategy.base import OptimizationStrategy

class ImageOptimizer(BaseExecutor):
    def execute(self, asset: Asset, profile: Dict[str, Any], strategies: Optional[List[OptimizationStrategy]] = None) -> OptimizationOperationResult:
        start_time = time.time()
        original_size = asset.path.stat().st_size
        
        if not strategies:
            strategies = [OptimizationStrategy.PRESERVE]
            
        best_candidate = None
        best_size = original_size
        best_strategy = OptimizationStrategy.PRESERVE
        error_msg = None
        
        for strategy in strategies:
            if strategy == OptimizationStrategy.PRESERVE:
                continue
                
            try:
                candidate_path, final_size = self._generate_candidate(asset, profile, strategy)
                
                if final_size < best_size and HeuristicsAnalyzer.is_meaningful_savings(original_size, final_size):
                    if best_candidate and best_candidate.exists():
                        best_candidate.unlink()
                        
                    best_candidate = candidate_path
                    best_size = final_size
                    best_strategy = strategy
                    
                    # Early exit: If we achieve decent savings, or if it's the first and only marginally good
                    savings_pct = (original_size - final_size) / original_size
                    if savings_pct > 0.20:
                        break
                else:
                    if candidate_path.exists():
                        candidate_path.unlink()
                    
                    # If an aggressive strategy can't achieve meaningful savings,
                    # a less aggressive one won't either.
                    break
                        
            except Exception as e:
                error_msg = str(e)
                
        if best_candidate:
            if best_candidate != asset.path:
                # the file was saved with e.g. .png.PNG_LOSSLESS.tmp
                real_ext = best_candidate.name.split('.')[-3] if len(best_candidate.name.split('.')) >= 3 else "png"
                real_ext = f".{real_ext}"
                
                asset.path.unlink()
                new_path = asset.path.with_suffix(real_ext)
                shutil.move(str(best_candidate), str(new_path))
            else:
                new_path = asset.path
                
            return OptimizationOperationResult(
                asset_path=new_path,
                status=OperationStatus.SUCCESS,
                original_size_bytes=original_size,
                final_size_bytes=best_size,
                duration_ms=(time.time() - start_time) * 1000,
                strategy_used=best_strategy.name
            )
        else:
            return OptimizationOperationResult(
                asset_path=asset.path,
                status=OperationStatus.SKIPPED if not error_msg else OperationStatus.FAILED,
                original_size_bytes=original_size,
                final_size_bytes=original_size,
                duration_ms=(time.time() - start_time) * 1000,
                reason_skipped=OptimizationDecision.SKIP_NO_MEANINGFUL_SAVINGS.value if not error_msg else None,
                error_message=error_msg,
                strategy_used=OptimizationStrategy.PRESERVE.name
            )
            
    def _generate_candidate(self, asset: Asset, profile: Dict[str, Any], strategy: OptimizationStrategy) -> Tuple[Path, int]:
        quality = profile.get("image_quality", 85)
        
        with Image.open(asset.path) as img:
            has_alpha = img.mode in ('RGBA', 'LA') or (img.mode == 'P' and 'transparency' in img.info)
            save_kwargs = {}
            output_ext = asset.path.suffix.lower()
            
            if strategy == OptimizationStrategy.WEBP:
                output_ext = ".webp"
                save_kwargs['format'] = 'WEBP'
                save_kwargs['quality'] = quality
                save_kwargs['method'] = 6
                if has_alpha and quality == 100:
                    save_kwargs['lossless'] = True
            elif strategy == OptimizationStrategy.JPG:
                output_ext = ".jpg"
                save_kwargs['format'] = 'JPEG'
                save_kwargs['quality'] = quality
            elif strategy in (OptimizationStrategy.PNG_LOSSLESS, OptimizationStrategy.PNG_QUANT_CONSERVATIVE, OptimizationStrategy.PNG_QUANT_AGGRESSIVE):
                output_ext = ".png"
                save_kwargs['format'] = 'PNG'
                save_kwargs['optimize'] = True
                
                if strategy == OptimizationStrategy.PNG_QUANT_CONSERVATIVE:
                    if img.mode in ('RGBA', 'LA'):
                        img = img.quantize(colors=256, method=Image.Quantize.FASTOCTREE)
                    else:
                        img = img.quantize(colors=256)
                elif strategy == OptimizationStrategy.PNG_QUANT_AGGRESSIVE:
                    colors = max(64, int((quality / 100.0) * 256))
                    if img.mode in ('RGBA', 'LA'):
                        img = img.quantize(colors=colors, method=Image.Quantize.FASTOCTREE)
                    else:
                        img = img.quantize(colors=colors)
                        
            temp_path = asset.path.with_suffix(f"{output_ext}.{strategy.name}.tmp")
            img.save(temp_path, **save_kwargs)
            
        return temp_path, temp_path.stat().st_size
