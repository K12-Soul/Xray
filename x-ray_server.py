#!/usr/bin/env python3
import subprocess
import os
import sys
import json
import urllib.request

def is_root():
    return os.geteuid() == 0

def run_command(command, description, shell=False, capture_output=False):
    print(f"[STEP] {description}...")
    try:
        if capture_output:
            result = subprocess.run(command, check=True, shell=shell, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            return result.stdout.strip()
        else:
            subprocess.run(command, check=True, shell=shell)
    except subprocess.CalledProcessError as e:
        print(f"[ERROR] Failed: {description}")
        if capture_output:
            print(f"Error output: {e.stderr}")
        sys.exit(1)

def install_xray_server():
    if os.path.exists("/usr/local/bin/xray"):
        print("\n[STEP] Xray is already installed on the server. Skipping download.")
        return
        
    install_cmd = 'bash -c "$(curl -L https://raw.githubusercontent.com/XTLS/Xray-install/main/install-release.sh)" @ install'
    run_command(install_cmd, "\nDownloading and installing official Xray server core", shell=True)

def generate_credentials(num_users):
    print(f"\n[STEP] Generating Server Keys and {num_users} User Profile(s)...")
    
    # Generate the master x25519 Key Pair for the server
    keys_output = run_command(["xray", "x25519"], "Generating REALITY x25519 key pair", capture_output=True)
    
    private_key = None
    public_key = None
    
    for line in keys_output.split('\n'):
        if "Private key:" in line:
            private_key = line.split("Private key:")[1].strip()
        elif "Public key:" in line:
            public_key = line.split("Public key:")[1].strip()
            
    if not private_key or not public_key:
        print("[ERROR] Failed to parse REALITY keys from Xray.")
        sys.exit(1)
        
    # Generate unique UUIDs and ShortIds for each user
    users = []
    short_ids = []
    
    for i in range(num_users):
        uuid = run_command(["xray", "uuid"], f"Generating Xray UUID for User {i+1}", capture_output=True)
        short_id = run_command("openssl rand -hex 4", f"Generating ShortId for User {i+1}", shell=True, capture_output=True)
        
        users.append({
            "name": f"User_{i+1}",
            "uuid": uuid,
            "short_id": short_id
        })
        short_ids.append(short_id)
    
    return users, short_ids, private_key, public_key

def get_public_ip():
    try:
        req = urllib.request.Request("https://api.ipify.org")
        with urllib.request.urlopen(req, timeout=5) as response:
            return response.read().decode('utf-8').strip()
    except Exception:
        return "YOUR_SERVER_IP"

def configure_xray_server(users, short_ids, private_key, sni):
    print("\n[STEP] Generating multi-user server config.json...")
    
    # Build the clients list dynamically
    client_configs = []
    for user in users:
        client_configs.append({
            "id": user["uuid"],
            "flow": "xtls-rprx-vision",
            "email": user["name"]
        })

    config = {
        "log": {
            "loglevel": "warning"
        },
        "inbounds": [
            {
                "listen": "0.0.0.0",
                "port": 443,
                "protocol": "vless",
                "settings": {
                    "clients": client_configs,
                    "decryption": "none"
                },
                "streamSettings": {
                    "network": "tcp",
                    "security": "reality",
                    "realitySettings": {
                        "dest": f"{sni}:443",
                        "serverNames": [sni],
                        "privateKey": private_key,
                        "shortIds": short_ids
                    }
                }
            }
        ],
        "outbounds": [
            {
                "protocol": "freedom",
                "tag": "direct"
            },
            {
                "protocol": "blackhole",
                "tag": "block"
            }
        ]
    }
    
    config_path = "/usr/local/etc/xray/config.json"
    os.makedirs(os.path.dirname(config_path), exist_ok=True)
    with open(config_path, "w") as f:
        json.dump(config, f, indent=2)

def main():
    if not is_root():
        print("[ERROR] Please run this script as root (sudo).")
        sys.exit(1)
        
    print("==========================================================")
    print("==== MULTI-USER XRAY SERVER SETUP ====")
    print("==========================================================")
    
    default_sni = "www.microsoft.com"
    sni_input = input(f"Enter decoy SNI domain (Default: {default_sni}): ").strip()
    sni = sni_input if sni_input else default_sni
    
    while True:
        try:
            num_users = int(input("How many users do you want to create? (e.g., 3): ").strip())
            if num_users < 1:
                print("You must create at least 1 user.")
                continue
            break
        except ValueError:
            print("Please enter a valid number.")
    
    install_xray_server()
    users, short_ids, private_key, public_key = generate_credentials(num_users)
    configure_xray_server(users, short_ids, private_key, sni)
    
    run_command(["systemctl", "restart", "xray"], "\nRestarting Xray Server Service")
    run_command(["systemctl", "enable", "xray"], "Enabling Xray on startup")
    
    server_ip = get_public_ip()
    
    print("\n==========================================================")
    print("==== SERVER SETUP COMPLETE ====")
    print("==========================================================")
    print(f" Server IP:          {server_ip}")
    print(f" VLESS Port:         443")
    print(f" Custom SNI:         {sni}")
    print(f" REALITY Public Key: {public_key}")
    print("\n--- USER CREDENTIALS ---")
    
    for user in users:
        print(f"\n {user['name']}:")
        print(f"  UUID:     {user['uuid']}")
        print(f"  ShortId:  {user['short_id']}")
        
    print("\n==========================================================")
    print("Distribute the Server IP, Public Key, Custom SNI, and individual UUID/ShortId to each respective user.")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n[WARNING] Script interrupted. Exiting cleanly.")
        sys.exit(0)