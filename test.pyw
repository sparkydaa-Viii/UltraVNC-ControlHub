import os
import subprocess
import json
import socket
import threading
from concurrent.futures import ThreadPoolExecutor
import customtkinter as ctk

# --- CONFIGURATION ---
VNC_VIEWER_PATH = r"C:\Program Files (x86)\uvnc bvba\UltraVNC\vncviewer.exe"

# === CONNECTIONS_START ===
DEFAULT_CONNECTIONS = [
    {
        "name": "G45 Promess",
        "host": "10.94.248.5",
        "port": "5900"
    },
    {
        "name": "VW LG2 PC",
        "host": "10.94.248.5",
        "port": "5900"
    },
    {
        "name": "FORD MY20 BUSHPRESS LOWER",
        "host": "192.168.2.241",
        "port": "5900"
    },
    {
        "name": "FORD MY20 BUSHPRESS UPPER",
        "host": "192.168.1.9",
        "port": "5900"
    },
    {
        "name": "G45 Piercing HMI",
        "host": "10.94.248.8",
        "port": "5900"
    },
    {
        "name": "G45 SQL IPC",
        "host": "10.94.248.200",
        "port": "5900"
    },
    {
        "name": "G45 Handeling HMI",
        "host": "10.94.248.15",
        "port": "5900"
    },
    {
        "name": "G45 Auto Gauge HMI",
        "host": "10.94.248.2",
        "port": "5900"
    }
]
# === CONNECTIONS_END ===

# VNC Colors (Matched to UltraVNC Green Eye Icon)
VNC_GREEN = "#28a745"  # Vibrant Green
VNC_DARK_GREEN = "#1e7e34" # Button hover / Header
VNC_TEXT_LIGHT = "#ffffff"

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("green")

