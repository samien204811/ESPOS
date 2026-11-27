class Shell {
  constructor(output) {
    this.output = output;
    this.history = [];
    this.historyIndex = -1;

    // ── SYSTEM API exposed to JS shell ──
    const cmd = async (c) => {
      const r = await fetch(`/api/cmd?c=${encodeURIComponent(c)}`);
      return r.text();
    };

    this.sys = {
      time: () => new Date().toString(),
      mem: () => cmd("mem"),
      ip: () => cmd("ip"),
      scan: () => cmd("scan"),
      ping: (ip) => cmd(`ping ${ip}`),
      portscan: (ip) => cmd(`portscan ${ip}`),
      wifi: async () => {
        const r = await fetch("/api/cmd?c=wifi");
        return r.json();
      },
    };

    // ── JS runtime context (safe-ish sandbox) ──
    this.context = {
      console,
      sys: this.sys,
    };
  }

  print(text) {
    this.output.insertAdjacentText("beforeend", text + "\n");
    this.output.scrollTop = this.output.scrollHeight;
  }

  async execute(input) {
    if (!input.trim()) return;

    this.print("$ " + input);

    this.history.push(input);
    this.historyIndex = this.history.length;

    // ─────────────────────────
    // BUILT-IN COMMANDS
    // ─────────────────────────

    if (input === "clear") {
      this.output.innerText = "";
      return;
    }

    if (input === "help") {
      this.print(`
FlexOS Shell Commands:

General:
  help                Show this help
  clear               Clear terminal
  js <code>           Execute JavaScript

System (Direct):
  mem                 Show free memory
  ip                  Show device IP
  scan                Scan WiFi networks
  ping <ip>           Ping a host
  portscan <ip>       Scan common ports

JS API (use with 'js' or direct):
  sys.time()          
  sys.mem()
  sys.ip()
  sys.scan()
  sys.ping("ip")
  sys.portscan("ip")

Examples:
  ping 192.168.0.1
  portscan 192.168.0.1
  js await sys.ping("192.168.0.1")
`);
      return;
    }

    // ─────────────────────────
    // JS EXECUTION (ASYNC CAPABLE)
    // ─────────────────────────
    if (input.startsWith("js ")) {
      const code = input.slice(3);

      try {
        const AsyncFunction = Object.getPrototypeOf(
          async function () { },
        ).constructor;

        const fn = new AsyncFunction(
          "sys",
          `
  "use strict";
  const console = undefined;
  return (async () => { 
    return (${code});
  })();
  `,
        );

        const result = await fn(this.sys);

        this.print("=> " + JSON.stringify(result));
      } catch (err) {
        this.print("JS ERROR: " + err.message);
      }

      return;
    }

    // ─────────────────────────
    // DIRECT SYS SHORTCUTS
    // ─────────────────────────
    if (input.startsWith("sys.")) {
      const cmd = input.replace("sys.", "").replace("()", "");

      if (this.sys[cmd]) {
        try {
          const result = await this.sys[cmd]();
          this.print("=> " + result);
        } catch (e) {
          this.print("SYS ERROR: " + e.message);
        }
      } else {
        this.print("Unknown sys command");
      }

      return;
    }

    // ─────────────────────────
    // BACKEND (ESP32)
    // ─────────────────────────
    try {
      const res = await fetch(`/api/cmd?c=${encodeURIComponent(input)}`);
      const data = await res.text();
      this.print(data);
    } catch {
      this.print("Backend offline");
    }
  }
}

class EventBus {
  static events = {};

  static on(event, fn) {
    (this.events[event] ||= []).push(fn);
  }

  static emit(event, data) {
    (this.events[event] || []).forEach((fn) => fn(data));
  }
}

/* --- 1. Boot Loader --- */
window.addEventListener("load", () => {
  setTimeout(() => {
    const bootScreen = document.getElementById("boot-screen");
    bootScreen.style.opacity = "0";
    setTimeout(() => bootScreen.remove(), 1000);
  }, 1200); // 1s fake boot time
});

/* --- 2. Clock --- */
function updateClock() {
  const now = new Date();
  const timeString = now.toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
  });
  document.getElementById("system-clock").innerText = timeString;
}
setInterval(updateClock, 1000);
updateClock();

/* --- 3. Start Menu Toggle --- */
function toggleStartMenu() {
  const menu = document.getElementById("start-menu");
  menu.classList.toggle("hidden");
}

function closeStartMenu() {
  document.getElementById("start-menu").classList.add("hidden");
}

// Close start menu if clicking on desktop
document.getElementById("desktop").addEventListener("click", (e) => {
  if (e.target.id === "desktop" || e.target.id === "window-area") {
    document.getElementById("start-menu").classList.add("hidden");
  }
});

window.addEventListener("message", (event) => {
  if (event.data.action === "navigate") {
    const browserFrame = document.querySelector("#browser-iframe");
    const urlInput = document.querySelector("#browser-url-bar");
    if (browserFrame) {
      browserFrame.src = event.data.url;
      urlInput.value = event.data.url;
    }
  }
});

/* --- 4. Window Manager Class --- */
class WindowManager {
  static zIndexCounter = 100;
  static activeWindows = {};

