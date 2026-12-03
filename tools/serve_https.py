"""Serve the web/ folder over HTTPS so phones (iOS / Android) on the same Wi-Fi can use the camera.

Phones only allow camera access on https:// pages, so this creates a self-signed certificate
(once, using openssl from Git for Windows) and serves on https://<PC-IP>:8443/demo_en.html

Usage:  python tools/serve_https.py [port]
"""
import http.server
import socket
import ssl
import subprocess
import sys
from functools import partial
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
CERT_DIR = ROOT / "tools" / "certs"
CERT, KEY = CERT_DIR / "cert.pem", CERT_DIR / "key.pem"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8443


def lan_ips():
    ips = set()
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))  # no packet is sent; just picks the outgoing interface
        ips.add(s.getsockname()[0])
        s.close()
    except OSError:
        pass
    try:
        ips.update(i[4][0] for i in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET))
    except OSError:
        pass
    ips.discard("127.0.0.1")
    return sorted(ips)


def make_cert(ips):
    if CERT.exists() and KEY.exists():
        return
    CERT_DIR.mkdir(parents=True, exist_ok=True)
    san = ",".join(["DNS:localhost", "IP:127.0.0.1"] + [f"IP:{ip}" for ip in ips])
    openssl = "openssl"
    git_ssl = Path(r"C:\Program Files\Git\usr\bin\openssl.exe")
    if git_ssl.exists():
        openssl = str(git_ssl)
    try:
        subprocess.run([openssl, "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "825",
                        "-keyout", str(KEY), "-out", str(CERT), "-subj", "/CN=CamPhotoscan",
                        "-addext", f"subjectAltName={san}"], check=True, capture_output=True)
        print(f"Created certificate: {CERT}")
    except (OSError, subprocess.CalledProcessError) as e:
        sys.exit(f"Could not create certificate (is openssl / Git for Windows installed?): {e}")


def main():
    ips = lan_ips()
    make_cert(ips)
    handler = partial(http.server.SimpleHTTPRequestHandler, directory=str(WEB))
    httpd = http.server.ThreadingHTTPServer(("0.0.0.0", PORT), handler)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(CERT, KEY)
    httpd.socket = ctx.wrap_socket(httpd.socket, server_side=True)
    print("\nOpen on this PC :  https://localhost:%d/demo_en.html" % PORT)
    for ip in ips:
        print("Open on phone   :  https://%s:%d/demo_en.html" % (ip, PORT))
    print("\nThe browser will warn 'not private' (self-signed) -> Advanced -> Proceed / Visit website.")
    print("Press Ctrl+C to stop.\n")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
