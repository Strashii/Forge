import time
import shutil
import subprocess
from typing import Dict, Any, List, Optional, Tuple
from pathlib import Path

from renpyforge.models.asset import Asset
from renpyforge.optimization.executors.base import BaseExecutor
from renpyforge.optimization.models import OptimizationOperationResult, OperationStatus
from renpyforge.optimization.intelligence.decision import OptimizationDecision
from renpyforge.optimization.intelligence.heuristics import HeuristicsAnalyzer
from renpyforge.optimization.strategy.base import OptimizationStrategy
from .analyzer import AudioAnalyzer
from .validator import AudioValidator

class AudioOptimizer(BaseExecutor):
    def execute(self, asset: Asset, profile: Dict[str, Any], strategies: Optional[List[OptimizationStrategy]] = None) -> OptimizationOperationResult:
        start_time = time.time()
        original_size = asset.path.stat().st_size
        
        if not strategies:
            strategies = [OptimizationStrategy.PRESERVE]
            
        best_candidate = None
        best_size = original_size
        best_strategy = OptimizationStrategy.PRESERVE
        error_msg = None
        
        original_metadata = AudioAnalyzer.analyze(asset.path)
        if not original_metadata:
            return OptimizationOperationResult(
                asset_path=asset.path,
                status=OperationStatus.FAILED,
                original_size_bytes=original_size,
                final_size_bytes=original_size,
                duration_ms=(time.time() - start_time) * 1000,
                error_message="Failed to analyze original audio file.",
                strategy_used=OptimizationStrategy.PRESERVE.name
            )
            
        for strategy in strategies:
            if strategy == OptimizationStrategy.PRESERVE:
                continue
                
            try:
                candidate_path, final_size = self._generate_candidate(asset, profile, strategy, original_metadata)
                
                if final_size < best_size and HeuristicsAnalyzer.is_meaningful_savings(original_size, final_size):
                    # Validate candidate before accepting
                    if AudioValidator.validate(original_metadata, candidate_path):
                        if best_candidate and best_candidate.exists():
                            best_candidate.unlink()
                            
                        best_candidate = candidate_path
                        best_size = final_size
                        best_strategy = strategy
                        
                        savings_pct = (original_size - final_size) / original_size
                        if savings_pct > 0.20:
                            break
                    else:
                        if candidate_path.exists():
                            candidate_path.unlink()
                else:
                    if candidate_path.exists():
                        candidate_path.unlink()
                    break
                        
            except Exception as e:
                error_msg = str(e)
                
        if best_candidate:
            real_ext = best_candidate.name.split('.')[-3] if len(best_candidate.name.split('.')) >= 3 else "ogg"
            real_ext = f".{real_ext}"
            
            asset.path.unlink()
            new_path = asset.path.with_suffix(real_ext)
            shutil.move(str(best_candidate), str(new_path))
            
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
            
    def _generate_candidate(self, asset: Asset, profile: Dict[str, Any], strategy: OptimizationStrategy, metadata) -> Tuple[Path, int]:
        output_ext = asset.path.suffix.lower()
        
        if strategy in [OptimizationStrategy.OGG_VORBIS_CONSERVATIVE, OptimizationStrategy.OGG_VORBIS_BALANCED, OptimizationStrategy.OGG_VORBIS_AGGRESSIVE]:
            output_ext = ".ogg"
            bitrate = "128k"
            if strategy == OptimizationStrategy.OGG_VORBIS_CONSERVATIVE:
                bitrate = "160k"
            elif strategy == OptimizationStrategy.OGG_VORBIS_AGGRESSIVE:
                bitrate = "96k"
                
            if not metadata.lossless and metadata.bitrate:
                target_bitrate_int = int(bitrate.replace("k", "000"))
                if metadata.bitrate <= target_bitrate_int:
                    raise ValueError(f"Original bitrate ({metadata.bitrate}) is <= target bitrate ({target_bitrate_int}).")
                    
            temp_path = asset.path.with_suffix(f"{output_ext}.{strategy.name}.tmp")
            cmd = ["ffmpeg", "-y", "-i", str(asset.path), "-c:a", "libvorbis", "-b:a", bitrate, "-f", "ogg", "-loglevel", "error", str(temp_path)]
            subprocess.run(cmd, check=True, capture_output=True)
            
        elif strategy == OptimizationStrategy.MP3_REENCODE:
            output_ext = ".mp3"
            temp_path = asset.path.with_suffix(f"{output_ext}.{strategy.name}.tmp")
            cmd = ["ffmpeg", "-y", "-i", str(asset.path), "-c:a", "libmp3lame", "-b:a", "128k", "-f", "mp3", "-loglevel", "error", str(temp_path)]
            subprocess.run(cmd, check=True, capture_output=True)
        else:
            raise ValueError(f"Unsupported strategy: {strategy.name}")
            
        return temp_path, temp_path.stat().st_size
