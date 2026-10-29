"""
Modern Desktop GUI for Windows Driver Updater
Built with Tkinter / TTK with Dark Theme styling, Per-Monitor High-DPI support,
System Health Check, Rollback Manager, Report Generator, and Task Scheduler.
"""

import sys
import os
import ctypes
import threading
import subprocess
import webbrowser
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from typing import List, Optional

from core.scanner import DriverScanner, DeviceInfo
from core.fetcher import DriverFetcher
from core.backup import DriverBackupManager
from core.installer import DriverInstaller
from core.safety import SafetyManager
from core.reporter import ReportManager
from core.scheduler import SchedulerManager
from core.config import ConfigManager

try:
    from PIL import Image, ImageTk
    HAS_PIL = True
except ImportError:
    HAS_PIL = False


def enable_high_dpi_awareness():
    """Enables Windows Per-Monitor High-DPI Awareness (V2) to eliminate blurry UI and fonts."""
    if sys.platform == "win32":
        # 1. Set explicit AppUserModelID so Windows Taskbar shows the app's custom icon, not python.exe
        try:
            myappid = "abdulmoizans.windriverupdater.gui.1.0"
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
        except Exception:
            pass

        # 2. Set Per-Monitor High-DPI Awareness
        try:
            ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
        except Exception:
            try:
                ctypes.windll.shcore.SetProcessDpiAwareness(2)
            except Exception:
                try:
                    ctypes.windll.user32.SetProcessDPIAware()
                except Exception:
                    pass


def get_screen_scale_factor() -> float:
    """Returns the display scale factor (e.g., 1.25 for 125%, 1.5 for 150%)."""
    if sys.platform == "win32":
        try:
            hdc = ctypes.windll.user32.GetDC(0)
            dpi = ctypes.windll.gdi32.GetDeviceCaps(hdc, 88)  # LOGPIXELSX
            ctypes.windll.user32.ReleaseDC(0, hdc)
            return max(1.0, dpi / 96.0)
        except Exception:
            return 1.0
    return 1.0


def is_admin() -> bool:
    try:
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except Exception:
        return False


