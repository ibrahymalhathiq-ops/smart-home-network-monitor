#!/usr/bin/env python3
"""Smart Home Network Monitor - discovers devices, alerts on new ones, checks risky open ports."""
import socket, subprocess, json, os, datetime, concurrent.futures, ipaddress

RISKY_PORTS = {21:"FTP",23:"Telnet",445:"SMB",3389:"RDP",5900:"VNC"}
STATE_FILE = os.path.join(os.path.dirname(__file__), "known_devices.json")

def local_network():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80)); ip = s.getsockname()[0]
    finally: s.close()
    return ipaddress.ip_network(ip + "/24", strict=False)

def ping(ip):
    r = subprocess.run(["ping","-c","1","-W","1",str(ip)], capture_output=True)
    return str(ip) if r.returncode == 0 else None

def scan_ports(ip):
    open_ports = []
    for port, name in RISKY_PORTS.items():
        with socket.socket() as s:
            s.settimeout(0.5)
            if s.connect_ex((ip, port)) == 0:
                open_ports.append(f"{port} ({name})")
    return open_ports

def main():
    net = local_network()
    print(f"Scanning {net} ...")
    with concurrent.futures.ThreadPoolExecutor(max_workers=50) as ex:
        devices = [d for d in ex.map(ping, net.hosts()) if d]
    known = set()
    if os.path.exists(STATE_FILE):
        known = set(json.load(open(STATE_FILE)))
    new = [d for d in devices if d not in known]
    print(f"\nDevices online: {len(devices)}")
    for d in devices:
        tag = "  <-- NEW DEVICE!" if d in new else ""
        ports = scan_ports(d)
        warn = f"  risky open ports: {', '.join(ports)}" if ports else ""
        print(f"  {d}{tag}{warn}")
    if new:
        print(f"\nALERT: {len(new)} new device(s) joined your network: {', '.join(new)}")
    json.dump(devices, open(STATE_FILE, "w"))
    print(f"\nReport saved. {datetime.datetime.now():%Y-%m-%d %H:%M}")

if __name__ == "__main__":
    main()
