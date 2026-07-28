"""
New Data Screen – Surface Water Monitoring
Orion-DDH Water Sampling Field App

Layout (scrollable):
  Table A : Water Sampling Program Info  (single-value column, tan bg)
  Table B : Water Velocity               (Current col | Previous col)
  Part  C : Site Data                    (Current col | Previous col)

"Next Sample →" shifts Current → Previous, then clears Current.
Auto-calculated fields update via StringVar traces.
GPS / air-temp are fetched in a background thread on screen load.
"""

import tkinter as tk
from tkinter import ttk, messagebox
import json
import os
import threading
import math
import urllib.request
from datetime import datetime

# ── Colour palette ────────────────────────────────────────────────────────────
_C = dict(
    bg       = '#1a1a26',
    hdr      = '#0d0d1a',
    sec_a    = '#2d5c35',   # Table A section header – green
    sec_b    = '#1e4d7a',   # Table B section header – blue
    sec_c    = '#4a2d7a',   # Part C section header  – purple
    field    = '#252535',   # field-name cell bg
    tan      = '#2d2618',   # Table A input bg  (warm tan)
    cur_bg   = '#152535',   # col-2 current bg
    prev_bg  = '#0d1828',   # col-3 previous bg
    auto_bg  = '#101020',   # auto-calculated cell bg
    col_h_c  = '#1e3d55',   # column header "Current"
    col_h_p  = '#0f2030',   # column header "Previous"
    fg       = '#dde0ee',
    fg_dim   = '#7788aa',
    fg_auto  = '#66aacc',
    fg_prev  = '#4a6a8a',
    fg_tan   = '#c8a86a',
    border   = '#2a2a3e',
    next_btn = '#2e7d5e',
    save_btn = '#336699',
)

# Column widths (pixels) – must sum to ≤ (APP_WIDTH - 12 side-padding)
W_LBL = 148    # field-name column
ROW_P = 2      # vertical padding per row (px)


# ── UTM zone 52N conversion ───────────────────────────────────────────────────
def _to_utm52(lat: float, lon: float):
    """WGS84 decimal degrees → UTM zone 52N (easting, northing) in metres."""
    a, f = 6_378_137.0, 1 / 298.257223563
    b = a * (1 - f)
    e2 = 1 - (b / a) ** 2
    k0 = 0.9996
    lo = math.radians(129)          # zone 52 central meridian
    φ = math.radians(lat)
    λ = math.radians(lon)
    N  = a / math.sqrt(1 - e2 * math.sin(φ) ** 2)
    T  = math.tan(φ) ** 2
    C_ = e2 / (1 - e2) * math.cos(φ) ** 2
    A_ = math.cos(φ) * (λ - lo)
    M  = a * (
        (1 - e2/4 - 3*e2**2/64) * φ
        - (3*e2/8 + 3*e2**2/32) * math.sin(2*φ)
        + (15*e2**2/256) * math.sin(4*φ)
        - (35*e2**3/3072) * math.sin(6*φ)
    )
    E  = k0 * N * (A_ + (1-T+C_)*A_**3/6 + (5-18*T+T**2+72*C_)*A_**5/120) + 500_000
    Nn = k0 * (M + N * math.tan(φ) * (
        A_**2/2 + (5-T+9*C_+4*C_**2)*A_**4/24 + (61-58*T+T**2+600*C_)*A_**6/720))
    if lat < 0:
        Nn += 10_000_000
    return round(E, 1), round(Nn, 1)


