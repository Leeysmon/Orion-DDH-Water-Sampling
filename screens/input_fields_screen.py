"""
Input Data Fields Screen – Orion-DDH Water Sampling Field App

Manages the persistent dropdown values used throughout the app.
Users can add, edit, and delete entries in each category.
All changes are saved to data/field_data.json.
"""

import tkinter as tk
from tkinter import simpledialog, messagebox
import json
import os

# ── Default field values (first-run seed) ────────────────────────────────────

_DEFAULT_FIELDS: dict[str, list[str]] = {
    "Year": [
        "2025",
        "2026",
    ],
    "Month": [
        "January", "February", "March", "April",
        "May", "June", "July", "August",
        "September", "October", "November", "December",
    ],
    "Program": [
        "Shin-Yamagano",
        "Yamagano",
    ],
    "Sample ID": [
        "Shin-Yamagano 1",  "Shin-Yamagano 2",  "Shin-Yamagano 3",
        "Shin-Yamagano 4",  "Shin-Yamagano 5",  "Shin-Yamagano 6",
        "Shin-Yamagano 7",  "Shin-Yamagano 8",  "Shin-Yamagano 9",
        "Shin-Yamagano 10",
        "Yamagano 1",  "Yamagano 2",  "Yamagano 3",  "Yamagano 4",
        "Yamagano 5",  "Yamagano 6",  "Yamagano 7",  "Yamagano 8",
        "Yamagano 9",  "Yamagano 10",
    ],
    "Personnel": [
        "Thomas", "Okabe", "Daishin", "Shoko", "Sato",
        "Jose", "Leeysmon", "Miyatake", "Kyoko",
    ],
    "Weather": [
        "Clear",
        "Overcast",
        "Mild periodic rain",
        "Moderate rain",
        "Heavy rain significant surface run off",
        "Thunderstorm",
    ],
    "Odor character": [
        "Earthy, woody resin aroma",
        "Oily, gasoline-like",
        "Pungent, sulfur-like, rotten eggs",
        "Putrid, rotting organic matter",
        "Sewage, gray-water, etc",
        "Ferrous, rust-like",
        "Sweet, sugary",
        "Fruity, aromatic",
        "Toasted, nutty",
        "Bright, citrus scent",
    ],
    "Odor intensity": [
        "Odorless - no detectable smell",
        "Barely detectable - only noticeable when actively sniffing",
        "Faint - noticeable but not distracting",
        "Mild - clearly present, but tolerable",
        "Strong - difficult to ignore",
        "Intense - irritating, causes discomfort",
        "Extreme - unbearable, provokes nausea",
    ],
    "Surface Appearance": [
        "Calm, glassy",
        "Slight ripples",
        "Moderate ripples / waves",
        "Turbulent / rough",
        "Foamy / frothy",
        "Oily sheen visible",
        "Floating debris",
        "Algae or aquatic growth visible",
    ],
    "Water colour/Transparency": [
        "Clear - no visible colour",
        "Slightly coloured - faint tint",
        "Lightly coloured - noticeable colour",
        "Moderately coloured - distinct colour",
        "Heavily coloured - dark/strongly coloured",
    ],
}

# One accent colour per section (cycles if more sections are added)
_SECTION_COLORS = [
    "#7a6e20",  # Year                    – golden
    "#1a6e7a",  # Month                   – cyan
    "#336699",  # Program                 – blue
    "#2e7d5e",  # Sample ID               – green
    "#7c4d99",  # Personnel               – purple
    "#8c6620",  # Weather                 – amber
    "#8c3a1a",  # Odor character          – burnt orange
    "#2e5c7a",  # Odor intensity          – teal
    "#3a6e3a",  # Surface Appearance      – forest green
    "#5c2e7a",  # Water colour/Transp.    – deep purple
]


