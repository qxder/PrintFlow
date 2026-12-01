"""Windows desktop interface backed by the PrintFlow PDF pipeline."""

import argparse
import ctypes
import json
import os
from dataclasses import dataclass
from math import ceil, isfinite
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, ttk

from PIL import Image, ImageTk

from .brand import printflow_icon
from .desktop_jobs import DesktopJobs
from .layout import Layout, resolve_layout
from .locales import CATALOGS, resolve_language, system_languages
from .pdf_io import PrintFlowError
from .pipeline import DPIS, MODES, convert_pdf, inspect_pdf, render_preview

LIGHT = dict(window="#eff4f3", panel="#ffffff", stage="#e9efef", line="#d9e4e3",
             text="#172b34", muted="#536975", field="#f0f5f4", drop="#e5f3ef", failure="#992f35")
DARK = dict(window="#17282d", panel="#20353b", stage="#162a30", line="#365158",
            text="#edf6f5", muted="#b8cecf", field="#2c454b", drop="#26474a", failure="#ffacaa")
DEFAULTS = dict(mode="enhanced", nup="4", orientation="auto", dpi="300",
                margin="10", gap="4", border=False, contrast=1.0, emphasis=1.0)
ORIENTATIONS = ("auto", "portrait", "landscape")
ZOOM_LEVELS = ("fit", "75%", "100%", "150%", "200%")


@dataclass(frozen=True)
class PrintSettings:
    layout: Layout
    mode: str
    dpi: int
    border: bool
    contrast: float
    emphasis: float

    def kwargs(self) -> dict:
        return dict(layout=self.layout, mode=self.mode, dpi=self.dpi, border=self.border,
                    contrast=self.contrast, emphasis=self.emphasis)


def read_settings(values: dict, sizes: list[tuple[float, float]]) -> PrintSettings:
    nup, dpi = int(values["nup"]), int(values["dpi"])
    mode, orientation = values["mode"], values["orientation"]
    margin, gap = float(values["margin"]), float(values["gap"])
    contrast, emphasis = float(values["contrast"]), float(values["emphasis"])
    if dpi not in DPIS or mode not in MODES or orientation not in ORIENTATIONS:
        raise ValueError("Invalid print settings")
    if any(not isfinite(x) or not 0 <= x <= 2 for x in (contrast, emphasis)):
        raise ValueError("Invalid enhancement settings")
    layout = resolve_layout(nup, orientation, margin, gap, sizes)
    return PrintSettings(layout, mode, dpi, bool(values["border"]), contrast, emphasis)


def error_code(error: object) -> str:
    if isinstance(error, PrintFlowError):
        return error.code
    if isinstance(error, FileNotFoundError):
        return "source_missing"
    if isinstance(error, OSError):
        return "io"
    return "failure"


def preferences_path() -> Path:
    if override := os.environ.get("PRINTFLOW_CONFIG_DIR"):
        return Path(override) / "settings.json"
    return Path(os.environ.get("LOCALAPPDATA", Path.home() / ".config")) / "PrintFlow" / "settings.json"


def load_preferences(path: Path) -> dict:
    try:
        values = json.loads(path.read_text(encoding="utf-8"))
        return values if isinstance(values, dict) else {}
    except (OSError, ValueError):
        return {}


def dpi_awareness() -> None:
    if os.name == "nt":
        try:
            ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
        except (AttributeError, OSError):
            ctypes.windll.user32.SetProcessDPIAware()


