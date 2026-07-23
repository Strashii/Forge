from renpyforge.models.analysis import AnalysisResult
from renpyforge.engine.intents import OptimizationIntent
from renpyforge.engine.profiles import ProfileBuilder
from renpyforge.models.asset import AssetCategory
from .plan import OptimizationPlan, PlanOperation, OperationType, PlanState

class OptimizationPlanBuilder:
    @classmethod
    def build_plan(cls, intent: OptimizationIntent, analysis: AnalysisResult) -> OptimizationPlan:
        profile = ProfileBuilder.build_profile(intent)
        
        operations = []
        
        current_size = sum(a.size_bytes for a in analysis.assets)
        total_assets = len(analysis.assets)
        
        image_assets = [a for a in analysis.assets if a.category == AssetCategory.IMAGE]
        audio_assets = [a for a in analysis.assets if a.category == AssetCategory.AUDIO]
        video_assets = [a for a in analysis.assets if a.category == AssetCategory.VIDEO]
        
        # Optimization Operations
        if profile.get("image_format") != "original" or profile.get("image_quality") < 100:
            est_reduction = int(sum(a.size_bytes for a in image_assets) * 0.4) # rough 40%
            operations.append(PlanOperation(
                type=OperationType.OPTIMIZATION,
                name="Optimize Images",
                description="Convert and compress images to reduce size.",
                target_count=len(image_assets),
                estimated_reduction_bytes=est_reduction
            ))
            
        if profile.get("audio_bitrate") != "original":
            est_reduction = int(sum(a.size_bytes for a in audio_assets) * 0.2)
            operations.append(PlanOperation(
                type=OperationType.OPTIMIZATION,
                name="Optimize Audio",
                description="Re-encode audio to lower bitrate.",
                target_count=len(audio_assets),
                estimated_reduction_bytes=est_reduction
            ))
            
        if profile.get("video_codec") != "original":
            est_reduction = int(sum(a.size_bytes for a in video_assets) * 0.5)
            operations.append(PlanOperation(
                type=OperationType.OPTIMIZATION,
                name="Optimize Video",
                description="Re-encode videos with efficient codecs.",
                target_count=len(video_assets),
                estimated_reduction_bytes=est_reduction
            ))
            
        # Cleanup Operations
        if profile.get("remove_junk", False):
            operations.append(PlanOperation(
                type=OperationType.CLEANUP,
                name="Project Cleanup",
                description="Remove development artifacts, backups, and unused files.",
                target_count=0, # TBD by real cleanup analyzer
                estimated_reduction_bytes=0
            ))
            
        intent_dict = {
            "type": intent.type.value,
            "aggressiveness": intent.aggressiveness.value if intent.aggressiveness else None
        }
            
        return OptimizationPlan(
            project_name=analysis.project.root_path.name,
            intent=intent_dict,
            profile=profile,
            state=PlanState.REVIEW_REQUIRED,
            operations=operations,
            total_assets=total_assets,
            current_size_bytes=current_size
        )
