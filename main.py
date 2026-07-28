"""
Orion-DDH  –  Water Sampling Field App
Main entry point (tkinter)
"""

import os
import tkinter as tk

# ── Window dimensions (portrait – mirrors Android target) ─────────────────────
APP_WIDTH  = 400
APP_HEIGHT = 700


def _asset(filename: str) -> str:
    """Return the absolute path to a file in the assets/ folder."""
    base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, "assets", filename)


class OrionWaterSamplingApp(tk.Tk):
    """Root application window."""

    # Expose constants so screens can read them
    APP_WIDTH  = APP_WIDTH
    APP_HEIGHT = APP_HEIGHT

    def asset_path(self, filename: str) -> str:
        return _asset(filename)

    def data_path(self, filename: str) -> str:
        """Return absolute path to a file in data/, creating the dir if needed."""
        base = os.path.dirname(os.path.abspath(__file__))
        path = os.path.join(base, "data", filename)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        return path

    def __init__(self):
        super().__init__()

        self.title("Orion - DDH  Water Sampling Field App")
        self.geometry(f"{APP_WIDTH}x{APP_HEIGHT}")
        self.resizable(False, False)
        self.configure(bg="#1a1a26")

        # App icon
        try:
            icon_img = tk.PhotoImage(file=_asset("Water Sampling_Field_Icon.png"))
            self.iconphoto(True, icon_img)
            self._icon_img = icon_img   # keep reference
        except Exception:
            pass

        # ── Screen container (stacked frames) ─────────────────────────
        container = tk.Frame(self, bg="#1a1a26")
        container.pack(fill="both", expand=True)
        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)

        self._frames: dict[str, tk.Frame] = {}

        # Import screens here to avoid circular imports
        from screens.cover_screen import CoverScreen
        from screens.input_fields_screen import InputFieldsScreen
        from screens.new_data_screen import NewDataScreen

        self._add_screen(container, "cover", CoverScreen)
        self._add_screen(container, "input_fields", InputFieldsScreen)
        self._add_screen(container, "new_data", NewDataScreen)

        self.show("cover")

    # ------------------------------------------------------------------
    # Navigation helpers
    # ------------------------------------------------------------------

    def _add_screen(self, container, name: str, FrameClass):
        frame = FrameClass(parent=container, controller=self)
        self._frames[name] = frame
        frame.grid(row=0, column=0, sticky="nsew")

    def show(self, name: str):
        """Bring a named screen to the front, calling on_show() if defined."""
        frame = self._frames[name]
        frame.tkraise()
        if hasattr(frame, 'on_show'):
            frame.on_show()


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = OrionWaterSamplingApp()
    app.mainloop()