class SetupWindow(ctk.CTkToplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.parent = parent
        self.title("VNC Profile Editor")
        self.geometry("500x650")
        self.resizable(False, False)
        self.editing_index = None

        # Set Icon from UltraVNC Executable
        try:
            self.after(200, lambda: self.iconbitmap(VNC_VIEWER_PATH))
        except:
            pass

        self.lift()
        self.wait_visibility()
        self.grab_set()
        self.focus_force()
        self.setup_ui()

    def setup_ui(self):
        self.form_title = ctk.CTkLabel(self, text="Connection Details", font=("Segoe UI", 16, "bold"), text_color=VNC_GREEN)
        self.form_title.pack(pady=(20, 10))

        input_frame = ctk.CTkFrame(self, fg_color="transparent")
        input_frame.pack(fill="x", padx=40)

        ctk.CTkLabel(input_frame, text="Friendly Name:", font=("Segoe UI", 12)).pack(anchor="w")
        self.name_entry = ctk.CTkEntry(input_frame, placeholder_text="e.g. Robot Cell 1", height=35)
        self.name_entry.pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(input_frame, text="VNC Server (IP or Hostname):", font=("Segoe UI", 12)).pack(anchor="w")
        self.host_entry = ctk.CTkEntry(input_frame, placeholder_text="192.168.x.x", height=35)
        self.host_entry.pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(input_frame, text="Port (Default 5900):", font=("Segoe UI", 12)).pack(anchor="w")
        self.port_entry = ctk.CTkEntry(input_frame, placeholder_text="5900", height=35)
        self.port_entry.insert(0, "5900")
        self.port_entry.pack(fill="x", pady=(0, 15))

        self.action_btn = ctk.CTkButton(
            self, text="Save Connection Profile", font=("Segoe UI", 13, "bold"),
            fg_color=VNC_GREEN, hover_color=VNC_DARK_GREEN, height=40,
            command=self.handle_submit
        )
        self.action_btn.pack(fill="x", padx=40, pady=10)

        ctk.CTkFrame(self, height=1, fg_color="#333333").pack(fill="x", padx=20, pady=15)

        self.scroll_frame = ctk.CTkScrollableFrame(self, height=300, label_text="Existing Connections", label_font=("Segoe UI", 11, "bold"))
        self.scroll_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        self.update_management_list()

    def handle_submit(self):
        name = self.name_entry.get().strip()
        host = self.host_entry.get().strip()
        port = self.port_entry.get().strip() or "5900"
        if not name or not host: return

        conn_data = {"name": name, "host": host, "port": port}
        if self.editing_index is not None:
            self.parent.connections[self.editing_index] = conn_data
            self.editing_index = None
            self.form_title.configure(text="Connection Details")
            self.action_btn.configure(text="Save Connection Profile")
        else:
            self.parent.connections.append(conn_data)

        self.parent.save_connections()
        self.update_management_list()
        self.parent.update_list()
        self.clear_form()

    def start_edit(self, conn):
        self.editing_index = self.parent.connections.index(conn)
        self.form_title.configure(text="Edit: " + conn['name'])
        self.action_btn.configure(text="Update Profile")
        self.clear_form(reset_port=False)
        self.name_entry.insert(0, conn["name"])
        self.host_entry.insert(0, conn["host"])
        self.port_entry.insert(0, conn["port"])

    def delete_profile(self, conn):
        if conn in self.parent.connections:
            self.parent.connections.remove(conn)
            self.parent.save_connections()
            self.parent.update_list()
        self.update_management_list()

    def clear_form(self, reset_port=True):
        self.name_entry.delete(0, "end")
        self.host_entry.delete(0, "end")
        self.port_entry.delete(0, "end")
        if reset_port:
            self.port_entry.insert(0, "5900")

    def update_management_list(self):
        for widget in self.scroll_frame.winfo_children(): widget.destroy()
        for conn in self.parent.connections:
            row = ctk.CTkFrame(self.scroll_frame, fg_color="#262626", height=40)
            row.pack(fill="x", padx=5, pady=2)
            row.pack_propagate(False)
            ctk.CTkLabel(row, text=f" {conn['name']}", font=("Segoe UI", 12)).pack(side="left", padx=10)
            btn_p = ctk.CTkFrame(row, fg_color="transparent")
            btn_p.pack(side="right", padx=5)
            ctk.CTkButton(btn_p, text="Edit", width=45, height=26, fg_color="#404040", command=lambda c=conn: self.start_edit(c)).pack(side="left", padx=2)
            ctk.CTkButton(btn_p, text="X", width=30, height=26, fg_color="#903030", hover_color="#702020", command=lambda c=conn: self.delete_profile(c)).pack(side="left", padx=2)

class ModernVNCManager(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("UltraVNC Control Hub")
        self.geometry("640x620")
        self.resizable(False, False)

        # Set Icon from UltraVNC Executable
        try:
            self.iconbitmap(VNC_VIEWER_PATH)
        except:
            pass

        self.connections = list(DEFAULT_CONNECTIONS)
        self.setup_gui()

    def save_connections(self):
        file_path = os.path.abspath(__file__)
        try:
            with open(file_path, "r", encoding="utf-8") as f: content = f.read()
            start_m, end_m = "# === CONNECTIONS_START ===", "# === CONNECTIONS_END ==="
            if start_m in content and end_m in content:
                s_idx = content.find(start_m) + len(start_m)
                e_idx = content.find(end_m)
                new_list = "\nDEFAULT_CONNECTIONS = " + json.dumps(self.connections, indent=4) + "\n"
                with open(file_path, "w", encoding="utf-8") as f: f.write(content[:s_idx] + new_list + content[e_idx:])
        except Exception as e:
            from tkinter import messagebox
            messagebox.showerror("Error", str(e))

    def launch_direct(self):
        target = self.direct_entry.get().strip()
        if target:
            if "::" not in target: target += "::5900"
            subprocess.Popen([VNC_VIEWER_PATH, "-connect", target])

    def launch_connection(self, conn):
        if not os.path.exists(VNC_VIEWER_PATH): return
        subprocess.Popen([VNC_VIEWER_PATH, "-connect", f"{conn['host']}::{conn['port']}"])

    def ping_connection(self, conn):
        # Opens a new CMD window and pings the host
        subprocess.Popen(f"start cmd /k ping {conn['host']}", shell=True)

    def scan_network(self):
        self.scan_btn.configure(state="disabled", text="Scanning...")
        self.status_label.configure(text="🔍 Scanning network for VNC servers (Port 5900)...")
        
        def run_scan():
            discovered = set()
            try:
                # Get all local IP addresses
                hostname = socket.gethostname()
                local_ips = socket.gethostbyname_ex(hostname)[2]
                
                # Identify unique subnets from local IPs
                subnets = set()
                for ip in local_ips:
                    if not ip.startswith("127."):
                        subnets.add(".".join(ip.split(".")[:-1]) + ".")
                
                # ALSO scan subnets of all existing connections (very likely where machines are)
                for conn in self.connections:
                    host = conn.get("host", "")
                    if host and host.count(".") == 3: # Basic IPv4 check
                        try:
                            subnets.add(".".join(host.split(".")[:-1]) + ".")
                        except: pass
                
                def check_port(ip):
                    try:
                        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                            s.settimeout(1.0)  # Increased to 1s for slow industrial devices
                            if s.connect_ex((ip, 5900)) == 0:
                                return ip
                    except:
                        pass
                    return None

                ips_to_scan = []
                for subnet in subnets:
                    for i in range(1, 255):
                        ips_to_scan.append(subnet + str(i))
                
                # Use a larger pool to handle multiple subnets efficiently
                with ThreadPoolExecutor(max_workers=150) as executor:
                    results = list(executor.map(check_port, ips_to_scan))
                    for ip in results:
                        if ip:
                            discovered.add(ip)

            except Exception as e:
                self.after(0, lambda: self.status_label.configure(text=f"❌ Scan failed: {str(e)}"))
            
            self.after(0, lambda: self.finish_scan(list(discovered)))

        threading.Thread(target=run_scan, daemon=True).start()

    def finish_scan(self, discovered):
        self.scan_btn.configure(state="normal", text="📡 Network Scan")
        if not discovered:
            self.status_label.configure(text="Check complete. No new VNC servers found.")
            return

        added_count = 0
        existing_hosts = [c['host'] for c in self.connections]
        for ip in discovered:
            if ip not in existing_hosts:
                self.connections.append({
                    "name": f"New: {ip}",
                    "host": ip,
                    "port": "5900"
                })
                added_count += 1
        
        self.status_label.configure(text=f"✅ Scan complete. Found {len(discovered)} servers ({added_count} new).")
        self.update_list()
        if added_count > 0:
            self.save_connections()

    def open_setup(self): SetupWindow(self)

    def update_list(self, event=None):
        for widget in self.table_content.winfo_children(): widget.destroy()
        search = self.search_entry.get().lower()
        idx = 0
        for conn in self.connections:
            if search and search not in f"{conn['name']} {conn['host']}".lower(): continue
            bg = "#222222" if idx % 2 == 0 else "#1a1a1a"
            row = ctk.CTkFrame(self.table_content, fg_color=bg, height=40, corner_radius=0)
            row.pack(fill="x")
            row.pack_propagate(False)
            
            # Using 'uniform' to force strict proportional widths
            row.grid_columnconfigure(0, weight=5, uniform="table_col")
            row.grid_columnconfigure(1, weight=3, uniform="table_col")
            row.grid_columnconfigure(2, weight=2, uniform="table_col")
            
            row_btn = ctk.CTkFrame(row, fg_color="transparent")
            row_btn.grid(row=0, column=2, sticky="e", padx=15)
            
            # Connection Name Label - Now Clickable for Ping
            name_label = ctk.CTkLabel(
                row, 
                text=f"👁️ {conn['name']}", 
                font=("Segoe UI", 13, "bold"), 
                anchor="w", 
                cursor="hand2"
            )
            name_label.grid(row=0, column=0, sticky="ew", padx=15)
            name_label.bind("<Button-1>", lambda e, c=conn: self.ping_connection(c))

            # Hover Effects: Change text and color to show Ping option
            name_label.bind("<Enter>", lambda e, l=name_label, n=conn['name']: l.configure(text=f"⚡ Ping: {n}", text_color=VNC_GREEN))
            name_label.bind("<Leave>", lambda e, l=name_label, n=conn['name']: l.configure(text=f"👁️ {n}", text_color="#ffffff"))

            ctk.CTkLabel(row, text=conn['host'], font=("Segoe UI", 12), text_color="#aaaaaa", anchor="w").grid(row=0, column=1, sticky="ew")
            ctk.CTkButton(row_btn, text="Connect", width=80, height=28, fg_color=VNC_GREEN, hover_color=VNC_DARK_GREEN, command=lambda c=conn: self.launch_connection(c)).pack()
            idx += 1

    def setup_gui(self):
        # Header with VNC Logo style
        header = ctk.CTkFrame(self, fg_color=VNC_DARK_GREEN, height=70, corner_radius=0)
        header.pack(fill="x")
        header.pack_propagate(False)
        ctk.CTkLabel(header, text="UltraVNC", font=("Arial", 28, "bold"), text_color="white").pack(side="left", padx=25)
        ctk.CTkLabel(header, text="CONTROL HUB", font=("Arial", 12), text_color="#cbd5e0").pack(side="left", pady=(8,0))
        
        btn_container = ctk.CTkFrame(header, fg_color="transparent")
        btn_container.pack(side="right", padx=25)

        self.scan_btn = ctk.CTkButton(btn_container, text="📡 Network Scan", width=120, height=35, fg_color="#333333", hover_color="#444444", command=self.scan_network)
        self.scan_btn.pack(side="left", padx=5)

        ctk.CTkButton(btn_container, text="⚙️ Profiles", width=100, height=35, fg_color="#333333", hover_color="#444444", command=self.open_setup).pack(side="left", padx=5)

        # Quick Connect Bar (Like the real VNC Viewer)
        quick_frame = ctk.CTkFrame(self, fg_color="#252525", height=60, corner_radius=0)
        quick_frame.pack(fill="x", pady=0)
        quick_frame.pack_propagate(False)
        ctk.CTkLabel(quick_frame, text="VNC Server:", font=("Segoe UI", 12, "bold")).pack(side="left", padx=(25, 10))
        self.direct_entry = ctk.CTkEntry(quick_frame, placeholder_text="192.168.1.1::5900", width=300, height=32)
        self.direct_entry.pack(side="left", padx=5)
        ctk.CTkButton(quick_frame, text="Connect", width=90, height=32, fg_color=VNC_GREEN, hover_color=VNC_DARK_GREEN, command=self.launch_direct).pack(side="left", padx=10)

        # Search / Filter
        search_f = ctk.CTkFrame(self, fg_color="transparent")
        search_f.pack(fill="x", padx=25, pady=15)
        self.search_entry = ctk.CTkEntry(search_f, placeholder_text="🔍 Filter saved connections...", height=35)
        self.search_entry.pack(fill="x")
        self.search_entry.bind("<KeyRelease>", self.update_list)

        # Connections List
        table_c = ctk.CTkFrame(self, fg_color="#1a1a1a", border_width=1, border_color="#333333")
        table_c.pack(fill="both", expand=True, padx=25, pady=(0, 10))
        
        h_bar = ctk.CTkFrame(table_c, fg_color="#2d2d2d", height=35, corner_radius=0)
        h_bar.pack(fill="x")
        h_bar.pack_propagate(False)
        
        # Match row weights and add 15px scrollbar compensation column
        h_bar.grid_columnconfigure(0, weight=5, uniform="table_col")
        h_bar.grid_columnconfigure(1, weight=3, uniform="table_col")
        h_bar.grid_columnconfigure(2, weight=2, uniform="table_col")
        h_bar.grid_columnconfigure(3, minsize=15) # Scrollbar spacer
        
        ctk.CTkLabel(h_bar, text="NAME", font=("Segoe UI", 11, "bold"), text_color="#888888", anchor="w").grid(row=0, column=0, sticky="ew", padx=15)
        ctk.CTkLabel(h_bar, text="ADDRESS", font=("Segoe UI", 11, "bold"), text_color="#888888", anchor="w").grid(row=0, column=1, sticky="ew")
        # Empty label for button column
        ctk.CTkLabel(h_bar, text="").grid(row=0, column=2) 
        # Empty label for scrollbar spacer
        ctk.CTkLabel(h_bar, text="").grid(row=0, column=3) 

        self.table_content = ctk.CTkScrollableFrame(table_c, fg_color="transparent", corner_radius=0)
        self.table_content.pack(fill="both", expand=True)

        # Status Bar
        self.status_label = ctk.CTkLabel(self, text="Ready", font=("Segoe UI", 10), text_color="#888888", anchor="w")
        self.status_label.pack(side="bottom", fill="x", padx=25, pady=(0, 5))

        self.update_list()

if __name__ == "__main__":
    app = ModernVNCManager()
    app.mainloop()
