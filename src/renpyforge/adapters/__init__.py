from pathlib import Path
from typing import Tuple, Optional
from .base_adapter import BaseAdapter
from .renpy.adapter import RenPyAdapter
from .generic_adapter import GenericAdapter
from renpyforge.models.project import Project

class AdapterFactory:
    @classmethod
    def get_adapter_for(cls, path: Path) -> Tuple[BaseAdapter, Project]:
        """Returns the appropriate adapter and the detected project."""
        # Detect sequentially
        renpy = RenPyAdapter()
        project = renpy.detect(path)
        if project:
            return renpy, project
            
        # Add future adapters here
        
        # Fallback
        generic = GenericAdapter()
        return generic, generic.detect(path)
