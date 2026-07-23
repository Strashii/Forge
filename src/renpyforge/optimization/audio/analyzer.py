import subprocess
import json
from pathlib import Path
from typing import Optional
from .metadata import AudioMetadata

class AudioAnalyzer:
    @staticmethod
    def analyze(file_path: Path) -> Optional[AudioMetadata]:
        if not file_path.exists():
            return None
            
        try:
            cmd = [
                "ffprobe",
                "-v", "error",
                "-select_streams", "a:0",
                "-show_entries", "stream=codec_name,sample_rate,channels,duration,bit_rate:format=format_name,duration,bit_rate",
                "-of", "json",
                str(file_path)
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            data = json.loads(result.stdout)
            
            if not data.get("streams") or not data.get("format"):
                return None
                
            stream = data["streams"][0]
            fmt = data["format"]
            
            codec_name = stream.get("codec_name", "unknown")
            format_name = fmt.get("format_name", "unknown")
            
            # Duration can be in stream or format
            duration_str = stream.get("duration") or fmt.get("duration")
            if not duration_str:
                return None
            duration = float(duration_str)
            
            sample_rate = int(stream.get("sample_rate", 0))
            channels = int(stream.get("channels", 0))
            
            # Bitrate can be in stream or format
            bitrate_str = stream.get("bit_rate") or fmt.get("bit_rate")
            bitrate = int(bitrate_str) if bitrate_str else None
            
            lossless_codecs = ["pcm_s16le", "pcm_s24le", "pcm_s32le", "pcm_f32le", "alac", "flac"]
            lossless = codec_name in lossless_codecs
            
            return AudioMetadata(
                format=format_name,
                codec=codec_name,
                duration=duration,
                sample_rate=sample_rate,
                channels=channels,
                bitrate=bitrate,
                lossless=lossless
            )
            
        except (subprocess.CalledProcessError, json.JSONDecodeError, ValueError, KeyError):
            return None
