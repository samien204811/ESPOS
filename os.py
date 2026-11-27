import network
import socket
import machine
import time
import ujson
from os_oled import OLEDDisplay
from usb_serial import USBSerialOutput
import ujson



class ESP32OS:
    def __init__(self):
        self.wlan = network.WLAN(network.STA_IF)
        self.oled = None
        self.oled_on = False
        self.display = OLEDDisplay()
        self.usb_serial = USBSerialOutput()
        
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
    
    
    def read_http_request(self, client):
        request = b""

        # Read until HTTP headers are complete.
        while b"\r\n\r\n" not in request:
            chunk = client.recv(512)

            if not chunk:
                break

            request += chunk

            if len(request) > 4096:
                raise ValueError("HTTP headers too large")

        if b"\r\n\r\n" not in request:
            return request

        headers, body = request.split(b"\r\n\r\n", 1)

        content_length = 0

        for line in headers.split(b"\r\n")[1:]:
            if line.lower().startswith(b"content-length:"):
                content_length = int(line.split(b":", 1)[1].strip())
                break

        if content_length > 8192:
            raise ValueError("HTTP body too large")

        # Read the remaining body.
        while len(body) < content_length:
            chunk = client.recv(min(512, content_length - len(body)))

            if not chunk:
                break

            body += chunk

        return headers + b"\r\n\r\n" + body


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
            # The HTTP request is received as bytes.
            headers, body = request.split(b"\r\n\r\n", 1)

            request_line = headers.split(b"\r\n", 1)[0].decode("utf-8")
            parts = request_line.split(" ")

            method = parts[0]
            path = parts[1]

        except Exception:
            return "text/plain", "400 Bad Request"

        # ---------------------------------
        # TOOLBOX -> ESP32 -> USB SERIAL
        # ---------------------------------
        if method == "POST" and path == "/api/sensors/transmit":
            try:
                payload = ujson.loads(body.decode("utf-8"))
                record = payload.get("record", "")

                if not isinstance(record, str) or not record:
                    raise ValueError("Invalid sensor record")

                success = self.usb_serial.send(record)

                return "application/json", ujson.dumps({
                    "success": success,
                    "records_sent": self.usb_serial.records_sent,
                    "error": self.usb_serial.last_error
                })

            except Exception as error:
                return "application/json", ujson.dumps({
                    "success": False,
                    "error": str(error)
                })

        # ---------------------------------
        # STATIC PAGES
        # ---------------------------------
        if path == "/":
            path = "/assets/index.html"

        elif path == "/browser":
            path = "/assets/browser.html"

        if path.startswith("/assets/"):
            return self.mime(path), self.read_file(path)

        # ---------------------------------
        # SENSOR STATUS
        # ---------------------------------
        if path == "/api/sensors/status":
            return (
                "application/json",
                ujson.dumps(self.usb_serial.get_status())
            )

        # ---------------------------------
        # OTHER API ROUTES
        # ---------------------------------
        if path.startswith("/api/"):
            result = self.handle_api(path)

            if result:
                return result

        return "text/plain", "404 Not Found"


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

                request = self.read_http_request(client)
                mime, response = self.handle_request(request)

                if isinstance(response, str):
                    response = response.encode("utf-8")

                header = (
                    "HTTP/1.1 200 OK\r\n"
                    "Content-Type: {}\r\n"
                    "Content-Length: {}\r\n"
                    "Connection: close\r\n"
                    "\r\n"
                ).format(mime, len(response))

                client.send(header.encode("utf-8"))
                client.send(response)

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

