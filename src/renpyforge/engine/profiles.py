from typing import Dict, Any
from .intents import IntentType, Aggressiveness, OptimizationIntent

class ProfileBuilder:
    @classmethod
    def build_profile(cls, intent: OptimizationIntent) -> Dict[str, Any]:
        """Translates a human intent into technical parameters."""
        profile = {
            "image_format": "original",
            "image_quality": 100,
            "video_codec": "original",
            "video_crf": 0,
            "audio_bitrate": "original",
            "remove_junk": False
        }
        
        if intent.type == IntentType.PREPARE_ANDROID:
            profile.update({
                "image_format": "webp",
                "image_quality": 80,
                "video_codec": "libx264",
                "video_crf": 26,
                "audio_bitrate": "96k",
                "remove_junk": True
            })
            
        elif intent.type == IntentType.REDUCE_SIZE:
            profile["remove_junk"] = True
            if intent.aggressiveness == Aggressiveness.PRESERVE:
                profile.update({
                    "image_quality": 95,
                    "video_crf": 18
                })
            elif intent.aggressiveness == Aggressiveness.BALANCED:
                profile.update({
                    "image_format": "webp",
                    "image_quality": 85,
                    "video_codec": "libx265",
                    "video_crf": 23,
                    "audio_bitrate": "128k"
                })
            elif intent.aggressiveness == Aggressiveness.MAXIMUM:
                profile.update({
                    "image_format": "webp",
                    "image_quality": 70,
                    "video_codec": "libx265",
                    "video_crf": 28,
                    "audio_bitrate": "64k"
                })
                
        return profile
