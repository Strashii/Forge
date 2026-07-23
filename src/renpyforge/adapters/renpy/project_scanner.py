from pathlib import Path
from typing import List

from renpyforge.models.project import Project
from renpyforge.adapters.renpy.asset_inventory import AssetInventory

class ProjectScanner:
    def __init__(self, inventory: AssetInventory = None):
        self.inventory = inventory or AssetInventory()
        self.ignore_dirs = {".git", "__pycache__", "saves", "cache"}
        self.ignore_exts = {".rpyc", ".rpyb", ".rpymc", ".bak"}

    def scan(self, project: Project) -> Project:
        assets = []
        
        for path in project.game_path.rglob("*"):
            if not path.is_file():
                continue
                
            if any(part in self.ignore_dirs for part in path.parts):
                continue
                
            if path.suffix.lower() in self.ignore_exts:
                continue
                
            asset = self.inventory.create_asset(path, project.game_path)
            assets.append(asset)
            
        project.assets = assets
        return project
