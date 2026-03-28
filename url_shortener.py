#!/usr/bin/env python3
"""url_shortener - URL shortener HTTP service."""
import argparse, hashlib, json, socket

store = {}

def shorten(url):
    h = hashlib.md5(url.encode()).hexdigest()[:6]
    store[h] = url
    return h

def handle(conn):
    data = conn.recv(8192).decode(errors='replace')
    if not data: return
    lines = data.split('\r\n')
    method, path, _ = lines[0].split(' ', 2)
    if method == "POST" and path == "/shorten":
        body = data.split('\r\n\r\n', 1)[1] if '\r\n\r\n' in data else ''
        try: url = json.loads(body)["url"]
        except: url = body.strip()
        code = shorten(url)
        resp = json.dumps({"short": code, "url": url})
        send(conn, 200, resp, "application/json")
    elif method == "GET" and path.startswith("/") and len(path) > 1:
        code = path[1:]
        if code in store:
            send(conn, 302, "", location=store[code])
        else:
            send(conn, 404, "Not found")
    else:
        info = json.dumps({"urls": len(store), "endpoints": ["POST /shorten", "GET /:code"]})
        send(conn, 200, info, "application/json")

def send(conn, code, body, ct="text/plain", location=None):
    reason = {200: "OK", 302: "Found", 404: "Not Found"}.get(code, "OK")
    headers = f"HTTP/1.1 {code} {reason}\r\nContent-Type: {ct}\r\nContent-Length: {len(body)}\r\n"
    if location: headers += f"Location: {location}\r\n"
    headers += "Connection: close\r\n\r\n"
    conn.sendall(headers.encode() + body.encode())

def main():
    p = argparse.ArgumentParser(description="URL shortener")
    p.add_argument("-p", "--port", type=int, default=8080)
    args = p.parse_args()
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(('0.0.0.0', args.port)); sock.listen(5)
    print(f"URL shortener on :{args.port}")
    try:
        while True:
            conn, _ = sock.accept()
            try: handle(conn)
            finally: conn.close()
    except KeyboardInterrupt: sock.close()

if __name__ == "__main__":
    main()
