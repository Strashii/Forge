import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, Any

from renpyforge.models.analysis import AnalysisResult
from renpyforge.models.staging import StagingConfig

class ManifestManager:
    @staticmethod
    def create_manifest(config: StagingConfig, analysis: AnalysisResult) -> Path:
        manifest_path = config.workspace_path / "manifest.json"
        
        data = {
            "staging_id": str(uuid.uuid4()),
            "source": str(config.source_path.resolve()),
            "created_at": datetime.now().isoformat(),
            "backend": config.backend,
            "original_size": sum(a.size_bytes for a in analysis.assets),
            "file_count": len(analysis.assets),
            "confidence": analysis.project.confidence
        }
        
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
            
        return manifest_path
