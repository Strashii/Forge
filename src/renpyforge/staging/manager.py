import shutil
from pathlib import Path

from renpyforge.adapters import AdapterFactory

from renpyforge.models.analysis import AnalysisResult
from renpyforge.models.staging import StagingConfig, StagingResult, IntegrityReport
from renpyforge.staging.backends.copy_backend import CopyBackend
from renpyforge.staging.manifest import ManifestManager

class StagingManager:
    def __init__(self):
        self.backends = {
            "copy": CopyBackend()
        }
        
    def create_staging(self, config: StagingConfig, original_analysis: AnalysisResult) -> StagingResult:
        try:
            # 1. Space Check
            required_space = sum(a.size_bytes for a in original_analysis.assets)
            required_space += 50 * 1024 * 1024  # 50MB overhead
            
            check_dir = config.workspace_path.parent if not config.workspace_path.exists() else config.workspace_path
            check_dir.mkdir(parents=True, exist_ok=True)
            
            free_space = shutil.disk_usage(check_dir).free
            
            if free_space < required_space:
                return StagingResult(
                    config=config,
                    is_valid=False,
                    error_message=f"Not enough disk space. Required: {required_space / (1024**3):.2f} GB. Available: {free_space / (1024**3):.2f} GB."
                )
                
            # 2. Setup workspace
            if config.workspace_path.exists():
                shutil.rmtree(config.workspace_path)
            config.workspace_path.mkdir(parents=True)
            
            # 3. Stage via Backend
            backend = self.backends.get(config.backend)
            if not backend:
                return StagingResult(config, False, error_message=f"Unknown backend: {config.backend}")
                
            project_dir_name = "project"
            staged_project_path = backend.stage(config, project_dir_name)
            
            # 4. Manifest
            manifest_path = ManifestManager.create_manifest(config, original_analysis)
            
            # 5. Semantic Integrity
            adapter, staged_project = AdapterFactory.get_adapter_for(staged_project_path)
            
            if not staged_project:
                self.cleanup(config.workspace_path)
                return StagingResult(config, False, error_message="Failed to detect project in staging.")
                
            staged_analysis = adapter.analyze(staged_project)
            
            report = self._compare_analysis(original_analysis, staged_analysis)
            
            if not report.valid:
                self.cleanup(config.workspace_path)
                return StagingResult(config, False, error_message="Integrity check failed.", integrity_report=report)
                
            return StagingResult(
                config=config,
                is_valid=True,
                project_path=staged_project_path,
                manifest_path=manifest_path,
                integrity_report=report
            )
            
        except Exception as e:
            self.cleanup(config.workspace_path)
            return StagingResult(config, False, error_message=f"Staging failed: {str(e)}")
            
    def cleanup(self, workspace_path: Path):
        if workspace_path.exists():
            shutil.rmtree(workspace_path)
            
    def _compare_analysis(self, original: AnalysisResult, staged: AnalysisResult) -> IntegrityReport:
        orig_assets = {a.relative_path: a for a in original.assets}
        staged_assets = {a.relative_path: a for a in staged.assets}
        
        missing = len(set(orig_assets.keys()) - set(staged_assets.keys()))
        added = len(set(staged_assets.keys()) - set(orig_assets.keys()))
        
        modified = 0
        for rel_path, o_asset in orig_assets.items():
            s_asset = staged_assets.get(rel_path)
            if s_asset and o_asset.size_bytes != s_asset.size_bytes:
                modified += 1
                
        physical_valid = missing == 0 and added == 0 and modified == 0
        
        orig_refs = len(original.references)
        staged_refs = len(staged.references)
        ref_diff = abs(orig_refs - staged_refs)
        
        orig_warn = len(original.warnings)
        staged_warn = len(staged.warnings)
        warn_diff = abs(orig_warn - staged_warn)
        
        semantic_valid = ref_diff == 0 and warn_diff == 0
        
        valid = physical_valid and semantic_valid
        
        return IntegrityReport(
            valid=valid,
            physical_integrity_valid=physical_valid,
            semantic_integrity_valid=semantic_valid,
            assets_missing=missing,
            assets_added=added,
            files_modified=modified,
            references_differences=ref_diff,
            warnings_differences=warn_diff
        )
