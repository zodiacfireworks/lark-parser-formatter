"""
Alignment manager for Lark rules.
"""

from typing import Literal, List, Optional
from dataclasses import dataclass

AlignMethod = Literal["none", "trailing", "hanging"]

@dataclass
class FormatterConfig:
    align_colons: AlignMethod = "trailing"
    indent_width: int = 4
    column_limit: int = 100
    grouped_alignments: bool = True

class AlignmentManager:
    def __init__(self, config: Optional[FormatterConfig] = None) -> None:
        self.config = config or FormatterConfig()
    
    def calculate_colon_column(self, grouped_names: List[str]) -> int:
        """
        Calculates the aligned column position for the colon (:) character
        across a given group of rule names.
        
        Ca = max(len(r.name)) + base_padding
        """
        if not grouped_names or self.config.align_colons == "none":
            return 0
        
        max_len = max(len(name) for name in grouped_names)
        
        # Base padding: at least 1 space between name and colon
        base_padding = 1
        return max_len + base_padding
