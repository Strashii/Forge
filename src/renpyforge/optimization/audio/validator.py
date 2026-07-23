from pathlib import Path
from typing import Optional
from .analyzer import AudioAnalyzer
from .metadata import AudioMetadata

class AudioValidator:
    @staticmethod
    def validate(original_metadata: AudioMetadata, optimized_path: Path) -> bool:
        if not original_metadata:
            return False
            
        if not optimized_path.exists():
            return False
            
        optimized_metadata = AudioAnalyzer.analyze(optimized_path)
        if not optimized_metadata:
            return False
            
        # Check duration (allow up to 0.5s difference due to encoder padding/cutting)
        if abs(original_metadata.duration - optimized_metadata.duration) > 0.5:
            return False
            
        # Check channels (should not change, e.g. stereo shouldn't become mono implicitly)
        if original_metadata.channels != optimized_metadata.channels:
            return False
            
        return True