  static open(appId, title, iconClass) {
    closeStartMenu();
    if (document.getElementById(`win-${appId}`)) {
      this.bringToFront(document.getElementById(`win-${appId}`));
      return;
    }

    const win = document.createElement("div");
    win.classList.add("window", "glass");
    win.id = `win-${appId}`;
    win.style.zIndex = ++this.zIndexCounter;

    // Set default size for browser to be larger
    if (appId === "browser") {
      win.style.width = "800px";
      win.style.height = "500px";
    } else {
      win.style.width = "400px";
      win.style.height = "300px";
    }

    // Center it
    win.style.top = "15%";
    win.style.left = "25%";

    /* --- CONTENT GENERATION --- */
    let content = "";

    if (appId === "browser") {
      // Browser UI: Address Bar + Iframe
      content = `
            <div class="browser-nav" style="display:flex; gap:10px; padding:8px; border-bottom:1px solid #ddd; background:rgba(255,255,255,0.8);">
                <button onclick="document.getElementById('browser-iframe').contentWindow.history.back()" style="border:none; background:transparent; cursor:pointer;"><i class="fa-solid fa-arrow-left"></i></button>
                <button onclick="document.getElementById('browser-iframe').src += ''" style="border:none; background:transparent; cursor:pointer;"><i class="fa-solid fa-rotate-right"></i></button>
                <input type="text" id="browser-url-bar" value="http://localhost:5000/browser" 
                    style="flex:1; border-radius:15px; border:1px solid #ccc; padding:4px 12px; outline:none; font-size:13px;"
                    onkeydown="if(event.key==='Enter') document.getElementById('browser-iframe').src = this.value">
            </div>
            <iframe id="browser-iframe" src="/browser" style="width:100%; height:calc(100% - 41px); border:none; background:white;"></iframe>
        `;
    } else if (appId === "notepad") {
      content = `
        <iframe
            src="/assets/notepad.html"
            style="width:100%; height:100%; border:none; background:white;">
        </iframe>
    `;
    } else if (appId === "terminal") {
      content = `
    <div class="terminal" onclick="document.getElementById('term-input')?.focus()">
        <div id="term-output" class="term-output">FlexOS Shell v1.0 — type 'help' for commands.\n\n</div>
        <div class="term-input-line">
            <span class="prompt">flexos@esp32:~$</span>
            <input id="term-input" type="text" autocomplete="off" spellcheck="false" autofocus>
        </div>
    </div>
  `;
    } else if (appId === "settings") {
      content = `
        <iframe
            src="/assets/settings.html"
            style="width:100%; height:100%; border:none; background:#f5f6f8;">
        </iframe>
    `;
    } else if (appId === "toolbox") {
      content = `
        <iframe
            src="/assets/toolbox.html"
            style="width:100%; height:100%; border:none; background:#f5f6f8;">
        </iframe>
    `;
    } else {
      content = `<div style="padding:20px;">Placeholder for ${title}</div>`;
    }
    /* -------------------------- */

    win.innerHTML = `
    <div class="title-bar" onmousedown="WindowManager.startDrag(event, '${win.id}')">
        <div style="display:flex; align-items:center; gap:8px;">
            <span><b>${title}</b></span>
        </div>
        <div class="win-controls">
            <span class="min-btn" onclick="WindowManager.minimize('${win.id}')"></span>
            <span class="max-btn" onclick="WindowManager.maximize('${win.id}')"></span>
            <span class="close-btn" onclick="WindowManager.close('${win.id}')"></span>
        </div>
    </div>
    <div class="window-body" style="padding:0; display:flex; flex-direction:column; height:calc(100% - 32px);">${content}</div>
`;

    document.getElementById("window-area").appendChild(win);

    if (appId === "terminal") {
      WindowManager.initTerminal(win);
    }

    // Event listeners (Notepad, Focus, etc.)
    if (appId === "notepad") {
      win
        .querySelector("#notepad-area")
        .addEventListener("input", (e) =>
          localStorage.setItem("notepad_data", e.target.value),
        );
    }
    win.addEventListener("mousedown", () => this.bringToFront(win));
  }

  static close(id) {
    const win = document.getElementById(id);
    if (win) win.remove();
  }

  static maximize(id) {
    const win = document.getElementById(id);
    if (win.style.width === "100%") {
      win.style.width = "";
      win.style.height = "";
      win.style.top = "20%";
      win.style.left = "20%";
    } else {
      win.style.width = "100%";
      win.style.height = "calc(100vh - 80px)";
      win.style.top = "0";
      win.style.left = "0";
    }
  }

  static minimize(id) {
    const win = document.getElementById(id);
    win.style.display = "none";
    // (In a real OS, this would create an icon on the taskbar to restore it)
    alert("App minimized to background (Click app icon to reopen)");
  }

  static bringToFront(el) {
    el.style.zIndex = ++this.zIndexCounter;
  }