class DriverUpdaterApp(tk.Tk):
    """Main application window with crisp High-DPI rendering and advanced driver management."""

    def __init__(self):
        enable_high_dpi_awareness()
        super().__init__()

        self.scale = get_screen_scale_factor()

        # Set true high-dpi font scaling in Tk
        try:
            self.tk.call("tk", "scaling", (96.0 * self.scale) / 72.0)
        except Exception:
            pass

        self.title("Windows Driver Updater - Open Source & WHQL Manager")

        # Responsive window dimensions based on DPI
        win_w = int(1200 * min(self.scale, 1.25))
        win_h = int(780 * min(self.scale, 1.25))
        self.geometry(f"{win_w}x{win_h}")
        self.minsize(int(980 * min(self.scale, 1.2)), int(640 * min(self.scale, 1.2)))

        self.config_mgr = ConfigManager()
        self.devices: List[DeviceInfo] = []
        self.filtered_devices: List[DeviceInfo] = []
        self.selected_device: Optional[DeviceInfo] = None
        self.is_scanning = False
        self.logo_img = None
        self.icon_img = None

        self._configure_theme()
        self._load_app_icons()
        self._build_ui()
        self._check_admin_banner()
        self._setup_context_menu()

    def _load_app_icons(self):
        """Loads and sets the window icon and header logo with native Windows taskbar integration."""
        assets_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
        ico_path = os.path.join(assets_dir, "logo.ico")
        jpg_path = os.path.join(assets_dir, "logo.jpg")

        # 1. Native Windows .ico for taskbar and titlebar
        if os.path.exists(ico_path):
            try:
                self.iconbitmap(default=ico_path)
            except Exception:
                try:
                    self.wm_iconbitmap(ico_path)
                except Exception:
                    pass

        # 2. High-DPI PIL icon and header logo
        if HAS_PIL and os.path.exists(jpg_path):
            try:
                pil_img = Image.open(jpg_path)
                icon_size = (int(48 * self.scale), int(48 * self.scale))
                self.icon_img = ImageTk.PhotoImage(pil_img.resize(icon_size, Image.Resampling.LANCZOS))
                self.iconphoto(True, self.icon_img)

                hdr_size = (int(44 * self.scale), int(44 * self.scale))
                self.logo_img = ImageTk.PhotoImage(pil_img.resize(hdr_size, Image.Resampling.LANCZOS))
            except Exception:
                pass

    def _configure_theme(self):
        self.style = ttk.Style(self)
        self.style.theme_use("clam")

        self.bg_color = "#12131c"
        self.card_bg = "#1d1e2c"
        self.card_light = "#282a3e"
        self.card_hover = "#343752"
        self.text_color = "#ffffff"
        self.text_muted = "#9ca3af"
        self.accent_color = "#3b82f6"
        self.accent_green = "#10b981"
        self.accent_amber = "#f59e0b"
        self.accent_red = "#ef4444"
        self.accent_purple = "#8b5cf6"

        self.configure(bg=self.bg_color)

        f_size_sm = max(9, int(9 * min(self.scale, 1.15)))
        f_size_base = max(10, int(10 * min(self.scale, 1.15)))
        f_size_lg = max(15, int(15 * min(self.scale, 1.15)))

        self.style.configure(".", background=self.bg_color, foreground=self.text_color)
        self.style.configure("TFrame", background=self.bg_color)
        self.style.configure("Card.TFrame", background=self.card_bg, relief="flat")
        self.style.configure("TLabel", background=self.bg_color, foreground=self.text_color, font=("Segoe UI", f_size_base))
        self.style.configure("Header.TLabel", font=("Segoe UI", f_size_lg, "bold"), foreground="#60a5fa")
        self.style.configure("SubHeader.TLabel", font=("Segoe UI", f_size_sm), foreground=self.text_muted)
        self.style.configure("Status.TLabel", font=("Segoe UI", f_size_sm, "bold"), foreground=self.accent_green)

        btn_pad_x = int(12 * min(self.scale, 1.2))
        btn_pad_y = int(6 * min(self.scale, 1.2))

        self.style.configure(
            "Primary.TButton",
            font=("Segoe UI", f_size_base, "bold"),
            background="#2563eb",
            foreground="#ffffff",
            padding=(btn_pad_x, btn_pad_y),
            borderwidth=0,
            focuscolor="none"
        )
        self.style.map("Primary.TButton", background=[("active", "#1d4ed8"), ("pressed", "#1e40af")])

        self.style.configure(
            "Secondary.TButton",
            font=("Segoe UI", f_size_base),
            background=self.card_light,
            foreground=self.text_color,
            padding=(btn_pad_x - 2, btn_pad_y),
            borderwidth=0,
            focuscolor="none"
        )
        self.style.map("Secondary.TButton", background=[("active", self.card_hover)])

        self.style.configure(
            "Tool.TButton",
            font=("Segoe UI", f_size_sm),
            background="#1e293b",
            foreground="#cbd5e1",
            padding=(btn_pad_x - 3, btn_pad_y - 1),
            borderwidth=0,
            focuscolor="none"
        )
        self.style.map("Tool.TButton", background=[("active", "#334155")])

        row_height = int(34 * self.scale)
        self.style.configure(
            "Treeview",
            background=self.card_bg,
            foreground=self.text_color,
            fieldbackground=self.card_bg,
            rowheight=row_height,
            font=("Segoe UI", f_size_base),
            borderwidth=0
        )
        self.style.configure(
            "Treeview.Heading",
            background=self.card_light,
            foreground="#f3f4f6",
            font=("Segoe UI", f_size_base, "bold"),
            padding=(int(6 * self.scale), int(6 * self.scale))
        )
        self.style.map("Treeview", background=[("selected", "#2563eb")])

    def _build_ui(self):
        pad_x = int(18 * min(self.scale, 1.2))
        pad_y = int(10 * min(self.scale, 1.2))

        # 1. Header Frame
        header_frame = ttk.Frame(self, padding=(pad_x, pad_y, pad_x, 4))
        header_frame.pack(fill="x")

        title_box = ttk.Frame(header_frame)
        title_box.pack(side="left", fill="y")

        if self.logo_img:
            logo_lbl = tk.Label(title_box, image=self.logo_img, bg=self.bg_color)
            logo_lbl.pack(side="left", padx=(0, 12))

        txt_box = ttk.Frame(title_box)
        txt_box.pack(side="left", fill="y")
        ttk.Label(txt_box, text="Windows Driver Updater", style="Header.TLabel").pack(anchor="w")
        ttk.Label(txt_box, text="Hardware Scanner & WHQL Driver Deployment Tool", style="SubHeader.TLabel").pack(anchor="w")

        # Admin Badge
        self.admin_badge_var = tk.StringVar(value="Checking privileges...")
        self.admin_badge_lbl = ttk.Label(
            header_frame,
            textvariable=self.admin_badge_var,
            font=("Segoe UI", max(9, int(9 * min(self.scale, 1.15))), "bold")
        )
        self.admin_badge_lbl.pack(side="right", padx=10)

        # 2. Primary Action Toolbar (Row 1)
        toolbar1 = ttk.Frame(self, padding=(pad_x, 6))
        toolbar1.pack(fill="x")

        ttk.Button(toolbar1, text="🔍 Scan Drivers", style="Primary.TButton", command=self.start_scan).pack(side="left", padx=4)
        ttk.Button(toolbar1, text="🌐 Check Updates Online", style="Secondary.TButton", command=self.start_online_check).pack(side="left", padx=4)
        ttk.Button(toolbar1, text="⚡ Update Selected", style="Primary.TButton", command=self.update_selected_driver).pack(side="left", padx=4)
        ttk.Button(toolbar1, text="💾 Backup All Drivers", style="Secondary.TButton", command=self.start_backup).pack(side="left", padx=4)
        ttk.Button(toolbar1, text="🛡️ Restore Backup", style="Secondary.TButton", command=self.start_restore).pack(side="left", padx=4)
        ttk.Button(toolbar1, text="📂 Device Manager", style="Secondary.TButton", command=self.open_device_manager).pack(side="right", padx=4)

        # 3. Secondary Tools Bar (Row 2: Advanced Features)
        toolbar2 = ttk.Frame(self, padding=(pad_x, 4))
        toolbar2.pack(fill="x")

        ttk.Button(toolbar2, text="🏥 System Health Check", style="Tool.TButton", command=self.show_health_check_modal).pack(side="left", padx=4)
        ttk.Button(toolbar2, text="📊 Export HTML Report", style="Tool.TButton", command=self.export_report_modal).pack(side="left", padx=4)
        ttk.Button(toolbar2, text="🔄 Rollback Points", style="Tool.TButton", command=self.show_rollback_modal).pack(side="left", padx=4)
        ttk.Button(toolbar2, text="⏰ Scheduled Scans", style="Tool.TButton", command=self.show_schedule_modal).pack(side="left", padx=4)

        # 4. Filter & Search Bar
        filter_bar = ttk.Frame(self, padding=(pad_x, 6))
        filter_bar.pack(fill="x")

        f_size_base = max(10, int(10 * min(self.scale, 1.15)))

        ttk.Label(filter_bar, text="Category:", foreground=self.text_muted).pack(side="left", padx=(0, 8))
        self.category_var = tk.StringVar(value="All")
        categories = ["All", "Net", "Display", "MEDIA", "Bluetooth", "System", "Mouse", "Keyboard", "Errors / Missing", "Ignored"]
        cat_combo = ttk.Combobox(
            filter_bar,
            textvariable=self.category_var,
            values=categories,
            state="readonly",
            width=16,
            font=("Segoe UI", f_size_base)
        )
        cat_combo.pack(side="left", padx=(0, 20))
        cat_combo.bind("<<ComboboxSelected>>", lambda e: self.apply_filters())

        ttk.Label(filter_bar, text="Search:", foreground=self.text_muted).pack(side="left", padx=(0, 8))
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *args: self.apply_filters())
        search_entry = tk.Entry(
            filter_bar,
            textvariable=self.search_var,
            bg=self.card_bg,
            fg=self.text_color,
            insertbackground=self.text_color,
            relief="flat",
            highlightthickness=1,
            highlightcolor=self.accent_color,
            highlightbackground=self.card_light,
            font=("Segoe UI", f_size_base),
            width=30
        )
        search_entry.pack(side="left")

        self.stats_lbl = ttk.Label(filter_bar, text="0 Devices found", foreground=self.text_muted)
        self.stats_lbl.pack(side="right")

        # 5. Device Table
        table_frame = ttk.Frame(self, padding=(pad_x, 6))
        table_frame.pack(fill="both", expand=True)

        cols = ("status", "name", "category", "version", "date", "update", "provider")
        self.tree = ttk.Treeview(table_frame, columns=cols, show="headings", selectmode="browse")

        self.tree.heading("status", text="Status")
        self.tree.heading("name", text="Device Description (Double-Click for Details)")
        self.tree.heading("category", text="Category")
        self.tree.heading("version", text="Installed Version")
        self.tree.heading("date", text="Driver Date")
        self.tree.heading("update", text="Available Update")
        self.tree.heading("provider", text="Provider")

        w_factor = self.scale
        self.tree.column("status", width=int(100 * w_factor), anchor="center")
        self.tree.column("name", width=int(320 * w_factor))
        self.tree.column("category", width=int(100 * w_factor), anchor="center")
        self.tree.column("version", width=int(130 * w_factor), anchor="center")
        self.tree.column("date", width=int(110 * w_factor), anchor="center")
        self.tree.column("update", width=int(140 * w_factor), anchor="center")
        self.tree.column("provider", width=int(140 * w_factor))

        self.tree.tag_configure("problem", foreground="#f87171")
        self.tree.tag_configure("update_ready", foreground="#60a5fa")
        self.tree.tag_configure("ok", foreground="#f1f5f9")
        self.tree.tag_configure("ignored", foreground="#6b7280")

        self.tree.bind("<<TreeviewSelect>>", self.on_device_selected)
        self.tree.bind("<Double-1>", lambda e: self.show_device_details_modal())

        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # 6. Bottom Console / Progress / Live Download Percentage
        bottom_frame = ttk.Frame(self, padding=(pad_x, 6, pad_x, int(12 * min(self.scale, 1.2))))
        bottom_frame.pack(fill="x")

        # Status text for download progress
        self.download_status_lbl = ttk.Label(bottom_frame, text="", foreground="#60a5fa", font=("Segoe UI", f_size_base, "bold"))
        self.download_status_lbl.pack(anchor="w", pady=(0, 2))

        self.progress_bar = ttk.Progressbar(bottom_frame, mode="indeterminate")
        self.progress_bar.pack(fill="x", pady=(0, 6))

        f_size_code = max(9, int(9.5 * min(self.scale, 1.15)))
        self.log_text = tk.Text(
            bottom_frame,
            height=4,
            bg=self.card_bg,
            fg="#94a3b8",
            insertbackground="white",
            relief="flat",
            font=("Consolas", f_size_code),
            highlightthickness=1,
            highlightbackground=self.card_light
        )
        self.log_text.pack(fill="x")
        self.log("Ready. Click 'Scan Drivers' to inspect this Windows system.")

    def _setup_context_menu(self):
        """Right-click context menu on device table."""
        self.context_menu = tk.Menu(self, tearoff=0, bg=self.card_light, fg=self.text_color, activebackground=self.accent_color)
        self.context_menu.add_command(label="ℹ️ View Device Properties", command=self.show_device_details_modal)
        self.context_menu.add_command(label="🔍 Search Online Update", command=self.update_selected_driver)
        self.context_menu.add_command(label="📋 Copy Hardware ID", command=self._copy_selected_hardware_id)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="🚫 Toggle Ignore / Exclude", command=self._toggle_selected_ignore)

        self.tree.bind("<Button-3>", self._show_context_menu)

    def _show_context_menu(self, event):
        item = self.tree.identify_row(event.y)
        if item:
            self.tree.selection_set(item)
            self.on_device_selected(None)
            self.context_menu.post(event.x_root, event.y_root)

    def _copy_selected_hardware_id(self):
        if self.selected_device:
            hid = self.selected_device.matching_device_id or (self.selected_device.hardware_ids[0] if self.selected_device.hardware_ids else "")
            if hid:
                self.clipboard_clear()
                self.clipboard_append(hid)
                self.log(f"Copied to clipboard: {hid}")

    def _toggle_selected_ignore(self):
        if not self.selected_device:
            return
        is_ign = self.config_mgr.toggle_ignore(self.selected_device.instance_id)
        status = "Ignored" if is_ign else "Unignored"
        self.log(f"Device {self.selected_device.name} is now {status}.")
        self.apply_filters()

    def log(self, message: str):
        self.log_text.insert("end", f"> {message}\n")
        self.log_text.see("end")

    def _check_admin_banner(self):
        if is_admin():
            self.admin_badge_var.set("🟢 Administrator Mode")
            self.admin_badge_lbl.configure(foreground=self.accent_green)
        else:
            self.admin_badge_var.set("🟡 Standard User (Run as Admin for Updates)")
            self.admin_badge_lbl.configure(foreground=self.accent_amber)

    def start_scan(self):
        if self.is_scanning:
            return
        self.is_scanning = True
        self.download_status_lbl.configure(text="")
        self.progress_bar.configure(mode="indeterminate")
        self.progress_bar.start(10)
        self.log("Scanning hardware devices via pnputil and Windows CIM...")

        threading.Thread(target=self._run_scan_thread, daemon=True).start()

    def _run_scan_thread(self):
        try:
            devs = DriverScanner.scan_all_devices()
            self.devices = devs
            self.after(0, self._on_scan_complete)
        except Exception as e:
            self.after(0, lambda: self.log(f"Error scanning: {e}"))
            self.after(0, self._stop_progress)

    def _on_scan_complete(self):
        self._stop_progress()
        self.log(f"Scan complete. Detected {len(self.devices)} devices.")
        self.apply_filters()

    def _stop_progress(self):
        self.is_scanning = False
        self.progress_bar.stop()

    def apply_filters(self):
        cat = self.category_var.get()
        search = self.search_var.get().lower().strip()

        filtered = []
        for d in self.devices:
            is_ign = self.config_mgr.is_ignored(d.instance_id)

            if cat == "Ignored":
                if not is_ign:
                    continue
            elif cat == "Errors / Missing":
                if not d.has_problem and d.status.lower() != "error":
                    continue
            elif cat != "All" and cat.lower() not in d.device_class.lower():
                continue

            if search:
                name_match = search in d.name.lower()
                id_match = search in d.matching_device_id.lower()
                prov_match = search in d.provider_name.lower()
                if not (name_match or id_match or prov_match):
                    continue

            filtered.append(d)

        self.filtered_devices = filtered
        self._populate_tree()

    def _populate_tree(self):
        self.tree.delete(*self.tree.get_children())
        for dev in self.filtered_devices:
            is_ign = self.config_mgr.is_ignored(dev.instance_id)

            if is_ign:
                status_text = "🚫 Ignored"
                tag = "ignored"
            elif dev.has_problem:
                status_text = "⚠️ Code " + str(dev.problem_code)
                tag = "problem"
            elif dev.available_update_version:
                status_text = "🔵 Update"
                tag = "update_ready"
            else:
                status_text = "🟢 OK"
                tag = "ok"

            update_text = dev.available_update_version or "—"

            self.tree.insert(
                "",
                "end",
                values=(
                    status_text,
                    dev.name,
                    dev.device_class,
                    dev.current_driver_version,
                    dev.current_driver_date,
                    update_text,
                    dev.provider_name or dev.manufacturer
                ),
                tags=(tag,)
            )

        self.stats_lbl.configure(text=f"{len(self.filtered_devices)} / {len(self.devices)} Devices")

    def on_device_selected(self, event):
        selected_items = self.tree.selection()
        if not selected_items:
            self.selected_device = None
            return
        idx = self.tree.index(selected_items[0])
        if idx < len(self.filtered_devices):
            self.selected_device = self.filtered_devices[idx]
            self.log(f"Selected: {self.selected_device.name} (ID: {self.selected_device.matching_device_id})")

    def start_online_check(self):
        if not self.devices:
            messagebox.showinfo("Scan Required", "Please scan the system first before checking online.")
            return

        self.progress_bar.configure(mode="indeterminate")
        self.progress_bar.start(10)
        self.log("Querying Microsoft Update Catalog for driver updates...")

        targets = [
            d for d in self.devices
            if d.device_class.lower() in ("net", "display", "media", "bluetooth")
            and d.matching_device_id
            and not self.config_mgr.is_ignored(d.instance_id)
        ]

        threading.Thread(target=self._run_online_check_thread, args=(targets,), daemon=True).start()

    def _run_online_check_thread(self, targets: List[DeviceInfo]):
        updates_found = 0
        total = min(len(targets), 15)
        for i, dev in enumerate(targets[:total]):
            self.after(0, lambda d=dev, curr=i+1, tot=total: self.log(f"Checking [{curr}/{tot}] {d.name}..."))
            candidate = DriverFetcher.check_updates_for_device(
                dev.matching_device_id,
                dev.current_driver_version,
                dev.current_driver_date
            )
            if candidate:
                dev.available_update_version = candidate.version
                dev.available_update_date = candidate.date_str
                dev.download_url = candidate.download_url
                dev.update_title = candidate.title
                updates_found += 1
                self.after(0, lambda d=dev, c=candidate: self.log(f"✨ Update found for {d.name}: {c.version} ({c.date_str})"))

        self.after(0, lambda: self._on_online_check_finished(updates_found))

    def _on_online_check_finished(self, count: int):
        self._stop_progress()
        self.log(f"Online update check finished. {count} update(s) found.")
        self.apply_filters()
        if count > 0:
            messagebox.showinfo("Updates Available", f"Found {count} driver update(s) ready to install!")
        else:
            messagebox.showinfo("Up to date", "All checked devices are running the latest certified drivers.")

    def start_backup(self):
        dest_folder = filedialog.askdirectory(title="Select Driver Backup Destination Folder")
        if not dest_folder:
            return

        self.progress_bar.configure(mode="indeterminate")
        self.progress_bar.start(10)
        self.log(f"Backing up all OEM drivers to: {dest_folder}...")

        def _backup_worker():
            ok, msg = DriverBackupManager.create_driver_backup(dest_folder)
            self.after(0, self._stop_progress)
            self.after(0, lambda: self.log(msg))
            if ok:
                self.after(0, lambda: messagebox.showinfo("Backup Successful", msg))
            else:
                self.after(0, lambda: messagebox.showerror("Backup Failed", msg))

        threading.Thread(target=_backup_worker, daemon=True).start()

    def start_restore(self):
        backup_folder = filedialog.askdirectory(title="Select Driver Backup Folder to Restore From")
        if not backup_folder:
            return

        if not messagebox.askyesno("Confirm Restore", "Are you sure you want to reinstall drivers from this backup?"):
            return

        self.progress_bar.configure(mode="indeterminate")
        self.progress_bar.start(10)
        self.log(f"Restoring drivers from: {backup_folder}...")

        def _restore_worker():
            ok, msg = DriverBackupManager.restore_driver_backup(backup_folder)
            self.after(0, self._stop_progress)
            self.after(0, lambda: self.log(msg))
            if ok:
                self.after(0, lambda: messagebox.showinfo("Restore Finished", msg))
            else:
                self.after(0, lambda: messagebox.showerror("Restore Failed", msg))

        threading.Thread(target=_restore_worker, daemon=True).start()

    def update_selected_driver(self):
        if not self.selected_device:
            messagebox.showwarning("Select Device", "Please select a device from the list first.")
            return

        dev = self.selected_device
        if not dev.download_url:
            self.progress_bar.configure(mode="indeterminate")
            self.progress_bar.start(10)
            self.log(f"Searching online update for: {dev.name}...")

            def _search_single():
                candidate = DriverFetcher.check_updates_for_device(
                    dev.matching_device_id,
                    dev.current_driver_version,
                    dev.current_driver_date
                )
                self.after(0, self._stop_progress)
                if candidate:
                    dev.available_update_version = candidate.version
                    dev.available_update_date = candidate.date_str
                    dev.download_url = candidate.download_url
                    dev.update_title = candidate.title
                    self.after(0, self.apply_filters)
                    self.after(0, lambda: self._prompt_install(dev))
                else:
                    self.after(0, lambda: messagebox.showinfo("No Updates", f"No newer drivers found for '{dev.name}'."))

            threading.Thread(target=_search_single, daemon=True).start()
            return

        self._prompt_install(dev)

    def _prompt_install(self, dev: DeviceInfo):
        if not is_admin():
            messagebox.showwarning(
                "Administrator Rights Required",
                "Installing drivers requires Administrator privileges.\nPlease restart this app by right-clicking and selecting 'Run as administrator'."
            )
            return

        confirm = messagebox.askyesno(
            "Install Driver Update",
            f"Device: {dev.name}\n"
            f"Current Version: {dev.current_driver_version}\n"
            f"New Version: {dev.available_update_version}\n\n"
            f"Do you want to download and install this certified driver now?"
        )
        if not confirm:
            return

        # Prepare progress bar for real-time percentage
        self.progress_bar.configure(mode="determinate", maximum=100, value=0)
        self.download_status_lbl.configure(text="Connecting to Microsoft CDN...")
        staging_dir = os.path.join(os.environ.get("TEMP", "C:\\Temp"), "DriverUpdateStage")

        def _on_download_progress(downloaded, total):
            if total > 0:
                pct = (downloaded / total) * 100
                mb_down = downloaded / (1024 * 1024)
                mb_tot = total / (1024 * 1024)
                self.after(0, lambda: self._update_download_ui(pct, mb_down, mb_tot))

        def _install_worker():
            ok, msg = DriverInstaller.update_from_url(
                dev.download_url,
                staging_dir,
                log_callback=lambda m: self.after(0, lambda msg=m: self.log(msg)),
                progress_callback=_on_download_progress
            )
            self.after(0, self._stop_progress)
            self.after(0, lambda: self.download_status_lbl.configure(text=""))
            if ok:
                self.after(0, lambda: messagebox.showinfo("Success", f"{dev.name} updated successfully!\n{msg}"))
                self.after(0, self.start_scan)
            else:
                self.after(0, lambda: messagebox.showerror("Installation Failed", msg))

        threading.Thread(target=_install_worker, daemon=True).start()

    def _update_download_ui(self, pct: float, mb_down: float, mb_tot: float):
        self.progress_bar["value"] = pct
        self.download_status_lbl.configure(
            text=f"⬇️ Downloading: {mb_down:.1f} MB / {mb_tot:.1f} MB ({pct:.1f}%)"
        )

    # ========================================================
    # NEW MODAL DIALOGS (Health Check, Reports, Rollback, Details)
    # ========================================================

    def show_health_check_modal(self):
        """Displays system health check dialog."""
        dlg = tk.Toplevel(self)
        dlg.title("System Health Check")
        dlg.geometry(f"{int(520 * self.scale)}x{int(380 * self.scale)}")
        dlg.configure(bg=self.bg_color)
        dlg.transient(self)
        dlg.grab_set()

        ttk.Label(dlg, text="🏥 System Health Check", font=("Segoe UI", 13, "bold"), foreground="#60a5fa").pack(anchor="w", padx=20, pady=(16, 6))

        health = SafetyManager.check_system_health()

        card = ttk.Frame(dlg, padding=16, style="Card.TFrame")
        card.pack(fill="both", expand=True, padx=20, pady=10)

        # Health overall
        overall_txt = "✅ System is Healthy" if health.get("is_healthy") else "⚠️ Issues / Warnings Detected"
        overall_color = self.accent_green if health.get("is_healthy") else self.accent_amber
        ttk.Label(card, text=f"Overall Status: {overall_txt}", font=("Segoe UI", 11, "bold"), foreground=overall_color).pack(anchor="w", pady=4)

        # Disk space
        disk_txt = "✅ Sufficient Disk Space (> 500MB Free)" if health.get("disk_space_ok") else "❌ Low Free Disk Space"
        ttk.Label(card, text=f"Disk Storage: {disk_txt}").pack(anchor="w", pady=3)

        # Restore points
        rp_txt = "✅ System Restore Points Active" if health.get("restore_points_enabled") else "⚠️ Restore Points Not Detected / Inactive"
        ttk.Label(card, text=f"Restore Points: {rp_txt}").pack(anchor="w", pady=3)

        # Pending reboot
        rb_txt = "⚠️ Reboot Required Before Updating" if health.get("pending_reboot") else "✅ No Pending Reboots"
        ttk.Label(card, text=f"Reboot Status: {rb_txt}").pack(anchor="w", pady=3)

        # Warnings box
        if health.get("warnings"):
            ttk.Label(card, text="Warnings:", font=("Segoe UI", 9, "bold"), foreground=self.accent_amber).pack(anchor="w", pady=(8, 2))
            for w in health["warnings"]:
                ttk.Label(card, text=f" • {w}", foreground=self.text_muted).pack(anchor="w")

        ttk.Button(dlg, text="Close", style="Secondary.TButton", command=dlg.destroy).pack(pady=12)

    def export_report_modal(self):
        """Generates comprehensive HTML report and opens in browser."""
        if not self.devices:
            messagebox.showinfo("Scan Required", "Please scan the system before generating a report.")
            return

        try:
            reporter = ReportManager()
            html_path = reporter.generate_scan_report(self.devices, format="html")
            self.log(f"Report generated: {html_path}")
            webbrowser.open(f"file:///{os.path.abspath(html_path)}")
        except Exception as e:
            messagebox.showerror("Report Error", f"Could not generate report: {e}")

    def show_rollback_modal(self):
        """Shows driver rollback points dialog."""
        dlg = tk.Toplevel(self)
        dlg.title("Driver Rollback Manager")
        dlg.geometry(f"{int(680 * self.scale)}x{int(420 * self.scale)}")
        dlg.configure(bg=self.bg_color)
        dlg.transient(self)
        dlg.grab_set()

        ttk.Label(dlg, text="🔄 Driver Rollback Checkpoints", font=("Segoe UI", 13, "bold"), foreground="#60a5fa").pack(anchor="w", padx=20, pady=(16, 6))

        base_dir = os.path.join(os.path.expanduser("~"), "DriverBackups")
        points = SafetyManager.get_all_rollback_points(base_dir)

        tree_frame = ttk.Frame(dlg, padding=(20, 10))
        tree_frame.pack(fill="both", expand=True)

        cols = ("time", "device", "old_ver", "new_ver")
        rb_tree = ttk.Treeview(tree_frame, columns=cols, show="headings", height=8)
        rb_tree.heading("time", text="Timestamp")
        rb_tree.heading("device", text="Device Name")
        rb_tree.heading("old_ver", text="Previous Version")
        rb_tree.heading("new_ver", text="Updated Version")

        rb_tree.column("time", width=140)
        rb_tree.column("device", width=220)
        rb_tree.column("old_ver", width=110)
        rb_tree.column("new_ver", width=110)

        for p in points:
            rb_tree.insert("", "end", values=(
                p.get("timestamp", ""),
                p.get("device_name", ""),
                p.get("old_driver_version", ""),
                p.get("new_driver_version", "")
            ))

        rb_tree.pack(fill="both", expand=True)

        btn_bar = ttk.Frame(dlg, padding=12)
        btn_bar.pack(fill="x")

        def _do_rollback():
            sel = rb_tree.selection()
            if not sel:
                messagebox.showwarning("Select Checkpoint", "Please select a rollback point first.")
                return
            idx = rb_tree.index(sel[0])
            if idx < len(points):
                target_folder = points[idx].get("folder_path")
                if messagebox.askyesno("Confirm Rollback", f"Restore previous driver for '{points[idx].get('device_name')}'?"):
                    ok, msg = SafetyManager.execute_rollback(target_folder)
                    if ok:
                        messagebox.showinfo("Rollback Complete", msg)
                        dlg.destroy()
                    else:
                        messagebox.showerror("Rollback Failed", msg)

        ttk.Button(btn_bar, text="Restore Selected Driver", style="Primary.TButton", command=_do_rollback).pack(side="left", padx=6)
        ttk.Button(btn_bar, text="Close", style="Secondary.TButton", command=dlg.destroy).pack(side="right", padx=6)

    def show_schedule_modal(self):
        """Shows automated task scheduling options."""
        dlg = tk.Toplevel(self)
        dlg.title("Automated Driver Scans Scheduler")
        dlg.geometry(f"{int(540 * self.scale)}x{int(360 * self.scale)}")
        dlg.configure(bg=self.bg_color)
        dlg.transient(self)
        dlg.grab_set()

        ttk.Label(dlg, text="⏰ Automated Driver Scan Schedule", font=("Segoe UI", 13, "bold"), foreground="#60a5fa").pack(anchor="w", padx=20, pady=(16, 6))

        card = ttk.Frame(dlg, padding=16, style="Card.TFrame")
        card.pack(fill="both", expand=True, padx=20, pady=10)

        tasks = SchedulerManager.list_driver_tasks()
        if tasks:
            ttk.Label(card, text="Active Scheduled Tasks:", font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=4)
            for t in tasks:
                ttk.Label(card, text=f" • {t.get('TaskName')} (Status: {t.get('Status')})", foreground=self.accent_green).pack(anchor="w")
        else:
            ttk.Label(card, text="No automated scan schedule is currently active.", foreground=self.text_muted).pack(anchor="w", pady=6)

        ttk.Label(card, text="Create a daily background scan using Windows Task Scheduler:").pack(anchor="w", pady=(12, 4))

        time_frame = ttk.Frame(card)
        time_frame.pack(anchor="w", pady=4)
        ttk.Label(time_frame, text="Daily Time (HH:MM): ").pack(side="left")
        time_var = tk.StringVar(value="09:00")
        time_ent = tk.Entry(time_frame, textvariable=time_var, width=8, bg=self.card_light, fg=self.text_color, insertbackground="white")
        time_ent.pack(side="left")

        def _create_task():
            ok, msg = SchedulerManager.create_daily_scan_task(time_str=time_var.get())
            if ok:
                messagebox.showinfo("Schedule Created", f"Task scheduled successfully!\n{msg}")
                dlg.destroy()
            else:
                messagebox.showerror("Error", msg)

        ttk.Button(card, text="📅 Set Daily Scheduled Scan", style="Primary.TButton", command=_create_task).pack(anchor="w", pady=12)

        ttk.Button(dlg, text="Close", style="Secondary.TButton", command=dlg.destroy).pack(pady=10)

    def show_device_details_modal(self):
        """Displays in-depth hardware properties modal for selected device."""
        if not self.selected_device:
            messagebox.showinfo("Select Device", "Please select a device to inspect properties.")
            return

        dev = self.selected_device
        dlg = tk.Toplevel(self)
        dlg.title(f"Device Details: {dev.name}")
        dlg.geometry(f"{int(640 * self.scale)}x{int(520 * self.scale)}")
        dlg.configure(bg=self.bg_color)
        dlg.transient(self)
        dlg.grab_set()

        ttk.Label(dlg, text=dev.name, font=("Segoe UI", 13, "bold"), foreground="#60a5fa").pack(anchor="w", padx=20, pady=(16, 4))

        card = ttk.Frame(dlg, padding=16, style="Card.TFrame")
        card.pack(fill="both", expand=True, padx=20, pady=10)

        def _add_row(label, val):
            f = ttk.Frame(card)
            f.pack(fill="x", pady=3)
            ttk.Label(f, text=f"{label}:", width=18, font=("Segoe UI", 9, "bold"), foreground=self.text_muted).pack(side="left")
            val_lbl = tk.Entry(f, bg=self.card_light, fg=self.text_color, relief="flat", font=("Segoe UI", 9))
            val_lbl.insert(0, str(val))
            val_lbl.configure(state="readonly")
            val_lbl.pack(side="left", fill="x", expand=True)

        _add_row("Class / Category", dev.device_class)
        _add_row("Driver Version", dev.current_driver_version)
        _add_row("Driver Date", dev.current_driver_date)
        _add_row("Provider", dev.provider_name or dev.manufacturer)
        _add_row("Matching ID", dev.matching_device_id)
        _add_row("Instance ID", dev.instance_id)

        status_desc = "Normal (Started)" if not dev.has_problem else f"Problem Code {dev.problem_code}"
        _add_row("Device Status", status_desc)

        # Hardware IDs box
        ttk.Label(card, text="Compatible Hardware IDs:", font=("Segoe UI", 9, "bold"), foreground=self.text_muted).pack(anchor="w", pady=(8, 4))
        hid_box = tk.Text(card, height=4, bg=self.card_light, fg=self.text_color, font=("Consolas", 8), relief="flat")
        for hid in dev.hardware_ids:
            hid_box.insert("end", f"{hid}\n")
        hid_box.configure(state="disabled")
        hid_box.pack(fill="x")

        # Action bar
        btn_bar = ttk.Frame(dlg, padding=(20, 10))
        btn_bar.pack(fill="x")

        is_ign = self.config_mgr.is_ignored(dev.instance_id)
        ign_text = "✅ Include in Updates" if is_ign else "🚫 Ignore / Exclude Device"

        def _toggle_ign():
            self.config_mgr.toggle_ignore(dev.instance_id)
            self.apply_filters()
            dlg.destroy()

        ttk.Button(btn_bar, text=ign_text, style="Secondary.TButton", command=_toggle_ign).pack(side="left", padx=4)
        ttk.Button(btn_bar, text="Close", style="Primary.TButton", command=dlg.destroy).pack(side="right", padx=4)

    def open_device_manager(self):
        try:
            subprocess.Popen(["devmgmt.msc"], shell=True)
        except Exception as e:
            self.log(f"Could not open Device Manager: {e}")


def launch_gui():
    enable_high_dpi_awareness()
    app = DriverUpdaterApp()
    app.mainloop()


if __name__ == "__main__":
    launch_gui()
