import customtkinter as ctk
from renpyforge.models.analysis import AnalysisResult
from renpyforge.models.asset import AssetCategory

class GuiReporter:
    def report(self, result: AnalysisResult):
        app = RenPyForgeApp(result)
        app.mainloop()

class RenPyForgeApp(ctk.CTk):
    def __init__(self, analysis: AnalysisResult):
        super().__init__()
        
        self.analysis = analysis
        
        # Configure window
        self.title("RenPyForge")
        self.geometry("800x550")
        
        # Set theme
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        
        self._build_ui()
        
    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=0)
        self.grid_rowconfigure(1, weight=1)
        self.grid_rowconfigure(2, weight=0)
        
        # Header
        header_frame = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        header_frame.grid(row=0, column=0, columnspan=2, sticky="ew", padx=30, pady=(30, 20))
        
        title_label = ctk.CTkLabel(header_frame, text=self.analysis.project.root_path.name, font=ctk.CTkFont(size=28, weight="bold"))
        title_label.pack(side="left")
        
        confidence_text = f"Ren'Py Project ({self.analysis.project.confidence}% confidence)"
        conf_label = ctk.CTkLabel(header_frame, text=confidence_text, text_color="gray", font=ctk.CTkFont(size=14))
        conf_label.pack(side="left", padx=15, pady=(10,0))
        
        # Content - Left Panel (Assets)
        left_frame = ctk.CTkFrame(self, corner_radius=10)
        left_frame.grid(row=1, column=0, sticky="nsew", padx=(30, 15), pady=(0, 30))
        
        ctk.CTkLabel(left_frame, text="Assets", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=(20, 15), padx=25, anchor="w")
        
        total_size = sum(a.size_bytes for a in self.analysis.assets) / (1024**3)
        images = sum(1 for a in self.analysis.assets if a.category == AssetCategory.IMAGE)
        audio = sum(1 for a in self.analysis.assets if a.category == AssetCategory.AUDIO)
        video = sum(1 for a in self.analysis.assets if a.category == AssetCategory.VIDEO)
        other = len(self.analysis.assets) - (images + audio + video)
        
        self._add_stat_row(left_frame, "🖼  Images", f"{images}")
        self._add_stat_row(left_frame, "🎵  Audio", f"{audio}")
        self._add_stat_row(left_frame, "🎬  Video", f"{video}")
        self._add_stat_row(left_frame, "📄  Other", f"{other}")
        
        ctk.CTkLabel(left_frame, text="─" * 35, text_color="gray").pack(pady=15)
        self._add_stat_row(left_frame, "Total Size", f"{total_size:.2f} GB", bold=True)
        self._add_stat_row(left_frame, "Total Files", f"{len(self.analysis.assets)}", bold=True)
        
        # Content - Right Panel (Safety)
        right_frame = ctk.CTkFrame(self, corner_radius=10)
        right_frame.grid(row=1, column=1, sticky="nsew", padx=(15, 30), pady=(0, 30))
        
        ctk.CTkLabel(right_frame, text="Optimization Safety", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=(20, 15), padx=25, anchor="w")
        
        safe = self.analysis.statistics.get('safe_to_optimize', 0)
        review = self.analysis.statistics.get('requires_review', 0)
        unsafe = self.analysis.statistics.get('unsafe_to_modify', 0)
        do_not_delete = self.analysis.statistics.get('do_not_delete', 0)
        
        self._add_stat_row(right_frame, "🟢  Safe to optimize", f"{safe}", text_color="#2ecc71")
        self._add_stat_row(right_frame, "🟡  Requires review", f"{review}", text_color="#f1c40f")
        self._add_stat_row(right_frame, "🔴  Unsafe to modify", f"{unsafe}", text_color="#e74c3c")
        self._add_stat_row(right_frame, "⚪  Do not delete", f"{do_not_delete}", text_color="#95a5a6")
        
        if self.analysis.warnings:
            ctk.CTkLabel(right_frame, text="─" * 35, text_color="gray").pack(pady=15)
            warning_label = ctk.CTkLabel(right_frame, text=f"⚠️ {len(self.analysis.warnings)} Warnings Found", text_color="#f39c12", font=ctk.CTkFont(weight="bold"))
            warning_label.pack(anchor="w", padx=25)
            
        # Footer Action Bar
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.grid(row=2, column=0, columnspan=2, sticky="ew", padx=30, pady=(0, 30))
        
        details_btn = ctk.CTkButton(footer, text="Ver Detalles", width=120, height=36, fg_color="transparent", border_width=1, text_color=("gray10", "#DCE4EE"), hover_color=("gray70", "gray30"))
        details_btn.pack(side="left")
        
        continue_btn = ctk.CTkButton(footer, text="Continuar →", width=120, height=36, font=ctk.CTkFont(weight="bold"), command=self._on_continue)
        continue_btn.pack(side="right")
        
    def _add_stat_row(self, parent, label, value, bold=False, text_color=None):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.pack(fill="x", padx=25, pady=6)
        
        font = ctk.CTkFont(size=14, weight="bold") if bold else ctk.CTkFont(size=14)
        
        lbl = ctk.CTkLabel(frame, text=label, font=font, text_color=text_color)
        lbl.pack(side="left")
        
        val = ctk.CTkLabel(frame, text=value, font=font, text_color=text_color)
        val.pack(side="right")
        
    def _on_continue(self):
        dialog = ctk.CTkToplevel(self)
        dialog.title("Staging")
        dialog.geometry("400x200")
        dialog.transient(self)
        dialog.grab_set()
        
        lbl = ctk.CTkLabel(dialog, text="Safe Staging (v0.3)\n¡Próximamente!", font=ctk.CTkFont(size=20, weight="bold"))
        lbl.pack(expand=True)
        
        btn = ctk.CTkButton(dialog, text="Cerrar", command=dialog.destroy)
        btn.pack(pady=20)
