import pytest
from pathlib import Path

from renpyforge.models.asset import Asset, AssetCategory
from renpyforge.optimization.intelligence.history import HistoryManager
from renpyforge.optimization.intelligence.analyzer import IntelligenceAnalyzer
from renpyforge.optimization.intelligence.fingerprint import FingerprintGenerator
from renpyforge.optimization.intelligence.decision import OptimizationDecision

def test_idempotence_scenarios(tmp_path):
    # Setup
    workspace = tmp_path / "project"
    workspace.mkdir()
    
    asset_file = workspace / "test.png"
    asset_file.write_bytes(b"dummy image data")
    
    asset = Asset(
        path=asset_file, 
        relative_path="test.png",
        category=AssetCategory.IMAGE,
        format="png",
        size_bytes=100
    )
    
    history_manager = HistoryManager(workspace)
    analyzer = IntelligenceAnalyzer(history_manager)
    
    profile = {"quality": 80}
    
    current_hash = FingerprintGenerator.generate(asset_file)
    
    # 1. Run 1: Not in history -> OPTIMIZE
    decision = analyzer.evaluate_before_optimization(asset, current_hash, profile)
    assert decision.decision == OptimizationDecision.OPTIMIZE
    
    # Simulate successful optimization
    history_manager.add_entry(asset.relative_path, {
        "original_hash": current_hash,
        "optimized_hash": "hash_optimized_123",
        "profile": profile,
        "optimizer": "test"
    })
    
    # 2. Run 2: In history, identical profile, current_hash == optimized_hash -> SKIP
    decision = analyzer.evaluate_before_optimization(asset, "hash_optimized_123", profile)
    assert decision.decision == OptimizationDecision.SKIP_ALREADY_PROCESSED
    
    # 3. User changed profile -> RE-EVALUATE
    new_profile = {"quality": 50}
    decision = analyzer.evaluate_before_optimization(asset, "hash_optimized_123", new_profile)
    assert decision.decision == OptimizationDecision.OPTIMIZE
    
    # 4. User modified asset (hash changed completely) -> OPTIMIZE
    decision = analyzer.evaluate_before_optimization(asset, "hash_completely_new", profile)
    assert decision.decision == OptimizationDecision.OPTIMIZE
    
    # 5. User restored original (current_hash == original_hash) -> OPTIMIZE (Re-evaluate)
    decision = analyzer.evaluate_before_optimization(asset, current_hash, profile)
    assert decision.decision == OptimizationDecision.OPTIMIZE
    
    # 6. Evaluate After: Meaningless savings
    decision = analyzer.evaluate_after_optimization(asset, 100, 100)
    assert decision.decision == OptimizationDecision.SKIP_OPTIMIZED_VERSION_LARGER
    
    decision = analyzer.evaluate_after_optimization(asset, 1000, 995) # 0.5% savings
    assert decision.decision == OptimizationDecision.SKIP_NO_MEANINGFUL_SAVINGS
    
    decision = analyzer.evaluate_after_optimization(asset, 1000, 500) # 50% savings
    assert decision.decision == OptimizationDecision.OPTIMIZE
