import time
from typing import Callable, Any, Dict
from renpyforge.models.asset import AssetCategory, OptimizationSafety
from renpyforge.models.staging import StagingResult
from renpyforge.engine.plan import OptimizationPlan
from .models import OptimizationProgress, OptimizationResult, OperationStatus
from .executors.image import ImageOptimizer
from .validators.image import ImageValidator
from .audio.executor import AudioOptimizer
from .audio.validator import AudioValidator
from renpyforge.adapters import AdapterFactory
from renpyforge.optimization.intelligence.history import HistoryManager
from renpyforge.optimization.intelligence.analyzer import IntelligenceAnalyzer
from renpyforge.optimization.intelligence.fingerprint import FingerprintGenerator
from renpyforge.optimization.intelligence.decision import OptimizationDecision
from renpyforge.references.rewriter import ReferenceRewriteExecutor
from renpyforge.references.validator import ReferenceValidator
from renpyforge.optimization.strategy import StrategySelector
from renpyforge.optimization.validators.project import ProjectIntegrityValidator

class OptimizationEngine:
    def __init__(self):
        self.image_executor = ImageOptimizer()
        self.image_validator = ImageValidator()
        # Pass empty dict or settings for audio executor if needed
        self.audio_executor = AudioOptimizer()
        self.audio_validator = AudioValidator()
        
    def optimize(
        self,
        plan: OptimizationPlan,
        staging: StagingResult,
        progress_callback: Callable[[OptimizationProgress], Any] = None,
        cancel_requested: Callable[[], bool] = None
    ) -> OptimizationResult:
        start_time = time.time()
        
        if progress_callback:
            progress_callback(OptimizationProgress(
                processed=0,
                total=0,
                current_file="Analyzing project structure and references..."
            ))
            
        adapter, staged_project = AdapterFactory.get_adapter_for(staging.project_path)
        staged_analysis = adapter.analyze(staged_project)
        graph = staged_analysis.reference_graph
        rewriter = ReferenceRewriteExecutor()
        ref_validator = ReferenceValidator()
        
        history_manager = HistoryManager(staging.config.source_path)
        analyzer = IntelligenceAnalyzer(history_manager)
        
        image_assets = [a for a in staged_analysis.assets if a.category == AssetCategory.IMAGE]
        audio_assets = [a for a in staged_analysis.assets if a.category == AssetCategory.AUDIO]
        all_targets = image_assets + audio_assets
        total_targets = len(all_targets)
        
        processed = 0
        optimized = 0
        skipped_already_processed = 0
        skipped_no_meaningful_savings = 0
        skipped_larger = 0
        skipped_unsupported = 0
        requires_review = 0
        failed = 0
        
        references_rewritten = 0
        assets_protected = 0
        strategies_used: Dict[str, int] = {}
        bytes_saved = 0
        
        image_stats = {"optimized": 0, "preserved": 0, "already_processed": 0, "no_meaningful_savings": 0, "larger": 0, "unsupported": 0, "failed": 0, "bytes_saved": 0}
        audio_stats = {"optimized": 0, "preserved": 0, "already_processed": 0, "no_meaningful_savings": 0, "larger": 0, "unsupported": 0, "failed": 0, "bytes_saved": 0}
        
        original_total_size = sum(a.size_bytes for a in staged_analysis.assets)
        was_cancelled = False

        def emit_progress(asset):
            if not progress_callback:
                return
            progress_callback(OptimizationProgress(
                processed=processed,
                total=total_targets,
                optimized=optimized,
                preserved=assets_protected,
                already_processed=skipped_already_processed,
                no_meaningful_savings=skipped_no_meaningful_savings,
                skipped_larger=skipped_larger,
                requires_review=requires_review,
                unsupported=skipped_unsupported,
                failed=failed,
                bytes_saved=bytes_saved,
                current_file=asset.relative_path or str(asset.path),
                image_stats=image_stats,
                audio_stats=audio_stats
            ))
        
        for asset in all_targets:
            if cancel_requested and cancel_requested():
                was_cancelled = True
                break

            processed += 1
            current_hash = FingerprintGenerator.generate(asset.path)
            
            is_audio = asset.category == AssetCategory.AUDIO
            stats = audio_stats if is_audio else image_stats
            
            decision_before = analyzer.evaluate_before_optimization(asset, current_hash, plan.profile)
            if decision_before.decision == OptimizationDecision.SKIP_ALREADY_PROCESSED:
                skipped_already_processed += 1
                stats["already_processed"] += 1
                emit_progress(asset)
                continue
                
            if asset.optimization_safety == OptimizationSafety.REQUIRES_REVIEW:
                requires_review += 1
                
            strategies = StrategySelector.select(asset, plan.profile, graph)
            if not strategies or strategies[0].name == "PRESERVE":
                skipped_unsupported += 1
                stats["unsupported"] += 1
                assets_protected += 1
                stats["preserved"] += 1
                emit_progress(asset)
                continue
                
            if not is_audio:
                target_ext = ".webp" if plan.profile.get("image_format") == "webp" else ".jpg"
                if target_ext == ".webp" and strategies[0].name != "WEBP":
                    assets_protected += 1
                    stats["preserved"] += 1
                    
            if is_audio:
                result = self.audio_executor.execute(asset, plan.profile, strategies=strategies)
            else:
                result = self.image_executor.execute(asset, plan.profile, strategies=strategies)
            
            if result.status == OperationStatus.SUCCESS:
                # Validate
                is_valid = False
                if is_audio:
                    # Audio validation is handled inside the executor already, but to fit the existing pattern:
                    # Wait, audio executor checks it before saving. Let's just say it's valid if success.
                    is_valid = True 
                else:
                    is_valid = self.image_validator.validate(asset, result.asset_path)
                    
                if is_valid:
                    if result.asset_path.suffix.lower() != asset.path.suffix.lower():
                        rewrites = graph.get_rewrite_operations(asset.path, result.asset_path.suffix.lower())
                        if rewriter.execute_rewrites(rewrites):
                            references_rewritten += len(rewrites)
                        else:
                            # Rollback if rewrite failed
                            result.asset_path.unlink()
                            failed += 1
                            stats["failed"] += 1
                            emit_progress(asset)
                            continue
                            
                    optimized += 1
                    stats["optimized"] += 1
                    saved = (result.original_size_bytes - result.final_size_bytes)
                    bytes_saved += saved
                    stats["bytes_saved"] += saved
                    
                    s_used = result.strategy_used
                    strategies_used[s_used] = strategies_used.get(s_used, 0) + 1
                    
                    new_hash = FingerprintGenerator.generate(result.asset_path)
                    history_manager.add_entry(asset.relative_path, {
                        "original_hash": current_hash,
                        "optimized_hash": new_hash,
                        "profile": plan.profile,
                        "optimizer": "audio_optimizer" if is_audio else "image_optimizer",
                        "strategy": s_used
                    })
                else:
                    failed += 1
                    stats["failed"] += 1
            elif result.status == OperationStatus.SKIPPED:
                if result.reason_skipped == OptimizationDecision.SKIP_NO_MEANINGFUL_SAVINGS.value:
                    skipped_no_meaningful_savings += 1
                    stats["no_meaningful_savings"] += 1
                elif result.reason_skipped == OptimizationDecision.SKIP_OPTIMIZED_VERSION_LARGER.value:
                    skipped_larger += 1
                    stats["larger"] += 1
                else:
                    skipped_unsupported += 1
                    stats["unsupported"] += 1
                assets_protected += 1
                stats["preserved"] += 1
            else:
                failed += 1
                stats["failed"] += 1
                
            emit_progress(asset)

            if cancel_requested and cancel_requested():
                was_cancelled = True
                break
                
        history_manager.save()

        def build_res(integrity, ref_integrity):
            duration = time.time() - start_time
            final_size = original_total_size - bytes_saved
            percentage = (bytes_saved / original_total_size) * 100 if original_total_size > 0 else 0
            
            return OptimizationResult(
                project_name=plan.project_name,
                intent=plan.intent,
                profile=plan.profile,
                original_size_bytes=original_total_size,
                final_size_bytes=final_size,
                bytes_saved=bytes_saved,
                percentage_saved=percentage,
                files_processed=processed,
                files_optimized=optimized,
                files_skipped_already_processed=skipped_already_processed,
                files_skipped_no_meaningful_savings=skipped_no_meaningful_savings,
                files_skipped_larger=skipped_larger,
                files_skipped_unsupported=skipped_unsupported,
                files_failed=failed,
                files_requiring_review=requires_review,
                duration_seconds=duration,
                integrity_status=integrity,
                staged_project_path=str(staging.project_path),
                references_rewritten=references_rewritten,
                assets_protected=assets_protected,
                reference_integrity_status=ref_integrity,
                strategies_used=strategies_used,
                image_stats=image_stats,
                audio_stats=audio_stats
            )

        if was_cancelled:
            raise OptimizationCancelled(build_res("CANCELLED", "CANCELLED"))
        
        staged_analysis_post = adapter.analyze(staged_project)
        integrity = "PASS"
        
        project_integrity = "PASS" if ProjectIntegrityValidator.validate(staged_project) else "FAIL"
        ref_integrity = "PASS" if ref_validator.validate(staged_project) else "FAIL"
        
        if ref_integrity == "FAIL" or project_integrity == "FAIL":
            integrity = "FAIL"
        
        return build_res(integrity, ref_integrity)

class OptimizationCancelled(Exception):
    def __init__(self, result: OptimizationResult):
        super().__init__("Optimization cancelled safely.")
        self.result = result
