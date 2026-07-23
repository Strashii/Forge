from typing import Dict, Any
from renpyforge.models.asset import Asset
from renpyforge.optimization.intelligence.decision import OptimizationDecision, IntelligenceDecision
from renpyforge.optimization.intelligence.history import HistoryManager
from renpyforge.optimization.intelligence.heuristics import HeuristicsAnalyzer

class IntelligenceAnalyzer:
    def __init__(self, history: HistoryManager):
        self.history = history

    def evaluate_before_optimization(self, asset: Asset, current_hash: str, profile: Dict[str, Any]) -> IntelligenceDecision:
        entry = self.history.get_entry(asset.relative_path)
        if entry:
            if current_hash == entry.get("optimized_hash"):
                if entry.get("profile") == profile:
                    return IntelligenceDecision(
                        OptimizationDecision.SKIP_ALREADY_PROCESSED, 
                        "Asset already processed by Forge with identical profile."
                    )
                else:
                    return IntelligenceDecision(
                        OptimizationDecision.OPTIMIZE, 
                        "Asset previously processed, but profile has changed. Re-evaluating."
                    )
            elif current_hash == entry.get("original_hash"):
                # User restored original file. Forge should re-evaluate.
                return IntelligenceDecision(
                    OptimizationDecision.OPTIMIZE, 
                    "Original asset restored. Re-evaluating."
                )
            else:
                # Hash changed completely
                return IntelligenceDecision(
                    OptimizationDecision.OPTIMIZE, 
                    "Asset changed since previous optimization. Re-evaluating."
                )
                    
        return IntelligenceDecision(
            OptimizationDecision.OPTIMIZE, 
            "Asset requires optimization evaluation."
        )

    def evaluate_after_optimization(self, asset: Asset, original_size: int, final_size: int) -> IntelligenceDecision:
        if final_size >= original_size:
            return IntelligenceDecision(
                OptimizationDecision.SKIP_OPTIMIZED_VERSION_LARGER, 
                f"Optimized version is larger or equal ({final_size} bytes >= {original_size} bytes)."
            )
            
        if not HeuristicsAnalyzer.is_meaningful_savings(original_size, final_size):
            pct = ((original_size - final_size) / original_size) * 100
            return IntelligenceDecision(
                OptimizationDecision.SKIP_NO_MEANINGFUL_SAVINGS, 
                f"Savings less than threshold (~{pct:.1f}%). Not worth the compatibility risk."
            )
            
        return IntelligenceDecision(
            OptimizationDecision.OPTIMIZE, 
            "Optimization successful and meaningful."
        )
