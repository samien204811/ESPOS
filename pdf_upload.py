import sys
import uselect
import machine
import ssd1306

# --- Hardware Setup ---
# 400 kHz Fast I2C Mode
i2c = machine.I2C(0, scl=machine.Pin(22), sda=machine.Pin(21), freq=400000)
oled = ssd1306.SSD1306_I2C(128, 64, i2c)

# --- Initial Boot Screen ---
oled.fill(0)
oled.text("Serial Pet Ready", 0, 28)
oled.show()

# Setup Non-blocking Serial Reader
poll = uselect.poll()
poll.register(sys.stdin, uselect.POLLIN)

# --- Drawing Parameters ---
curr_x = 0.0
curr_y = 0.0
curr_left_blink = 0.0
curr_right_blink = 0.0

def draw_eyes(target_x, target_y, left_closed, right_closed):
    global curr_x, curr_y, curr_left_blink, curr_right_blink

    # Smooth movement interpolation
    curr_x += (target_x - curr_x) * 0.4
    curr_y += (target_y - curr_y) * 0.4

    target_l = 1.0 if left_closed else 0.0
    target_r = 1.0 if right_closed else 0.0
    curr_left_blink += (target_l - curr_left_blink) * 0.7
    curr_right_blink += (target_r - curr_right_blink) * 0.7

    oled.fill(0)

    # Left eye center = (36, 32), Right eye center = (92, 32)
    eyes = [((36, 32), curr_left_blink), ((92, 32), curr_right_blink)]
    base_r = 18

    for (cx, cy), blink_val in eyes:
        px = cx + int(curr_x * 8)
        py = cy + int(curr_y * 6)

        # 1. Outer Sclera (Filled Circle)
        oled.fill_rect(cx - base_r, cy - base_r, base_r * 2, base_r * 2, 1)

        # 2. Pupil (Inverted Box/Circle)
        pr = 7
        oled.fill_rect(px - pr, py - pr, pr * 2, pr * 2, 0)
        # Pupil Highlight
        oled.fill_rect(px - pr + 2, py - pr + 2, 3, 3, 1)

        # 3. Independent Eyelids
        if blink_val > 0.05:
            lid_h = int((base_r * 2) * blink_val)
            oled.fill_rect(cx - base_r - 2, cy - base_r - 2, (base_r * 2) + 4, lid_h, 0)

    oled.show()

def main():
    buf = bytearray()
    
    while True:
        # Check if USB Serial data is available
        if poll.poll(0):
            chunk = sys.stdin.buffer.read(128)
            if chunk:
                buf.extend(chunk)

        # Find 8-byte frame delimited by header b'\xAA\xBB' and footer b'\xCC\xDD'
        while len(buf) >= 8:
            if buf[0] == 0xAA and buf[1] == 0xBB and buf[6] == 0xCC and buf[7] == 0xDD:
                look_x = (buf[2] - 100) / 100.0  # Normalized -1.0 to 1.0
                look_y = (buf[3] - 100) / 100.0
                left_closed = bool(buf[4])
                right_closed = bool(buf[5])

                draw_eyes(look_x, look_y, left_closed, right_closed)
                del buf[:8]  # Clear processed packet
            else:
                buf.pop(0)  # Align frame buffer

if __name__ == "__main__":
    main()