import os
import re
from pathlib import Path
from typing import List, Tuple
from renpyforge.models.reference import Reference, ReferenceSafety

class ReferenceRewriteExecutor:
    def execute_rewrites(self, rewrites: List[Reference]) -> bool:
        """
        Executes a list of reference rewrites atomically per file.
        If any rewrite fails within a file, the whole file is reverted.
        Returns True if all rewrites succeeded.
        """
        if not rewrites:
            return True
            
        # Group by source file
        by_file = {}
        for r in rewrites:
            if r.source_file not in by_file:
                by_file[r.source_file] = []
            by_file[r.source_file].append(r)
            
        success = True
        
        for source_file, refs in by_file.items():
            if str(source_file) == "AUTO_DISCOVERY":
                continue
                
            try:
                # Read original
                with open(source_file, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    
                # Apply rewrites
                for ref in refs:
                    if ref.safety != ReferenceSafety.SAFE_TO_REWRITE:
                        raise ValueError(f"Cannot rewrite unsafe reference on line {ref.line_number}")
                        
                    idx = ref.line_number - 1
                    if idx < 0 or idx >= len(lines):
                        raise ValueError(f"Line number out of bounds for {source_file}")
                        
                    old_line = lines[idx]
                    
                    if ref.referenced_path not in old_line:
                        raise ValueError(f"Target '{ref.referenced_path}' not found in line {ref.line_number} of {source_file}")
                        
                    # Safe Replacement Logic
                    # We escape the referenced path for regex
                    escaped_path = re.escape(ref.referenced_path)
                    
                    # Pattern matches the exact string literal boundaries
                    # \1 captures the quote (' or "), \2 captures the path
                    pattern = r'(["\'])(' + escaped_path + r')\1'
                    
                    # We only replace if we find the exact string literal
                    if not re.search(pattern, old_line):
                        # If it's not inside quotes, or there's some mismatch, it's unsafe.
                        # E.g. _effect_support_belt would not match the quotes pattern.
                        raise ValueError(f"Target '{ref.referenced_path}' is not safely encapsulated in quotes on line {ref.line_number}")
                        
                    # Replace with the new target while keeping the original quotes
                    # We must escape the rewrite_target in case it contains regex escape sequences
                    replacement = r'\g<1>' + ref.rewrite_target.replace('\\', '\\\\') + r'\1'
                    new_line = re.sub(pattern, replacement, old_line)
                    
                    # Basic syntax integrity check: Ensure we didn't corrupt the line's quotes
                    if old_line.count('"') != new_line.count('"') or old_line.count("'") != new_line.count("'"):
                        raise ValueError(f"Quote parity mismatch after rewrite on line {ref.line_number}")
                        
                    lines[idx] = new_line
                    
                # Write to temp file first
                temp_file = source_file.with_suffix('.tmp')
                with open(temp_file, 'w', encoding='utf-8') as f:
                    f.writelines(lines)
                    
                # Atomic replace
                temp_file.replace(source_file)
                
            except Exception as e:
                # We do not need to revert manually because we wrote to .tmp first and replace is atomic
                # If we failed before replace, original is untouched.
                success = False
                
        return success
