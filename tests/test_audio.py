import pytest
import shutil
import subprocess
from pathlib import Path

from renpyforge.models.asset import Asset, AssetCategory
from renpyforge.optimization.strategy.base import OptimizationStrategy
from renpyforge.optimization.audio.metadata import AudioMetadata
from renpyforge.optimization.audio.analyzer import AudioAnalyzer
from renpyforge.optimization.audio.validator import AudioValidator
from renpyforge.optimization.audio.executor import AudioOptimizer

def create_dummy_wav(path: Path, duration=1.0):
    cmd = [
        "ffmpeg", "-y", "-f", "lavfi", "-i", f"sine=frequency=1000:duration={duration}",
        "-c:a", "pcm_s16le", str(path)
    ]
    subprocess.run(cmd, check=True, capture_output=True)

def create_dummy_mp3(path: Path, bitrate="128k"):
    cmd = [
        "ffmpeg", "-y", "-f", "lavfi", "-i", "sine=frequency=1000:duration=1.0",
        "-c:a", "libmp3lame", "-b:a", bitrate, str(path)
    ]
    subprocess.run(cmd, check=True, capture_output=True)

@pytest.fixture
def temp_workspace(tmp_path):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    yield workspace

def test_audio_analyzer(temp_workspace):
    wav_path = temp_workspace / "test.wav"
    create_dummy_wav(wav_path, duration=2.0)
    
    meta = AudioAnalyzer.analyze(wav_path)
    assert meta is not None
    assert meta.lossless == True
    assert abs(meta.duration - 2.0) < 0.1
    assert meta.channels == 1

def test_audio_validator(temp_workspace):
    wav_path = temp_workspace / "test.wav"
    create_dummy_wav(wav_path, duration=2.0)
    meta = AudioAnalyzer.analyze(wav_path)
    
    ogg_path = temp_workspace / "test.ogg"
    cmd = ["ffmpeg", "-y", "-i", str(wav_path), "-c:a", "libvorbis", str(ogg_path)]
    subprocess.run(cmd, check=True, capture_output=True)
    
    assert AudioValidator.validate(meta, ogg_path) == True

def test_audio_optimizer_success(temp_workspace):
    wav_path = temp_workspace / "test.wav"
    create_dummy_wav(wav_path)
    
    asset = Asset(
        path=wav_path,
        relative_path="test.wav",
        category=AssetCategory.AUDIO,
        format="wav",
        size_bytes=wav_path.stat().st_size
    )
    
    optimizer = AudioOptimizer()
    # Test valid optimization to OGG aggressive (it should reduce size significantly)
    result = optimizer.execute(asset, profile={}, strategies=[OptimizationStrategy.OGG_VORBIS_AGGRESSIVE])
    
    assert result.status.name == "SUCCESS"
    assert result.asset_path.suffix == ".ogg"
    assert result.final_size_bytes < result.original_size_bytes

def test_audio_optimizer_reject_low_bitrate(temp_workspace):
    mp3_path = temp_workspace / "test.mp3"
    create_dummy_mp3(mp3_path, bitrate="96k")
    
    asset = Asset(
        path=mp3_path,
        relative_path="test.mp3",
        category=AssetCategory.AUDIO,
        format="mp3",
        size_bytes=mp3_path.stat().st_size
    )
    
    optimizer = AudioOptimizer()
    # Converting 96k mp3 to 128k ogg should fail (prevent generation loss to higher bitrate)
    result = optimizer.execute(asset, profile={}, strategies=[OptimizationStrategy.OGG_VORBIS_BALANCED])
    
    # Meaning it fails the strategy and falls back to nothing or skipped
    assert result.status.name == "SKIPPED" or result.status.name == "FAILED"
