from __future__ import annotations

import argparse
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from .core import GenerationConfig, generate_mobile_output, parse_size

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
except Exception:  # pragma: no cover - optional dependency
    DND_FILES = None
    TkinterDnD = None


class PhantomTankGUI:
    def __init__(self) -> None:
        self.root = (TkinterDnD.Tk() if TkinterDnD else tk.Tk())
        self.root.title("Phantom Tank Generator")
        self.root.geometry("760x520")
        self.root.minsize(700, 480)

        self.cover_var = tk.StringVar()
        self.hidden_var = tk.StringVar()
        self.out_dir_var = tk.StringVar()
        self.size_var = tk.StringVar(value="")
        self.fit_var = tk.StringVar(value="cover")
        self.white_light_var = tk.StringVar(value="1.20")
        self.black_light_var = tk.StringVar(value="0.12")
        self.white_color_var = tk.StringVar(value="0.56")
        self.black_color_var = tk.StringVar(value="0.60")
        self.status_var = tk.StringVar(value="拖入图片或点击选择，然后选输出文件夹。")

        self._build_style()
        self._build_ui()
        self._setup_drag_drop()

    def _build_style(self) -> None:
        style = ttk.Style(self.root)
        try:
            style.theme_use("vista")
        except tk.TclError:
            pass
        style.configure("Title.TLabel", font=("Segoe UI", 16, "bold"))
        style.configure("Hint.TLabel", foreground="#666666")

    def _build_ui(self) -> None:
        container = ttk.Frame(self.root, padding=16)
        container.pack(fill="both", expand=True)
        container.columnconfigure(0, weight=1)

        ttk.Label(container, text="QQ 幻影坦克生成器", style="Title.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(
            container,
            text="把两张图拖进来，或点按钮选择，最后输出 output.png。",
            style="Hint.TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(4, 14))

        inputs = ttk.LabelFrame(container, text="图片输入", padding=12)
        inputs.grid(row=2, column=0, sticky="nsew")
        inputs.columnconfigure(1, weight=1)

        self._add_path_row(inputs, 0, "封面图", self.cover_var, self._choose_cover)
        self._add_path_row(inputs, 1, "隐藏图", self.hidden_var, self._choose_hidden)

        output = ttk.LabelFrame(container, text="输出", padding=12)
        output.grid(row=3, column=0, sticky="nsew", pady=(12, 0))
        output.columnconfigure(1, weight=1)
        ttk.Label(output, text="输出文件夹").grid(row=0, column=0, sticky="w")
        output_entry = ttk.Entry(output, textvariable=self.out_dir_var)
        output_entry.grid(row=0, column=1, sticky="ew", padx=(8, 8))
        ttk.Button(output, text="选择", command=self._choose_out_dir).grid(row=0, column=2)

        settings = ttk.LabelFrame(container, text="参数", padding=12)
        settings.grid(row=4, column=0, sticky="nsew", pady=(12, 0))
        for col in (1, 3, 5):
            settings.columnconfigure(col, weight=1)

        self._add_setting(settings, 0, "尺寸", self.size_var)
        self._add_setting(settings, 2, "适配", self.fit_var, combo=True, values=("cover", "contain"))
        self._add_setting(settings, 4, "白图亮度", self.white_light_var)
        self._add_setting(settings, 0, "黑图亮度", self.black_light_var, row=1)
        self._add_setting(settings, 2, "白图保色", self.white_color_var, row=1)
        self._add_setting(settings, 4, "黑图保色", self.black_color_var, row=1)

        actions = ttk.Frame(container)
        actions.grid(row=5, column=0, sticky="ew", pady=(14, 0))
        actions.columnconfigure(0, weight=1)
        ttk.Button(actions, text="生成 output.png", command=self._generate).grid(row=0, column=0, sticky="ew")

        ttk.Label(container, textvariable=self.status_var, style="Hint.TLabel").grid(
            row=6, column=0, sticky="w", pady=(10, 0)
        )

    def _add_path_row(self, parent: ttk.LabelFrame, row: int, label: str, variable: tk.StringVar, browse_cmd) -> None:
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", pady=6)
        entry = ttk.Entry(parent, textvariable=variable)
        entry.grid(row=row, column=1, sticky="ew", padx=(8, 8), pady=6)
        ttk.Button(parent, text="选择", command=browse_cmd).grid(row=row, column=2, pady=6)
        if DND_FILES and hasattr(entry, "drop_target_register"):
            entry.drop_target_register(DND_FILES)
            entry.dnd_bind("<<Drop>>", lambda event, var=variable: self._handle_drop(event, var))

    def _add_setting(self, parent: ttk.LabelFrame, col: int, label: str, variable: tk.StringVar, *, row: int = 0, combo: bool = False, values=()) -> None:
        ttk.Label(parent, text=label).grid(row=row, column=col, sticky="w", pady=6)
        widget_col = col + 1
        if combo:
            widget = ttk.Combobox(parent, textvariable=variable, values=values, state="readonly")
        else:
            widget = ttk.Entry(parent, textvariable=variable)
        widget.grid(row=row, column=widget_col, sticky="ew", padx=(8, 16), pady=6)
        if DND_FILES and hasattr(widget, "drop_target_register"):
            widget.drop_target_register(DND_FILES)
            widget.dnd_bind("<<Drop>>", lambda event, var=variable: self._handle_drop(event, var))

    def _setup_drag_drop(self) -> None:
        if not DND_FILES:
            self.status_var.set("未安装拖拽组件，只能点击选择。")

    def _handle_drop(self, event, variable: tk.StringVar) -> None:
        items = self.root.tk.splitlist(event.data)
        if not items:
            return
        raw = str(items[0]).strip("{}")
        variable.set(str(Path(raw)))
        self.status_var.set("已拖入文件。")

    def _choose_cover(self) -> None:
        path = filedialog.askopenfilename(title="选择封面图", filetypes=self._filetypes())
        if path:
            self.cover_var.set(path)

    def _choose_hidden(self) -> None:
        path = filedialog.askopenfilename(title="选择隐藏图", filetypes=self._filetypes())
        if path:
            self.hidden_var.set(path)

    def _choose_out_dir(self) -> None:
        path = filedialog.askdirectory(title="选择输出文件夹")
        if path:
            self.out_dir_var.set(path)

    def _filetypes(self):
        return [
            ("Image files", "*.png *.jpg *.jpeg"),
            ("PNG", "*.png"),
            ("JPEG", "*.jpg *.jpeg"),
            ("All files", "*.*"),
        ]

    def _generate(self) -> None:
        cover = self.cover_var.get().strip()
        hidden = self.hidden_var.get().strip()
        out_dir = self.out_dir_var.get().strip()
        if not cover or not hidden or not out_dir:
            messagebox.showerror("缺少输入", "请先选择封面图、隐藏图和输出文件夹。")
            return

        try:
            size_text = self.size_var.get().strip()
            size = parse_size(size_text or None)
            if size is None:
                cover_image = Path(cover)
                hidden_image = Path(hidden)
                if cover_image.exists() and hidden_image.exists():
                    try:
                        from PIL import Image

                        with Image.open(cover_image) as cimg, Image.open(hidden_image) as himg:
                            if cimg.size == himg.size:
                                size = cimg.size
                    except Exception:
                        size = None
            config = GenerationConfig(
                size=size,
                fit=self.fit_var.get().strip() or "cover",
                mobile_white_light=float(self.white_light_var.get()),
                mobile_black_light=float(self.black_light_var.get()),
                mobile_white_color=float(self.white_color_var.get()),
                mobile_black_color=float(self.black_color_var.get()),
            )
            outputs = generate_mobile_output(cover, hidden, out_dir, config)
        except Exception as exc:  # pragma: no cover - UI path
            messagebox.showerror("生成失败", str(exc))
            self.status_var.set("生成失败。")
            return

        self.status_var.set(f"已生成: {outputs['mobile']}")
        messagebox.showinfo("完成", f"已生成 output.png\n{outputs['mobile']}")

    def run(self) -> int:
        self.root.mainloop()
        return 0


def main(argv: list[str] | None = None) -> int:
    return PhantomTankGUI().run()
