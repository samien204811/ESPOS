import network
import machine
import asyncio
import time
import ssd1306
import hashlib
import binascii
import os

# --- Configuration ---
WIFI_SSID = "Vodafone-6464"
WIFI_PASS = "VbGDtuUMQBnK84YE"
SAVE_FILE = "canvas.bin"

# --- 1. Fast I2C OLED Setup (400kHz Clock Speed) ---
i2c = machine.I2C(0, scl=machine.Pin(22), sda=machine.Pin(21), freq=400000)
oled = ssd1306.SSD1306_I2C(128, 64, i2c)

# Restore saved canvas state from flash on boot if present
try:
    with open(SAVE_FILE, "rb") as f:
        saved_data = f.read()
        if len(saved_data) == 1024:
            oled.buffer[:] = saved_data
            oled.show()
except Exception:
    oled.fill(0)
    oled.text("Connecting...", 0, 0)
    oled.show()

# --- 2. Connect to Local Wi-Fi ---
wlan = network.WLAN(network.STA_IF)
wlan.active(True)
wlan.connect(WIFI_SSID, WIFI_PASS)

timeout = 15
while not wlan.isconnected() and timeout > 0:
    time.sleep(1)
    timeout -= 1

if not wlan.isconnected():
    oled.fill(0)
    oled.text("Wi-Fi Failed!", 0, 0)
    oled.show()
    raise RuntimeError("Could not connect to Wi-Fi")

ip_address = wlan.ifconfig()[0]