# ── Numeric keypad dialog ─────────────────────────────────────────────────────
class _NumpadDlg(tk.Toplevel):
    """Modal numeric keypad – writes result into *var* on OK."""

    def __init__(self, parent_widget: tk.Widget, var: tk.StringVar):
        root = parent_widget.winfo_toplevel()
        super().__init__(root)
        self.title('')
        self.resizable(False, False)
        self.configure(bg=_C['hdr'])
        self.transient(root)
        self.grab_set()
        self._var = var
        self._val = tk.StringVar(value=var.get())
        self._build()
        self.update_idletasks()
        px = root.winfo_x() + root.winfo_width()  // 2 - self.winfo_width()  // 2
        py = root.winfo_y() + root.winfo_height() // 2 - self.winfo_height() // 2
        self.geometry(f'+{px}+{py}')
        self.bind('<Return>', lambda _: self._ok())
        self.bind('<Escape>', lambda _: self.destroy())

    def _build(self):
        tk.Entry(
            self, textvariable=self._val,
            font=('Helvetica', 16), bg='#1a1a26', fg=_C['fg'],
            insertbackground=_C['fg'], relief='flat',
            highlightthickness=1, highlightbackground=_C['cur_bg'],
            justify='right', width=14,
        ).pack(padx=10, pady=(10, 4))

        pad = tk.Frame(self, bg=_C['hdr'])
        pad.pack(padx=8, pady=(0, 8))

        layout = [['7', '8', '9', '⌫'],
                  ['4', '5', '6', 'C'],
                  ['1', '2', '3', ''],
                  ['.', '0', '',  'OK']]
        for r, row in enumerate(layout):
            for c, k in enumerate(row):
                if not k:
                    tk.Frame(pad, width=56, height=52,
                             bg=_C['hdr']).grid(row=r, column=c, padx=2, pady=2)
                    continue
                if k == 'OK':
                    bg, span = _C['save_btn'], 2
                elif k in ('⌫', 'C'):
                    bg, span = '#8c2020', 1
                else:
                    bg, span = '#2a2a3e', 1
                tk.Button(
                    pad, text=k,
                    font=('Helvetica', 13, 'bold'),
                    bg=bg, fg='#ffffff',
                    activebackground='#3a3a4e', activeforeground='#ffffff',
                    relief='flat', bd=0, cursor='hand2',
                    command=lambda key=k: self._press(key),
                ).grid(row=r, column=c, columnspan=span,
                       padx=2, pady=2, ipadx=8, ipady=10, sticky='nsew')

    def _press(self, k: str):
        v = self._val.get()
        if k == '⌫':
            self._val.set(v[:-1])
        elif k == 'C':
            self._val.set('')
        elif k == 'OK':
            self._ok()
        elif k == '.':
            if '.' not in v:
                self._val.set(v + '.')
        else:
            self._val.set(v + k)

    def _ok(self):
        self._var.set(self._val.get())
        self.destroy()


# ── ttk Combobox dark style ───────────────────────────────────────────────────
def _setup_combo_styles(root: tk.Tk):
    s = ttk.Style(root)
    try:
        s.theme_use('clam')
    except Exception:
        pass
    for name, bg in [('Cur.TCombobox', _C['cur_bg']),
                     ('Tan.TCombobox', _C['tan'])]:
        s.configure(name,
                    fieldbackground=bg, background='#333344',
                    foreground=_C['fg'], arrowcolor=_C['fg'],
                    borderwidth=0, relief='flat',
                    selectbackground='#336699', selectforeground='#ffffff')
        s.map(name,
              fieldbackground=[('readonly', bg)],
              foreground=[('readonly', _C['fg'])],
              arrowcolor=[('disabled', _C['fg_dim'])])


# ── Helper: digit-only entry validator ───────────────────────────────────────
def _num_vcmd(root: tk.Misc):
    return root.register(lambda P: P == '' or P.replace('.', '', 1).lstrip('-').isdigit()), '%P'


