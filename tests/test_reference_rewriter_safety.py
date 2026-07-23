import pytest
from pathlib import Path
from renpyforge.models.reference import Reference, ReferenceType, DiscoveryType, ReferenceSafety, ReferenceContext
from renpyforge.references.rewriter import ReferenceRewriteExecutor
from renpyforge.adapters.renpy.reference_analyzer import ReferenceAnalyzer
from renpyforge.models.project import Project, ProjectType
from renpyforge.models.asset import Asset, AssetCategory

@pytest.fixture
def rewriter():
    return ReferenceRewriteExecutor()

def create_temp_script(tmp_path, content, filename="script.rpy"):
    path = tmp_path / filename
    path.write_text(content)
    return path

def test_dictionary_key_rewrite(tmp_path, rewriter):
    content = '{"support_belt.png": {"purchase": _effect_support_belt}}\n'
    script_path = create_temp_script(tmp_path, content)
    
    ref = Reference(
        source_file=script_path,
        line_number=1,
        matched_text=content.strip(),
        ref_type=ReferenceType.EXPLICIT,
        context=ReferenceContext.DICTIONARY_KEY,
        referenced_path="support_belt.png",
        safety=ReferenceSafety.SAFE_TO_REWRITE,
        rewrite_target="support_belt.webp"
    )
    
    success = rewriter.execute_rewrites([ref])
    assert success == True
    
    new_content = script_path.read_text()
    assert new_content == '{"support_belt.webp": {"purchase": _effect_support_belt}}\n'

def test_python_identifier_protection(tmp_path, rewriter):
    content = '{"support_belt.png": {"purchase": _effect_support_belt}}\n'
    script_path = create_temp_script(tmp_path, content)
    
    # Simulate a bug where the reference was just "support_belt"
    # But it's SAFE_TO_REWRITE. Since it's not enclosed in quotes, it should fail.
    ref = Reference(
        source_file=script_path,
        line_number=1,
        matched_text=content.strip(),
        ref_type=ReferenceType.EXPLICIT,
        context=ReferenceContext.UNKNOWN,
        referenced_path="support_belt",
        safety=ReferenceSafety.SAFE_TO_REWRITE,
        rewrite_target="support_belt.webp"
    )
    
    success = rewriter.execute_rewrites([ref])
    assert success == False
    
    # Original file is untouched
    new_content = script_path.read_text()
    assert new_content == content

def test_function_call_protection(tmp_path, rewriter):
    content = 'show "support_belt" at _effect_support_belt()\n'
    script_path = create_temp_script(tmp_path, content)
    
    ref = Reference(
        source_file=script_path,
        line_number=1,
        matched_text=content.strip(),
        ref_type=ReferenceType.EXPLICIT,
        context=ReferenceContext.IMAGE_CALL,
        referenced_path="support_belt",
        safety=ReferenceSafety.SAFE_TO_REWRITE,
        rewrite_target="support_belt.webp"
    )
    
    success = rewriter.execute_rewrites([ref])
    assert success == True
    
    new_content = script_path.read_text()
    assert new_content == 'show "support_belt.webp" at _effect_support_belt()\n'

def test_attribute_protection(tmp_path, rewriter):
    content = 'add "support_belt.png" if obj._effect_support_belt.png else None\n'
    script_path = create_temp_script(tmp_path, content)
    
    # Should only replace the string literal
    ref = Reference(
        source_file=script_path,
        line_number=1,
        matched_text=content.strip(),
        ref_type=ReferenceType.EXPLICIT,
        context=ReferenceContext.IMAGE_CALL,
        referenced_path="support_belt.png",
        safety=ReferenceSafety.SAFE_TO_REWRITE,
        rewrite_target="support_belt.webp"
    )
    
    success = rewriter.execute_rewrites([ref])
    assert success == True
    
    new_content = script_path.read_text()
    assert new_content == 'add "support_belt.webp" if obj._effect_support_belt.png else None\n'

def test_dynamic_reference_detection(tmp_path):
    content = 'add f"{item}.png"\n'
    script_path = create_temp_script(tmp_path, content)
    
    project = Project(root_path=tmp_path, type=ProjectType.RENPY, confidence=100)
    asset = Asset(
        path=tmp_path / "sword.png",
        relative_path="sword.png",
        category=AssetCategory.IMAGE,
        format="png",
        size_bytes=10
    )
    project.assets = [asset]
    
    asset2 = Asset(
        path=script_path,
        relative_path="script.rpy",
        category=AssetCategory.SCRIPT,
        format="rpy",
        size_bytes=10
    )
    project.assets.append(asset2)
    
    analyzer = ReferenceAnalyzer()
    analyzer.analyze(project)
    
    # The sword asset should have a reference from the f-string, but flagged REQUIRES_REVIEW
    refs = asset.references
    assert len(refs) == 1
    assert refs[0].safety == ReferenceSafety.REQUIRES_REVIEW
    assert refs[0].context == ReferenceContext.DYNAMIC