# --- 3. HTML Web Client ---
HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <title>OLED Canvas Studio</title>
  <style>
    :root {
      --bg: #0f172a;
      --card: #1e293b;
      --accent: #38bdf8;
      --success: #10b981;
      --danger: #ef4444;
      --text: #f8fafc;
    }
    * { box-sizing: border-box; touch-action: none; margin: 0; padding: 0; }
    body {
      font-family: system-ui, -apple-system, sans-serif;
      background: var(--bg);
      color: var(--text);
      display: flex;
      flex-direction: column;
      align-items: center;
      min-height: 100vh;
      padding: 16px;
    }
    .container {
      width: 100%;
      max-width: 480px;
      display: flex;
      flex-direction: column;
      gap: 12px;
      align-items: center;
    }
    .header {
      width: 100%;
      display: flex;
      justify-content: space-between;
      align-items: center;
    }
    .status-badge {
      font-size: 12px;
      padding: 4px 10px;
      border-radius: 99px;
      background: #334155;
      color: #94a3b8;
    }
    .status-badge.connected { background: #065f46; color: #34d399; }
    
    .canvas-card {
      background: var(--card);
      padding: 12px;
      border-radius: 16px;
      box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.5);
      border: 1px solid #334155;
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 8px;
      width: 100%;
    }
    
    .zoom-bar {
      width: 100%;
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 0 4px;
    }
    .zoom-controls {
      display: flex;
      gap: 4px;
      align-items: center;
    }
    .btn-sm {
      padding: 4px 10px;
      font-size: 12px;
      font-weight: bold;
      border-radius: 6px;
      border: none;
      background: #334155;
      color: var(--text);
      cursor: pointer;
    }

    .canvas-viewport {
      width: 384px;
      height: 192px;
      max-width: 100%;
      overflow: hidden;
      position: relative;
      background: #000;
      border-radius: 8px;
      border: 1px solid #475569;
      display: flex;
      align-items: center;
      justify-content: center;
    }

    canvas {
      background: #000;
      image-rendering: pixelated;
      width: 384px;
      height: 192px;
      cursor: crosshair;
    }

    .toolbar {
      width: 100%;
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 8px;
    }
    .btn {
      padding: 10px 14px;
      font-size: 14px;
      font-weight: 600;
      border: none;
      border-radius: 8px;
      background: #334155;
      color: var(--text);
      cursor: pointer;
    }
    .btn.active { background: var(--accent); color: #0f172a; }
    .btn-sync { background: var(--success); color: #0f172a; grid-column: span 3; font-size: 14px; padding: 12px; }
    .btn-danger { background: var(--danger); color: #fff; }

    .toggle-card {
      width: 100%;
      display: flex;
      align-items: center;
      justify-content: space-between;
      background: var(--card);
      padding: 10px 16px;
      border-radius: 12px;
      border: 1px solid #334155;
    }

    .switch {
      position: relative;
      display: inline-block;
      width: 44px;
      height: 24px;
    }
    .switch input { opacity: 0; width: 0; height: 0; }
    .slider {
      position: absolute;
      cursor: pointer;
      top: 0; left: 0; right: 0; bottom: 0;
      background-color: #334155;
      transition: .2s;
      border-radius: 24px;
    }
    .slider:before {
      position: absolute;
      content: "";
      height: 18px;
      width: 18px;
      left: 3px;
      bottom: 3px;
      background-color: white;
      transition: .2s;
      border-radius: 50%;
    }
    input:checked + .slider { background-color: var(--accent); }
    input:checked + .slider:before { transform: translateX(20px); }

    .stroke-selector {
      width: 100%;
      display: flex;
      align-items: center;
      justify-content: space-between;
      background: var(--card);
      padding: 10px 16px;
      border-radius: 12px;
      border: 1px solid #334155;
    }
    input[type=range] { accent-color: var(--accent); width: 60%; }
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h2>OLED Canvas</h2>
      <span id="status" class="status-badge">Connecting...</span>
    </div>

    <div class="canvas-card">
      <div class="zoom-bar">
        <span style="font-size:12px; color:#94a3b8;">Zoom: <strong id="zoomVal" style="color:#f8fafc;">100%</strong></span>
        <div class="zoom-controls">
          <button class="btn-sm" onclick="zoomOut()">-</button>
          <button class="btn-sm" onclick="zoomIn()">+</button>
          <button class="btn-sm" onclick="resetZoom()">Reset</button>
        </div>
      </div>

      <div class="canvas-viewport" id="viewport">
        <canvas id="cv" width="128" height="64"></canvas>
      </div>
    </div>

    <div class="stroke-selector">
      <span>Brush Size: <strong id="brushVal">1px</strong></span>
      <input type="range" id="brushSize" min="1" max="5" value="1">
    </div>

    <div class="toggle-card">
      <span>Live Sync to OLED</span>
      <label class="switch">
        <input type="checkbox" id="liveSyncToggle" checked onchange="toggleLiveSync(this.checked)">
        <span class="slider"></span>
      </label>
    </div>

    <div class="toolbar">
      <button id="drawBtn" class="btn active" onclick="setMode('draw')">Draw</button>
      <button id="eraseBtn" class="btn" onclick="setMode('erase')">Erase</button>
      <button class="btn btn-danger" onclick="clearCanvas()">Clear</button>
      <button class="btn btn-sync" onclick="syncNow()">Instant Sync Now</button>
    </div>
  </div>

  <script>
    const cv = document.getElementById('cv');
    const viewport = document.getElementById('viewport');
    const ctx = cv.getContext('2d', { willReadFrequently: true });
    
    const offCanvas = document.createElement('canvas');
    offCanvas.width = 128;
    offCanvas.height = 64;
    const offCtx = offCanvas.getContext('2d', { willReadFrequently: true });

    const statusEl = document.getElementById('status');
    const brushInput = document.getElementById('brushSize');
    const brushVal = document.getElementById('brushVal');
    const zoomVal = document.getElementById('zoomVal');

    let mode = 'draw';
    let drawing = false;
    let panning = false;
    let ws = null;
    let needsSync = false;
    let isLiveSyncEnabled = true;
    let lastX = 0, lastY = 0;

    let zoomLevel = 1.0;
    let panX = 0;
    let panY = 0;
    let startPanX = 0, startPanY = 0;

    offCtx.fillStyle = "black";
    offCtx.fillRect(0, 0, 128, 64);

    // Fetch existing buffer state from ESP memory on load
    async function loadSavedCanvas() {
      try {
        const res = await fetch('/get_canvas');
        if (res.ok) {
          const buf = await res.arrayBuffer();
          const bytes = new Uint8Array(buf);
          if (bytes.length === 1024) {
            const imgData = offCtx.createImageData(128, 64);
            for (let page = 0; page < 8; page++) {
              for (let x = 0; x < 128; x++) {
                const byte = bytes[(page << 7) + x];
                for (let bit = 0; bit < 8; bit++) {
                  const y = (page << 3) | bit;
                  const idx = ((y << 7) + x) << 2;
                  const val = (byte & (1 << bit)) ? 255 : 0;
                  imgData.data[idx] = val;
                  imgData.data[idx+1] = val;
                  imgData.data[idx+2] = val;
                  imgData.data[idx+3] = 255;
                }
              }
            }
            offCtx.putImageData(imgData, 0, 0);
            renderDisplay();
          }
        }
      } catch (e) {
        console.log("No saved canvas found or fetch failed.");
      }
    }

    function toggleLiveSync(enabled) {
      isLiveSyncEnabled = enabled;
      if (enabled) needsSync = true;
    }

    function renderDisplay() {
      ctx.fillStyle = "black";
      ctx.fillRect(0, 0, 128, 64);
      ctx.imageSmoothingEnabled = false;

      const sw = 128 / zoomLevel;
      const sh = 64 / zoomLevel;
      const sx = (128 - sw) / 2 - (panX / zoomLevel);
      const sy = (64 - sh) / 2 - (panY / zoomLevel);

      ctx.drawImage(offCanvas, sx, sy, sw, sh, 0, 0, 128, 64);
      if (isLiveSyncEnabled) needsSync = true;
    }

    function zoomIn() {
      zoomLevel = Math.min(zoomLevel + 0.25, 4.0);
      zoomVal.textContent = `${Math.round(zoomLevel * 100)}%`;
      renderDisplay();
    }

    function zoomOut() {
      zoomLevel = Math.max(zoomLevel - 0.25, 0.5);
      zoomVal.textContent = `${Math.round(zoomLevel * 100)}%`;
      renderDisplay();
    }

    function resetZoom() {
      zoomLevel = 1.0;
      panX = 0; panY = 0;
      zoomVal.textContent = '100%';
      renderDisplay();
    }

    viewport.addEventListener('wheel', (e) => {
      e.preventDefault();
      if (e.deltaY < 0) zoomIn();
      else zoomOut();
    }, { passive: false });

    function connectWS() {
      const wsUrl = `ws://${location.host}/ws`;
      ws = new WebSocket(wsUrl);

      ws.onopen = () => {
        statusEl.textContent = 'Ready';
        statusEl.classList.add('connected');
      };

      ws.onerror = () => {
        statusEl.textContent = 'Connection Error';
        statusEl.classList.remove('connected');
      };

      ws.onclose = () => {
        statusEl.textContent = 'Disconnected';
        statusEl.classList.remove('connected');
        setTimeout(connectWS, 2000);
      };
    }

    function getPos(e) {
      const rect = cv.getBoundingClientRect();
      const clientX = e.touches ? e.touches[0].clientX : e.clientX;
      const clientY = e.touches ? e.touches[0].clientY : e.clientY;
      
      const vx = Math.floor((clientX - rect.left) * (128 / rect.width));
      const vy = Math.floor((clientY - rect.top) * (64 / rect.height));

      const sw = 128 / zoomLevel;
      const sh = 64 / zoomLevel;
      const sx = (128 - sw) / 2 - (panX / zoomLevel);
      const sy = (64 - sh) / 2 - (panY / zoomLevel);

      const ox = Math.floor(sx + (vx / 128) * sw);
      const oy = Math.floor(sy + (vy / 64) * sh);

      return { x: ox, y: oy };
    }

    function drawLine(x0, y0, x1, y1) {
      offCtx.lineWidth = parseInt(brushInput.value);
      offCtx.lineCap = 'round';
      offCtx.strokeStyle = mode === 'draw' ? 'white' : 'black';
      
      offCtx.beginPath();
      offCtx.moveTo(x0, y0);
      offCtx.lineTo(x1, y1);
      offCtx.stroke();

      renderDisplay();
    }

    function start(e) {
      if (e.button === 1 || e.shiftKey) {
        panning = true;
        const clientX = e.touches ? e.touches[0].clientX : e.clientX;
        const clientY = e.touches ? e.touches[0].clientY : e.clientY;
        startPanX = clientX - panX;
        startPanY = clientY - panY;
        return;
      }

      drawing = true;
      const {x, y} = getPos(e);
      lastX = x; lastY = y;
      drawLine(x, y, x, y);
    }

    function draw(e) {
      if (panning) {
        const clientX = e.touches ? e.touches[0].clientX : e.clientX;
        const clientY = e.touches ? e.touches[0].clientY : e.clientY;
        panX = clientX - startPanX;
        panY = clientY - startPanY;
        renderDisplay();
        return;
      }

      if (!drawing) return;
      const {x, y} = getPos(e);
      drawLine(lastX, lastY, x, y);
      lastX = x; lastY = y;
    }

    function stop() { 
      drawing = false; 
      panning = false;
    }

    viewport.addEventListener('mousedown', start);
    window.addEventListener('mousemove', draw);
    window.addEventListener('mouseup', stop);
    viewport.addEventListener('touchstart', start);
    window.addEventListener('touchmove', draw);
    window.addEventListener('touchend', stop);

    brushInput.addEventListener('input', (e) => brushVal.textContent = e.target.value + 'px');

    function setMode(m) {
      mode = m;
      document.getElementById('drawBtn').classList.toggle('active', m === 'draw');
      document.getElementById('eraseBtn').classList.toggle('active', m === 'erase');
    }

    function clearCanvas() {
      offCtx.fillStyle = "black";
      offCtx.fillRect(0, 0, 128, 64);
      renderDisplay();
    }

    function encodeFrame() {
      const imgData = offCtx.getImageData(0, 0, 128, 64).data;
      const buffer = new Uint8Array(1024);
      
      for (let page = 0; page < 8; page++) {
        for (let x = 0; x < 128; x++) {
          let byte = 0;
          for (let bit = 0; bit < 8; bit++) {
            const y = (page << 3) | bit;
            const idx = ((y << 7) + x) << 2;
            if (imgData[idx] > 128) byte |= (1 << bit);
          }
          buffer[(page << 7) + x] = byte;
        }
      }
      return buffer;
    }

    function sendFrame() {
      if (ws && ws.readyState === WebSocket.OPEN) {
        ws.send(encodeFrame());
        needsSync = false;
      }
    }

    function syncNow() {
      sendFrame();
    }

    function syncLoop() {
      if (isLiveSyncEnabled && needsSync && ws && ws.readyState === WebSocket.OPEN && ws.bufferedAmount === 0) {
        sendFrame();
      }
      requestAnimationFrame(syncLoop);
    }

    loadSavedCanvas();
    connectWS();
    syncLoop();
  </script>
</body>
</html>
"""

# --- 4. Asynchronous Web & WebSocket Server ---
async def handle_client(reader, writer):
    try:
        header_bytes = b""
        while True:
            line = await reader.readline()
            if not line or line == b"\r\n":
                break
            header_bytes += line

        header_str = header_bytes.decode('utf-8', 'ignore')

        if 'GET /ws' in header_str or 'Upgrade: websocket' in header_str:
            sec_key = ""
            for l in header_str.split("\r\n"):
                if l.lower().startswith("sec-websocket-key:"):
                    sec_key = l.split(":", 1)[1].strip()
                    break

            if sec_key:
                sha1 = hashlib.sha1((sec_key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest()
                accept_key = binascii.b2a_base64(sha1).decode().strip()

                response = (
                    "HTTP/1.1 101 Switching Protocols\r\n"
                    "Upgrade: websocket\r\n"
                    "Connection: Upgrade\r\n"
                    f"Sec-WebSocket-Accept: {accept_key}\r\n\r\n"
                )
                writer.write(response.encode())
                await writer.drain()

                while True:
                    head = await reader.readexactly(2)
                    if not head:
                        break
                    
                    length = head[1] & 127
                    if length == 126:
                        length = int.from_bytes(await reader.readexactly(2), 'big')

                    masks = await reader.readexactly(4)
                    payload = bytearray(await reader.readexactly(length))

                    for i in range(len(payload)):
                        payload[i] ^= masks[i % 4]

                    if len(payload) == 1024:
                        oled.buffer[:] = payload
                        oled.show()
                        # Save frame directly to Flash Memory
                        try:
                            with open(SAVE_FILE, "wb") as f:
                                f.write(payload)
                        except Exception:
                            pass

        elif 'GET /get_canvas' in header_str:
            try:
                with open(SAVE_FILE, "rb") as f:
                    data = f.read()
                response = f"HTTP/1.1 200 OK\r\nContent-Type: application/octet-stream\r\nContent-Length: {len(data)}\r\n\r\n".encode() + data
            except Exception:
                response = b"HTTP/1.1 404 Not Found\r\n\r\n"
            writer.write(response)
            await writer.drain()
            await writer.aclose()

        else:
            response = "HTTP/1.1 200 OK\r\nContent-Type: text/html\r\nContent-Length: {}\r\n\r\n{}".format(len(HTML), HTML)
            writer.write(response.encode())
            await writer.drain()
            await writer.aclose()

    except Exception:
        pass
    finally:
        try:
            await writer.aclose()
        except:
            pass

async def main():
    server = await asyncio.start_server(handle_client, "0.0.0.0", 80)
    print("Server running...")
    while True:
        await asyncio.sleep(2000)

asyncio.run(main())