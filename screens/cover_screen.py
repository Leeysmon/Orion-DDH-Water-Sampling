"""
Cover / Start Screen for Orion-DDH Water Sampling Field App
"""

import tkinter as tk
from PIL import Image, ImageTk, ImageDraw


def _build_overlay_image(bg_path, width, height):
    """Composite the background with a semi-transparent dark overlay using PIL."""
    bg = Image.open(bg_path).resize((width, height), Image.LANCZOS)
    overlay = Image.new("RGBA", (width, height), (26, 26, 38, 179))  # ~70 % opacity dark
    composite = Image.alpha_composite(bg.convert("RGBA"), overlay)
    return ImageTk.PhotoImage(composite.convert("RGB"))


class CoverScreen(tk.Frame):
    """Cover / start screen with the three main navigation buttons."""

    def __init__(self, parent, controller):
        super().__init__(parent, bg="#1a1a26")
        self.controller = controller
        self._build_ui()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self):
        w = self.controller.APP_WIDTH
        h = self.controller.APP_HEIGHT

        # ── Canvas fills the whole frame ──────────────────────────────
        self.canvas = tk.Canvas(self, width=w, height=h, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

        # ── Background + overlay composite ───────────────────────────
        try:
            self._bg_img = _build_overlay_image(
                self.controller.asset_path("Water Sampling_Field_Background.png"), w, h
            )
            self.canvas.create_image(0, 0, anchor="nw", image=self._bg_img)
        except Exception:
            self.canvas.configure(bg="#1a1a26")

        # ── Title ─────────────────────────────────────────────────────
        self.canvas.create_text(
            w // 2, int(h * 0.10),
            text="Orion  –  DDH",
            font=("Helvetica", 26, "bold"),
            fill="#e5e5f2",
            anchor="center",
        )

        # ── Subtitle ──────────────────────────────────────────────────
        self.canvas.create_text(
            w // 2, int(h * 0.17),
            text="Water Sampling Field App",
            font=("Helvetica", 14),
            fill="#b3b3bf",
            anchor="center",
        )

        # ── Buttons ───────────────────────────────────────────────────
        btn_width  = int(w * 0.72)
        btn_height = 52
        btn_x      = w // 2

        button_defs = [
            ("New Data",                 "#336699", "#2a5580", self._on_new_data),
            ("Water Sampling Program",   "#2e7d5e", "#256650", self._on_program),
            ("Input Data Fields",        "#4a3d8c", "#3a2e70", self._on_input_fields),
            ("Settings",                 "#555560", "#44444f", self._on_settings),
        ]

        # Spread the four buttons across the lower-middle of the screen
        btn_top = int(h * 0.44)
        spacing = int(h * 0.105)

        for i, (label, bg_col, active_col, cmd) in enumerate(button_defs):
            y_pos = btn_top + i * spacing
            btn = tk.Button(
                self,
                text=label,
                font=("Helvetica", 16, "bold"),
                fg="#ffffff",
                bg=bg_col,
                activebackground=active_col,
                activeforeground="#ffffff",
                relief="flat",
                cursor="hand2",
                bd=0,
                highlightthickness=0,
                width=0,           # managed by canvas window width
                command=cmd,
            )
            self.canvas.create_window(
                btn_x, y_pos,
                window=btn,
                width=btn_width,
                height=btn_height,
                anchor="center",
            )

        # ── Version label ─────────────────────────────────────────────
        self.canvas.create_text(
            w // 2, int(h * 0.96),
            text="Version 1.0",
            font=("Helvetica", 10),
            fill="#666677",
            anchor="center",
        )

    # ------------------------------------------------------------------
    # Button callbacks  (to be wired up to real screens in later prompts)
    # ------------------------------------------------------------------

    def _on_new_data(self):
        self.controller.show("new_data")

    def _on_program(self):
        print("Water Sampling Program pressed")   # placeholder

    def _on_input_fields(self):
        self.controller.show("input_fields")

    def _on_settings(self):
        print("Settings pressed")          # placeholder