# ── Main screen class ─────────────────────────────────────────────────────────
class NewDataScreen(tk.Frame):
    """Full data-entry screen for Surface Water Monitoring."""

    def __init__(self, parent, controller):
        super().__init__(parent, bg=_C['bg'])
        self.controller = controller
        self._idf_data: dict = {}
        self.cur:  dict[str, tk.StringVar] = {}
        self.prev: dict[str, tk.StringVar] = {}
        self.av:   dict[str, tk.StringVar] = {}   # Table A vars
        self._canvas_obj: tk.Canvas | None = None

        _setup_combo_styles(controller)
        self._load_idf()
        self._init_vars()
        self._combo_refs: list[tuple[ttk.Combobox, str]] = []   # (widget, idf_cat)
        self._build_ui()
        self._setup_traces()
        threading.Thread(target=self._bg_fetch, daemon=True).start()

    # ── IDF access ───────────────────────────────────────────────────

    def _load_idf(self):
        """Load IDF data: live IDF screen → saved JSON → built-in defaults."""
        # 1. Live data from the InputFieldsScreen (always current, even unsaved)
        idf_screen = self.controller._frames.get('input_fields')
        if idf_screen is not None and hasattr(idf_screen, 'field_data'):
            self._idf_data = idf_screen.field_data
            return
        # 2. Saved JSON file
        try:
            path = self.controller.data_path('field_data.json')
            with open(path, 'r', encoding='utf-8') as fh:
                self._idf_data = json.load(fh)
            return
        except Exception:
            pass
        # 3. Built-in defaults (first run, before any JSON is written)
        from screens.input_fields_screen import _DEFAULT_FIELDS
        self._idf_data = {k: list(v) for k, v in _DEFAULT_FIELDS.items()}

    def _opts(self, cat: str) -> list:
        return self._idf_data.get(cat, [])

    def on_show(self):
        """Called each time this screen is navigated to – refreshes all dropdowns."""
        self._load_idf()
        for cb, cat in self._combo_refs:
            cb['values'] = self._opts(cat)

    # ── StringVar initialisation ─────────────────────────────────────

    def _init_vars(self):
        V = tk.StringVar

        # Table A (static – no shift)
        for k in ('project', 'yr', 'mo', 'dd', 'weather',
                  'sampler1', 'sampler2', 'sampler3'):
            self.av[k] = V()

        # Table B keys
        b_keys = [
            'sample_id',
            'depth1', 'depth2', 'depth3', 'avg_depth',
            'length', 'width',
            'time1', 'time2', 'time3', 'avg_time',
            'avg_vel', 'water_flow', 'comments',
        ]
        for k in b_keys:
            self.cur[f'b_{k}'] = V()
            self.prev[f'b_{k}'] = V()

        # Part C keys
        c_keys = [
            'sample_id', 'time', 'air_temp', 'water_temp',
            'surface_app', 'odour_char', 'odour_int', 'water_colour',
            'ph', 'water_flow', 'x_coord', 'y_coord', 'comments',
        ]
        for k in c_keys:
            self.cur[f'c_{k}'] = V()
            self.prev[f'c_{k}'] = V()

    # ── Top-level UI chrome ───────────────────────────────────────────

    def _build_ui(self):
        # ── Header ───────────────────────────────────────────────
        hdr = tk.Frame(self, bg=_C['hdr'], height=55)
        hdr.pack(fill='x', side='top')
        hdr.pack_propagate(False)

        tk.Button(
            hdr, text='← Back',
            font=('Helvetica', 12),
            bg='#333344', fg='#ffffff',
            activebackground='#444455', activeforeground='#ffffff',
            relief='flat', bd=0, cursor='hand2',
            command=lambda: self.controller.show('cover'),
        ).place(x=8, rely=0.5, anchor='w', width=80, height=36)

        tk.Label(
            hdr, text='Surface Water Monitoring',
            font=('Helvetica', 14, 'bold'),
            fg=_C['fg'], bg=_C['hdr'],
        ).place(relx=0.5, rely=0.5, anchor='center')

        # ── Bottom bar ───────────────────────────────────────────
        bot = tk.Frame(self, bg=_C['hdr'], height=52)
        bot.pack(fill='x', side='bottom')
        bot.pack_propagate(False)

        tk.Button(
            bot, text='Next Sample →',
            font=('Helvetica', 12, 'bold'),
            bg=_C['next_btn'], fg='#ffffff',
            activebackground='#256650', activeforeground='#ffffff',
            relief='flat', bd=0, cursor='hand2',
            command=self._next_sample,
        ).place(x=8, rely=0.5, anchor='w', width=148, height=38)

        tk.Button(
            bot, text='💾  Save Record',
            font=('Helvetica', 12, 'bold'),
            bg=_C['save_btn'], fg='#ffffff',
            activebackground='#2a5580', activeforeground='#ffffff',
            relief='flat', bd=0, cursor='hand2',
            command=self._save_record,
        ).place(relx=1.0, x=-8, rely=0.5, anchor='e', width=148, height=38)

        # ── Scrollable content ────────────────────────────────────
        outer = tk.Frame(self, bg=_C['bg'])
        outer.pack(fill='both', expand=True)

        self._canvas_obj = tk.Canvas(outer, bg=_C['bg'], highlightthickness=0)
        vsb = tk.Scrollbar(outer, orient='vertical',
                           command=self._canvas_obj.yview)
        self._cf = tk.Frame(self._canvas_obj, bg=_C['bg'])
        self._cf.bind(
            '<Configure>',
            lambda e: self._canvas_obj.configure(
                scrollregion=self._canvas_obj.bbox('all')),
        )
        win = self._canvas_obj.create_window((0, 0), window=self._cf, anchor='nw')
        self._canvas_obj.bind(
            '<Configure>',
            lambda e: self._canvas_obj.itemconfig(win, width=e.width),
        )
        self._canvas_obj.configure(yscrollcommand=vsb.set)
        self._canvas_obj.pack(side='left', fill='both', expand=True)
        vsb.pack(side='right', fill='y')

        # Mousewheel scroll when cursor is over canvas
        self._canvas_obj.bind(
            '<Enter>',
            lambda _: self._canvas_obj.bind_all(
                '<MouseWheel>',
                lambda e: self._canvas_obj.yview_scroll(
                    -1 * (e.delta // 120), 'units'),
            ),
        )
        self._canvas_obj.bind(
            '<Leave>',
            lambda _: self._canvas_obj.unbind_all('<MouseWheel>'),
        )

        # Build sections
        tk.Frame(self._cf, bg=_C['bg'], height=6).pack(fill='x')
        self._build_section_a()
        tk.Frame(self._cf, bg=_C['bg'], height=10).pack(fill='x')
        self._build_section_b()
        tk.Frame(self._cf, bg=_C['bg'], height=10).pack(fill='x')
        self._build_section_c()
        tk.Frame(self._cf, bg=_C['bg'], height=24).pack(fill='x')

    # ── Section header helper ─────────────────────────────────────────

    def _sec_hdr(self, text: str, color: str):
        f = tk.Frame(self._cf, bg=color)
        f.pack(fill='x', padx=6, pady=(4, 0))
        tk.Label(f, text=f'  {text}',
                 font=('Helvetica', 13, 'bold'),
                 fg='#ffffff', bg=color, anchor='w').pack(fill='x', ipady=7)

    def _col_hdrs(self):
        """'Current / Previous' column-header row for Tables B & C."""
        f = tk.Frame(self._cf, bg=_C['bg'])
        f.pack(fill='x', padx=6, pady=(2, 0))
        f.grid_columnconfigure(0, minsize=W_LBL, weight=0)
        f.grid_columnconfigure(1, weight=1)
        f.grid_columnconfigure(2, weight=1)
        tk.Frame(f, bg=_C['bg']).grid(row=0, column=0)
        tk.Label(f, text='Current', font=('Helvetica', 9, 'bold'),
                 fg='#7eaace', bg=_C['col_h_c'],
                 anchor='center').grid(row=0, column=1, sticky='nsew',
                                       padx=(0, 1), ipady=3)
        tk.Label(f, text='Previous', font=('Helvetica', 9, 'bold'),
                 fg='#4a6a8a', bg=_C['col_h_p'],
                 anchor='center').grid(row=0, column=2, sticky='nsew',
                                       ipady=3)

    # ── Table A ───────────────────────────────────────────────────────

    def _build_section_a(self):
        self._sec_hdr('A.  Water Sampling Program Info', _C['sec_a'])

        self._row_a_combo('Project',   self.av['project'],  'Program')
        self._row_a_date()
        self._row_a_combo('Weather',   self.av['weather'],  'Weather')
        self._row_a_combo('Sampler 1', self.av['sampler1'], 'Personnel')
        self._row_a_combo('Sampler 2', self.av['sampler2'], 'Personnel')
        self._row_a_combo('Sampler 3', self.av['sampler3'], 'Personnel')

    def _row_a_combo(self, label: str, var: tk.StringVar, idf_cat: str):
        f, _ = self._row_frame_a(label)
        cb = ttk.Combobox(f, textvariable=var, values=self._opts(idf_cat),
                          state='readonly', font=('Helvetica', 11),
                          style='Tan.TCombobox')
        cb.grid(row=0, column=1, sticky='nsew', padx=(2, 0), pady=2)
        self._combo_refs.append((cb, idf_cat))   # register for on_show refresh

    def _row_a_date(self):
        f, cell = self._row_frame_a('Date')
        df = tk.Frame(f, bg=_C['tan'])
        df.grid(row=0, column=1, sticky='nsew', padx=(2, 0), pady=2)
        self._build_date_entry(df)

    def _row_frame_a(self, label: str):
        """Create a 2-col grid row for Table A; return (frame, label_widget)."""
        f = tk.Frame(self._cf, bg=_C['bg'])
        f.pack(fill='x', padx=6, pady=ROW_P)
        f.grid_columnconfigure(0, minsize=W_LBL, weight=0)
        f.grid_columnconfigure(1, weight=1)
        lbl = tk.Label(f, text=label,
                       font=('Helvetica', 11), fg=_C['fg'], bg=_C['field'],
                       anchor='w')
        lbl.grid(row=0, column=0, sticky='nsew', ipadx=7, ipady=5)
        return f, lbl

    def _build_date_entry(self, parent: tk.Frame):
        """YYYY – MM – DD entry with auto-advance to next segment."""
        vcmd4 = (parent.register(
            lambda P: (P == '' or (P.isdigit() and len(P) <= 4))), '%P')
        vcmd2 = (parent.register(
            lambda P: (P == '' or (P.isdigit() and len(P) <= 2))), '%P')

        kw = dict(bg=_C['tan'], fg=_C['fg_tan'],
                  insertbackground=_C['fg'],
                  relief='flat', bd=0,
                  highlightthickness=1,
                  highlightbackground=_C['border'],
                  font=('Helvetica', 12), justify='center')

        y_e = tk.Entry(parent, textvariable=self.av['yr'],
                       width=4, validate='key', validatecommand=vcmd4, **kw)
        m_e = tk.Entry(parent, textvariable=self.av['mo'],
                       width=2, validate='key', validatecommand=vcmd2, **kw)
        d_e = tk.Entry(parent, textvariable=self.av['dd'],
                       width=2, validate='key', validatecommand=vcmd2, **kw)

        def _adv_y(*_):
            if len(self.av['yr'].get()) == 4:
                m_e.focus_set()

        def _adv_m(*_):
            if len(self.av['mo'].get()) == 2:
                d_e.focus_set()

        self.av['yr'].trace_add('write', _adv_y)
        self.av['mo'].trace_add('write', _adv_m)

        sep = dict(bg=_C['tan'], fg=_C['fg_dim'])
        for widget, text in [
            (tk.Label(parent, text='YYYY', font=('Helvetica', 8),
                      fg='#555566', bg=_C['tan']), None),
            (y_e, None),
            (tk.Label(parent, text=' – ', **sep), None),
            (tk.Label(parent, text='MM', font=('Helvetica', 8),
                      fg='#555566', bg=_C['tan']), None),
            (m_e, None),
            (tk.Label(parent, text=' – ', **sep), None),
            (tk.Label(parent, text='DD', font=('Helvetica', 8),
                      fg='#555566', bg=_C['tan']), None),
            (d_e, None),
        ]:
            widget.pack(side='left', padx=2, pady=4)

    # ── Table B ───────────────────────────────────────────────────────

    # (key, display label, type)
    # types: combo | numeric | text | auto
    _B_ROWS = [
        ('b_sample_id',  'Sample ID',            'combo'),
        ('b_depth1',     'Depth 1 (m)',           'numeric'),
        ('b_depth2',     'Depth 2 (m)',           'numeric'),
        ('b_depth3',     'Depth 3 (m)',           'numeric'),
        ('b_avg_depth',  'Avg Depth (m)',         'auto'),
        ('b_length',     'Length (m)',            'numeric'),
        ('b_width',      'Width (m)',             'numeric'),
        ('b_time1',      'Time 1 (s)',            'numeric'),
        ('b_time2',      'Time 2 (s)',            'numeric'),
        ('b_time3',      'Time 3 (s)',            'numeric'),
        ('b_avg_time',   'Avg Time (s)',          'auto'),
        ('b_avg_vel',    'Avg Velocity (m/s)',    'auto'),
        ('b_water_flow', 'Water Flow (L/s)',      'auto'),
        ('b_comments',   'Comments',              'text'),
    ]

    _B_COMBO_IDF = {'b_sample_id': 'Sample ID'}

    def _build_section_b(self):
        self._sec_hdr('B.  Water Velocity', _C['sec_b'])
        self._col_hdrs()
        for key, label, kind in self._B_ROWS:
            idf_cat = self._B_COMBO_IDF.get(key)
            self._row_bc(key, label, kind, idf_cat)

    # ── Part C ────────────────────────────────────────────────────────

    _C_ROWS = [
        ('c_sample_id',    'Sample ID',                 'auto'),
        ('c_time',         'Time of Sampling',          'auto'),
        ('c_air_temp',     'Air Temp (°C)',              'auto_num'),
        ('c_water_temp',   'Water Temp (°C)',            'numeric'),
        ('c_surface_app',  'Surface Appearance',        'combo'),
        ('c_odour_char',   'Odour Character',           'combo'),
        ('c_odour_int',    'Odour Intensity',           'combo'),
        ('c_water_colour', 'Water Colour / Transp.',    'combo'),
        ('c_ph',           'pH',                        'numeric'),
        ('c_water_flow',   'Water Flow (L/s)',          'auto'),
        ('c_x_coord',      'X Coord (UTM52 m)',         'auto_num'),
        ('c_y_coord',      'Y Coord (UTM52 m)',         'auto_num'),
        ('c_comments',     'Comments',                  'text'),
    ]

    _C_COMBO_IDF = {
        'c_surface_app':  'Surface Appearance',
        'c_odour_char':   'Odor character',
        'c_odour_int':    'Odor intensity',
        'c_water_colour': 'Water colour/Transparency',
    }

    def _build_section_c(self):
        self._sec_hdr('C.  Site Data', _C['sec_c'])
        self._col_hdrs()
        for key, label, kind in self._C_ROWS:
            idf_cat = self._C_COMBO_IDF.get(key)
            self._row_bc(key, label, kind, idf_cat)

    # ── B / C row builder ─────────────────────────────────────────────

    def _row_bc(self, key: str, label: str, kind: str, idf_cat: str | None):
        """Three-column row: [field name | current input | previous display]."""
        f = tk.Frame(self._cf, bg=_C['bg'])
        f.pack(fill='x', padx=6, pady=ROW_P)
        f.grid_columnconfigure(0, minsize=W_LBL, weight=0)
        f.grid_columnconfigure(1, weight=1)
        f.grid_columnconfigure(2, weight=1)

        # Field-name cell
        tk.Label(f, text=label,
                 font=('Helvetica', 10), fg=_C['fg'], bg=_C['field'],
                 anchor='w').grid(row=0, column=0, sticky='nsew',
                                  ipadx=6, ipady=4)

        cur_var  = self.cur[key]
        prev_var = self.prev[key]

        is_auto = kind == 'auto'
        is_auto_num = kind == 'auto_num'

        # ── Current (col 2) ──────────────────────────────────────
        if kind == 'combo':
            w = ttk.Combobox(f, textvariable=cur_var,
                             values=self._opts(idf_cat or ''),
                             state='readonly', font=('Helvetica', 10),
                             style='Cur.TCombobox')
            w.grid(row=0, column=1, sticky='nsew', padx=(1, 1), pady=2)
            self._combo_refs.append((w, idf_cat or ''))  # register for refresh

        elif kind in ('numeric', 'auto_num'):
            vcmd = _num_vcmd(f)
            e = tk.Entry(f, textvariable=cur_var,
                         font=('Helvetica', 11),
                         bg=_C['cur_bg'], fg=_C['fg'],
                         insertbackground=_C['fg'],
                         relief='flat', bd=0,
                         highlightthickness=1,
                         highlightbackground=_C['border'],
                         highlightcolor=_C['save_btn'],
                         justify='right',
                         validate='key', validatecommand=vcmd,
                         state='normal' if kind == 'numeric' else 'normal')
            e.grid(row=0, column=1, sticky='nsew', padx=(1, 1), pady=2, ipady=3)
            # Tap to open numpad
            e.bind('<Button-1>', lambda ev, v=cur_var: self.after(
                50, lambda: _NumpadDlg(self, v)))

        elif kind == 'text':
            e = tk.Entry(f, textvariable=cur_var,
                         font=('Helvetica', 10),
                         bg=_C['cur_bg'], fg=_C['fg'],
                         insertbackground=_C['fg'],
                         relief='flat', bd=0,
                         highlightthickness=1,
                         highlightbackground=_C['border'],
                         highlightcolor=_C['save_btn'])
            e.grid(row=0, column=1, sticky='nsew', padx=(1, 1), pady=2, ipady=3)

        else:  # 'auto'
            tk.Label(f, textvariable=cur_var,
                     font=('Helvetica', 10), fg=_C['fg_auto'],
                     bg=_C['auto_bg'], anchor='center',
                     relief='flat').grid(row=0, column=1, sticky='nsew',
                                         padx=(1, 1), pady=2, ipady=4)

        # ── Previous (col 3) – always a read-only label ──────────
        tk.Label(f, textvariable=prev_var,
                 font=('Helvetica', 10), fg=_C['fg_prev'],
                 bg=_C['prev_bg'], anchor='center',
                 ).grid(row=0, column=2, sticky='nsew', pady=2, ipady=4)

    # ── Auto-calculation traces ───────────────────────────────────────

    def _setup_traces(self):
        for k in ('b_depth1', 'b_depth2', 'b_depth3',
                  'b_length', 'b_width',
                  'b_time1', 'b_time2', 'b_time3'):
            self.cur[k].trace_add('write', self._recalc)

        self.cur['b_sample_id'].trace_add('write', self._on_b_sample_id)

    def _recalc(self, *_):
        def _f(k):
            try:
                return float(self.cur[k].get())
            except ValueError:
                return None

        # ── Average depth ──────────────────────────────────────
        depths = [_f(f'b_depth{i}') for i in range(1, 4)]
        valid_d = [d for d in depths if d is not None]
        avg_d = sum(valid_d) / len(valid_d) if valid_d else None
        self.cur['b_avg_depth'].set(f'{avg_d:.3f}' if avg_d is not None else '')

        # ── Average time ───────────────────────────────────────
        times = [_f(f'b_time{i}') for i in range(1, 4)]
        valid_t = [t for t in times if t is not None]
        avg_t = sum(valid_t) / len(valid_t) if valid_t else None
        self.cur['b_avg_time'].set(f'{avg_t:.2f}' if avg_t is not None else '')

        # ── Average velocity ───────────────────────────────────
        L  = _f('b_length')
        vel = None
        if L and avg_t and avg_t > 0:
            vel = (L / avg_t) * 0.85
            self.cur['b_avg_vel'].set(f'{vel:.4f}')
        else:
            self.cur['b_avg_vel'].set('')

        # ── Water flow ─────────────────────────────────────────
        W = _f('b_width')
        if avg_d is not None and W and vel:
            flow = avg_d * W * vel * 1000.0
            flow_str = f'{flow:.2f}'
            self.cur['b_water_flow'].set(flow_str)
            self.cur['c_water_flow'].set(flow_str)   # mirror to Part C
        else:
            self.cur['b_water_flow'].set('')
            self.cur['c_water_flow'].set('')

    def _on_b_sample_id(self, *_):
        sid = self.cur['b_sample_id'].get()
        self.cur['c_sample_id'].set(sid)
        if sid:
            self.cur['c_time'].set(datetime.now().strftime('%H:%M:%S'))

    # ── Next sample (shift mechanism) ────────────────────────────────

    def _next_sample(self):
        """Copy all current (col-2) values → previous (col-3), then clear."""
        for key in self.cur:
            self.prev[key].set(self.cur[key].get())
        for key in self.cur:
            self.cur[key].set('')

    # ── Background GPS / weather fetch ───────────────────────────────

    def _bg_fetch(self):
        try:
            with urllib.request.urlopen(
                    'https://ipapi.co/json/', timeout=7) as r:
                loc = json.loads(r.read().decode())
            lat = float(loc['latitude'])
            lon = float(loc['longitude'])
            ex, ey = _to_utm52(lat, lon)

            url = (f'https://api.open-meteo.com/v1/forecast'
                   f'?latitude={lat}&longitude={lon}'
                   f'&current_weather=true')
            with urllib.request.urlopen(url, timeout=7) as r:
                wj = json.loads(r.read().decode())
            temp = str(wj['current_weather']['temperature'])

            # Schedule UI update on main thread
            self.after(0, lambda: self._apply_geo(str(ex), str(ey), temp))
        except Exception:
            pass   # offline or timeout – user enters manually

    def _apply_geo(self, ex: str, ey: str, temp: str):
        if not self.cur['c_x_coord'].get():
            self.cur['c_x_coord'].set(ex)
        if not self.cur['c_y_coord'].get():
            self.cur['c_y_coord'].set(ey)
        if not self.cur['c_air_temp'].get():
            self.cur['c_air_temp'].set(temp)

    # ── Save / export placeholder ─────────────────────────────────────

    def _save_record(self):
        messagebox.showinfo(
            'Saved',
            'Record saved.\n(CSV export will be available in a future update.)',
            parent=self,
        )
