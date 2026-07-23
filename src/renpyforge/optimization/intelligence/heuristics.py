class HeuristicsAnalyzer:
    @staticmethod
    def is_meaningful_savings(original_size: int, final_size: int) -> bool:
        """Returns True if the optimization brings meaningful size savings."""
        if original_size == 0:
            return False
            
        if final_size >= original_size:
            return False
            
        savings = original_size - final_size
        pct_savings = savings / original_size
        
        # Less than 1% savings -> skip
        if pct_savings < 0.01:
            return False
            
        return True
