from dataclasses import dataclass
from enum import Enum
from pathlib import Path

class ReferenceType(Enum):
    EXPLICIT = "EXPLICIT"
    DYNAMIC = "DYNAMIC"
    UNKNOWN = "UNKNOWN"

class DiscoveryType(Enum):
    EXPLICIT = "EXPLICIT"
    DYNAMIC = "DYNAMIC"
    AUTO_DISCOVERED = "AUTO_DISCOVERED"
    UNKNOWN = "UNKNOWN"

class ReferenceSafety(Enum):
    SAFE_TO_REWRITE = "SAFE_TO_REWRITE"
    REWRITE_REQUIRED = "REWRITE_REQUIRED"
    REQUIRES_REVIEW = "REQUIRES_REVIEW"
    UNSAFE = "UNSAFE"

class ReferenceContext(Enum):
    STRING_LITERAL = "string_literal"
    IMAGE_CALL = "image_call"
    DISPLAYABLE_CALL = "displayable_call"
    CONFIGURATION = "configuration"
    DICTIONARY_KEY = "dictionary_key"
    ROOT_RELATIVE_PATH = "root_relative_path"
    DYNAMIC = "dynamic"
    UNKNOWN = "unknown"

@dataclass(unsafe_hash=True)
class Reference:
    source_file: Path
    line_number: int
    matched_text: str
    ref_type: ReferenceType
    context: ReferenceContext = ReferenceContext.UNKNOWN
    discovery_type: DiscoveryType = DiscoveryType.UNKNOWN
    referenced_path: str = ""
    resolved_asset: Path = None
    safety: ReferenceSafety = ReferenceSafety.UNSAFE
    rewrite_target: str = ""
