#!/usr/bin/env python3
import subprocess
import os
import sys
import json
import shutil
import platform
import urllib.request
import urllib.error
import zipfile

# --- Local Proxy Configuration ---
LOCAL_SOCKS_PORT = 1080
LOCAL_HTTP_PORT = 1081

def is_admin():
    try:
        if platform.system() == "Windows":
            import ctypes
            return ctypes.windll.shell32.IsUserAnAdmin() != 0
        else:
            return os.geteuid() == 0
    except Exception as e:
        print(f"[ERROR] Could not verify administrator privileges: {e}")
        return False

def run_command(command, description, shell=False):
    print(f"\n[STEP] Running: {description}...")
    try:
        subprocess.run(command, check=True, shell=shell)
    except subprocess.CalledProcessError as e:
        print(f"[ERROR] Failed: {description}.")
        print(f" -> Command returned non-zero exit status: {e.returncode}")
        sys.exit(1)
    except FileNotFoundError:
        print(f"[ERROR] Failed: {description}.")
        print(f" -> Command not found. Ensure required tools are installed.")
        sys.exit(1)

# ==========================================
# THRONE INSTALLATION LOGIC
# ==========================================
def install_throne_dependencies():
    if platform.system() != "Linux":
        return

    print("\n[STEP] Checking Linux package manager to install Throne dependencies...")
    try:
        if shutil.which("apt"):
            run_command(["apt", "update"], "Updating APT repositories")
            run_command(["apt", "install", "-y", "unzip", "wget"], "Installing dependencies (APT)")
        elif shutil.which("dnf"):
            run_command(["dnf", "install", "-y", "unzip", "wget"], "Installing dependencies (DNF)")
        elif shutil.which("pacman"):
            run_command(["pacman", "-Sy", "--noconfirm", "unzip", "wget"], "Installing dependencies (Pacman)")
        else:
            print("[WARNING] Unsupported package manager. Make sure unzip and wget are installed manually.")
    except Exception as e:
        print(f"[ERROR] Dependency installation failed: {e}")
        sys.exit(1)

def install_throne():
    sys_name = platform.system()
    install_throne_dependencies()

    print("\n[STEP] Fetching latest Throne release from GitHub...")
    try:
        req = urllib.request.Request("https://api.github.com/repos/throneproj/Throne/releases/latest")
        with urllib.request.urlopen(req, timeout=10) as response:
            release_info = json.loads(response.read())
    except urllib.error.URLError as e:
        print(f"[ERROR] Network error while fetching Throne release data: {e.reason}")
        return
    except json.JSONDecodeError:
        print("[ERROR] Failed to parse GitHub API response.")
        return
    except Exception as e:
        print(f"[ERROR] Unexpected error fetching release: {e}")
        return

    asset_keyword = "windows-amd64.zip" if sys_name == "Windows" else "linux-amd64.zip"
    download_url = None
    
    for asset in release_info.get("assets", []):
        if asset_keyword in asset.get("name", ""):
            download_url = asset.get("browser_download_url")
            break
            
    if not download_url:
        print(f"[ERROR] Could not find a valid Throne release for {sys_name}.")
        return

    if sys_name == "Windows":
        zip_path = os.path.join(os.environ.get("TEMP", "C:\\"), "throne.zip")
        extract_dir = "C:\\Throne"
    else:
        zip_path = "/tmp/throne.zip"
        extract_dir = "/opt/throne"

    print(f"[STEP] Downloading Throne from {download_url}...")
    try:
        urllib.request.urlretrieve(download_url, zip_path)
    except urllib.error.URLError as e:
        print(f"[ERROR] Failed to download Throne archive: {e.reason}")
        return

    print(f"[STEP] Extracting Throne to {extract_dir}...")
    try:
        os.makedirs(extract_dir, exist_ok=True)
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            # Basic validation of the zip file to prevent extraction errors
            if zip_ref.testzip() is not None:
                raise zipfile.BadZipFile("Corrupted archive")
            zip_ref.extractall(extract_dir)
        os.remove(zip_path)
        print(f"[SUCCESS] Throne installed successfully to {extract_dir}")
    except zipfile.BadZipFile:
        print("[ERROR] The downloaded zip file is corrupted.")
    except PermissionError:
        print(f"[ERROR] Permission denied when extracting to {extract_dir}. Are you running as Admin/Root?")
    except Exception as e:
        print(f"[ERROR] Failed to extract Throne: {e}")

# ==========================================
# XRAY CLI & SECURITY LOGIC
# ==========================================
def install_xray_core():
    if platform.system() == "Windows":
        return
        
    if shutil.which("xray"):
        print("\n[STEP] Xray is already installed. Skipping installation.")
        return
        
    install_cmd = 'bash -c "$(curl -L https://raw.githubusercontent.com/XTLS/Xray-install/main/install-release.sh)" @ install'
    run_command(install_cmd, "Downloading and installing official Xray core via .sh script", shell=True)

def gather_server_details():
    print("\n==========================================================")
    print("==== ENTER SERVER DETAILS ====")
    print("==========================================================")
    
    server_ip = input("Server IP: ").strip()
    
    while True:
        try:
            port_input = input("VLESS Port (Default: 443): ").strip()
            server_port = int(port_input) if port_input else 443
            if not (1 <= server_port <= 65535):
                raise ValueError("Port out of range")
            break
        except ValueError:
            print("[WARNING] Please enter a valid port number between 1 and 65535.")
            
    server_uuid = input("UUID: ").strip()
    
    if not server_ip or not server_uuid:
        print("[ERROR] Server IP and UUID are required!")
        sys.exit(1)
        
    use_reality = input("\nEnable XTLS-REALITY? (y/n) [Default: y]: ").strip().lower() != 'n'
    
    reality_config = None
    if use_reality:
        print("\n--- REALITY Configuration ---")
        sni = input("Custom SNI (e.g., www.microsoft.com): ").strip()
        pub_key = input("REALITY Public Key: ").strip()
        short_id = input("REALITY ShortId (leave blank if none): ").strip()
        utls = input("uTLS Fingerprint (chrome/firefox/safari/random) [Default: chrome]: ").strip() or "chrome"
        
        if not sni or not pub_key:
            print("[ERROR] SNI and Public Key are mandatory for a REALITY setup!")
            sys.exit(1)
            
        reality_config = {
            "sni": sni,
            "pub_key": pub_key,
            "short_id": short_id,
            "utls": utls
        }
        
    return server_ip, server_port, server_uuid, reality_config