class InputFieldsScreen(tk.Frame):
    """Screen for managing persistent dropdown/menu values."""

    def __init__(self, parent, controller):
        super().__init__(parent, bg="#1a1a26")
        self.controller = controller
        self._data_path = controller.data_path("field_data.json")
        self.field_data: dict[str, list[str]] = self._load_data()
        self._canvas: tk.Canvas | None = None
        self._build_ui()

    # ── Persistence ───────────────────────────────────────────────────────────

    def _load_data(self) -> dict:
        """Load from JSON; merge any new default categories into saved data."""
        if os.path.exists(self._data_path):
            try:
                with open(self._data_path, "r", encoding="utf-8") as fh:
                    saved = json.load(fh)
                # Rebuild in default order, inserting new keys from defaults
                merged: dict[str, list[str]] = {}
                for key in _DEFAULT_FIELDS:
                    merged[key] = saved[key] if key in saved else list(_DEFAULT_FIELDS[key])
                # Preserve any user-created categories not in defaults
                for key, vals in saved.items():
                    if key not in merged:
                        merged[key] = vals
                return merged
            except (json.JSONDecodeError, OSError):
                pass
        return {k: list(v) for k, v in _DEFAULT_FIELDS.items()}

    def save_data(self):
        """Write current field_data to JSON permanently."""
        os.makedirs(os.path.dirname(self._data_path), exist_ok=True)
        try:
            with open(self._data_path, "w", encoding="utf-8") as fh:
                json.dump(self.field_data, fh, indent=2, ensure_ascii=False)
            messagebox.showinfo(
                "Saved", "Input field data saved successfully.", parent=self
            )
        except OSError as exc:
            messagebox.showerror(
                "Save Error", f"Could not save:\n{exc}", parent=self
            )

    # ── Static chrome (header + save bar) ────────────────────────────────────

    def _build_ui(self):
        # Header bar
        header = tk.Frame(self, bg="#0d0d1a", height=55)
        header.pack(fill="x", side="top")
        header.pack_propagate(False)

        tk.Button(
            header, text="← Back",
            font=("Helvetica", 12),
            bg="#333344", fg="#ffffff",
            activebackground="#444455", activeforeground="#ffffff",
            relief="flat", bd=0, cursor="hand2",
            command=lambda: self.controller.show("cover"),
        ).place(x=8, rely=0.5, anchor="w", width=80, height=36)

        tk.Label(
            header, text="Input Data Fields",
            font=("Helvetica", 16, "bold"),
            fg="#e5e5f2", bg="#0d0d1a",
        ).place(relx=0.5, rely=0.5, anchor="center")

        # Save bar — packed BEFORE scroll area so it stays anchored to bottom
        save_bar = tk.Frame(self, bg="#0d0d1a", height=55)
        save_bar.pack(fill="x", side="bottom")
        save_bar.pack_propagate(False)

        tk.Button(
            save_bar, text="  💾  Save Changes",
            font=("Helvetica", 13, "bold"),
            bg="#336699", fg="#ffffff",
            activebackground="#2a5580", activeforeground="#ffffff",
            relief="flat", bd=0, cursor="hand2",
            command=self.save_data,
        ).place(relx=0.5, rely=0.5, anchor="center", width=240, height=40)

        # Scrollable middle
        self._scroll_outer = tk.Frame(self, bg="#1a1a26")
        self._scroll_outer.pack(fill="both", expand=True)
        self._rebuild_scroll()

    # ── Scrollable content ────────────────────────────────────────────────────

    def _rebuild_scroll(self):
        """Destroy and recreate the entire scrollable section list."""
        # Unbind mousewheel before destroying old canvas
        if self._canvas is not None:
            try:
                self._canvas.unbind_all("<MouseWheel>")
            except Exception:
                pass

        for w in self._scroll_outer.winfo_children():
            w.destroy()

        self._canvas = tk.Canvas(
            self._scroll_outer, bg="#1a1a26", highlightthickness=0
        )
        vsb = tk.Scrollbar(
            self._scroll_outer, orient="vertical", command=self._canvas.yview
        )
        content = tk.Frame(self._canvas, bg="#1a1a26")

        content.bind(
            "<Configure>",
            lambda e: self._canvas.configure(
                scrollregion=self._canvas.bbox("all")
            ),
        )
        win_id = self._canvas.create_window((0, 0), window=content, anchor="nw")
        self._canvas.bind(
            "<Configure>",
            lambda e: self._canvas.itemconfig(win_id, width=e.width),
        )
        self._canvas.configure(yscrollcommand=vsb.set)
        self._canvas.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        # Mousewheel only active while cursor is over the canvas
        self._canvas.bind("<Enter>", self._mw_on)
        self._canvas.bind("<Leave>", self._mw_off)

        # Top padding
        tk.Frame(content, bg="#1a1a26", height=6).pack(fill="x")

        for idx, (category, values) in enumerate(self.field_data.items()):
            color = _SECTION_COLORS[idx % len(_SECTION_COLORS)]
            self._build_section(content, idx + 1, category, values, color)

        tk.Frame(content, bg="#1a1a26", height=24).pack(fill="x")

    def _mw_on(self, _e):
        self._canvas.bind_all(
            "<MouseWheel>",
            lambda e: self._canvas.yview_scroll(-1 * (e.delta // 120), "units"),
        )

    def _mw_off(self, _e):
        self._canvas.unbind_all("<MouseWheel>")

    # ── Section ───────────────────────────────────────────────────────────────

    def _build_section(
        self,
        parent: tk.Frame,
        number: int,
        category: str,
        values: list[str],
        color: str,
    ):
        # Coloured section header
        hdr = tk.Frame(parent, bg=color)
        hdr.pack(fill="x", padx=8, pady=(10, 0))
        tk.Label(
            hdr,
            text=f"  {number}.  {category}",
            font=("Helvetica", 13, "bold"),
            fg="#ffffff", bg=color, anchor="w",
        ).pack(fill="x", ipady=7)

        # Value rows (alternating row shading)
        rows_frame = tk.Frame(parent, bg="#1e1e30")
        rows_frame.pack(fill="x", padx=8)

        for j, val in enumerate(values):
            row_bg = "#242436" if j % 2 == 0 else "#1e1e30"
            self._build_value_row(rows_frame, category, j, val, row_bg)

        # Blank add-entry row at the bottom of every table
        self._build_add_row(parent, category, color)

    def _build_value_row(
        self,
        parent: tk.Frame,
        category: str,
        index: int,
        value: str,
        bg: str,
    ):
        row = tk.Frame(parent, bg=bg)
        row.pack(fill="x")

        # Right-side action buttons first (so label gets leftover width)
        tk.Button(
            row, text="Del",
            font=("Helvetica", 9, "bold"),
            fg="#ffffff", bg="#8c2020",
            activebackground="#6e1818", activeforeground="#ffffff",
            relief="flat", bd=0, cursor="hand2", width=4,
            command=lambda c=category, i=index: self._delete_value(c, i),
        ).pack(side="right", padx=(2, 8), pady=4)

        tk.Button(
            row, text="Edit",
            font=("Helvetica", 9, "bold"),
            fg="#ffffff", bg="#336699",
            activebackground="#2a5580", activeforeground="#ffffff",
            relief="flat", bd=0, cursor="hand2", width=4,
            command=lambda c=category, i=index: self._edit_value(c, i),
        ).pack(side="right", padx=2, pady=4)

        # Value label (wraps for long strings)
        wrap = max(160, self.controller.APP_WIDTH - 150)
        tk.Label(
            row, text=value,
            font=("Helvetica", 11),
            fg="#ccccdd", bg=bg,
            anchor="w", justify="left",
            wraplength=wrap,
        ).pack(side="left", fill="x", expand=True, padx=(12, 4), pady=5)

    def _build_add_row(self, parent: tk.Frame, category: str, color: str):
        """Blank entry + Add button below each table."""
        add_row = tk.Frame(parent, bg="#131320")
        add_row.pack(fill="x", padx=8, pady=(0, 2))

        entry_var = tk.StringVar()
        tk.Entry(
            add_row, textvariable=entry_var,
            font=("Helvetica", 11),
            bg="#2a2a3e", fg="#e0e0ee",
            insertbackground="#ffffff",
            relief="flat", bd=0,
            highlightthickness=1,
            highlightcolor=color,
            highlightbackground="#3a3a4e",
        ).pack(side="left", fill="x", expand=True, ipady=7, padx=(0, 4))

        tk.Button(
            add_row, text="+ Add",
            font=("Helvetica", 10, "bold"),
            fg="#ffffff", bg=color,
            activebackground="#1a402c",
            activeforeground="#ffffff",
            relief="flat", bd=0, cursor="hand2",
            command=lambda c=category, ev=entry_var: self._add_value(c, ev),
        ).pack(side="right", ipadx=6, ipady=7)

    # ── Data mutation ─────────────────────────────────────────────────────────

    def _edit_value(self, category: str, index: int):
        current = self.field_data[category][index]
        new_val = simpledialog.askstring(
            "Edit Value",
            f'Edit entry in  [{category}]:',
            initialvalue=current,
            parent=self,
        )
        if new_val is not None and new_val.strip():
            self.field_data[category][index] = new_val.strip()
            self._rebuild_scroll()

    def _delete_value(self, category: str, index: int):
        value = self.field_data[category][index]
        if messagebox.askyesno(
            "Confirm Delete",
            f'Delete  "{value}"  from  [{category}]?',
            parent=self,
        ):
            del self.field_data[category][index]
            self._rebuild_scroll()

    def _add_value(self, category: str, entry_var: tk.StringVar):
        new_val = entry_var.get().strip()
        if new_val:
            self.field_data[category].append(new_val)
            entry_var.set("")
            self._rebuild_scroll()
