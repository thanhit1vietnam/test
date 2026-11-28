import os
import sys
import csv
import time
import ctypes
import platform
import tempfile
import threading
import subprocess
from datetime import datetime
import psutil
import customtkinter as ctk
from tkinter import messagebox, filedialog

# =====================================================================
# CẤU HÌNH GIAO DIỆN MẶC ĐỊNH
# =====================================================================
ctk.set_appearance_mode("Light")
ctk.set_default_color_theme("blue")


def is_admin() -> bool:
    """Kiểm tra ứng dụng có đang chạy với quyền Administrator trên Windows không."""
    if platform.system() != "Windows":
        return False
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def request_admin_elevation():
    """Tự động bật cửa sổ UAC xin quyền Administrator khi khởi chạy."""
    if platform.system() != "Windows" or is_admin():
        return False
    try:
        if getattr(sys, "frozen", False):
            # Đang chạy từ file .exe đã đóng gói
            executable = sys.executable
            params = " ".join(f'"{arg}"' for arg in sys.argv[1:])
        else:
            # Đang chạy từ file .py
            executable = sys.executable
            script = os.path.abspath(sys.argv[0])
            params = f'"{script}" ' + " ".join(f'"{arg}"' for arg in sys.argv[1:])

        ret = ctypes.windll.shell32.ShellExecuteW(
            None, "runas", executable, params, None, 1
        )
        return ret > 32
    except Exception:
        return False


class PCTechToolApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.admin_mode = is_admin()
        admin_tag = " [Administrator]" if self.admin_mode else " [User - Hạn chế]"
        self.title(f"PC Tech Tool Pro v2.0 - Công Cụ Kỹ Thuật Máy Tính{admin_tag}")
        self.geometry("1180x740")
        self.minsize(1000, 640)

        self.current_process = None
        self.stop_flag = False
        self.last_net_io = psutil.net_io_counters()
        self.last_net_time = time.perf_counter()
        self.hardware_report_rows = []

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()
        self._build_main_area()

        self.show_frame("sysinfo")
        self.update_realtime_stats()

    # =====================================================================
    # SIDEBAR & KHUNG CHÍNH
    # =====================================================================
    def _build_sidebar(self):
        self.sidebar = ctk.CTkFrame(self, width=240, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_rowconfigure(10, weight=1)

        logo = ctk.CTkLabel(
            self.sidebar,
            text="PC TECH TOOL\nPRO v2.0",
            font=ctk.CTkFont(size=20, weight="bold"),
        )
        logo.grid(row=0, column=0, padx=20, pady=(20, 6))

        status_color = "#10B981" if self.admin_mode else "#F59E0B"
        status_text = "● Quyền Administrator" if self.admin_mode else "● Chưa có quyền Admin"
        self.lbl_admin = ctk.CTkLabel(
            self.sidebar,
            text=status_text,
            text_color=status_color,
            font=ctk.CTkFont(size=12, weight="bold"),
        )
        self.lbl_admin.grid(row=1, column=0, padx=12, pady=(0, 14))

        self.nav_buttons = {}
        menu_items = [
            ("sysinfo", "🖥  Xem Cấu Hình Máy"),
            ("license", "🔑  Key Win/Office & Quét Crack"),
            ("diskbench", "⚡  Đo Tốc Độ Ổ Đĩa"),
            ("repair", "🛠  Sửa Lỗi Windows"),
            ("optimize", "🚀  Tối Ưu, CPU & Đổi DNS"),
            ("apps", "📦  Tải Ứng Dụng (Winget)"),
        ]

        for idx, (key, text) in enumerate(menu_items, start=2):
            btn = ctk.CTkButton(
                self.sidebar,
                text=text,
                anchor="w",
                height=42,
                font=ctk.CTkFont(size=13, weight="bold"),
                fg_color="transparent",
                text_color=("gray10", "gray90"),
                hover_color=("gray78", "gray25"),
                command=lambda k=key: self.show_frame(k),
            )
            btn.grid(row=idx, column=0, padx=12, pady=4, sticky="ew")
            self.nav_buttons[key] = btn

        # Nút đổi giao diện Sáng / Tối ở đáy Sidebar
        theme_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        theme_frame.grid(row=11, column=0, padx=12, pady=(10, 16), sticky="ew")

        ctk.CTkLabel(theme_frame, text="Giao diện:", font=ctk.CTkFont(size=12)).pack(
            side="left", padx=(4, 8)
        )
        self.theme_menu = ctk.CTkOptionMenu(
            theme_frame,
            values=["Light", "Dark", "System"],
            width=110,
            command=ctk.set_appearance_mode,
        )
        self.theme_menu.set("Light")
        self.theme_menu.pack(side="right")

    def _build_main_area(self):
        self.main_container = ctk.CTkFrame(self, fg_color="transparent")
        self.main_container.grid(row=0, column=1, sticky="nsew", padx=15, pady=15)
        self.main_container.grid_rowconfigure(0, weight=1)
        self.main_container.grid_columnconfigure(0, weight=1)

        self.frames = {}
        self.build_sysinfo_frame()
        self.build_license_frame()
        self.build_diskbench_frame()
        self.build_repair_frame()
        self.build_optimize_frame()
        self.build_apps_frame()

        # Thanh tiêu đề Log + nút Dừng / Xóa Log / Copy Log
        log_header = ctk.CTkFrame(self.main_container, fg_color="transparent")
        log_header.grid(row=1, column=0, sticky="ew", pady=(10, 2))

        ctk.CTkLabel(
            log_header,
            text="Nhật ký hoạt động (Console Log)",
            font=ctk.CTkFont(size=12, weight="bold"),
        ).pack(side="left")

        ctk.CTkButton(
            log_header,
            text="Xóa Log",
            width=75,
            height=26,
            fg_color="gray50",
            command=lambda: self.log_box.delete("1.0", "end"),
        ).pack(side="right", padx=(6, 0))

        ctk.CTkButton(
            log_header,
            text="Sao chép Log",
            width=95,
            height=26,
            fg_color="gray40",
            command=self.copy_log,
        ).pack(side="right", padx=(6, 0))

        self.btn_stop = ctk.CTkButton(
            log_header,
            text="■ Dừng tác vụ",
            width=105,
            height=26,
            fg_color="#DC2626",
            hover_color="#B91C1C",
            command=self.stop_current_task,
        )
        self.btn_stop.pack(side="right")

        self.log_box = ctk.CTkTextbox(
            self.main_container, height=145, font=("Consolas", 11)
        )
        self.log_box.grid(row=2, column=0, sticky="ew", pady=(2, 0))

        if self.admin_mode:
            self.log("Hệ thống sẵn sàng (Đang chạy với quyền Administrator).")
        else:
            self.log(
                "CẢNH BÁO: Đang chạy không có quyền Administrator. Một số lệnh sửa lỗi/đổi DNS có thể bị từ chối."
            )

    # =====================================================================
    # TIỆN ÍCH LOG & CHẠY LỆNH AN TOÀN ĐA LUỒNG (THREAD-SAFE)
    # =====================================================================
    def log(self, message: str):
        """Ghi log an toàn từ bất kỳ luồng nào."""
        timestamp = time.strftime("%H:%M:%S")
        line = f"[{timestamp}] {message}\n"

        def _append():
            self.log_box.insert("end", line)
            self.log_box.see("end")

        if threading.current_thread() is threading.main_thread():
            _append()
        else:
            self.after(0, _append)

    def copy_log(self):
        text = self.log_box.get("1.0", "end").strip()
        self.clipboard_clear()
        self.clipboard_append(text)
        self.log("Đã sao chép nhật ký vào Clipboard.")

    def stop_current_task(self):
        self.stop_flag = True
        if self.current_process and self.current_process.poll() is None:
            try:
                self.current_process.terminate()
                self.log("Đã gửi tín hiệu dừng tác vụ đang chạy.")
            except Exception as e:
                self.log(f"Không thể dừng tác vụ: {e}")
        else:
            self.log("Không có tác vụ nền nào đang chạy.")

    def _creation_flags(self):
        return subprocess.CREATE_NO_WINDOW if platform.system() == "Windows" else 0

    def run_cmd_async(self, cmd: str, title: str = "Đang thực thi..."):
        def task():
            self.stop_flag = False
            self.log(f"▶ Bắt đầu: {title}")
            try:
                proc = subprocess.Popen(
                    cmd,
                    shell=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding="utf-8",
                    errors="ignore",
                    creationflags=self._creation_flags(),
                )
                self.current_process = proc
                if proc.stdout:
                    for line in proc.stdout:
                        if self.stop_flag:
                            break
                        clean = line.strip()
                        if clean:
                            self.log(clean)
                proc.wait()
                self.current_process = None
                if self.stop_flag:
                    self.log(f"■ Đã dừng: {title}")
                else:
                    self.log(f"✔ Hoàn tất: {title} (Mã thoát: {proc.returncode})")
            except Exception as e:
                self.current_process = None
                self.log(f"✖ Lỗi khi chạy '{title}': {e}")

        threading.Thread(target=task, daemon=True).start()

    def show_frame(self, key: str):
        for k, f in self.frames.items():
            f.grid_forget()
            self.nav_buttons[k].configure(fg_color="transparent")
        self.frames[key].grid(row=0, column=0, sticky="nsew")
        self.nav_buttons[key].configure(fg_color=("gray82", "gray28"))

    # =====================================================================
    # 1. XEM CẤU HÌNH & GIÁM SÁT REALTIME
    # =====================================================================
    def build_sysinfo_frame(self):
        frame = ctk.CTkScrollableFrame(
            self.main_container, label_text="Xem Cấu Hình & Giám Sát Hệ Thống"
        )
        self.frames["sysinfo"] = frame

        # 4 thẻ thông số realtime
        stats_row = ctk.CTkFrame(frame, fg_color="transparent")
        stats_row.pack(fill="x", padx=6, pady=8)
        stats_row.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self.card_cpu, self.lbl_cpu, self.bar_cpu = self._create_stat_card(
            stats_row, 0, "CPU", "#10B981"
        )
        self.card_ram, self.lbl_ram, self.bar_ram = self._create_stat_card(
            stats_row, 1, "RAM", "#3B82F6"
        )
        self.card_disk, self.lbl_disk, self.bar_disk = self._create_stat_card(
            stats_row, 2, "Ổ Đĩa C:", "#F59E0B"
        )
        self.card_net, self.lbl_net, self.bar_net = self._create_stat_card(
            stats_row, 3, "Mạng (KB/s)", "#8B5CF6"
        )

        # Thanh nút chức năng
        action_bar = ctk.CTkFrame(frame, fg_color="transparent")
        action_bar.pack(fill="x", padx=8, pady=(4, 8))

        ctk.CTkButton(
            action_bar, text="↻ Quét Lại", width=110, command=self.load_hardware_info
        ).pack(side="left", padx=4)
        ctk.CTkButton(
            action_bar,
            text="📋 Sao Chép",
            width=110,
            fg_color="gray45",
            command=self.copy_sysinfo,
        ).pack(side="left", padx=4)
        ctk.CTkButton(
            action_bar,
            text="📄 Xuất CSV",
            width=110,
            fg_color="#059669",
            hover_color="#047857",
            command=self.export_sysinfo_csv,
        ).pack(side="left", padx=4)
        ctk.CTkButton(
            action_bar,
            text="📝 Xuất TXT",
            width=110,
            fg_color="#2563EB",
            hover_color="#1D4ED8",
            command=self.export_sysinfo_txt,
        ).pack(side="left", padx=4)

        self.sys_text = ctk.CTkTextbox(frame, height=310, font=("Consolas", 12))
        self.sys_text.pack(fill="both", expand=True, padx=8, pady=4)

        self.load_hardware_info()

    def _create_stat_card(self, parent, col, title, accent):
        card = ctk.CTkFrame(parent, corner_radius=10)
        card.grid(row=0, column=col, padx=5, sticky="ew")
        ctk.CTkLabel(
            card, text=title, font=ctk.CTkFont(size=12, weight="bold"), text_color="gray50"
        ).pack(pady=(8, 2))
        val_lbl = ctk.CTkLabel(
            card, text="--", font=ctk.CTkFont(size=15, weight="bold")
        )
        val_lbl.pack(pady=2)
        bar = ctk.CTkProgressBar(card, height=8, progress_color=accent)
        bar.set(0)
        bar.pack(fill="x", padx=12, pady=(4, 10))
        return card, val_lbl, bar

    def update_realtime_stats(self):
        try:
            cpu = psutil.cpu_percent(interval=None)
            ram = psutil.virtual_memory()
            disk_path = "C:\\" if platform.system() == "Windows" else "/"
            disk = psutil.disk_usage(disk_path)

            now = time.perf_counter()
            net = psutil.net_io_counters()
            dt = max(now - self.last_net_time, 0.1)
            kb_s = ((net.bytes_sent - self.last_net_io.bytes_sent) + (net.bytes_recv - self.last_net_io.bytes_recv)) / 1024 / dt
            self.last_net_io = net
            self.last_net_time = now

            self.lbl_cpu.configure(text=f"{cpu:.1f}%")
            self.bar_cpu.set(min(cpu / 100.0, 1.0))

            self.lbl_ram.configure(
                text=f"{ram.percent:.1f}% ({ram.used / (1024**3):.1f}/{ram.total / (1024**3):.1f} GB)"
            )
            self.bar_ram.set(min(ram.percent / 100.0, 1.0))

            self.lbl_disk.configure(
                text=f"{disk.percent:.1f}% (Trống {disk.free / (1024**3):.1f} GB)"
            )
            self.bar_disk.set(min(disk.percent / 100.0, 1.0))

            self.lbl_net.configure(text=f"{kb_s:.1f} KB/s")
            self.bar_net.set(min(kb_s / 5000.0, 1.0))
        except Exception:
            pass
        self.after(2000, self.update_realtime_stats)

    def load_hardware_info(self):
        def task():
            rows = [
                ("Tên máy tính", platform.node()),
                ("Hệ điều hành", f"{platform.system()} {platform.release()} (Build {platform.version()})"),
                ("Vi xử lý (CPU)", platform.processor() or "Không xác định"),
                ("Số nhân / luồng", f"{psutil.cpu_count(logical=False)} nhân / {psutil.cpu_count(logical=True)} luồng"),
                ("Tổng RAM", f"{psutil.virtual_memory().total / (1024**3):.2f} GB"),
            ]

            if platform.system() == "Windows":
                ps_cmd = (
                    'powershell -NoProfile -Command "'
                    '$cs = Get-CimInstance Win32_ComputerSystem; '
                    '$mb = Get-CimInstance Win32_BaseBoard; '
                    '$bios = Get-CimInstance Win32_BIOS; '
                    '$cpu = (Get-CimInstance Win32_Processor | Select-Object -First 1).Name; '
                    '$gpu = (Get-CimInstance Win32_VideoController).Name -join \', \'; '
                    '$uuid = (Get-CimInstance Win32_ComputerSystemProduct).UUID; '
                    'Write-Output (\'CPU_NAME|\' + $cpu); '
                    'Write-Output (\'MODEL|\' + $cs.Manufacturer + \' \' + $cs.Model); '
                    'Write-Output (\'MAINBOARD|\' + $mb.Manufacturer + \' \' + $mb.Product); '
                    'Write-Output (\'BIOS|\' + $bios.Manufacturer + \' - \' + $bios.SMBIOSBIOSVersion); '
                    'Write-Output (\'SERIAL|\' + $bios.SerialNumber); '
                    'Write-Output (\'UUID|\' + $uuid); '
                    'Write-Output (\'GPU|\' + $gpu)"'
                )
                try:
                    out = subprocess.check_output(
                        ps_cmd,
                        shell=True,
                        text=True,
                        encoding="utf-8",
                        errors="ignore",
                        creationflags=self._creation_flags(),
                    )
                    mapping = {
                        "CPU_NAME": "Tên CPU chi tiết",
                        "MODEL": "Hãng / Model máy",
                        "MAINBOARD": "Bo mạch chủ (Mainboard)",
                        "BIOS": "BIOS / UEFI",
                        "SERIAL": "Service Tag / Serial",
                        "UUID": "UUID Hệ thống",
                        "GPU": "Card đồ họa (GPU)",
                    }
                    for line in out.strip().splitlines():
                        if "|" in line:
                            k, v = line.split("|", 1)
                            if k in mapping and v.strip():
                                rows.append((mapping[k], v.strip()))
                except Exception as e:
                    rows.append(("Lỗi WMI/CIM", str(e)))

            lines = [f"{k:<26}: {v}" for k, v in rows]
            lines.append("-" * 64)
            lines.append("DANH SÁCH PHÂN VÙNG Ổ ĐĨA:")
            for part in psutil.disk_partitions():
                try:
                    u = psutil.disk_usage(part.mountpoint)
                    disk_line = (
                        f"  {part.device:<6} ({part.fstype:<5}) | "
                        f"Tổng: {u.total/(1024**3):>6.1f} GB | "
                        f"Đã dùng: {u.used/(1024**3):>6.1f} GB ({u.percent:>4.1f}%) | "
                        f"Trống: {u.free/(1024**3):>6.1f} GB"
                    )
                    lines.append(disk_line)
                    rows.append((f"Ổ đĩa {part.device}", disk_line.strip()))
                except PermissionError:
                    continue

            self.hardware_report_rows = rows
            result = "\n".join(lines)
            self.after(
                0,
                lambda: (
                    self.sys_text.delete("1.0", "end"),
                    self.sys_text.insert("1.0", result),
                ),
            )

        threading.Thread(target=task, daemon=True).start()

    def copy_sysinfo(self):
        text = self.sys_text.get("1.0", "end").strip()
        self.clipboard_clear()
        self.clipboard_append(text)
        self.log("Đã sao chép thông tin cấu hình máy vào Clipboard.")

    def export_sysinfo_txt(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text File", "*.txt")],
            initialfile=f"CauHinh_{platform.node()}_{datetime.now().strftime('%Y%m%d')}.txt",
        )
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self.sys_text.get("1.0", "end"))
            self.log(f"Đã xuất báo cáo cấu hình ra: {path}")

    def export_sysinfo_csv(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV File", "*.csv")],
            initialfile=f"CauHinh_{platform.node()}_{datetime.now().strftime('%Y%m%d')}.csv",
        )
        if path:
            with open(path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow(["Hạng mục", "Thông số"])
                writer.writerows(self.hardware_report_rows)
            self.log(f"Đã xuất báo cáo CSV ra: {path}")

    # =====================================================================
    # 2. KIỂM TRA BẢN QUYỀN WIN/OFFICE & QUÉT DẤU VẾT CRACK
    # =====================================================================
    def build_license_frame(self):
        frame = ctk.CTkScrollableFrame(
            self.main_container, label_text="Kiểm Tra Bản Quyền Windows/Office & Quét Dấu Vết Crack"
        )
        self.frames["license"] = frame

        btn_frame = ctk.CTkFrame(frame, fg_color="transparent")
        btn_frame.pack(fill="x", padx=10, pady=10)
        btn_frame.grid_columnconfigure((0, 1, 2), weight=1)

        buttons = [
            ("Kiểm Tra Windows (SLMGR /dli)", lambda: self.run_cmd_async("cscript //nologo C:\\Windows\\System32\\slmgr.vbs /dli", "Kiểm tra Windows License")),
            ("Kiểm Tra Hạn Kích Hoạt (/xpr)", lambda: self.run_cmd_async("cscript //nologo C:\\Windows\\System32\\slmgr.vbs /xpr", "Kiểm tra hạn kích hoạt")),
            ("Đọc Key OEM Trong BIOS", lambda: self.run_cmd_async('powershell -NoProfile -Command "(Get-CimInstance -query \'select * from SoftwareLicensingService\').OA3xOriginalProductKey"', "Đọc Key OEM BIOS")),
            ("Kiểm Tra Office License", self.check_office_license),
            ("Kiểm Tra File Hosts", lambda: self.run_cmd_async("type C:\\Windows\\System32\\drivers\\etc\\hosts", "Đọc file Hosts")),
            ("🔍 Quét Dấu Vết Crack (KMS/IFEO)", self.scan_crack_traces),
        ]

        for idx, (label, cmd) in enumerate(buttons):
            r, c = divmod(idx, 3)
            ctk.CTkButton(btn_frame, text=label, height=42, command=cmd).grid(
                row=r, column=c, padx=6, pady=6, sticky="ew"
            )

        self.crack_text = ctk.CTkTextbox(frame, height=220, font=("Consolas", 11))
        self.crack_text.pack(fill="both", expand=True, padx=10, pady=8)
        self.crack_text.insert(
            "1.0",
            "Nhấn 'Quét Dấu Vết Crack' để kiểm tra: máy chủ KMS giả lập, tệp Ohook (sppc.dll), "
            "Debugger IFEO, thư mục KMSpico/MAS và các dòng chặn máy chủ bản quyền trong file Hosts.",
        )

    def check_office_license(self):
        paths = [
            r"C:\Program Files\Microsoft Office\Office16\OSPP.VBS",
            r"C:\Program Files (x86)\Microsoft Office\Office16\OSPP.VBS",
            r"C:\Program Files\Microsoft Office\Office15\OSPP.VBS",
        ]
        for p in paths:
            if os.path.exists(p):
                self.run_cmd_async(f'cscript //nologo "{p}" /dstatus', "Kiểm tra Office License")
                return
        self.log("Không tìm thấy tệp OSPP.VBS của Office 2013/2016/2019/2021/365.")

    def scan_crack_traces(self):
        def task():
            self.log("Đang quét dấu vết Crack Windows & Office...")
            report = []

            # 1. Kiểm tra file Hosts
            hosts_path = r"C:\Windows\System32\drivers\etc\hosts"
            suspicious_hosts = []
            if os.path.exists(hosts_path):
                try:
                    with open(hosts_path, "r", encoding="utf-8", errors="ignore") as f:
                        for line in f:
                            s = line.strip().lower()
                            if s and not s.startswith("#") and any(
                                k in s for k in ("kms", "microsoft", "licensing", "adobe", "activation")
                            ):
                                suspicious_hosts.append(line.strip())
                except Exception:
                    pass
            report.append(
                f"[{'CẢNH BÁO' if suspicious_hosts else 'SẠCH'}] File Hosts: "
                + (f"Phát hiện {len(suspicious_hosts)} dòng đáng ngờ" if suspicious_hosts else "Không phát hiện chặn máy chủ bản quyền")
            )

            # 2. Kiểm tra tệp Ohook Office
            ohook_paths = [
                r"C:\Program Files\Microsoft Office\root\vfs\System\sppc.dll",
                r"C:\Program Files (x86)\Microsoft Office\root\vfs\System\sppc.dll",
                r"C:\Program Files\Microsoft Office\root\vfs\System\sppcs.dll",
            ]
            found_ohook = [p for p in ohook_paths if os.path.exists(p)]
            report.append(
                f"[{'CẢNH BÁO' if found_ohook else 'SẠCH'}] Ohook Office (sppc.dll): "
                + (", ".join(found_ohook) if found_ohook else "Không phát hiện")
            )

            # 3. Kiểm tra thư mục KMS phổ biến
            crack_dirs = [
                r"C:\Program Files\KMSpico",
                r"C:\ProgramData\KMSAuto",
                r"C:\ProgramData\KMSAutoS",
                r"C:\Windows\SECOH-QAD.exe",
            ]
            found_dirs = [d for d in crack_dirs if os.path.exists(d)]
            report.append(
                f"[{'CẢNH BÁO' if found_dirs else 'SẠCH'}] Thư mục/Tệp KMS: "
                + (", ".join(found_dirs) if found_dirs else "Không phát hiện")
            )

            # 4. Kiểm tra máy chủ KMS trong Registry qua PowerShell
            if platform.system() == "Windows":
                ps = (
                    'powershell -NoProfile -Command "'
                    '$kms = (Get-ItemProperty -Path \'HKLM:\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\SoftwareProtectionPlatform\' -ErrorAction SilentlyContinue).KeyManagementServiceName; '
                    'if ($kms) { Write-Output $kms } else { Write-Output \'NONE\' }"'
                )
                try:
                    kms_out = subprocess.check_output(
                        ps, shell=True, text=True, encoding="utf-8", errors="ignore",
                        creationflags=self._creation_flags()
                    ).strip()
                    if kms_out and kms_out != "NONE":
                        report.append(f"[CẢNH BÁO] Máy chủ KMS đang cấu hình: {kms_out}")
                    else:
                        report.append("[SẠCH] Máy chủ KMS giả lập: Không phát hiện")
                except Exception:
                    report.append("[THÔNG TIN] Không thể truy vấn Registry KMS.")

            text = "\n".join(report)
            self.after(
                0,
                lambda: (
                    self.crack_text.delete("1.0", "end"),
                    self.crack_text.insert("1.0", text),
                ),
            )
            self.log("Hoàn tất quét dấu vết Crack.")

        threading.Thread(target=task, daemon=True).start()

    # =====================================================================
    # 3. ĐO TỐC ĐỘ Ổ ĐĨA (KHẮC PHỤC LỖI RAM CACHE BẰNG NO_BUFFERING API)
    # =====================================================================
    def build_diskbench_frame(self):
        frame = ctk.CTkFrame(self.main_container)
        self.frames["diskbench"] = frame

        ctk.CTkLabel(
            frame,
            text="Đo Tốc Độ Đọc / Ghi Tuần Tự Ổ Đĩa (SEQ1M - Bỏ Qua RAM Cache)",
            font=ctk.CTkFont(size=17, weight="bold"),
        ).pack(pady=(15, 8))

        ctrl = ctk.CTkFrame(frame, fg_color="transparent")
        ctrl.pack(pady=8)

        drives = [p.device for p in psutil.disk_partitions() if os.path.exists(p.mountpoint)]
        self.drive_var = ctk.StringVar(value=drives[0] if drives else "C:\\")
        ctk.CTkOptionMenu(ctrl, values=drives or ["C:\\"], variable=self.drive_var, width=110).pack(
            side="left", padx=6
        )

        self.bench_size_var = ctk.StringVar(value="256 MB")
        ctk.CTkOptionMenu(
            ctrl, values=["128 MB", "256 MB", "512 MB", "1024 MB"], variable=self.bench_size_var, width=110
        ).pack(side="left", padx=6)

        self.btn_bench = ctk.CTkButton(
            ctrl, text="▶ Bắt Đầu Đo", width=130, command=self.run_disk_bench
        )
        self.btn_bench.pack(side="left", padx=6)

        self.bench_progress = ctk.CTkProgressBar(frame, width=520, height=12)
        self.bench_progress.set(0)
        self.bench_progress.pack(pady=10)

        res_box = ctk.CTkFrame(frame, corner_radius=12)
        res_box.pack(fill="x", padx=40, pady=15)
        res_box.grid_columnconfigure((0, 1), weight=1)

        self.lbl_read_speed = ctk.CTkLabel(
            res_box, text="Tốc độ ĐỌC\n-- MB/s", font=ctk.CTkFont(size=22, weight="bold"), text_color="#2563EB"
        )
        self.lbl_read_speed.grid(row=0, column=0, pady=24)

        self.lbl_write_speed = ctk.CTkLabel(
            res_box, text="Tốc độ GHI\n-- MB/s", font=ctk.CTkFont(size=22, weight="bold"), text_color="#D97706"
        )
        self.lbl_write_speed.grid(row=0, column=1, pady=24)

        ctk.CTkLabel(
            frame,
            text="Lưu ý: Trên Windows, bài đo sử dụng cờ FILE_FLAG_NO_BUFFERING & WRITE_THROUGH để đọc/ghi trực tiếp vào ổ đĩa, tránh tốc độ ảo từ RAM Cache.",
            font=ctk.CTkFont(size=11),
            text_color="gray50",
            wraplength=700,
        ).pack(pady=6)

    def _get_writable_test_path(self, drive: str) -> str:
        """Chọn vị trí ghi file test an toàn (ưu tiên gốc ổ, nếu bị chặn quyền thì dùng thư mục Temp)."""
        root_candidate = os.path.join(drive, "pctech_bench_temp.bin")
        try:
            with open(root_candidate, "wb") as f:
                f.write(b"0")
            os.remove(root_candidate)
            return root_candidate
        except PermissionError:
            return os.path.join(tempfile.gettempdir(), "pctech_bench_temp.bin")

    def _windows_unbuffered_bench(self, test_file: str, size_mb: int):
        """Đo tốc độ Đọc/Ghi trực tiếp không qua RAM Cache bằng Win32 CreateFileW."""
        kernel32 = ctypes.windll.kernel32
        GENERIC_READ = 0x80000000
        GENERIC_WRITE = 0x40000000
        CREATE_ALWAYS = 2
        OPEN_EXISTING = 3
        FILE_FLAG_NO_BUFFERING = 0x20000000
        FILE_FLAG_WRITE_THROUGH = 0x80000000
        INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value

        block_size = 1024 * 1024  # 1 MB (bội số của sector 4096 bytes)
        # Cấp phát bộ nhớ căn chỉnh trang (VirtualAlloc) cho FILE_FLAG_NO_BUFFERING
        MEM_COMMIT_RESERVE = 0x3000
        PAGE_READWRITE = 0x04
        MEM_RELEASE = 0x8000

        kernel32.VirtualAlloc.restype = ctypes.c_void_p
        kernel32.CreateFileW.restype = ctypes.c_void_p
        buf = kernel32.VirtualAlloc(None, block_size, MEM_COMMIT_RESERVE, PAGE_READWRITE)
        if not buf:
            raise OSError("Không thể cấp phát bộ nhớ đệm căn chỉnh trang.")

        try:
            # Điền dữ liệu ngẫu nhiên vào buffer
            raw = os.urandom(block_size)
            ctypes.memmove(buf, raw, block_size)
            written = ctypes.c_ulong(0)

            # --- ĐO TỐC ĐỘ GHI ---
            h_write = kernel32.CreateFileW(
                test_file,
                GENERIC_WRITE,
                0,
                None,
                CREATE_ALWAYS,
                FILE_FLAG_NO_BUFFERING | FILE_FLAG_WRITE_THROUGH,
                None,
            )
            if h_write == INVALID_HANDLE_VALUE:
                raise OSError("CreateFileW (Write) thất bại.")

            t0 = time.perf_counter()
            for i in range(size_mb):
                ok = kernel32.WriteFile(
                    ctypes.c_void_p(h_write), ctypes.c_void_p(buf), block_size, ctypes.byref(written), None
                )
                if not ok:
                    kernel32.CloseHandle(ctypes.c_void_p(h_write))
                    raise OSError("WriteFile gặp lỗi khi ghi dữ liệu.")
                if i % 16 == 0:
                    self.after(0, self.bench_progress.set, (i / size_mb) * 0.5)
            kernel32.CloseHandle(ctypes.c_void_p(h_write))
            write_speed = size_mb / max(time.perf_counter() - t0, 0.001)

            self.after(0, lambda: self.lbl_write_speed.configure(text=f"Tốc độ GHI\n{write_speed:.1f} MB/s"))

            # --- ĐO TỐC ĐỘ ĐỌC (KHÔNG DÙNG RAM CACHE) ---
            h_read = kernel32.CreateFileW(
                test_file,
                GENERIC_READ,
                0,
                None,
                OPEN_EXISTING,
                FILE_FLAG_NO_BUFFERING,
                None,
            )
            if h_read == INVALID_HANDLE_VALUE:
                raise OSError("CreateFileW (Read) thất bại.")

            read_bytes = ctypes.c_ulong(0)
            t1 = time.perf_counter()
            for i in range(size_mb):
                ok = kernel32.ReadFile(
                    ctypes.c_void_p(h_read), ctypes.c_void_p(buf), block_size, ctypes.byref(read_bytes), None
                )
                if not ok or read_bytes.value == 0:
                    break
                if i % 16 == 0:
                    self.after(0, self.bench_progress.set, 0.5 + (i / size_mb) * 0.5)
            kernel32.CloseHandle(ctypes.c_void_p(h_read))
            read_speed = size_mb / max(time.perf_counter() - t1, 0.001)

            return read_speed, write_speed
        finally:
            kernel32.VirtualFree(ctypes.c_void_p(buf), 0, MEM_RELEASE)

    def run_disk_bench(self):
        drive = self.drive_var.get()
        size_mb = int(self.bench_size_var.get().split()[0])
        self.btn_bench.configure(state="disabled")
        self.bench_progress.set(0)

        def task():
            test_file = self._get_writable_test_path(drive)
            self.log(f"Đang đo tốc độ ổ {drive} ({size_mb} MB) tại: {test_file}")
            try:
                if platform.system() == "Windows":
                    read_speed, write_speed = self._windows_unbuffered_bench(test_file, size_mb)
                else:
                    # Fallback cho non-Windows
                    block = os.urandom(1024 * 1024)
                    t0 = time.perf_counter()
                    with open(test_file, "wb") as f:
                        for i in range(size_mb):
                            f.write(block)
                        f.flush()
                        os.fsync(f.fileno())
                    write_speed = size_mb / max(time.perf_counter() - t0, 0.001)
                    t1 = time.perf_counter()
                    with open(test_file, "rb") as f:
                        while f.read(1024 * 1024):
                            pass
                    read_speed = size_mb / max(time.perf_counter() - t1, 0.001)

                self.after(0, lambda: self.lbl_write_speed.configure(text=f"Tốc độ GHI\n{write_speed:.1f} MB/s"))
                self.after(0, lambda: self.lbl_read_speed.configure(text=f"Tốc độ ĐỌC\n{read_speed:.1f} MB/s"))
                self.after(0, self.bench_progress.set, 1.0)
                self.log(f"✔ Hoàn tất đo ổ {drive}: Đọc {read_speed:.1f} MB/s | Ghi {write_speed:.1f} MB/s")
            except Exception as e:
                self.log(f"✖ Lỗi đo ổ đĩa: {e}")
            finally:
                if os.path.exists(test_file):
                    try:
                        os.remove(test_file)
                    except OSError:
                        pass
                self.after(0, lambda: self.btn_bench.configure(state="normal"))

        threading.Thread(target=task, daemon=True).start()

    # =====================================================================
    # 4. SỬA LỖI WINDOWS TOÀN DIỆN (CÓ TÌM KIẾM NHANH)
    # =====================================================================
    def build_repair_frame(self):
        frame = ctk.CTkScrollableFrame(
            self.main_container, label_text="Sửa Lỗi Hệ Thống Windows Toàn Diện"
        )
        self.frames["repair"] = frame

        self.repair_search_var = ctk.StringVar()
        self.repair_search_var.trace_add("write", lambda *_: self._render_repair_tools())

        search_entry = ctk.CTkEntry(
            frame,
            placeholder_text="Tìm nhanh công cụ sửa lỗi (VD: sfc, dns, update, store, audio, temp)...",
            textvariable=self.repair_search_var,
            height=36,
        )
        search_entry.pack(fill="x", padx=10, pady=(4, 10))

        self.repair_grid = ctk.CTkFrame(frame, fg_color="transparent")
        self.repair_grid.pack(fill="both", expand=True, padx=6)
        self.repair_grid.grid_columnconfigure((0, 1), weight=1)

        self.repair_tools = [
            ("Quét & Sửa File Hệ Thống (SFC /scannow)", "sfc /scannow"),
            ("Sửa Ảnh Hệ Thống (DISM RestoreHealth)", "DISM /Online /Cleanup-Image /RestoreHealth"),
            ("Dọn Thành Phần WinSxS (DISM Cleanup)", "DISM /Online /Cleanup-Image /StartComponentCleanup"),
            ("Xóa Bộ Nhớ Đệm DNS (FlushDNS)", "ipconfig /flushdns"),
            ("Reset Mạng (Winsock + IP Stack)", "netsh winsock reset && netsh int ip reset"),
            ("Reset Windows Firewall về mặc định", "netsh advfirewall reset"),
            ("Reset Dịch Vụ Windows Update", "net stop wuauserv && net stop bits && rd /s /q C:\\Windows\\SoftwareDistribution && net start wuauserv && net start bits"),
            ("Sửa Lỗi Microsoft Store (WSReset)", "wsreset.exe"),
            ("Khởi Động Lại Dịch Vụ Âm Thanh (Fix Audio)", "net stop Audiosrv && net stop AudioEndpointBuilder && net start AudioEndpointBuilder && net start Audiosrv"),
            ("Sửa Lỗi Windows Search", "net stop WSearch && net start WSearch"),
            ("Dọn File Rác Temp & Windows Temp", "del /q /f /s %TEMP%\\* & del /q /f /s C:\\Windows\\Temp\\*"),
            ("Khởi Động Lại Explorer (Fix Taskbar/Icon)", "taskkill /f /im explorer.exe && start explorer.exe"),
        ]
        self._render_repair_tools()

    def _render_repair_tools(self):
        for w in self.repair_grid.winfo_children():
            w.destroy()
        q = self.repair_search_var.get().strip().lower()
        filtered = [t for t in self.repair_tools if q in t[0].lower() or q in t[1].lower()]
        for idx, (label, cmd) in enumerate(filtered):
            r, c = divmod(idx, 2)
            ctk.CTkButton(
                self.repair_grid,
                text=label,
                height=44,
                command=lambda l=label, cm=cmd: self.run_cmd_async(cm, l),
            ).grid(row=r, column=c, padx=8, pady=6, sticky="ew")

    # =====================================================================
    # 5. TỐI ƯU HỆ THỐNG, UNPARK CPU & ĐỔI DNS
    # =====================================================================
    def build_optimize_frame(self):
        frame = ctk.CTkScrollableFrame(
            self.main_container, label_text="Tối Ưu Hiệu Năng, Unpark CPU & Đổi DNS Nhanh"
        )
        self.frames["optimize"] = frame

        grid = ctk.CTkFrame(frame, fg_color="transparent")
        grid.pack(fill="x", padx=10, pady=10)
        grid.grid_columnconfigure((0, 1), weight=1)

        actions = [
            ("🌐 Đổi DNS Cloudflare (1.1.1.1 / 1.0.0.1)", 'powershell -NoProfile -Command "Get-NetAdapter | Where Status -eq Up | Set-DnsClientServerAddress -ServerAddresses (\'1.1.1.1\',\'1.0.0.1\')"'),
            ("🌐 Đổi DNS Google (8.8.8.8 / 8.8.4.4)", 'powershell -NoProfile -Command "Get-NetAdapter | Where Status -eq Up | Set-DnsClientServerAddress -ServerAddresses (\'8.8.8.8\',\'8.8.4.4\')"'),
            ("🌐 Khôi Phục DNS Tự Động (DHCP)", 'powershell -NoProfile -Command "Get-NetAdapter | Where Status -eq Up | Set-DnsClientServerAddress -ResetServerAddresses"'),
            ("⚡ Bật Chế Độ Nguồn High Performance", "powercfg /setactive 8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c"),
            ("⚡ Mở Khóa Ultimate Performance", "powercfg -duplicatescheme e9a42b02-d5df-448d-aa00-03f14749eb61"),
            ("🔥 Unpark CPU (Mở Toàn Bộ Nhân/Luồng)", "powercfg -setacvalueindex scheme_current sub_processor CPMINCORES 100 && powercfg -setactive scheme_current"),
            ("💾 Tắt Ngủ Đông (Hibernation - Giải Phóng Ổ C)", "powercfg -h off"),
            ("💾 Bật Lại Ngủ Đông (Hibernation)", "powercfg -h on"),
            ("🧹 Xóa Event Logs Cũ", 'powershell -NoProfile -Command "wevtutil el | ForEach-Object { wevtutil cl $_ 2>$null }"'),
            ("🛡 Tắt Telemetry Theo Dõi Cơ Bản", 'reg add "HKLM\\SOFTWARE\\Policies\\Microsoft\\Windows\\DataCollection" /v AllowTelemetry /t REG_DWORD /d 0 /f'),
        ]

        for idx, (label, cmd) in enumerate(actions):
            r, c = divmod(idx, 2)
            ctk.CTkButton(
                grid,
                text=label,
                height=44,
                command=lambda l=label, cm=cmd: self.run_cmd_async(cm, l),
            ).grid(row=r, column=c, padx=8, pady=6, sticky="ew")

    # =====================================================================
    # 6. TẢI & CÀI ỨNG DỤNG QUA WINGET (CHẠY VÒNG LẶP KHÔNG NGẮT QUÃNG)
    # =====================================================================
    def build_apps_frame(self):
        frame = ctk.CTkScrollableFrame(
            self.main_container, label_text="Tải & Cài Đặt Ứng Dụng Tự Động Qua Winget"
        )
        self.frames["apps"] = frame

        top_bar = ctk.CTkFrame(frame, fg_color="transparent")
        top_bar.pack(fill="x", padx=10, pady=(4, 8))

        self.app_search_var = ctk.StringVar()
        self.app_search_var.trace_add("write", lambda *_: self._render_apps())
        ctk.CTkEntry(
            top_bar, placeholder_text="Tìm ứng dụng...", textvariable=self.app_search_var, width=260
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            top_bar, text="Bỏ Chọn Tất Cả", width=115, fg_color="gray50", command=self.deselect_all_apps
        ).pack(side="left", padx=4)

        ctk.CTkButton(
            top_bar, text="▶ Cài Đã Chọn", width=130, fg_color="#059669", hover_color="#047857",
            command=self.install_selected_apps
        ).pack(side="right", padx=4)

        ctk.CTkButton(
            top_bar, text="⬆ Cập Nhật Đã Chọn", width=145, fg_color="#D97706", hover_color="#B45309",
            command=self.upgrade_selected_apps
        ).pack(side="right", padx=4)

        self.app_list = [
            ("Google Chrome", "Google.Chrome"),
            ("Mozilla Firefox", "Mozilla.Firefox"),
            ("Brave Browser", "Brave.Brave"),
            ("Zalo PC", "VNGCorp.Zalo"),
            ("7-Zip", "7zip.7zip"),
            ("WinRAR", "RARLab.WinRAR"),
            ("UltraViewer", "DucFabulous.UltraViewer"),
            ("AnyDesk", "AnyDeskSoftwareGmbH.AnyDesk"),
            ("Visual Studio Code", "Microsoft.VisualStudioCode"),
            ("Notepad++", "Notepad++.Notepad++"),
            ("Python 3", "Python.Python.3.12"),
            ("Git", "Git.Git"),
            ("VLC Media Player", "VideoLAN.VLC"),
            ("OBS Studio", "OBSProject.OBSStudio"),
            ("Rufus (Tạo USB Boot)", "Rufus.Rufus"),
            ("Ventoy (USB Multiboot)", "Ventoy.Ventoy"),
            ("PuTTY", "PuTTY.PuTTY"),
            ("UniKey (Bộ gõ tiếng Việt)", "UniKey.UniKey"),
        ]

        self.app_vars = {pid: (name, ctk.BooleanVar()) for name, pid in self.app_list}
        self.apps_grid = ctk.CTkFrame(frame, fg_color="transparent")
        self.apps_grid.pack(fill="both", expand=True, padx=8)
        self.apps_grid.grid_columnconfigure((0, 1, 2), weight=1)
        self._render_apps()

    def _render_apps(self):
        for w in self.apps_grid.winfo_children():
            w.destroy()
        q = self.app_search_var.get().strip().lower()
        filtered = [(n, p) for n, p in self.app_list if q in n.lower() or q in p.lower()]
        for idx, (name, pkg_id) in enumerate(filtered):
            r, c = divmod(idx, 3)
            _, var = self.app_vars[pkg_id]
            cb = ctk.CTkCheckBox(self.apps_grid, text=name, variable=var)
            cb.grid(row=r, column=c, padx=10, pady=8, sticky="w")

    def deselect_all_apps(self):
        for _, var in self.app_vars.values():
            var.set(False)

    def _run_winget_batch(self, action: str):
        selected = [(name, pid) for pid, (name, var) in self.app_vars.items() if var.get()]
        if not selected:
            messagebox.showinfo("Thông báo", "Vui lòng tick chọn ít nhất 1 ứng dụng.")
            return

        def task():
            self.stop_flag = False
            verb = "Cài đặt" if action == "install" else "Cập nhật"
            self.log(f"▶ Bắt đầu {verb} {len(selected)} ứng dụng qua Winget...")
            ok_count = 0
            for idx, (name, pid) in enumerate(selected, start=1):
                if self.stop_flag:
                    self.log("■ Đã dừng tiến trình Winget theo yêu cầu.")
                    break
                self.log(f"--- [{idx}/{len(selected)}] {verb}: {name} ({pid}) ---")
                cmd = (
                    f'winget {action} --id "{pid}" -e --silent '
                    f'--accept-package-agreements --accept-source-agreements'
                )
                try:
                    proc = subprocess.Popen(
                        cmd,
                        shell=True,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.STDOUT,
                        text=True,
                        encoding="utf-8",
                        errors="ignore",
                        creationflags=self._creation_flags(),
                    )
                    self.current_process = proc
                    if proc.stdout:
                        for line in proc.stdout:
                            if self.stop_flag:
                                break
                            clean = line.strip()
                            if clean:
                                self.log(clean)
                    proc.wait()
                    self.current_process = None
                    if proc.returncode == 0:
                        ok_count += 1
                        self.log(f"✔ {name}: Thành công.")
                    else:
                        self.log(f"⚠ {name}: Kết thúc với mã {proc.returncode} (có thể đã cài sẵn hoặc không có bản mới).")
                except Exception as e:
                    self.log(f"✖ Lỗi khi {verb} {name}: {e}")
            self.log(f"✔ Hoàn tất danh sách Winget ({ok_count}/{len(selected)} thành công).")

        threading.Thread(target=task, daemon=True).start()

    def install_selected_apps(self):
        self._run_winget_batch("install")

    def upgrade_selected_apps(self):
        self._run_winget_batch("upgrade")


if __name__ == "__main__":
    # Tự động xin quyền Administrator nếu đang chạy trên Windows mà chưa có quyền Admin
    if platform.system() == "Windows" and not is_admin():
        if request_admin_elevation():
            sys.exit(0)
    app = PCTechToolApp()
    app.mainloop()
