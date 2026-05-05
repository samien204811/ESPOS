import network
import socket
import time


class ESP32OS:
    def __init__(self):
        self.wlan = network.WLAN(network.STA_IF)
        self.server_socket = None

    # -------------------------
    # CONNECT TO HOME NETWORK
    # -------------------------
    def connect_wifi(self, ssid, password, timeout=15):
        self.wlan.active(True)

        if not self.wlan.isconnected():
            print("Connecting to WiFi...")
            self.wlan.connect(ssid, password)

            start = time.time()

            while not self.wlan.isconnected():
                if time.time() - start > timeout:
                    print("WiFi connection failed")
                    return False
                time.sleep(0.5)

        print("Connected to WiFi")
        print("Network config:", self.wlan.ifconfig())
        return True

    # -------------------------
    # UI (your OS homepage)
    # -------------------------
    def html_ui(self):
        return """
        <html>
        <head>
            <title>ESP32 OS</title>
            <style>
                body { font-family: Arial; background:#0f0f0f; color:#00ff88; text-align:center; }
                button { padding:10px; margin:10px; }
                .card { margin:20px; padding:20px; border:1px solid #00ff88; display:inline-block; }
            </style>
        </head>

        <body>
            <h1>ESP32 Web OS</h1>

            <div class="card">
                <button onclick="scan()">WiFi Scan</button>
                <pre id="out"></pre>
            </div>

            <script>
                function scan(){
                    fetch('/api/scan')
                    .then(r => r.text())
                    .then(d => document.getElementById('out').innerText = d);
                }
            </script>
        </body>
        </html>
        """

    # -------------------------
    # TOOL: WIFI SCANNER
    # -------------------------
    def scan_wifi(self):
        scan_wlan = network.WLAN(network.STA_IF)
        scan_wlan.active(True)

        nets = scan_wlan.scan()
        result = []

        for n in nets:
            ssid = n[0].decode()
            rssi = n[3]
            result.append(f"{ssid} ({rssi})")

        return "\n".join(result)

    # -------------------------
    # API ROUTER
    # -------------------------
    def handle_request(self, request):
        if "/api/scan" in request:
            return self.scan_wifi()

        return self.html_ui()

    # -------------------------
    # WEB SERVER
    # -------------------------
    def start_server(self):
        addr = socket.getaddrinfo('0.0.0.0', 80)[0][-1]

        self.server_socket = socket.socket()
        self.server_socket.bind(addr)
        self.server_socket.listen(5)

        print("OS running on:")
        print(self.wlan.ifconfig()[0])

        while True:
            client, addr = self.server_socket.accept()
            request = client.recv(1024).decode()

            response = self.handle_request(request)

            client.send("HTTP/1.1 200 OK\r\nContent-Type: text/html\r\n\r\n")
            client.send(response)
            client.close()