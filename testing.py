import sys
import time
import uselect
import machine
import ssd1306

# --- Hardware Setup ---
i2c = machine.I2C(0, scl=machine.Pin(22), sda=machine.Pin(21), freq=400000)
oled = ssd1306.SSD1306_I2C(128, 64, i2c)

oled.fill(0)
oled.text("Waiting for Test", 0, 28)
oled.show()

poll = uselect.poll()
poll.register(sys.stdin, uselect.POLLIN)

print("\n--- REPL Test Mode Ready ---")
print("Send raw bytes using sys.stdout.buffer.write(...) in Thonny shell.\n")

def draw_test_eyes(x_val, y_val, left_closed, right_closed):
    oled.fill(0)
    
    # Left Eye
    if left_closed:
        oled.hline(22, 32, 28, 1)
    else:
        oled.fill_rect(22, 18, 28, 28, 1)
        oled.fill_rect(31 + x_val, 27 + y_val, 10, 10, 0)
        oled.fill_rect(33 + x_val, 29 + y_val, 2, 2, 1)

    # Right Eye
    if right_closed:
        oled.hline(78, 32, 28, 1)
    else:
        oled.fill_rect(78, 18, 28, 28, 1)
        oled.fill_rect(87 + x_val, 27 + y_val, 10, 10, 0)
        oled.fill_rect(89 + x_val, 29 + y_val, 2, 2, 1)

    oled.show()

buf = bytearray()

while True:
    if poll.poll(0):
        chunk = sys.stdin.buffer.read(64)
        if chunk:
            buf.extend(chunk)

    while len(buf) >= 8:
        if buf[0] == 0xAA and buf[1] == 0xBB and buf[6] == 0xCC and buf[7] == 0xDD:
            x_offset = int((buf[2] - 100) / 20)  # Maps 0..200 range to -5..+5 pixels
            y_offset = int((buf[3] - 100) / 20)
            l_closed = bool(buf[4])
            r_closed = bool(buf[5])

            print(f"[REPL RECEIVED] X:{x_offset} Y:{y_offset} | L_Closed:{l_closed} | R_Closed:{r_closed}")
            draw_test_eyes(x_offset, y_offset, l_closed, r_closed)
            del buf[:8]
        else:
            # Fixed: Use del instead of pop on bytearray
            del buf[0]

    time.sleep_ms(10)