def configure_xray_client(server_ip, server_port, server_uuid, reality_config):
    if platform.system() == "Windows":
        return 
        
    print("\n[STEP] Generating secure client config.json (Strict Routing + Obfuscation)...")
    
    vless_user = {
        "id": server_uuid,
        "encryption": "none",
        "level": 0
    }
    
    stream_settings = {
        "network": "tcp"
    }
    
    if reality_config:
        vless_user["flow"] = "xtls-rprx-vision"
        stream_settings["security"] = "reality"
        stream_settings["realitySettings"] = {
            "serverName": reality_config["sni"],
            "fingerprint": reality_config["utls"],
            "publicKey": reality_config["pub_key"],
            "shortId": reality_config["short_id"],
            "spiderX": ""
        }
    
    config = {
        "log": {"loglevel": "warning"},
        "inbounds": [
            {"port": LOCAL_SOCKS_PORT, "listen": "127.0.0.1", "protocol": "socks", "settings": {"udp": True}},
            {"port": LOCAL_HTTP_PORT, "listen": "127.0.0.1", "protocol": "http"}
        ],
        "routing": {
            "domainStrategy": "AsIs",
            "rules": [
                {
                    "type": "field",
                    "port": "80,443,22",
                    "outboundTag": "proxy"
                },
                {
                    "type": "field",
                    "network": "tcp,udp",
                    "outboundTag": "block"
                }
            ]
        },
        "outbounds": [
            {
                "protocol": "vless",
                "tag": "proxy",
                "settings": {
                    "vnext": [{"address": server_ip, "port": server_port, "users": [vless_user]}]
                },
                "streamSettings": stream_settings
            },
            {"protocol": "freedom", "tag": "direct"},
            {"protocol": "blackhole", "tag": "block"}
        ]
    }
    
    config_path = "/usr/local/etc/xray/config.json"
    
    try:
        os.makedirs(os.path.dirname(config_path), exist_ok=True)
        with open(config_path, "w") as f:
            json.dump(config, f, indent=2)
        print(f"[SUCCESS] Configuration written to {config_path}")
    except PermissionError:
        print(f"[ERROR] Permission denied. Cannot write to {config_path}. Run with sudo.")
        sys.exit(1)
    except IOError as e:
        print(f"[ERROR] Failed to write configuration file: {e}")
        sys.exit(1)

def setup_service():
    if platform.system() == "Linux" and shutil.which("systemctl"):
        run_command(["systemctl", "daemon-reload"], "Reloading daemon")
        run_command(["systemctl", "restart", "xray"], "Restarting Xray Client")
        run_command(["systemctl", "enable", "xray"], "Ensuring Xray runs on startup")

def setup_ufw_firewall():
    if platform.system() != "Linux":
        return
        
    if not shutil.which("ufw"):
        print("\n[WARNING] UFW is not installed. Skipping firewall setup.")
        return

    print("\n[STEP] Configuring UFW Firewall for maximum client security...")
    
    ufw_commands = [
        ["ufw", "--force", "enable"],
        ["ufw", "default", "deny", "incoming"],
        ["ufw", "default", "allow", "outgoing"],
        ["ufw", "allow", "from", "127.0.0.1", "to", "127.0.0.1", "port", str(LOCAL_SOCKS_PORT)],
        ["ufw", "allow", "from", "127.0.0.1", "to", "127.0.0.1", "port", str(LOCAL_HTTP_PORT)]
    ]
    
    for cmd in ufw_commands:
        run_command(cmd, f"Applying firewall rule: {' '.join(cmd)}")

def main():
    if not is_admin():
        print("[ERROR] Please run this script as Administrator (Windows) or root/sudo (Linux).")
        sys.exit(1)
        
    install_throne()
    install_xray_core()
    
    server_ip, server_port, server_uuid, reality_config = gather_server_details()
    
    configure_xray_client(server_ip, server_port, server_uuid, reality_config)
    setup_service()
    setup_ufw_firewall()
    
    print("\n==========================================================")
    print("==== SECURE CLIENT SETUP COMPLETE ====")
    print("==========================================================")
    if reality_config:
         print(f" Protocol: VLESS + XTLS-REALITY (SNI: {reality_config['sni']}, uTLS: {reality_config['utls']})")
         
    if platform.system() == "Windows":
        print(f" Server info saved for: {server_ip}:{server_port}")
        print(" -> Launch the 'Throne' application from C:\\Throne to connect.")
    else:
        print("\n Your local proxy is now running securely!")
        print(f" SOCKS5 Proxy: 127.0.0.1:{LOCAL_SOCKS_PORT}")
        print(f" HTTP Proxy:   127.0.0.1:{LOCAL_HTTP_PORT}")
    print("==========================================================")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n[WARNING] Script interrupted by user (Ctrl+C). Exiting cleanly.")
        sys.exit(0)
    except Exception as e:
        print(f"\n[FATAL ERROR] An unexpected error occurred: {e}")
        sys.exit(1)
        