  // Drag Logic
  static startDrag(e, id) {
    const win = document.getElementById(id);
    let shiftX = e.clientX - win.getBoundingClientRect().left;
    let shiftY = e.clientY - win.getBoundingClientRect().top;

    function moveAt(pageX, pageY) {
      win.style.left = pageX - shiftX + "px";
      win.style.top = pageY - shiftY + "px";
    }

    function onMouseMove(event) {
      moveAt(event.pageX, event.pageY);
    }

    document.addEventListener("mousemove", onMouseMove);

    document.onmouseup = function () {
      document.removeEventListener("mousemove", onMouseMove);
      document.onmouseup = null;
    };
  }

  static initTerminal(win) {
    const output = win.querySelector("#term-output");
    const input = win.querySelector("#term-input");

    const shell = new Shell(output);

    input.addEventListener("keydown", async (e) => {
      if (e.key === "Enter") {
        const cmd = input.value;
        input.value = "";
        await shell.execute(cmd);
      }

      // history up/down
      if (e.key === "ArrowUp") {
        if (shell.historyIndex > 0) {
          shell.historyIndex--;
          input.value = shell.history[shell.historyIndex];
        }
      }

      if (e.key === "ArrowDown") {
        if (shell.historyIndex < shell.history.length - 1) {
          shell.historyIndex++;
          input.value = shell.history[shell.historyIndex];
        } else {
          input.value = "";
        }
      }
    });

    shell.print("FlexOS Shell Runtime v1");
    shell.print("Type 'help'\n");

    input.focus();
  }
}

function updateAnalogClock() {
  const now = new Date();
  const sec = now.getSeconds() + now.getMilliseconds() / 1000;
  const min = now.getMinutes() + sec / 60;
  const hr = (now.getHours() % 12) + min / 60;

  document.getElementById("hour-hand").style.transform =
    `translateX(-50%) rotate(${hr * 30}deg)`;
  document.getElementById("minute-hand").style.transform =
    `translateX(-50%) rotate(${min * 6}deg)`;
  document.getElementById("second-hand").style.transform =
    `translateX(-50%) rotate(${sec * 6}deg)`;
}

setInterval(updateAnalogClock, 1000);
updateAnalogClock();

async function loadWifiInfo() {
  const popup = document.getElementById("wifi-popup");

  try {
    const res = await fetch("/api/cmd?c=wifi");
    const text = await res.text();

    let data;

    try {
      data = JSON.parse(text); // safe parse
    } catch {
      popup.innerHTML = `
        <div class="title">WiFi Error</div>
        <div class="row">${text}</div>
      `;
      return;
    }

    let signal = "Unknown";
    if (typeof data.rssi === "number") {
      if (data.rssi > -60) signal = "Strong";
      else if (data.rssi > -75) signal = "Medium";
      else signal = "Weak";
    }

    popup.innerHTML = `
      <div class="title">WiFi</div>
      <div class="row"><b>${data.ssid}</b></div>
      <div class="row">IP: ${data.ip}</div>
      <div class="row">Signal: ${signal} (${data.rssi})</div>
    `;
  } catch (e) {
    popup.innerHTML = `
      <div class="title">WiFi Error</div>
      <div class="row">ESP32 unreachable</div>
    `;
  }
}

const wifiIcon = document.getElementById("wifi-icon");
const wifiPopup = document.getElementById("wifi-popup");

// toggle function
function toggleWifiPopup() {
  const popup = document.getElementById("wifi-popup");
  popup.classList.toggle("hidden");

  if (!popup.classList.contains("hidden")) {
    loadWifiInfo();
  }
}

// hover show
wifiIcon.addEventListener("mouseenter", () => {
  wifiPopup.classList.remove("hidden");
  loadWifiInfo();
});

// hover hide
wifiIcon.addEventListener("mouseleave", () => {
  wifiPopup.classList.add("hidden");
});

// click toggle (mobile-friendly)
wifiIcon.addEventListener("click", (e) => {
  e.stopPropagation();
  toggleWifiPopup();
});

// close when clicking outside
document.addEventListener("click", () => {
  wifiPopup.classList.add("hidden");
});

async function showWifiInfo() {
  const popup = document.getElementById("wifi-popup");

  try {
    const data = await WindowManager.sys.wifi();

    popup.innerHTML = `
      <div><b>SSID:</b> ${data.ssid}</div>
      <div><b>IP:</b> ${data.ip}</div>
      <div><b>Signal:</b> ${data.rssi}</div>
    `;

    popup.classList.toggle("hidden");
  } catch (e) {
    popup.innerHTML = "WiFi unavailable";
    popup.classList.remove("hidden");
  }
}

async function toggleOLED() {
  const btn = document.getElementById("oledBtn");
  const status = document.getElementById("oledStatus");

  btn.disabled = true;

  try {
    const response = await fetch("/api/oled");
    const data = await response.json();

    status.innerText = data.status;

  } catch (error) {
    status.innerText = "Connection error";
  }

  btn.disabled = false;
}

function setWallpaper(url) {
  document.documentElement.style.setProperty(
    "--bg-image",
    `url("${url}")`
  );
}

window.addEventListener("message", (event) => {
  if (event.origin !== window.location.origin) return;

  if (event.data?.type === "flexos-wallpaper") {
    setWallpaper(event.data.url);
  }
});
