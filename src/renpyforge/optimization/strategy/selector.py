from typing import List, Dict, Any, Optional
from renpyforge.models.asset import Asset, AssetCategory, OptimizationSafety
from .base import OptimizationStrategy

class StrategySelector:
    @staticmethod
    def select(asset: Asset, profile: Dict[str, Any], graph=None) -> List[OptimizationStrategy]:
        """
        Selects the best valid strategies for an asset based on the profile, asset safety,
        and reference intelligence. Returns a list of strategies to try in order of preference.
        """
        if asset.optimization_safety == OptimizationSafety.UNSAFE_TO_MODIFY:
            return [OptimizationStrategy.PRESERVE]
            
        preset = profile.get("preset", "balanced")
        
        is_safe = True
        if graph:
            is_safe = graph.is_safe_to_convert(asset.path)
        else:
            is_safe = asset.optimization_safety != OptimizationSafety.REQUIRES_REVIEW
            
        strategies = []
        
        if asset.category == AssetCategory.AUDIO:
            ext = asset.path.suffix.lower()
            if ext == ".wav":
                if preset == "maximum":
                    if is_safe:
                        strategies.extend([
                            OptimizationStrategy.OGG_VORBIS_AGGRESSIVE,
                            OptimizationStrategy.OGG_VORBIS_BALANCED,
                            OptimizationStrategy.OGG_VORBIS_CONSERVATIVE
                        ])
                    else:
                        # Cannot change extension
                        strategies.append(OptimizationStrategy.PRESERVE)
                elif preset == "balanced":
                    if is_safe:
                        strategies.extend([
                            OptimizationStrategy.OGG_VORBIS_BALANCED,
                            OptimizationStrategy.OGG_VORBIS_CONSERVATIVE
                        ])
                    else:
                        strategies.append(OptimizationStrategy.PRESERVE)
                else: # preserve
                    strategies.append(OptimizationStrategy.PRESERVE)
                    
            elif ext in [".mp3", ".ogg", ".m4a"]:
                if preset == "maximum":
                    if ext == ".mp3" and is_safe:
                        # Try converting high bitrate mp3 to ogg
                        strategies.append(OptimizationStrategy.OGG_VORBIS_BALANCED)
                        strategies.append(OptimizationStrategy.OGG_VORBIS_CONSERVATIVE)
                    strategies.append(OptimizationStrategy.PRESERVE)
                elif preset == "balanced":
                    if ext == ".mp3" and is_safe:
                        strategies.append(OptimizationStrategy.OGG_VORBIS_BALANCED)
                    strategies.append(OptimizationStrategy.PRESERVE)
                else:
                    strategies.append(OptimizationStrategy.PRESERVE)
            else:
                strategies.append(OptimizationStrategy.PRESERVE)
                
        elif asset.category == AssetCategory.IMAGE:
            target_format = profile.get("image_format", "original")
            quality = profile.get("image_quality", 85)
            
            # If target format is webp but it's not safe to change extension, we MUST preserve original extension (e.g. PNG).
            if target_format == "webp" and is_safe:
                strategies.append(OptimizationStrategy.WEBP)
            elif target_format in ("jpg", "jpeg") and is_safe:
                strategies.append(OptimizationStrategy.JPG)
                
            # Fallback to PNG strategies if we are forced to keep original extension (or if requested)
            if asset.path.suffix.lower() == '.png':
                if target_format == "original" and quality == 100:
                    strategies.append(OptimizationStrategy.PNG_LOSSLESS)
                else:
                    # Heuristic to detect if it's a UI element or small sprite
                    name = asset.path.name.lower()
                    is_ui_or_sprite = any(x in name for x in ["gui", "ui", "cursor", "icon", "sprite"]) or asset.size_bytes < 100 * 1024
                    
                    if preset == "maximum":
                        if is_ui_or_sprite:
                            strategies.append(OptimizationStrategy.PNG_QUANT_CONSERVATIVE)
                            strategies.append(OptimizationStrategy.PNG_LOSSLESS)
                        else:
                            strategies.append(OptimizationStrategy.PNG_QUANT_AGGRESSIVE)
                            strategies.append(OptimizationStrategy.PNG_QUANT_CONSERVATIVE)
                            strategies.append(OptimizationStrategy.PNG_LOSSLESS)
                    elif preset == "balanced":
                        if not is_ui_or_sprite:
                            strategies.append(OptimizationStrategy.PNG_QUANT_CONSERVATIVE)
                        strategies.append(OptimizationStrategy.PNG_LOSSLESS)
                    else: # preserve
                        strategies.append(OptimizationStrategy.PNG_LOSSLESS)
            else:
                if not strategies:
                    strategies.append(OptimizationStrategy.PRESERVE)
        else:
            strategies.append(OptimizationStrategy.PRESERVE)
                
        # Always fallback to PRESERVE if nothing else works or improves the size
        if OptimizationStrategy.PRESERVE not in strategies:
            strategies.append(OptimizationStrategy.PRESERVE)
            
        return strategies
