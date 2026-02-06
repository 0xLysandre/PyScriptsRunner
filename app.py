"""Main GUI window for PyScriptsRunner."""

import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import script_manager
from runner import ScriptRunner

WINDOW_TITLE = "PyScriptsRunner"
WINDOW_MIN_SIZE = (780, 560)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(WINDOW_TITLE)
        self.minsize(*WINDOW_MIN_SIZE)
        self.geometry("900x640")
        self._runner = ScriptRunner()
        self._scripts: list[dict] = []

        self._build_ui()
        self._refresh_list()

    # ── UI Construction ───────────────────────────────────────────────

    def _build_ui(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        self._build_toolbar()
        self._build_paned()
        self._build_statusbar()

    def _build_toolbar(self):
        toolbar = ttk.Frame(self, padding=4)
        toolbar.grid(row=0, column=0, sticky="ew")

        ttk.Button(toolbar, text="Add Script", command=self._on_add).pack(side="left", padx=2)
        ttk.Button(toolbar, text="Remove", command=self._on_remove).pack(side="left", padx=2)
        ttk.Button(toolbar, text="Edit", command=self._on_edit).pack(side="left", padx=2)

        ttk.Separator(toolbar, orient="vertical").pack(side="left", fill="y", padx=6)

        ttk.Button(toolbar, text="Run", command=self._on_run).pack(side="left", padx=2)
        ttk.Button(toolbar, text="Stop", command=self._on_stop).pack(side="left", padx=2)

        ttk.Separator(toolbar, orient="vertical").pack(side="left", fill="y", padx=6)

        ttk.Label(toolbar, text="Filter:").pack(side="left", padx=(4, 2))
        self._filter_var = tk.StringVar()
        self._filter_var.trace_add("write", lambda *_: self._refresh_list())
        filter_entry = ttk.Entry(toolbar, textvariable=self._filter_var, width=24)
        filter_entry.pack(side="left", padx=2)

    def _build_paned(self):
        paned = ttk.PanedWindow(self, orient="vertical")
        paned.grid(row=1, column=0, sticky="nsew", padx=4, pady=2)

        # ── Script list (top) ─────────────────────────────────────────
        list_frame = ttk.Frame(paned)
        paned.add(list_frame, weight=3)

        columns = ("name", "path")
        self._tree = ttk.Treeview(list_frame, columns=columns, show="headings", selectmode="browse")
        self._tree.heading("name", text="Name", anchor="w")
        self._tree.heading("path", text="Path", anchor="w")
        self._tree.column("name", width=200, minwidth=120)
        self._tree.column("path", width=500, minwidth=200)
        self._tree.bind("<Double-1>", lambda _: self._on_run())

        vsb = ttk.Scrollbar(list_frame, orient="vertical", command=self._tree.yview)
        self._tree.configure(yscrollcommand=vsb.set)

        self._tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        # ── Output console (bottom) ──────────────────────────────────
        console_frame = ttk.LabelFrame(paned, text="Output", padding=4)
        paned.add(console_frame, weight=2)

        self._console = tk.Text(
            console_frame,
            wrap="word",
            state="disabled",
            bg="#1e1e1e",
            fg="#d4d4d4",
            insertbackground="#d4d4d4",
            font=("Consolas", 10),
        )
        csb = ttk.Scrollbar(console_frame, orient="vertical", command=self._console.yview)
        self._console.configure(yscrollcommand=csb.set)
        self._console.pack(side="left", fill="both", expand=True)
        csb.pack(side="right", fill="y")

    def _build_statusbar(self):
        self._status_var = tk.StringVar(value="Ready")
        status = ttk.Label(self, textvariable=self._status_var, relief="sunken", anchor="w", padding=2)
        status.grid(row=2, column=0, sticky="ew")

    # ── List helpers ──────────────────────────────────────────────────

    def _refresh_list(self):
        self._scripts = script_manager.load_scripts()
        filt = self._filter_var.get().lower()

        self._tree.delete(*self._tree.get_children())
        for s in self._scripts:
            if filt and filt not in s["name"].lower() and filt not in s["path"].lower():
                continue
            self._tree.insert("", "end", iid=s["id"], values=(s["name"], s["path"]))

    def _selected_script(self) -> dict | None:
        sel = self._tree.selection()
        if not sel:
            return None
        sid = sel[0]
        for s in self._scripts:
            if s["id"] == sid:
                return s
        return None

    # ── Toolbar actions ───────────────────────────────────────────────

    def _on_add(self):
        path = filedialog.askopenfilename(
            title="Select a Python Script",
            filetypes=[("Python files", "*.py *.pyw"), ("All files", "*.*")],
        )
        if not path:
            return
        default_name = os.path.splitext(os.path.basename(path))[0]
        name = self._ask_name("Add Script", default_name)
        if name is None:
            return
        script_manager.add_script(name, path)
        self._refresh_list()
        self._status_var.set(f"Added: {name}")

    def _on_remove(self):
        s = self._selected_script()
        if not s:
            messagebox.showinfo("Remove", "Select a script first.")
            return
        if not messagebox.askyesno("Remove Script", f"Remove \"{s['name']}\"?"):
            return
        script_manager.remove_script(s["id"])
        self._refresh_list()
        self._status_var.set(f"Removed: {s['name']}")

    def _on_edit(self):
        s = self._selected_script()
        if not s:
            messagebox.showinfo("Edit", "Select a script first.")
            return
        self._open_edit_dialog(s)

    def _on_run(self):
        s = self._selected_script()
        if not s:
            messagebox.showinfo("Run", "Select a script first.")
            return
        if self._runner.is_running:
            messagebox.showwarning("Run", "A script is already running. Stop it first.")
            return
        if not os.path.isfile(s["path"]):
            messagebox.showerror("Run", f"File not found:\n{s['path']}")
            return

        self._clear_console()
        self._append_console(f">>> Running: {s['path']}\n\n")
        self._status_var.set(f"Running: {s['name']}")

        def on_output(text):
            self.after(0, self._append_console, text)

        def on_finish(rc):
            def _done():
                self._append_console(f"\n>>> Process exited with code {rc}\n")
                self._status_var.set("Ready")

            self.after(0, _done)

        self._runner.run(s["path"], on_output, on_finish)

    def _on_stop(self):
        if self._runner.is_running:
            self._runner.stop()
            self._append_console("\n>>> Process terminated by user.\n")
            self._status_var.set("Ready")

    # ── Console helpers ───────────────────────────────────────────────

    def _clear_console(self):
        self._console.configure(state="normal")
        self._console.delete("1.0", "end")
        self._console.configure(state="disabled")

    def _append_console(self, text: str):
        self._console.configure(state="normal")
        self._console.insert("end", text)
        self._console.see("end")
        self._console.configure(state="disabled")

    # ── Dialogs ───────────────────────────────────────────────────────

    def _ask_name(self, title: str, default: str) -> str | None:
        dlg = tk.Toplevel(self)
        dlg.title(title)
        dlg.resizable(False, False)
        dlg.grab_set()

        ttk.Label(dlg, text="Script name:").pack(padx=12, pady=(12, 4), anchor="w")
        var = tk.StringVar(value=default)
        entry = ttk.Entry(dlg, textvariable=var, width=40)
        entry.pack(padx=12, pady=4)
        entry.select_range(0, "end")
        entry.focus_set()

        result: list[str | None] = [None]

        def _ok(*_):
            val = var.get().strip()
            if val:
                result[0] = val
                dlg.destroy()

        entry.bind("<Return>", _ok)
        btn_frame = ttk.Frame(dlg)
        btn_frame.pack(pady=(4, 12))
        ttk.Button(btn_frame, text="OK", command=_ok).pack(side="left", padx=4)
        ttk.Button(btn_frame, text="Cancel", command=dlg.destroy).pack(side="left", padx=4)

        self.wait_window(dlg)
        return result[0]

    def _open_edit_dialog(self, script: dict):
        dlg = tk.Toplevel(self)
        dlg.title("Edit Script")
        dlg.resizable(False, False)
        dlg.grab_set()

        ttk.Label(dlg, text="Name:").grid(row=0, column=0, padx=12, pady=(12, 4), sticky="w")
        name_var = tk.StringVar(value=script["name"])
        name_entry = ttk.Entry(dlg, textvariable=name_var, width=50)
        name_entry.grid(row=0, column=1, padx=12, pady=(12, 4))

        ttk.Label(dlg, text="Path:").grid(row=1, column=0, padx=12, pady=4, sticky="w")
        path_var = tk.StringVar(value=script["path"])
        path_entry = ttk.Entry(dlg, textvariable=path_var, width=50)
        path_entry.grid(row=1, column=1, padx=12, pady=4)

        def _browse():
            p = filedialog.askopenfilename(
                title="Select a Python Script",
                filetypes=[("Python files", "*.py *.pyw"), ("All files", "*.*")],
            )
            if p:
                path_var.set(p)

        ttk.Button(dlg, text="Browse...", command=_browse).grid(row=1, column=2, padx=(0, 12), pady=4)

        def _save():
            n = name_var.get().strip()
            p = path_var.get().strip()
            if not n or not p:
                messagebox.showwarning("Edit Script", "Name and path cannot be empty.", parent=dlg)
                return
            script_manager.update_script(script["id"], name=n, path=p)
            self._refresh_list()
            self._status_var.set(f"Updated: {n}")
            dlg.destroy()

        btn_frame = ttk.Frame(dlg)
        btn_frame.grid(row=2, column=0, columnspan=3, pady=(4, 12))
        ttk.Button(btn_frame, text="Save", command=_save).pack(side="left", padx=4)
        ttk.Button(btn_frame, text="Cancel", command=dlg.destroy).pack(side="left", padx=4)

        name_entry.focus_set()
        self.wait_window(dlg)
