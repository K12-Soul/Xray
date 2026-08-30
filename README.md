[Throne_Xray_Proxy_System_README.md](https://github.com/user-attachments/files/31620004/Throne_Xray_Proxy_System_README.md)
# Throne & Xray Multi-User Proxy System: Comprehensive Documentation

This documentation provides an in-depth overview, detailed setup instructions, and extensive troubleshooting steps for deploying a robust VLESS + XTLS-REALITY proxy network using the provided Python orchestration scripts. 

This system is designed to provide secure, undetectable internet access by masking proxy traffic as standard web traffic to popular domains.

---

## 1. System Overview & Network Topology

The proxy network consists of a central server handling incoming connections and client applications routing local traffic securely to the server.

* **Core Protocol**: The system utilizes the **VLESS + XTLS-REALITY** proxy protocol. VLESS is a lightweight, stateless protocol, while XTLS-REALITY eliminates the need for a dedicated domain name and SSL certificate by dynamically masking your traffic as standard TLS connections to whitelisted websites.
* **Server Node**: The server listens for encrypted connections on port `443` (the standard HTTPS port). It masquerades traffic behind a decoy SNI (Server Name Indication) domain (e.g., `www.microsoft.com` or `www.apple.com`) to evade Deep Packet Inspection (DPI) and active probing.
* **Client Node**: The client script securely routes the user's traffic to the server. To make this connection usable by local applications (like web browsers), the client exposes two local proxy ports:
  * **SOCKS5 Proxy**: `127.0.0.1:1080` (Ideal for generic application routing, Telegram, etc.)
  * **HTTP Proxy**: `127.0.0.1:1081` (Ideal for standard web browser proxy extensions like FoxyProxy or SwitchyOmega).

---

## 2. Server Setup (`x-ray_server.py`)

The server script establishes the central node that clients will connect to. It is intended to be run on a fresh Linux VPS (Virtual Private Server) such as Ubuntu or Debian.

### Prerequisites
* You must run the server setup script with `root` (sudo) privileges.
* Ensure port `443` is open on your server's provider firewall (AWS, DigitalOcean, etc.).

### Deployment Steps
1. **Initialization**: Run the script. You will be prompted to specify your desired decoy SNI domain. This should be a high-traffic, TLS 1.3 enabled domain (default: `www.microsoft.com`).
2. **User Allocation**: Input the number of independent user profiles you wish to generate. Each user gets their own credentials to prevent overlapping sessions.
3. **Automated Installation**: The script automatically downloads and installs the official Xray server core from the XTLS GitHub repository.
4. **Cryptographic Generation**: 
   * The script generates a master `x25519` Key Pair (Private/Public) for the server's REALITY configuration.
   * It generates unique `UUID`s and `ShortId`s for every requested user.
5. **Output & Distribution**: Upon successful completion, the console will display the **Server Public IP**, **REALITY Public Key**, **Custom SNI**, and individual user credentials. 
   * *Important*: Distribute the specific `UUID` and `ShortId`, along with the Server IP, Port (443), and Public Key, to each respective user securely. The Private Key never leaves the server.

---

## 3. Client Setup (`Unified_V2RAY_client.py`)

The client script configures a local machine (Windows or Linux) to route traffic securely to your newly created server.

### Prerequisites
* **Windows**: The script must be run as an Administrator (Right-click Command Prompt/PowerShell -> Run as Administrator).
* **Linux**: The script must be run with `root/sudo` privileges.

### Deployment Steps
1. **Automated Fetching**: The script automatically fetches the latest Throne proxy client release from GitHub and extracts it to the appropriate system directory.
2. **Dependency Resolution (Linux)**: On Linux, the script queries your local package manager (`apt`, `dnf`, or `pacman`) to install required tools like `unzip` and `wget`.
3. **Configuration Prompts**: You will be prompted to enter the connection details provided by the server administrator:
   * Server IP
   * VLESS Port (Default 443)
   * UUID
   * Custom SNI
   * REALITY Public Key
   * REALITY ShortId (Optional, but recommended if generated)
   * uTLS Fingerprint (e.g., `chrome`, `firefox`, `random`)
4. **Security & Routing Integration**:
   * **Linux**: The script sets up strict routing rules (blocking unwanted local network exposure), configures the `xray` systemd service, and applies `UFW` firewall exceptions specifically for the local SOCKS (1080) and HTTP (1081) ports to ensure maximum client security.
   * **Windows**: The Throne application is cleanly extracted to `C:\Throne`. 
5. **Connection Execution**: 
   * **Linux**: The proxy runs automatically in the background as a system service.
   * **Windows**: You must navigate to `C:\Throne` and manually launch the Throne executable to initiate the connection.
6. **Application Configuration**: Point your browser (via an extension) or your system proxy settings to `127.0.0.1:1080` (SOCKS5).

---

## 4. System Uninstallation (`Uninstall.py`)

If you need to completely wipe the proxy system from a device, use the provided uninstallation script. It guarantees a clean slate.

### Prerequisites
* Requires Administrator (Windows) or `root/sudo` (Linux) privileges.

### Cleanup Process
* **Warning**: This process completely removes Throne, Xray-core, your `config.json` files, and reverts local firewall rules.
* **Linux Cleanup**: 
  * Gracefully stops and disables the Xray background systemd service.
  * Removes the systemd service file.
  * Recursively deletes `/usr/local/bin/xray`, `/usr/local/share/xray`, `/usr/local/etc/xray`, and `/opt/throne`.
  * Deletes the UFW firewall rules that previously allowed traffic on ports 1080 and 1081.
* **Windows Cleanup**: Forcefully deletes the `C:\Throne` directory and all of its contents, leaving no residual configurations behind.

---

## 5. Troubleshooting & Common Issues

* **Permission Denied Errors**: All three scripts require administrative access to install services, extract archives to system directories, or modify firewalls. If you see permission errors, ensure you are using `sudo` (Linux) or an Admin prompt (Windows).
* **Port Conflicts (1080/1081)**: If another application on your client machine is already using port 1080 or 1081, the client will fail to bind. Check for running instances of other VPNs or proxies.
* **System Time Synchronization**: VLESS and XTLS protocols are highly sensitive to time discrepancies. If the client cannot connect, ensure the system time on *both* the server and the client are synchronized using NTP. A time difference of more than 90 seconds will cause connections to be dropped.
* **Invalid Port Configurations**: When setting up the client, ensure the VLESS port entered is a valid number between `1` and `65535` (usually `443`).
* **Archive Extraction Failures**: If the client script fails with a "Corrupted archive" message, the downloaded GitHub zip file is invalid. This is usually caused by an interrupted network connection or GitHub API rate limits. Wait a few minutes and try again.
* **Unsupported Linux Package Managers**: If your Linux distribution does not use `apt`, `dnf`, or `pacman` (e.g., Alpine or openSUSE), the client script will issue a warning. You must manually install `unzip` and `wget` before running the client script.
* **Missing REALITY Keys**: If the server script fails to parse the REALITY keys from Xray during setup, ensure the Xray core was installed correctly and that your server architecture is supported (AMD64/ARM64).
