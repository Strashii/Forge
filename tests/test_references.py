import pytest
from pathlib import Path
from renpyforge.models.project import Project
from renpyforge.models.asset import Asset, AssetCategory
from renpyforge.adapters.renpy.reference_analyzer import ReferenceAnalyzer
from renpyforge.references.rewriter import ReferenceRewriteExecutor
from renpyforge.models.reference import ReferenceSafety

@pytest.fixture
def temp_project(tmp_path):
    game_dir = tmp_path / "game"
    game_dir.mkdir()
    images_dir = game_dir / "images"
    images_dir.mkdir()
    gui_dir = game_dir / "gui"
    gui_dir.mkdir()
    cursor_dir = gui_dir / "cursor"
    cursor_dir.mkdir()
    
    script = game_dir / "script.rpy"
    script.write_text("""
image my_bg = "images/bg.png"
add "images/sprite.png"
background "images/bg.png"
$ style.foo.background = "gui/button.png"
define config.mouse = { "default": [("gui/cursor/cursor_frame1.png", 0, 0)] }
path = f"images/{name}.png"
add "/gui/cursor/cursor_frame1.png"
""")
    
    # Create the files so they exist
    (images_dir / "bg.png").touch()
    (images_dir / "sprite.png").touch()
    (gui_dir / "button.png").touch()
    (cursor_dir / "cursor_frame1.png").touch()
    
    assets = [
        Asset(script, "game/script.rpy", AssetCategory.SCRIPT, "rpy", 100),
        Asset(images_dir / "bg.png", "game/images/bg.png", AssetCategory.IMAGE, "png", 100),
        Asset(images_dir / "sprite.png", "game/images/sprite.png", AssetCategory.IMAGE, "png", 100),
        Asset(gui_dir / "button.png", "game/gui/button.png", AssetCategory.IMAGE, "png", 100),
        Asset(cursor_dir / "cursor_frame1.png", "game/gui/cursor/cursor_frame1.png", AssetCategory.IMAGE, "png", 100),
    ]
    from renpyforge.models.project import ProjectType
    return Project(
        root_path=tmp_path,
        type=ProjectType.RENPY,
        confidence=100,
        game_path=game_dir,
        assets=assets
    )

def test_static_reference_detection(temp_project):
    analyzer = ReferenceAnalyzer()
    res = analyzer.analyze(temp_project)
    
    bg_asset = next(a for a in res.assets if a.path.name == "bg.png")
    sprite_asset = next(a for a in res.assets if a.path.name == "sprite.png")
    
    # Check that bg is referenced by image and background
    refs = bg_asset.references
    assert len(refs) >= 2
    assert any("image my_bg =" in r.matched_text for r in refs)
    assert any("background" in r.matched_text for r in refs)
    
    assert sprite_asset.references[0].safety == ReferenceSafety.SAFE_TO_REWRITE

def test_renpy_absolute_path(temp_project):
    analyzer = ReferenceAnalyzer()
    res = analyzer.analyze(temp_project)
    
    cursor_asset = next(a for a in res.assets if a.path.name == "cursor_frame1.png")
    refs = cursor_asset.references
    
    # We should have two explicit references: one from config.mouse and one from absolute "/gui/..."
    assert len([r for r in refs if r.safety == ReferenceSafety.SAFE_TO_REWRITE]) >= 2
    
    absolute_ref = next(r for r in refs if r.referenced_path == "/gui/cursor/cursor_frame1.png")
    assert absolute_ref.safety == ReferenceSafety.SAFE_TO_REWRITE

def test_dynamic_reference_flagged(temp_project):
    analyzer = ReferenceAnalyzer()
    res = analyzer.analyze(temp_project)
    
    # Dynamic string `images/" + name + ".png` shouldn't break the scanner but shouldn't match a specific asset directly 
    # Actually our scanner maps dynamic paths to ALL possible assets that match the regex.
    # So `images/.*\.png` will match bg.png and sprite.png and mark them as REQUIRES_REVIEW
    
    bg_asset = next(a for a in res.assets if a.path.name == "bg.png")
    dyn_refs = [r for r in bg_asset.references if r.safety == ReferenceSafety.REQUIRES_REVIEW]
    assert len(dyn_refs) >= 1

def test_safe_rewrite(temp_project):
    analyzer = ReferenceAnalyzer()
    res = analyzer.analyze(temp_project)
    graph = res.reference_graph
    
    bg_asset = next(a for a in res.assets if a.path.name == "bg.png")
    
    # We manually remove the dynamic ref from the graph for this test so it is safe to rewrite
    bg_asset.references = [r for r in bg_asset.references if r.safety == ReferenceSafety.SAFE_TO_REWRITE]
    # In graph it might still be there, but we only pull SAFE_TO_REWRITE ops
    
    rewrites = graph.get_rewrite_operations(bg_asset.path, ".webp")
    assert len(rewrites) >= 2
    
    rewriter = ReferenceRewriteExecutor()
    assert rewriter.execute_rewrites(rewrites) == True
    
    # Verify file is changed
    script = temp_project.root_path / "game/script.rpy"
    content = script.read_text()
    assert "image my_bg = \"images/bg.webp\"" in content
    assert "background \"images/bg.webp\"" in content
    
def test_atomic_rewrite_rollback(tmp_path):
    script = tmp_path / "script.rpy"
    script.write_text("image bg = 'images/bg.png'")
    
    from renpyforge.models.reference import Reference, ReferenceType, DiscoveryType
    ref = Reference(script, 10, "image bg = 'images/bg.png'", ReferenceType.EXPLICIT, DiscoveryType.EXPLICIT, "images/bg.png", None, ReferenceSafety.SAFE_TO_REWRITE, "images/bg.webp")
    
    rewriter = ReferenceRewriteExecutor()
    # Should fail because line 10 doesn't exist
    assert rewriter.execute_rewrites([ref]) == False
    
    # Check that file was not modified
    assert script.read_text() == "image bg = 'images/bg.png'"
    
def test_cursor_reference_survives_webp(temp_project):
    """
    Regression test: cursor_frame1.png must have its references rewritten if converted.
    """
    analyzer = ReferenceAnalyzer()
    res = analyzer.analyze(temp_project)
    graph = res.reference_graph
    
    cursor_asset = next(a for a in res.assets if a.path.name == "cursor_frame1.png")
    
    # Is it safe? (Assuming no dynamic refs match it)
    is_safe = graph.is_safe_to_convert(cursor_asset.path)
    assert is_safe == True
    
    rewrites = graph.get_rewrite_operations(cursor_asset.path, ".webp")
    
    rewriter = ReferenceRewriteExecutor()
    rewriter.execute_rewrites(rewrites)
    
    script = temp_project.root_path / "game/script.rpy"
    content = script.read_text()
    assert "gui/cursor/cursor_frame1.webp" in content
    assert "/gui/cursor/cursor_frame1.webp" in content
