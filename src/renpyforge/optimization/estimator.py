import time
import shutil
import random
from pathlib import Path
from typing import Dict, Any, List

from renpyforge.models.asset import AssetCategory, Asset
from renpyforge.engine.plan import OptimizationPlan
from renpyforge.models.analysis import AnalysisResult
from renpyforge.optimization.models import OptimizationEstimate, WorthwhileScore
from renpyforge.optimization.executors.image import ImageOptimizer
from renpyforge.optimization.audio.executor import AudioOptimizer
from renpyforge.optimization.intelligence.history import HistoryManager
from renpyforge.optimization.intelligence.analyzer import IntelligenceAnalyzer
from renpyforge.optimization.intelligence.fingerprint import FingerprintGenerator
from renpyforge.optimization.intelligence.decision import OptimizationDecision
from renpyforge.optimization.strategy import StrategySelector

class OptimizationEstimator:
    def __init__(self):
        self.image_executor = ImageOptimizer()
        self.audio_executor = AudioOptimizer()
        
    def estimate(self, plan: OptimizationPlan, analysis: AnalysisResult) -> OptimizationEstimate:
        image_assets = [a for a in analysis.assets if a.category == AssetCategory.IMAGE]
        audio_assets = [a for a in analysis.assets if a.category == AssetCategory.AUDIO]
        
        total_targets = len(image_assets) + len(audio_assets)
        total_size = sum(a.size_bytes for a in image_assets + audio_assets)
        
        if total_targets == 0:
            return OptimizationEstimate(
                current_size_bytes=total_size,
                estimated_final_size_min=total_size,
                estimated_final_size_max=total_size,
                estimated_savings_min=0,
                estimated_savings_max=0,
                estimated_time_sec_min=0,
                estimated_time_sec_max=0,
                total_assets=0,
                assets_worth_optimizing=0,
                assets_skipped=0,
                worthwhile_score=WorthwhileScore.UNKNOWN
            )
            
        temp_dir = Path("/tmp/forge_sampling")
        temp_dir.mkdir(parents=True, exist_ok=True)
        
        project_path = analysis.project.root_path if (analysis.project and hasattr(analysis.project, 'root_path')) else Path("/tmp")
        history_manager = HistoryManager(project_path)
        analyzer = IntelligenceAnalyzer(history_manager)
        
        def _estimate_category(assets: List[Asset], executor) -> dict:
            if not assets:
                return {"savings": 0, "time_ms": 0, "final_size": 0, "skipped": 0, "total_size": 0}
                
            sorted_assets = sorted(assets, key=lambda a: a.size_bytes, reverse=True)
            sample_size = min(10, len(assets))
            
            if len(assets) <= 10:
                sample_assets = sorted_assets
            else:
                largest = sorted_assets[:3]
                remaining = sorted_assets[3:]
                random_sample = random.sample(remaining, 7)
                sample_assets = largest + random_sample
                
            sample_original_size = sum(a.size_bytes for a in sample_assets)
            sample_final_size = 0
            sample_time_ms = 0
            skipped_in_sample = 0
            
            for asset in sample_assets:
                original_size = asset.size_bytes
                current_hash = FingerprintGenerator.generate(asset.path)
                
                decision_before = analyzer.evaluate_before_optimization(asset, current_hash, plan.profile)
                if decision_before.decision != OptimizationDecision.OPTIMIZE:
                    skipped_in_sample += 1
                    sample_final_size += original_size
                    continue
                    
                temp_file = temp_dir / asset.path.name
                shutil.copy2(asset.path, temp_file)
                
                original_path = asset.path
                asset.path = temp_file
                
                graph = analysis.reference_graph
                strategies = StrategySelector.select(asset, plan.profile, graph)
                if not strategies or strategies[0].name == "PRESERVE":
                    skipped_in_sample += 1
                    sample_final_size += original_size
                    asset.path = original_path
                    temp_file.unlink()
                    continue
                    
                result = executor.execute(asset, plan.profile, strategies=strategies)
                
                sample_time_ms += result.duration_ms
                
                if result.status.name == "SKIPPED" or result.status.name == "FAILED":
                    skipped_in_sample += 1
                    sample_final_size += result.original_size_bytes
                else:
                    decision_after = analyzer.evaluate_after_optimization(asset, original_size, result.final_size_bytes)
                    if decision_after.decision != OptimizationDecision.OPTIMIZE:
                        skipped_in_sample += 1
                        sample_final_size += original_size
                    else:
                        sample_final_size += result.final_size_bytes
                    
                asset.path = original_path
                if temp_file.exists():
                    temp_file.unlink()
                    
            cat_total_size = sum(a.size_bytes for a in assets)
            sample_ratio = len(assets) / sample_size
            
            est_time_ms = sample_time_ms * sample_ratio
            compression_ratio = (sample_final_size / sample_original_size) if sample_original_size > 0 else 1.0
            
            est_final_size = cat_total_size * compression_ratio
            est_savings = max(0, cat_total_size - est_final_size)
            est_skipped = int(skipped_in_sample * sample_ratio)
            
            return {
                "savings": est_savings,
                "time_ms": est_time_ms,
                "final_size": est_final_size,
                "skipped": est_skipped,
                "total_size": cat_total_size
            }

        img_res = _estimate_category(image_assets, self.image_executor)
        aud_res = _estimate_category(audio_assets, self.audio_executor)
        
        shutil.rmtree(temp_dir, ignore_errors=True)
        
        total_savings = img_res["savings"] + aud_res["savings"]
        total_time_ms = img_res["time_ms"] + aud_res["time_ms"]
        
        est_savings_min = max(0, int(total_savings * 0.9))
        est_savings_max = int(total_savings * 1.1)
        
        image_savings_min = max(0, int(img_res["savings"] * 0.9))
        image_savings_max = int(img_res["savings"] * 1.1)
        
        audio_savings_min = max(0, int(aud_res["savings"] * 0.9))
        audio_savings_max = int(aud_res["savings"] * 1.1)
        
        est_time_sec_min = max(0, (total_time_ms * 0.9) / 1000.0)
        est_time_sec_max = (total_time_ms * 1.1) / 1000.0
        
        est_skipped = img_res["skipped"] + aud_res["skipped"]
        est_worth = total_targets - est_skipped
        
        score = WorthwhileScore.MODERATE
        if total_size > 0:
            pct_savings = total_savings / total_size
            if pct_savings > 0.20:
                score = WorthwhileScore.HIGH
            elif pct_savings < 0.05:
                score = WorthwhileScore.LOW
                
        return OptimizationEstimate(
            current_size_bytes=total_size,
            estimated_final_size_min=max(0, int(total_size - est_savings_max)),
            estimated_final_size_max=max(0, int(total_size - est_savings_min)),
            estimated_savings_min=est_savings_min,
            estimated_savings_max=est_savings_max,
            estimated_time_sec_min=est_time_sec_min,
            estimated_time_sec_max=est_time_sec_max,
            total_assets=total_targets,
            assets_worth_optimizing=est_worth,
            assets_skipped=est_skipped,
            image_savings_min=image_savings_min,
            image_savings_max=image_savings_max,
            audio_savings_min=audio_savings_min,
            audio_savings_max=audio_savings_max,
            worthwhile_score=score
        )