class Desktop:
    def __init__(self, root: tk.Tk, drop_files: str) -> None:
        self.root = root
        self.drop_files = drop_files
        self.jobs = DesktopJobs()
        self.path = preferences_path()
        self.preferences = load_preferences(self.path)
        preference = self.preferences.get("language")
        self.language_preference = preference if isinstance(preference, str) and preference in CATALOGS else None
        self.language = resolve_language(self.language_preference, system_languages())
        self.dark = self.preferences.get("dark") is True
        self.recent = [p for p in self.preferences.get("recent", []) if isinstance(p, str)][:8] \
            if isinstance(self.preferences.get("recent"), list) else []
        loaded = self.preferences.get("settings", {})
        loaded = {**DEFAULTS, **loaded} if isinstance(loaded, dict) else DEFAULTS
        try:
            read_settings(loaded, [])
        except (TypeError, ValueError):
            loaded = DEFAULTS
        self.parameters = {
            name: (tk.BooleanVar if isinstance(default, bool) else tk.DoubleVar if isinstance(default, float)
                   else tk.StringVar)(root, value=loaded[name])
            for name, default in DEFAULTS.items()
        }
        self.output = tk.StringVar(root)
        self.jump = tk.StringVar(root, value="1")
        self.before = tk.BooleanVar(root)
        self.zoom = "fit"
        self.source: Path | None = None
        self.output_path: Path | None = None
        self.sizes: list[tuple[float, float]] = []
        self.file_bytes = 0
        self.sheet = 0
        self.activity: str | None = None
        self.notice: str | None = None
        self.failure: str | None = None
        self.progress_counts: tuple[int, int] | None = None
        self.help_window: tk.Toplevel | None = None
        self.preview_timer: str | None = None
        self.image: Image.Image | None = None
        self.photo: ImageTk.PhotoImage | None = None
        self.ui_scale = max(1, self.root.winfo_fpixels("1i") / 96)
        width = min(self.px(1230), root.winfo_screenwidth() - 55)
        height = min(self.px(900), root.winfo_screenheight() - 115)
        root.geometry(f"{width}x{height}")
        root.minsize(min(self.px(790), width), min(self.px(550), height))
        root.title("PrintFlow")
        self.icon = ImageTk.PhotoImage(printflow_icon(self.px(34)), master=root)
        root.iconphoto(True, self.icon)
        self.style = ttk.Style(root)
        self.style.theme_use("clam")
        self.build()
        for variable in self.parameters.values():
            variable.trace_add("write", self.setting_changed)
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.after(45, self.poll)

    def px(self, value: int) -> int:
        return round(value * self.ui_scale)

    def tr(self, key: str) -> str:
        return CATALOGS[self.language].TEXT[key]

    def set_language(self, language: str) -> None:
        self.language = self.language_preference = language
        self.save_preferences()
        self.build()
        self.language_picker.focus_set()

    def flip_theme(self) -> None:
        self.dark = not self.dark
        self.build()

    def build(self) -> None:
        for child in self.root.winfo_children():
            if child is not self.help_window:
                child.destroy()
        self.colors = DARK if self.dark else LIGHT
        c = self.colors
        font = CATALOGS[self.language].FONT
        self.root.configure(background=c["window"])
        self.style.configure(".", font=(font, 10), background=c["panel"], foreground=c["text"],
                             fieldbackground=c["field"], bordercolor=c["line"],
                             lightcolor=c["line"], darkcolor=c["line"], troughcolor=c["field"])
        self.style.configure("TButton", padding=(9, 5), background=c["field"])
        self.style.map("TButton", background=[("active", c["drop"])])
        self.style.layout("Segment.TRadiobutton", self.style.layout("TButton"))
        self.style.configure("Segment.TRadiobutton", padding=(5, 6), background=c["field"], borderwidth=1)
        self.style.map("Segment.TRadiobutton", background=[("selected", c["drop"]), ("active", c["drop"])],
                       foreground=[("selected", "#087e75" if not self.dark else "#a7e5d9")])
        self.style.configure("Primary.TButton", background="#087e75", foreground="white", padding=(13, 9))
        self.style.map("Primary.TButton", background=[("disabled", "#557f7c"), ("active", "#075f59")],
                       foreground=[("disabled", "#edf6f5")])
        self.style.map("TCombobox", fieldbackground=[("readonly", c["field"])],
                       foreground=[("readonly", c["text"])])
        self.style.configure("TCombobox", padding=(6, 3))
        self.style.configure("TEntry", padding=(6, 3))
        self.style.configure("Horizontal.TProgressbar", background="#20a99b")
        self.style.configure("Section.TLabel", font=(font, 11, "bold"))
        self.style.configure("Heading.TLabel", font=(font, 14, "bold"))
        self.style.configure("Muted.TLabel", foreground=c["muted"])
        self.style.configure("Error.TLabel", foreground=c["failure"])
        self.root.option_add("*TCombobox*Listbox.background", c["panel"])
        self.root.option_add("*TCombobox*Listbox.foreground", c["text"])

        top = tk.Frame(self.root, background="#122b33", padx=self.px(19), pady=self.px(12))
        top.pack(fill="x")
        tk.Label(top, image=self.icon, bg="#122b33").pack(side="left")
        tk.Label(top, text="PrintFlow", font=("Segoe UI", 17, "bold"), bg="#122b33", fg="white").pack(side="left", padx=9)
        languages = list(CATALOGS)
        picker = ttk.Frame(top, style="Toolbar.TFrame")
        self.style.configure("Toolbar.TFrame", background="#122b33")
        picker.pack(side="right", padx=(8, 0))
        tk.Label(picker, text=self.tr("language"), bg="#122b33", fg="#c0dfdb", font=(font, 9)).pack(
            side="left", padx=(0, 5))
        self.language_picker = ttk.Combobox(picker, values=[CATALOGS[key].NAME for key in languages],
                                            state="readonly", width=12)
        self.language_picker.current(languages.index(self.language))
        self.language_picker.pack(side="left")
        self.language_picker.bind("<<ComboboxSelected>>",
                                  lambda _: self.set_language(languages[self.language_picker.current()]))
        ttk.Button(top, text=self.tr("help"), command=self.show_help).pack(side="right", padx=(8, 0))
        ttk.Button(top, text=self.tr("light" if self.dark else "theme"), command=self.flip_theme).pack(side="right")
        tk.Label(top, text=self.tr("local"), bg="#122b33", fg="#c0dfdb", font=(font, 9)).pack(
            side="right", padx=self.px(15))

        body = tk.Frame(self.root, background=c["window"], padx=self.px(17), pady=self.px(16))
        body.pack(fill="both", expand=True)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)
        sidebar = ttk.Frame(body)
        sidebar.grid(row=0, column=0, padx=(0, self.px(15)), sticky="ns")
        sidebar.columnconfigure(0, weight=1)
        sidebar.rowconfigure(0, weight=1)
        scroll = tk.Canvas(sidebar, width=self.px(334), highlightthickness=0, bg=c["panel"])
        scrollbar = ttk.Scrollbar(sidebar, orient="vertical", command=scroll.yview)
        scroll.configure(yscrollcommand=scrollbar.set)
        scroll.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        controls = ttk.Frame(scroll, padding=self.px(14))
        inner = scroll.create_window(0, 0, anchor="nw", window=controls)
        controls.bind("<Configure>", lambda _: scroll.configure(scrollregion=scroll.bbox("all")))
        scroll.bind("<Configure>", lambda e: scroll.itemconfigure(inner, width=e.width))
        scroll.bind("<MouseWheel>", lambda e: scroll.yview_scroll(-int(e.delta / 120), "units"))

        ttk.Label(controls, text=self.tr("settings"), style="Heading.TLabel").pack(anchor="w")
        self.file_button = tk.Button(controls, text=self.tr("drop"), bg=c["drop"], fg=c["text"],
                                     activebackground=c["field"], activeforeground=c["text"],
                                     relief="flat", wraplength=self.px(275), justify="left",
                                     anchor="w", padx=self.px(10), font=(font, 10, "bold"),
                                     command=self.choose_source, pady=self.px(7))
        self.file_button.pack(fill="x", pady=(8, 4))
        if hasattr(self.file_button, "drop_target_register"):
            self.file_button.drop_target_register(self.drop_files)
            self.file_button.dnd_bind("<<Drop>>", self.drop_source)
        self.recent_button = ttk.Menubutton(controls, text=self.tr("recent"))
        self.recent_menu = tk.Menu(self.recent_button, tearoff=False)
        self.recent_button.configure(menu=self.recent_menu)
        self.recent_button.pack(anchor="w")
        self.choice(controls, "mode", MODES)

        self.section(controls, "layout")
        self.choice(controls, "nup", ("1", "2", "4", "8"), translated=False)
        self.choice(controls, "orientation", ORIENTATIONS)
        self.dpi_select = self.choice(controls, "dpi", tuple(str(v) for v in DPIS), translated=False)
        paired = ttk.Frame(controls)
        paired.pack(fill="x", pady=(5, 0))
        for key in ("margin", "gap"):
            field = ttk.Frame(paired)
            field.pack(side="left", expand=True, fill="x", padx=(0, 5))
            ttk.Label(field, text=self.tr(key), style="Muted.TLabel").pack(anchor="w")
            ttk.Entry(field, textvariable=self.parameters[key], width=7).pack(fill="x")
        ttk.Checkbutton(controls, text=self.tr("border"), variable=self.parameters["border"]).pack(anchor="w", pady=(5, 0))

        self.section(controls, "enhance")
        self.sliders = []
        self.slider_values = {}
        for key in ("contrast", "emphasis"):
            row = ttk.Frame(controls)
            row.pack(fill="x", pady=1)
            ttk.Label(row, text=self.tr(key), style="Muted.TLabel").pack(side="left")
            value = ttk.Label(row)
            value.pack(side="right")
            self.slider_values[key] = value
            slider = ttk.Scale(controls, from_=0, to=2, variable=self.parameters[key])
            slider.pack(fill="x")
            self.sliders.append(slider)

        self.section(controls, "output")
        row = ttk.Frame(controls)
        row.pack(fill="x")
        ttk.Entry(row, textvariable=self.output).pack(side="left", fill="x", expand=True, padx=(0, 5))
        self.browse_button = ttk.Button(row, text=self.tr("browse"), command=self.choose_output)
        self.browse_button.pack(side="right")

        action = ttk.Frame(sidebar, padding=self.px(12))
        action.grid(row=1, column=0, columnspan=2, sticky="ew")
        self.export_button = ttk.Button(action, text=self.tr("export"), style="Primary.TButton", command=self.export)
        self.export_button.pack(fill="x")
        next_row = ttk.Frame(action)
        next_row.pack(fill="x", pady=(3, 0))
        self.cancel_button = ttk.Button(next_row, text=self.tr("cancel"), command=self.cancel)
        self.cancel_button.pack(side="left")
        self.folder_button = ttk.Button(next_row, text=self.tr("folder"), command=self.open_folder)
        self.folder_button.pack(side="right")
        self.progress = ttk.Progressbar(action, maximum=1)
        self.progress.pack(fill="x", pady=(5, 0))
        self.status = ttk.Label(action, wraplength=self.px(311))
        self.status.pack(anchor="w")

        right = ttk.Frame(body)
        right.grid(row=0, column=1, sticky="nsew")
        heading = ttk.Frame(right, padding=(self.px(15), self.px(12)))
        heading.pack(fill="x")
        ttk.Label(heading, text=self.tr("preview"), style="Heading.TLabel").pack(side="left")
        ttk.Checkbutton(heading, text=self.tr("before"), variable=self.before,
                        command=self.schedule_preview).pack(side="right")
        self.summary = ttk.Label(right, padding=(self.px(15), 0), style="Muted.TLabel")
        self.summary.pack(anchor="w")
        tools = ttk.Frame(right, padding=(self.px(15), self.px(8)))
        tools.pack(fill="x")
        self.prev = ttk.Button(tools, text=self.tr("previous"), command=lambda: self.set_sheet(self.sheet - 1))
        self.prev.pack(side="left")
        self.sheet_entry = ttk.Entry(tools, textvariable=self.jump, width=5, justify="center")
        self.sheet_entry.pack(side="left", padx=(6, 4))
        self.sheet_entry.bind("<Return>", self.jump_sheet)
        self.sheet_entry.bind("<FocusOut>", self.jump_sheet)
        self.sheet_label = ttk.Label(tools)
        self.sheet_label.pack(side="left", padx=(0, 6))
        self.next = ttk.Button(tools, text=self.tr("next"), command=lambda: self.set_sheet(self.sheet + 1))
        self.next.pack(side="left")
        zoom_options = (self.tr("fit"), *ZOOM_LEVELS[1:])
        zoom = ttk.Combobox(tools, values=zoom_options, state="readonly", width=12)
        zoom.current(ZOOM_LEVELS.index(self.zoom))
        zoom.pack(side="right")
        zoom.bind("<<ComboboxSelected>>", lambda _: self.set_zoom(ZOOM_LEVELS[zoom.current()]))

        stage = ttk.Frame(right)
        stage.pack(fill="both", expand=True)
        stage.columnconfigure(0, weight=1)
        stage.rowconfigure(0, weight=1)
        self.canvas = tk.Canvas(stage, background=c["stage"], highlightthickness=0, width=1, height=1)
        hscroll = ttk.Scrollbar(stage, orient="horizontal", command=self.canvas.xview)
        vscroll = ttk.Scrollbar(stage, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(xscrollcommand=hscroll.set, yscrollcommand=vscroll.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        hscroll.grid(row=1, column=0, sticky="ew")
        vscroll.grid(row=0, column=1, sticky="ns")
        self.canvas.bind("<Configure>", lambda _: self.paint_preview())
        self.refresh()
        if self.help_window is not None:
            self.populate_help()

    def show_help(self) -> None:
        if self.help_window is None:
            self.help_window = tk.Toplevel(self.root)
            self.help_window.transient(self.root)
            self.help_window.protocol("WM_DELETE_WINDOW", self.close_help)
            self.help_window.bind("<Escape>", self.close_help)
            self.populate_help()
        self.help_window.lift()

    def close_help(self, _event=None) -> None:
        if self.help_window is not None:
            self.help_window.destroy()
            self.help_window = None

    def populate_help(self) -> None:
        window = self.help_window
        for child in window.winfo_children():
            child.destroy()
        window.title(self.tr("guide"))
        panel = ttk.Frame(window, padding=self.px(18))
        panel.pack(fill="both", expand=True)
        ttk.Label(panel, text=self.tr("guide"), style="Heading.TLabel").pack(anchor="w", pady=(0, 9))
        for step in CATALOGS[self.language].HELP:
            ttk.Label(panel, text=step, wraplength=self.px(460), justify="left").pack(anchor="w", pady=(0, 8))
        ttk.Button(panel, text=self.tr("close"), command=self.close_help).pack(anchor="e")

    def section(self, parent, key) -> None:
        ttk.Separator(parent).pack(fill="x", pady=(9, 5))
        ttk.Label(parent, text=self.tr(key), style="Section.TLabel").pack(anchor="w")

    def choice(self, parent, key, choices, translated=True):
        ttk.Label(parent, text=self.tr(key), style="Muted.TLabel").pack(anchor="w", pady=(5, 1))
        labels = [self.tr(choice) if translated else choice for choice in choices]
        if key != "dpi":
            row = ttk.Frame(parent)
            row.pack(fill="x")
            for i, (value, label) in enumerate(zip(choices, labels)):
                row.columnconfigure(i, weight=1, uniform="choice")
                ttk.Radiobutton(row, text=label, value=value, variable=self.parameters[key],
                                style="Segment.TRadiobutton").grid(row=0, column=i, padx=(0, 2), sticky="ew")
            return row
        box = ttk.Combobox(parent, state="readonly", values=labels, width=14)
        box.current(choices.index(self.parameters[key].get()))
        box.pack(fill="x")
        box.bind("<<ComboboxSelected>>", lambda _: self.parameters[key].set(choices[box.current()]))
        return box

    def settings(self) -> PrintSettings:
        return read_settings({key: var.get() for key, var in self.parameters.items()}, self.sizes)

    def sheet_count(self) -> int:
        return ceil(len(self.sizes) / int(self.parameters["nup"].get()))

    def refresh(self) -> None:
        active = self.activity in ("loading", "exporting")
        count = self.sheet_count()
        pages = len(self.sizes)
        page_unit = self.tr("page_unit" if pages == 1 else "pages_unit")
        sheet_unit = self.tr("sheet_unit" if count == 1 else "sheets_unit")
        self.file_button.configure(text=(
            self.source.name + ("\n" + self.tr("size").format(pages=pages, page_unit=page_unit, size=self.file_bytes / 1024)
                                if self.sizes else "")
        ) if self.source else self.tr("drop"), state="disabled" if self.activity == "exporting" else "normal")
        self.recent_menu.delete(0, "end")
        for path in self.recent:
            self.recent_menu.add_command(label=Path(path).name, command=lambda p=path: self.open_source(Path(p)))
        self.recent_button.configure(state="disabled" if not self.recent or self.activity == "exporting" else "normal")
        try:
            settings = self.settings()
        except (tk.TclError, ValueError):
            settings = None
        self.summary.configure(text=self.tr("count").format(pages=pages, page_unit=page_unit, sheets=count,
                               sheet_unit=sheet_unit,
                               orientation=self.tr(settings.layout.orientation)) if count and settings else "")
        self.export_button.configure(state="normal" if count and settings and not active else "disabled")
        self.cancel_button.configure(state="normal" if active else "disabled")
        self.folder_button.configure(state="normal" if self.output_path else "disabled")
        self.dpi_select.configure(state="disabled" if self.parameters["mode"].get() == "original" else "readonly")
        for slider in self.sliders:
            slider.configure(state="normal" if self.parameters["mode"].get() == "enhanced" else "disabled")
        for key, label in self.slider_values.items():
            label.configure(text=f"{self.parameters[key].get():.1f}")
        self.prev.configure(state="normal" if self.sheet > 0 else "disabled")
        self.next.configure(state="normal" if self.sheet + 1 < count else "disabled")
        self.sheet_entry.configure(state="normal" if count else "disabled")
        self.sheet_label.configure(text=f"/ {count}")
        self.jump.set(str(self.sheet + 1) if count else "0")
        self.refresh_status()
        self.paint_preview()

    def refresh_status(self) -> None:
        done, total = self.progress_counts or (0, 1)
        self.progress.configure(value=done, maximum=max(1, total))
        key = self.failure or self.notice
        text = self.tr(key) if key else ""
        if key == "exporting" and self.progress_counts:
            text += f" {done}/{total}"
        self.status.configure(text=text, style="Error.TLabel" if self.failure else "Muted.TLabel")

    def choose_source(self) -> None:
        if path := filedialog.askopenfilename(parent=self.root, title=self.tr("open"),
                                              filetypes=[(self.tr("file_type"), "*.pdf")]):
            self.open_source(Path(path))

    def drop_source(self, event) -> None:
        paths = self.root.tk.splitlist(event.data)
        if paths:
            self.open_source(Path(paths[0]))

    def open_source(self, path: Path) -> None:
        if self.activity == "exporting":
            return
        self.source, self.sizes, self.sheet, self.image = path, [], 0, None
        self.output.set(str(path.with_name(path.stem + "-printflow.pdf")))
        self.output_path = None
        self.start("loading", lambda cancel, _: inspect_pdf(path, cancel))

    def choose_output(self) -> None:
        initial = Path(self.output.get())
        if path := filedialog.asksaveasfilename(parent=self.root, title=self.tr("browse"), initialfile=initial.name,
                initialdir=str(initial.parent), defaultextension=".pdf", filetypes=[(self.tr("file_type"), "*.pdf")]):
            self.output.set(path)

    def set_sheet(self, index: int) -> None:
        selected = min(max(index, 0), max(0, self.sheet_count() - 1))
        if selected != self.sheet:
            self.sheet = selected
            self.schedule_preview()

    def jump_sheet(self, _event) -> None:
        try:
            self.set_sheet(int(self.jump.get()) - 1)
        except ValueError:
            pass
        self.jump.set(str(self.sheet + 1) if self.sheet_count() else "0")

    def set_zoom(self, zoom: str) -> None:
        self.zoom = zoom
        self.schedule_preview()

    def setting_changed(self, key, *_args) -> None:
        self.sheet = min(self.sheet, max(0, self.sheet_count() - 1))
        self.schedule_preview()

    def schedule_preview(self) -> None:
        if self.preview_timer:
            self.root.after_cancel(self.preview_timer)
            self.preview_timer = None
        if self.activity in ("loading", "exporting"):
            self.refresh()
            return
        self.jobs.invalidate()
        self.image = None
        self.failure = None
        if self.activity == "rendering":
            self.notice = None
        self.activity = None
        if self.source and self.sizes:
            try:
                self.settings()
            except (tk.TclError, ValueError):
                self.failure = "spacing"
            else:
                self.preview_timer = self.root.after(250, self.preview)
        self.refresh()

    def preview(self) -> None:
        self.preview_timer = None
        if not self.source:
            return
        source, sheet = self.source, self.sheet
        options = self.settings().kwargs()
        if self.before.get():
            options["mode"] = "original"
        scale = self.ui_scale * (1.4 if self.zoom == "fit" else 1.35 * float(self.zoom[:-1]) / 100)
        self.start("rendering", lambda cancel, _: render_preview(
            source, sheet, **options, scale=scale, cancelled=cancel))

    def paint_preview(self) -> None:
        canvas = self.canvas
        canvas.delete("all")
        width, height = canvas.winfo_width(), canvas.winfo_height()
        if self.image is None:
            self.photo = None
            key = "rendering" if self.activity == "rendering" else "empty"
            canvas.create_text(width / 2, height / 2, text=self.tr(key), fill=self.colors["muted"],
                               font=(CATALOGS[self.language].FONT, 11), width=max(1, width - 42))
            canvas.configure(scrollregion=(0, 0, width, height))
            return
        padding = self.px(22)
        image = self.image
        if self.zoom == "fit":
            ratio = max(0.01, min((width - 2 * padding) / image.width, (height - 2 * padding) / image.height))
        else:
            ratio = (96 / 72) / 1.35
        display = image.resize((max(1, round(image.width * ratio)), max(1, round(image.height * ratio))),
                               Image.Resampling.LANCZOS)
        self.photo = ImageTk.PhotoImage(display, master=self.root)
        x, y = max(padding, (width - display.width) // 2), max(padding, (height - display.height) // 2)
        canvas.create_rectangle(x + 2, y + 3, x + display.width + 4, y + display.height + 5,
                                fill="#bccdce", outline="")
        canvas.create_image(x, y, anchor="nw", image=self.photo)
        canvas.configure(scrollregion=(0, 0, max(width, x + display.width + padding),
                                       max(height, y + display.height + padding)))

    def export(self) -> None:
        if not self.source or not self.sizes or self.activity in ("loading", "exporting"):
            return
        if not self.output.get().strip():
            self.choose_output()
            if not self.output.get().strip():
                return
        source, path = self.source, Path(self.output.get().strip())
        options = self.settings().kwargs()

        def task(cancel, progress):
            convert_pdf(source, path, **options, cancelled=cancel, progress=progress)
            return path

        self.start("exporting", task)

    def start(self, activity: str, task) -> None:
        if self.preview_timer:
            self.root.after_cancel(self.preview_timer)
            self.preview_timer = None
        self.activity, self.notice, self.failure = activity, activity, None
        self.progress_counts = None
        self.jobs.start(task)
        self.refresh()

    def cancel(self) -> None:
        self.jobs.cancel()
        self.notice = "canceling"
        self.refresh()

    def poll(self) -> None:
        for message in self.jobs.poll():
            if message.kind == "progress":
                self.progress_counts = message.value
                self.refresh_status()
                continue
            activity, self.activity = self.activity, None
            self.notice = None
            self.progress_counts = None
            if message.kind == "cancelled":
                self.notice = "cancelled"
                if activity == "exporting" and self.image is None:
                    self.schedule_preview()
            elif message.kind == "error":
                self.failure = error_code(message.value)
            elif activity == "loading":
                self.file_bytes, self.sizes = message.value
                recent = str(self.source)
                self.recent = [recent, *[value for value in self.recent if value != recent]][:8]
                self.schedule_preview()
            elif activity == "rendering":
                self.image = message.value
            elif activity == "exporting":
                self.output_path = message.value
                if self.image is None:
                    self.schedule_preview()
                self.notice = "saved"
            self.refresh()
        self.root.after(45, self.poll)

    def open_folder(self) -> None:
        if self.output_path and os.name == "nt":
            try:
                os.startfile(self.output_path.resolve().parent)
            except OSError:
                self.failure = "directory"
                self.refresh()

    def save_preferences(self) -> None:
        try:
            values = {key: var.get() for key, var in self.parameters.items()}
            read_settings(values, self.sizes)
        except (tk.TclError, ValueError):
            values = DEFAULTS
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.path.with_suffix(".tmp")
            preferences = dict(dark=self.dark, recent=self.recent, settings=values)
            if self.language_preference is not None:
                preferences["language"] = self.language_preference
            temporary.write_text(json.dumps(preferences, ensure_ascii=False, indent=2), encoding="utf-8")
            temporary.replace(self.path)
        except OSError:
            pass

    def close(self) -> None:
        self.jobs.close()
        self.save_preferences()
        self.root.destroy()


def main() -> int:
    from tkinterdnd2 import DND_FILES, TkinterDnD

    language = resolve_language(load_preferences(preferences_path()).get("language"), system_languages())
    copy = CATALOGS[language].TEXT
    parser = argparse.ArgumentParser(description=copy["launcher_help"])
    parser.add_argument("file", nargs="?", type=Path, help=copy["launcher_file"])
    args = parser.parse_args()
    dpi_awareness()
    root = TkinterDnD.Tk()
    app = Desktop(root, DND_FILES)
    if args.file:
        root.after(80, app.open_source, args.file)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
