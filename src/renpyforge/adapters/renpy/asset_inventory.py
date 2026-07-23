from pathlib import Path

from renpyforge.models.asset import Asset, AssetCategory

class AssetInventory:
    IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".avif", ".gif"}
    AUDIO_EXTS = {".wav", ".ogg", ".mp3", ".flac", ".opus"}
    VIDEO_EXTS = {".webm", ".mp4", ".mkv", ".avi", ".ogv"}
    SCRIPT_EXTS = {".rpy"}
    
    def create_asset(self, path: Path, project_game_dir: Path) -> Asset:
        ext = path.suffix.lower()
        size = path.stat().st_size
        rel_path = path.relative_to(project_game_dir).as_posix()
        
        category = AssetCategory.UNKNOWN
        if ext in self.IMAGE_EXTS:
            category = AssetCategory.IMAGE
        elif ext in self.AUDIO_EXTS:
            category = AssetCategory.AUDIO
        elif ext in self.VIDEO_EXTS:
            category = AssetCategory.VIDEO
        elif ext in self.SCRIPT_EXTS:
            category = AssetCategory.SCRIPT
            
        return Asset(
            path=path,
            relative_path=rel_path,
            category=category,
            format=ext.lstrip('.'),
            size_bytes=size
        )
