
import network
import gc
import machine
import time

from machine import Pin, I2C
import ssd1306


class OLEDDisplay:

    def __init__(self):
        self.oled = None
        self.oled_on = False
        self.start_time = time.ticks_ms()

    def init_oled(self):
        if self.oled is None:
            i2c = I2C(
                0,
                scl=Pin(22),
                sda=Pin(21),
                freq=400000
            )

            self.oled = ssd1306.SSD1306_I2C(128, 64, i2c)

    def update_oled(self):
        if not self.oled_on:
            return

        self.init_oled()

        oled = self.oled
        oled.fill(0)

        # WiFi information
        try:
            wlan = network.WLAN(network.STA_IF)
            connected = wlan.isconnected()

            if connected:
                ip = wlan.ifconfig()[0]
                rssi = wlan.status("rssi")
                wifi = "CONNECTED"
            else:
                ip = "Not connected"
                rssi = None
                wifi = "OFFLINE"

        except Exception:
            ip = "Unavailable"
            rssi = None
            wifi = "UNKNOWN"

        # Memory
        free_ram = gc.mem_free() // 1024

        # CPU frequency
        cpu = machine.freq() // 1000000

        # Uptime
        elapsed = time.ticks_diff(
            time.ticks_ms(),
            self.start_time
        ) // 1000

        hours = (elapsed // 3600) % 100
        minutes = (elapsed // 60) % 60
        seconds = elapsed % 60

        uptime = "{:02}:{:02}:{:02}".format(
            hours, minutes, seconds
        )

        # Render dashboard
        oled.text("FLEXOS MONITOR", 0, 0)
        oled.hline(0, 9, 128, 1)

        oled.text("WIFI: " + wifi, 0, 12)
        oled.text("IP: " + ip, 0, 21)

        if rssi is not None:
            oled.text("RSSI: {} dBm".format(rssi), 0, 30)
        else:
            oled.text("RSSI: N/A", 0, 30)

        oled.text("RAM: {} KB FREE".format(free_ram), 0, 39)
        oled.text("CPU: {} MHz".format(cpu), 0, 48)
        oled.text("UP: " + uptime, 0, 57)

        oled.show()

    def toggle_oled(self):
        self.init_oled()

        if not self.oled_on:
            self.oled.poweron()
            self.oled_on = True
            self.update_oled()
        else:
            self.oled.fill(0)
            self.oled.show()
            self.oled.poweroff()
            self.oled_on = False

        return self.oled_on

    def turn_off(self):
        if self.oled is not None and self.oled_on:
            self.oled.fill(0)
            self.oled.show()
            self.oled.poweroff()
            self.oled_on = False

    def refresh(self):
        self.update_oled()
