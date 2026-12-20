import subprocess
import threading
import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk


class CloudMounterApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.title("My 5TB Cloud Mounter")
        self.geometry("460x360")
        self.resizable(False, False)

        self.mount_process = None
        self.remote_name = tk.StringVar(value="mycloud")
        self.drive_letter = tk.StringVar(value="G:")
        self.cache_size = tk.StringVar(value="10G")

        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def _build_ui(self):
        ctk.CTkLabel(
            self,
            text="5TB Cloud Drive Mounter",
            font=ctk.CTkFont(size=22, weight="bold"),
        ).pack(pady=(20, 4))

        ctk.CTkLabel(
            self,
            text="Mounts your cloud storage directly inside This PC",
            font=ctk.CTkFont(size=12),
            text_color="#9CA3AF",
        ).pack(pady=(0, 18))

        form = ctk.CTkFrame(self)
        form.pack(fill="x", padx=28, pady=6)

        # Remote Name
        ctk.CTkLabel(form, text="Rclone Remote Name:").grid(row=0, column=0, padx=14, pady=(14, 6), sticky="w")
        ctk.CTkEntry(form, textvariable=self.remote_name, width=180).grid(row=0, column=1, padx=14, pady=(14, 6))

        # Drive Letter
        ctk.CTkLabel(form, text="Drive Letter:").grid(row=1, column=0, padx=14, pady=6, sticky="w")
        ctk.CTkOptionMenu(
            form,
            variable=self.drive_letter,
            values=["G:", "H:", "I:", "J:", "K:", "M:", "X:", "Y:", "Z:"],
            width=180,
        ).grid(row=1, column=1, padx=14, pady=6)

        # Cache Size
        ctk.CTkLabel(form, text="Local Cache Limit:").grid(row=2, column=0, padx=14, pady=(6, 14), sticky="w")
        ctk.CTkOptionMenu(
            form,
            variable=self.cache_size,
            values=["2G", "5G", "10G", "20G", "50G"],
            width=180,
        ).grid(row=2, column=1, padx=14, pady=(6, 14))

        # Mount / Unmount Buttons
        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(fill="x", padx=28, pady=(18, 10))

        self.mount_btn = ctk.CTkButton(
            btn_row,
            text="Mount Drive",
            height=42,
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self.mount_drive,
        )
        self.mount_btn.pack(side="left", fill="x", expand=True, padx=(0, 6))

        self.unmount_btn = ctk.CTkButton(
            btn_row,
            text="Unmount",
            height=42,
            fg_color="#374151",
            hover_color="#4B5563",
            state="disabled",
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self.unmount_drive,
        )
        self.unmount_btn.pack(side="right", fill="x", expand=True, padx=(6, 0))

        self.status_label = ctk.CTkLabel(
            self,
            text="Status: Not mounted",
            font=ctk.CTkFont(size=12),
            text_color="#D1D5DB",
        )
        self.status_label.pack(pady=(6, 0))

    def mount_drive(self):
        if self.mount_process and self.mount_process.poll() is None:
            return

        remote = self.remote_name.get().strip().rstrip(":")
        letter = self.drive_letter.get().strip()
        cache = self.cache_size.get().strip()

        if not remote:
            messagebox.showerror("Missing Remote", "Enter your rclone remote name (e.g., mycloud).")
            return

        cmd = [
            "rclone",
            "mount",
            f"{remote}:",
            letter,
            "--vfs-cache-mode",
            "full",
            "--vfs-cache-max-size",
            cache,
            "--volname",
            "My 5TB Cloud",
            "--network-mode",
        ]

        try:
            # CREATE_NO_WINDOW hides the black console window
            self.mount_process = subprocess.Popen(
                cmd,
                creationflags=subprocess.CREATE_NO_WINDOW,
                stderr=subprocess.PIPE,
                text=True,
            )
        except FileNotFoundError:
            messagebox.showerror(
                "Rclone Not Found",
                "Make sure rclone is installed (winget install Rclone.Rclone) and restart VS Code.",
            )
            return

        self.mount_btn.configure(state="disabled")
        self.unmount_btn.configure(state="normal")
        self.status_label.configure(text=f"Status: Mounted at {letter} (Keep app open)", text_color="#34D399")

        # Watch process in case it exits with an error
        threading.Thread(target=self._watch_mount, daemon=True).start()

    def _watch_mount(self):
        proc = self.mount_process
        if not proc:
            return
        stderr_out = proc.stderr.read()
        code = proc.wait()
        self.after(0, self._on_mount_stopped, code, stderr_out)

    def _on_mount_stopped(self, code, stderr_out):
        self.mount_process = None
        self.mount_btn.configure(state="normal")
        self.unmount_btn.configure(state="disabled")
        if code not in (0, 1, -15, None) and stderr_out:
            self.status_label.configure(text="Status: Mount failed", text_color="#F87171")
            messagebox.showerror("Mount Error", stderr_out[:600])
        else:
            self.status_label.configure(text="Status: Unmounted", text_color="#D1D5DB")

    def unmount_drive(self):
        if self.mount_process and self.mount_process.poll() is None:
            self.mount_process.terminate()
        self.status_label.configure(text="Status: Unmounting...", text_color="#FBBF24")

    def on_close(self):
        if self.mount_process and self.mount_process.poll() is None:
            self.mount_process.terminate()
        self.destroy()


if __name__ == "__main__":
    app = CloudMounterApp()
    app.mainloop()