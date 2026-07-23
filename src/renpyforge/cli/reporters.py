import json
from dataclasses import asdict
from colorama import Fore, Style
from renpyforge.models.analysis import AnalysisResult
from renpyforge.models.asset import AssetCategory

class ConsoleReporter:
    def report(self, result: AnalysisResult):
        print(f"{Style.BRIGHT}{Fore.CYAN}RenPyForge - Analysis Report{Style.RESET_ALL}")
        print(f"{Fore.CYAN}────────────────────────────{Style.RESET_ALL}\n")
        
        print(f"Project: {Style.BRIGHT}{result.project.root_path.name}{Style.RESET_ALL}")
        print(f"Confidence: {result.project.confidence}%\n")
        
        # Calculate size
        total_size = sum(a.size_bytes for a in result.assets)
        total_size_gb = total_size / (1024**3)
        
        # Calculate types
        images = sum(1 for a in result.assets if a.category == AssetCategory.IMAGE)
        audio = sum(1 for a in result.assets if a.category == AssetCategory.AUDIO)
        video = sum(1 for a in result.assets if a.category == AssetCategory.VIDEO)
        other = len(result.assets) - (images + audio + video)
        
        print(f"{Style.BRIGHT}Assets:{Style.RESET_ALL}")
        print(f"  Images: {images}")
        print(f"  Audio:  {audio}")
        print(f"  Video:  {video}")
        print(f"  Other:  {other}")
        print(f"  Total:  {total_size_gb:.2f} GB\n")
        
        print(f"{Style.BRIGHT}References:{Style.RESET_ALL}")
        print(f"  Total: {result.statistics.get('total_references', 0)}\n")
        
        print(f"{Style.BRIGHT}Optimization Safety:{Style.RESET_ALL}")
        print(f"  {Fore.GREEN}Safe candidates:{Style.RESET_ALL} {result.statistics.get('safe_to_optimize', 0)}")
        print(f"  {Fore.YELLOW}Requires review:{Style.RESET_ALL} {result.statistics.get('requires_review', 0)}")
        print(f"  {Fore.RED}Do not delete:{Style.RESET_ALL}   {result.statistics.get('do_not_delete', 0)}")
        
        if result.warnings:
            print(f"\n{Style.BRIGHT}{Fore.YELLOW}Warnings ({len(result.warnings)}):{Style.RESET_ALL}")
            # Show up to 5 warnings
            for w in result.warnings[:5]:
                print(f"  - [{w.severity}] {w.asset.relative_path}: {w.message}")
            if len(result.warnings) > 5:
                print(f"  ... and {len(result.warnings) - 5} more.")

class JsonReporter:
    def report(self, result: AnalysisResult):
        # We need a custom serializer for Path and Enums, but for now we just dump stats
        # A full serializer would walk through dataclass
        data = {
            "project": result.project.root_path.name,
            "confidence": result.project.confidence,
            "statistics": result.statistics,
            "warnings_count": len(result.warnings)
        }
        print(json.dumps(data, indent=2))
