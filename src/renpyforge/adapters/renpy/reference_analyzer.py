import re
from pathlib import Path
from typing import Dict, List

from renpyforge.models.project import Project
from renpyforge.models.asset import Asset, AssetCategory, Confidence, OptimizationSafety
from renpyforge.models.reference import Reference, ReferenceType, DiscoveryType, ReferenceSafety, ReferenceContext
from renpyforge.models.analysis import AnalysisResult, Warning
from renpyforge.references.graph import ReferenceGraph

class ReferenceAnalyzer:
    def __init__(self):
        self.graph = ReferenceGraph()
        # Basic regex to catch Ren'Py commands that might use files
        self.renpy_commands = re.compile(
            r'^\s*(show|scene|play\s+(music|sound|audio)|queue\s+(music|sound|audio)|voice|image\s+\w+\s*=)\s+(.+)',
            re.IGNORECASE
        )
        self.dynamic_patterns = re.compile(r'(\%[sd]|\{.*?\}|\[.+?\]|f".*?\{.+?\}.*?")')
        
        # Match string literals that contain formatting markers
        self.dynamic_string_literal = re.compile(r'f?["\']([^"\']*(?:\%[sd]|\{.*?\}|\[.+?\])[^"\']*)["\']')
        
    def analyze(self, project: Project) -> AnalysisResult:
        warnings: List[Warning] = []
        
        for asset in project.assets:
            if asset.category == AssetCategory.IMAGE:
                # Basic auto-discovery convention
                if asset.relative_path.startswith("images/"):
                    ref = Reference(
                        source_file=Path("AUTO_DISCOVERY"),
                        line_number=0,
                        matched_text="Auto-discovered by Ren'Py directory convention",
                        ref_type=ReferenceType.UNKNOWN,
                        discovery_type=DiscoveryType.AUTO_DISCOVERED,
                        referenced_path=asset.relative_path,
                        safety=ReferenceSafety.SAFE_TO_REWRITE,
                        context=ReferenceContext.UNKNOWN
                    )
                    asset.references.append(ref)
                    self.graph.add_reference(ref, asset.path)
                elif asset.relative_path.startswith("gui/"):
                    # GUI assets are critical runtime assets, require review unless explicitly referenced
                    ref = Reference(
                        source_file=Path("AUTO_DISCOVERY"),
                        line_number=0,
                        matched_text="Auto-discovered GUI asset",
                        ref_type=ReferenceType.UNKNOWN,
                        discovery_type=DiscoveryType.AUTO_DISCOVERED,
                        referenced_path=asset.relative_path,
                        safety=ReferenceSafety.REQUIRES_REVIEW,
                        context=ReferenceContext.UNKNOWN
                    )
                    asset.references.append(ref)
                    self.graph.add_reference(ref, asset.path)
                    
        scripts = [a for a in project.assets if a.category == AssetCategory.SCRIPT]
        
        project_root = project.root_path
        asset_lookup = {}
        for asset in project.assets:
            if asset.category in (AssetCategory.IMAGE, AssetCategory.AUDIO, AssetCategory.VIDEO):
                basename = Path(asset.path).stem
                asset_lookup[basename] = asset
                # Store paths in forward slashes for matching
                rel = asset.relative_path.replace('\\', '/')
                if rel.startswith("game/"):
                    rel = rel[5:]
                asset_lookup[rel] = asset
                
        # We will collect all dynamic patterns first to avoid O(N^2) per-line matching
        # Map of regex_pattern -> list of (script_path, line_number, matched_text, dyn_str)
        dynamic_patterns_found = {}
        
        for script in scripts:
            self._analyze_script(script.path, asset_lookup, warnings, project_root, dynamic_patterns_found)
            
        # Now evaluate all unique dynamic patterns against assets
        for regex_pattern, instances in dynamic_patterns_found.items():
            try:
                matcher = re.compile(f"{regex_pattern}$", re.IGNORECASE)
                for rel_path, asset in asset_lookup.items():
                    if matcher.search(rel_path) or matcher.search(Path(rel_path).stem):
                        # Attach the first instance as the reference
                        script_path, line_number, matched_text, dyn_str = instances[0]
                        ref = Reference(
                            source_file=script_path,
                            line_number=line_number,
                            matched_text=matched_text,
                            ref_type=ReferenceType.DYNAMIC,
                            discovery_type=DiscoveryType.DYNAMIC,
                            referenced_path=dyn_str,
                            safety=ReferenceSafety.REQUIRES_REVIEW,
                            context=ReferenceContext.DYNAMIC
                        )
                        asset.references.append(ref)
                        self.graph.add_reference(ref, asset.path)
            except Exception:
                pass
            
        for asset in project.assets:
            if asset.category == AssetCategory.SCRIPT:
                continue
                
            has_dynamic = any(r.safety == ReferenceSafety.REQUIRES_REVIEW for r in asset.references)
            has_safe = any(r.safety == ReferenceSafety.SAFE_TO_REWRITE for r in asset.references)
            
            if has_dynamic:
                asset.confidence = Confidence.MEDIUM
                asset.optimization_safety = OptimizationSafety.REQUIRES_REVIEW
                warnings.append(Warning(asset, "Requires review due to dynamic or unverified references.", "WARNING"))
            elif has_safe:
                asset.confidence = Confidence.HIGH
                asset.optimization_safety = OptimizationSafety.SAFE_TO_OPTIMIZE
            else:
                asset.confidence = Confidence.LOW
                asset.optimization_safety = OptimizationSafety.DO_NOT_DELETE
                warnings.append(Warning(asset, "No known references found. Do not delete automatically.", "INFO"))
                
        all_refs = [r for a in project.assets for r in a.references]
        stats = {
            "total_assets": len(project.assets),
            "total_references": len(all_refs),
            "safe_to_optimize": sum(1 for a in project.assets if a.optimization_safety == OptimizationSafety.SAFE_TO_OPTIMIZE),
            "requires_review": sum(1 for a in project.assets if a.optimization_safety == OptimizationSafety.REQUIRES_REVIEW),
            "unsafe_to_modify": sum(1 for a in project.assets if a.optimization_safety == OptimizationSafety.UNSAFE_TO_MODIFY),
            "do_not_delete": sum(1 for a in project.assets if a.optimization_safety == OptimizationSafety.DO_NOT_DELETE),
        }
        
        return AnalysisResult(
            project=project,
            assets=project.assets,
            references=all_refs,
            warnings=warnings,
            statistics=stats,
            is_safe_to_proceed=True,
            reference_graph=self.graph
        )

    def _resolve_renpy_path(self, path: str, project_root: Path, asset_lookup: Dict[str, Asset]) -> Asset:
        path = path.replace('\\', '/')
        if path.startswith('/'):
            # It's relative to game directory in Ren'Py
            # e.g. /gui/cursor.png -> game/gui/cursor.png
            check_path = "game" + path
            if check_path in asset_lookup:
                return asset_lookup[check_path]
            # Try just removing the leading slash if game/ isn't there
            check_path = path[1:]
            if check_path in asset_lookup:
                return asset_lookup[check_path]
        else:
            if path in asset_lookup:
                return asset_lookup[path]
            # Try prepending images/ or gui/ as Ren'Py often does implicitly
            if "images/" + path in asset_lookup:
                return asset_lookup["images/" + path]
            if "gui/" + path in asset_lookup:
                return asset_lookup["gui/" + path]
        return None

    def _analyze_script(self, script_path: Path, asset_lookup: Dict[str, Asset], warnings: List[Warning], project_root: Path, dynamic_patterns_found: Dict[str, List]):
        try:
            with open(script_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
        except Exception:
            return
            
        for i, line in enumerate(lines):
            line_str = line.strip('\n')
            if not line_str:
                continue
                
            # 1. Search for dynamic string literals (requires review)
            dyn_strings = self.dynamic_string_literal.findall(line_str)
            for dyn_str in dyn_strings:
                # Filter out generic UI text and dialogue
                lower_dyn = dyn_str.lower()
                looks_like_path = False
                
                # Check for known asset extensions
                extensions = ['.png', '.jpg', '.jpeg', '.webp', '.ogg', '.mp3', '.wav', '.webm', '.ogv', '.mp4', '.mkv']
                if any(lower_dyn.endswith(ext) for ext in extensions):
                    looks_like_path = True
                    
                # Check for known root directories if it has a slash
                roots = ['images/', 'gui/', 'audio/', 'music/', 'sounds/', 'video/']
                if any(lower_dyn.startswith(root) for root in roots) and '/' in dyn_str:
                    looks_like_path = True
                    
                if not looks_like_path:
                    continue
                    
                tokens = re.split(r'(\%[sd]|\{.*?\}|\[.+?\])', dyn_str)
                escaped_tokens = [re.escape(t) if j % 2 == 0 else '.*' for j, t in enumerate(tokens)]
                regex_pattern = ''.join(escaped_tokens)
                
                if regex_pattern not in dynamic_patterns_found:
                    dynamic_patterns_found[regex_pattern] = []
                dynamic_patterns_found[regex_pattern].append((script_path, i + 1, line_str.strip(), dyn_str))
                
            # 2. Extract ALL string literals to find explicit paths
            # This captures image ..., add, background, Python calls, configurations, etc.
            string_literals = re.findall(r'(["\'])(.*?)\1', line_str)
            for quote, literal in string_literals:
                if not literal or self.dynamic_patterns.search(literal):
                    continue
                    
                asset = self._resolve_renpy_path(literal, project_root, asset_lookup)
                if asset:
                    # Detect Context
                    ctx = ReferenceContext.STRING_LITERAL
                    idx = line_str.find(f"{quote}{literal}{quote}")
                    if idx != -1:
                        after = line_str[idx + len(literal) + 2:].strip()
                        before = line_str[:idx].strip()
                        if after.startswith(':'):
                            ctx = ReferenceContext.DICTIONARY_KEY
                        elif before.startswith('image ') or before.startswith('define '):
                            ctx = ReferenceContext.CONFIGURATION
                        elif 'add ' in before or 'show ' in before or 'scene ' in before:
                            ctx = ReferenceContext.IMAGE_CALL
                        elif '+' in before or '+' in after:
                            ctx = ReferenceContext.DYNAMIC
                            
                    ref = Reference(
                        source_file=script_path,
                        line_number=i + 1,
                        matched_text=line_str.strip(),
                        ref_type=ReferenceType.EXPLICIT if ctx != ReferenceContext.DYNAMIC else ReferenceType.DYNAMIC,
                        context=ctx,
                        discovery_type=DiscoveryType.EXPLICIT,
                        referenced_path=literal,
                        safety=ReferenceSafety.SAFE_TO_REWRITE if ctx != ReferenceContext.DYNAMIC else ReferenceSafety.REQUIRES_REVIEW
                    )
                    asset.references.append(ref)
                    self.graph.add_reference(ref, asset.path)