def test_concatenation_detection(tmp_path):
    content = 'add item + ".png"\n'
    script_path = create_temp_script(tmp_path, content)
    
    project = Project(root_path=tmp_path, type=ProjectType.RENPY, confidence=100)
    asset = Asset(
        path=tmp_path / "sword.png",
        relative_path="sword.png",
        category=AssetCategory.IMAGE,
        format="png",
        size_bytes=10
    )
    project.assets = [asset]
    asset2 = Asset(
        path=script_path,
        relative_path="script.rpy",
        category=AssetCategory.SCRIPT,
        format="rpy",
        size_bytes=10
    )
    project.assets.append(asset2)
    
    analyzer = ReferenceAnalyzer()
    analyzer.analyze(project)
    
    assert len(asset.references) == 0

def test_root_relative_path(tmp_path, rewriter):
    content = 'image cursor = "/gui/cursor/cursor_frame1.png"\n'
    script_path = create_temp_script(tmp_path, content)
    
    ref = Reference(
        source_file=script_path,
        line_number=1,
        matched_text=content.strip(),
        ref_type=ReferenceType.EXPLICIT,
        context=ReferenceContext.CONFIGURATION,
        referenced_path="/gui/cursor/cursor_frame1.png",
        safety=ReferenceSafety.SAFE_TO_REWRITE,
        rewrite_target="/gui/cursor/cursor_frame1.webp"
    )
    
    success = rewriter.execute_rewrites([ref])
    assert success == True
    
    new_content = script_path.read_text()
    assert new_content == 'image cursor = "/gui/cursor/cursor_frame1.webp"\n'

def test_dictionary_asset_key(tmp_path, rewriter):
    content = '{\n    "support_belt.png": _effect_support_belt\n}\n'
    script_path = create_temp_script(tmp_path, content)
    
    ref = Reference(
        source_file=script_path,
        line_number=2,
        matched_text='    "support_belt.png": _effect_support_belt',
        ref_type=ReferenceType.EXPLICIT,
        context=ReferenceContext.DICTIONARY_KEY,
        referenced_path="support_belt.png",
        safety=ReferenceSafety.SAFE_TO_REWRITE,
        rewrite_target="support_belt.webp"
    )
    
    success = rewriter.execute_rewrites([ref])
    assert success == True
    
    new_content = script_path.read_text()
    assert new_content == '{\n    "support_belt.webp": _effect_support_belt\n}\n'

def test_atomic_rollback(tmp_path, rewriter):
    content = 'add "valid.png"\nadd "invalid.png"\n'
    script_path = create_temp_script(tmp_path, content)
    
    ref1 = Reference(
        source_file=script_path,
        line_number=1,
        matched_text='add "valid.png"',
        ref_type=ReferenceType.EXPLICIT,
        context=ReferenceContext.IMAGE_CALL,
        referenced_path="valid.png",
        safety=ReferenceSafety.SAFE_TO_REWRITE,
        rewrite_target="valid.webp"
    )
    
    # This one will fail because "invalid.png" is missing from line 3 (which is empty)
    ref2 = Reference(
        source_file=script_path,
        line_number=3,
        matched_text='invalid line',
        ref_type=ReferenceType.EXPLICIT,
        context=ReferenceContext.IMAGE_CALL,
        referenced_path="invalid.png",
        safety=ReferenceSafety.SAFE_TO_REWRITE,
        rewrite_target="invalid.webp"
    )
    
    success = rewriter.execute_rewrites([ref1, ref2])
    assert success == False
    
    # Ensure source was restored entirely (ref1 wasn't written)
    assert script_path.read_text() == content

def test_real_world_regression(tmp_path, rewriter):
    content = '"support_belt.png": {"purchase": _effect_support_belt},\n'
    script_path = create_temp_script(tmp_path, content)
    
    ref = Reference(
        source_file=script_path,
        line_number=1,
        matched_text=content.strip(),
        ref_type=ReferenceType.EXPLICIT,
        context=ReferenceContext.DICTIONARY_KEY,
        referenced_path="support_belt.png",
        safety=ReferenceSafety.SAFE_TO_REWRITE,
        rewrite_target="support_belt.webp"
    )
    
    success = rewriter.execute_rewrites([ref])
    assert success == True
    
    new_content = script_path.read_text()
    assert new_content == '"support_belt.webp": {"purchase": _effect_support_belt},\n'
