import network
import socket
import machine
import time
import ujson
from os_oled import OLEDDisplay



class ESP32OS:
    def __init__(self):
        self.wlan = network.WLAN(network.STA_IF)
        self.oled = None
        self.oled_on = False
        self.display = OLEDDisplay()
        
    # OLED (Handeled in os_oled.py)
    
    def toggle_oled(self):
        return self.display.toggle_oled()

    def update_oled(self):
        self.display.refresh()
        

    # -------------------------
    # WIFI CONNECT
    # -------------------------
    def connect_wifi(self, ssid, password):
        self.wlan.active(True)
        self.wlan.connect(ssid, password)

        while not self.wlan.isconnected():
            pass

        print("Connected:", self.wlan.ifconfig())
        self.ip = self.wlan.ifconfig()[0]
        return True

    # -------------------------
    # READ FILE
    # -------------------------
    def read_file(self, path):
        try:
            with open(path, "r") as f:
                return f.read()
        except:
            return "404 Not Found"

    # -------------------------
    # MIME TYPES
    # -------------------------
    def mime(self, path):
        if path.endswith(".html"):
            return "text/html"
        if path.endswith(".css"):
            return "text/css"
        if path.endswith(".js"):
            return "application/javascript"
        return "text/plain"
    
    def url_decode(self, s):
        s = s.replace('+', ' ')
        parts = s.split('%')
        if len(parts) == 1:
            return s
        result = parts[0]
        for p in parts[1:]:
            try:
                result += chr(int(p[:2], 16)) + p[2:]
            except:
                result += '%' + p
        return result
    
    # -------------------------
    # Handle API
    # -------------------------
    def handle_api(self, path):

        # /api/ping
        if path == "/api/ping":
            return "text/plain", "pong"
        
        # /api/oled
        if path == "/api/oled":
            state = self.toggle_oled()

            return "application/json", ujson.dumps({
                "oled": state,
                "status": "ON" if state else "OFF"
            })

        # /api/cmd?c=xxx
        if path.startswith("/api/cmd"):
            try:
                if "c=" in path:
                    cmd_encoded = path.split("c=")[1]
                    cmd_raw = self.url_decode(cmd_encoded)
                    cmd_parts = cmd_raw.split(" ")

                    cmd = cmd_parts[0]
                    args = cmd_parts[1:]
                else:
                    cmd = ""

                # ---- SYSTEM COMMANDS ----
                if cmd == "mem":
                    import gc
                    gc.collect()
                    return "text/plain", "Free RAM: {}".format(gc.mem_free())

                elif cmd == "time":
                    return "text/plain", str(time.time())

                elif cmd == "scan":
                    nets = self.wlan.scan()
                    result = []

                    for n in nets:
                        result.append({
                            "ssid": n[0].decode(),
                            "rssi": n[3]
                        })

                    return "application/json", ujson.dumps(result)
                
                elif cmd == "ping":
                    if len(args) == 0:
                        return "text/plain", "Usage: ping <ip>"

                    ip = args[0]

                    try:
                        s = socket.socket()
                        s.settimeout(2)
                        start = time.ticks_ms()
                        s.connect((ip, 80))   # try HTTP port
                        s.close()
                        end = time.ticks_ms()

                        latency = time.ticks_diff(end, start)
                        return "text/plain", "Reply from {}: time={}ms".format(ip, latency)

                    except:
                        return "text/plain", "Host unreachable"
                    
                elif cmd == "portscan":
                    if len(args) == 0:
                        return "text/plain", "Usage: portscan <ip>"

                    ip = args[0]
                    open_ports = []

                    common_ports = [21, 22, 23, 80, 443, 8080]

                    for port in common_ports:
                        try:
                            s = socket.socket()
                            s.settimeout(0.5)
                            s.connect((ip, port))
                            s.close()
                            open_ports.append(port)
                        except:
                            pass

                    return "application/json", ujson.dumps(open_ports)

                elif cmd == "ip":
                    return "text/plain", self.wlan.ifconfig()[0]
                
                elif cmd == "wifi":
                    try:
                        ssid = self.wlan.config('essid') if self.wlan.isconnected() else "Not Connected"
                        ip = self.wlan.ifconfig()[0]
                        rssi = self.wlan.status('rssi') if self.wlan.isconnected() else 0

                        data = {
                            "ssid": ssid,
                            "ip": ip,
                            "rssi": rssi
                        }

                        return "application/json", ujson.dumps(data)

                    except Exception as e:
                        return "text/plain", "Error: " + str(e)

                else:
                    return "text/plain", "Unknown cmd: " + cmd

            except Exception as e:
                return "text/plain", "Error: " + str(e)

        return None

    # -------------------------
    # ROUTER
    # -------------------------
    def handle_request(self, request):

        try:
            path = request.split(" ")[1]
        except:
            path = "/"

        # root → index.html in assets
        if path == "/":
            path = "/assets/index.html"
        
        elif path == "/browser":
            path = "/assets/browser.html"

        # serve static assets
        if path.startswith("/assets/"):
            content = self.read_file(path)
            return self.mime(path), content

        # API handling
        if path.startswith("/api/"):
            result = self.handle_api(path)
            if result:
                return result

        return "text/plain", "404"

    # -------------------------
    # SERVER
    # -------------------------
    def start_server(self):
        addr = socket.getaddrinfo('0.0.0.0', 80)[0][-1]

        s = socket.socket()
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(addr)
        s.listen(5)
        s.settimeout(0.5)

        print("OS running at:", self.wlan.ifconfig()[0])

        last_oled_update = time.ticks_ms()

        while True:
            try:
                client, addr = s.accept()

                request = client.recv(1024).decode()

                mime, response = self.handle_request(request)

                client.send("HTTP/1.1 200 OK\r\n")
                client.send("Content-Type: {}\r\n\r\n".format(mime))
                client.send(response)

                client.close()

            except OSError:
                # Timeout: no incoming connection
                pass

            except Exception as e:
                print("Server error:", e)

            # Independent OLED refresh
            if time.ticks_diff(
                time.ticks_ms(), last_oled_update
            ) >= 2000:
                self.update_oled()
                last_oled_update = time.ticks_ms()

