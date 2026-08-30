#!/usr/bin/env python3
import subprocess
import os
import sys
import shutil
import platform

# --- Local Proxy Configuration (Used to find the right firewall rules) ---
LOCAL_SOCKS_PORT = 1080
LOCAL_HTTP_PORT = 1081

def is_admin():
    """Check for root on Linux or Administrator on Windows."""
    try:
        if platform.system() == "Windows":
            import ctypes
            return ctypes.windll.shell32.IsUserAnAdmin() != 0
        else:
            return os.geteuid() == 0
    except Exception:
        return False

def run_command(command, description):
    """Run a system command and hide the output, ignoring errors if things are already deleted."""
    print(f"[STEP] {description}...")
    try:
        # We suppress output and ignore errors so the script doesn't crash 
        # if a file or service is already missing.
        subprocess.run(command, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass # Ignore errors during uninstallation

def uninstall_linux():
    print("\n--- Starting Linux Uninstallation ---")
    
    # 1. Stop and disable the Xray system service
    if shutil.which("systemctl"):
        run_command(["systemctl", "stop", "xray"], "Stopping Xray background service")
        run_command(["systemctl", "disable", "xray"], "Disabling Xray startup service")
        run_command(["rm", "-f", "/etc/systemd/system/xray.service"], "Removing systemd service file")
        run_command(["systemctl", "daemon-reload"], "Reloading systemd daemon")

    # 2. Remove configuration and program files
    paths_to_remove = [
        "/usr/local/bin/xray",
        "/usr/local/share/xray",
        "/usr/local/etc/xray",
        "/opt/throne"
    ]
    
    for path in paths_to_remove:
        if os.path.exists(path):
            print(f"[STEP] Deleting {path}...")
            if os.path.isdir(path):
                shutil.rmtree(path, ignore_errors=True)
            else:
                try:
                    os.remove(path)
                except OSError:
                    pass
    
    # 3. Revert Firewall rules
    if shutil.which("ufw"):
        run_command(
            ["ufw", "delete", "allow", "from", "127.0.0.1", "to", "127.0.0.1", "port", str(LOCAL_SOCKS_PORT)], 
            "Removing local SOCKS5 firewall exception"
        )
        run_command(
            ["ufw", "delete", "allow", "from", "127.0.0.1", "to", "127.0.0.1", "port", str(LOCAL_HTTP_PORT)], 
            "Removing local HTTP firewall exception"
        )

    print("--- Linux Uninstallation Complete ---")

def uninstall_windows():
    print("\n--- Starting Windows Uninstallation ---")
    throne_path = "C:\\Throne"
    
    if os.path.exists(throne_path):
        print(f"[STEP] Removing {throne_path} and all its contents...")
        shutil.rmtree(throne_path, ignore_errors=True)
    else:
        print(f"[INFO] {throne_path} not found. Looks like it's already gone!")
        
    print("--- Windows Uninstallation Complete ---")

def main():
    if not is_admin():
        print("[ERROR] Please run this script as Administrator (Windows) or root/sudo (Linux).")
        sys.exit(1)
        
    print("==========================================================")
    print("==== PROXY UNINSTALLATION SCRIPT ====")
    print("==========================================================")
    print("WARNING: This will completely remove Throne, Xray-core, your configurations,")
    print("and revert the local firewall proxy rules.")
    
    confirm = input("\nAre you sure you want to proceed? (y/N): ").strip().lower()
    
    if confirm != 'y':
        print("\nUninstallation cancelled by user. Nothing was changed.")
        sys.exit(0)

    # Branch based on OS
    if platform.system() == "Windows":
        uninstall_windows()
    elif platform.system() == "Linux":
        uninstall_linux()
    else:
        print(f"[ERROR] Unsupported Operating System: {platform.system()}")
        sys.exit(1)
        
    print("\n==========================================================")
    print("==== [SUCCESS] SYSTEM RESTORED ====")
    print("==========================================================")
    print("The proxy software and configurations have been successfully removed.")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n[WARNING] Script interrupted. Exiting cleanly.")
        sys.exit(0)