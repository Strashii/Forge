from typing import Dict, List, Set, Optional
from pathlib import Path
from renpyforge.models.asset import Asset
from renpyforge.models.reference import Reference, ReferenceSafety

class ReferenceGraph:
    def __init__(self):
        self._asset_to_refs: Dict[Path, List[Reference]] = {}
        self._ref_to_asset: Dict[Reference, Path] = {}
        self._source_to_refs: Dict[Path, List[Reference]] = {}
        
    def add_reference(self, reference: Reference, asset_path: Path):
        # Update dictionaries
        if asset_path not in self._asset_to_refs:
            self._asset_to_refs[asset_path] = []
        self._asset_to_refs[asset_path].append(reference)
        
        self._ref_to_asset[reference] = asset_path
        
        if reference.source_file not in self._source_to_refs:
            self._source_to_refs[reference.source_file] = []
        self._source_to_refs[reference.source_file].append(reference)
        
        reference.resolved_asset = asset_path
        
    def get_references_for_asset(self, asset_path: Path) -> List[Reference]:
        return self._asset_to_refs.get(asset_path, [])
        
    def get_assets_referenced_by(self, source_file: Path) -> List[Path]:
        refs = self._source_to_refs.get(source_file, [])
        assets = set()
        for r in refs:
            if r in self._ref_to_asset:
                assets.add(self._ref_to_asset[r])
        return list(assets)
        
    def is_safe_to_convert(self, asset_path: Path) -> bool:
        """
        An asset is safe to convert ONLY if ALL its references are SAFE_TO_REWRITE.
        If there are zero references, it depends on the policy (auto-discovery might be safe).
        """
        refs = self.get_references_for_asset(asset_path)
        if not refs:
            # We assume it's safe if there are no known unsafe references,
            # but usually assets without refs might be auto-discovered.
            return True
            
        for ref in refs:
            if ref.safety != ReferenceSafety.SAFE_TO_REWRITE:
                return False
        return True
        
    def get_rewrite_operations(self, asset_path: Path, new_extension: str) -> List[Reference]:
        """
        Returns a list of references that need to be rewritten with the new extension.
        """
        refs = self.get_references_for_asset(asset_path)
        ops = []
        for ref in refs:
            if ref.safety == ReferenceSafety.SAFE_TO_REWRITE:
                # Calculate the rewrite_target
                # If referenced_path is "images/foo.png", target is "images/foo.webp"
                old_ext = Path(ref.referenced_path).suffix
                if old_ext:
                    # Only replace the extension if there was one
                    ref.rewrite_target = ref.referenced_path[:-len(old_ext)] + new_extension
                else:
                    ref.rewrite_target = ref.referenced_path + new_extension
                ops.append(ref)
        return ops
