import asyncio
import select
import sys
import ssd1306
from machine import I2C, Pin

# ------------------------------------------------------------------
# Hardware Setup
# ------------------------------------------------------------------
# I2C Pins: SCL = GPIO 22, SDA = GPIO 21
i2c = I2C(0, scl=Pin(22), sda=Pin(21))
oled = ssd1306.SSD1306_I2C(128, 64, i2c)

# Set up non-blocking serial input reader (stdin)
poll = select.poll()
poll.register(sys.stdin, select.POLLIN)

# ------------------------------------------------------------------
# Game State
# ------------------------------------------------------------------
GROUND_Y = 54
DINO_X, DINO_W, DINO_H = 15, 8, 10

dino_y = GROUND_Y - DINO_H
velocity_y = 0
GRAVITY = 1
JUMP_STRENGTH = -7
is_jumping = False

cactus_x = 128
cactus_w, cactus_h = 6, 12
cactus_y = GROUND_Y - cactus_h
speed = 4

score = 0
game_over = False


def reset_game():
  global dino_y, velocity_y, is_jumping, cactus_x, score, speed, game_over
  dino_y = GROUND_Y - DINO_H
  velocity_y = 0
  is_jumping = False
  cactus_x = 128
  score = 0
  speed = 4
  game_over = False


def check_serial_jump():
  """Non-blocking check for keypresses in Thonny REPL/Shell."""
  jump_triggered = False
  # Poll stdin for incoming key bytes from Thonny
  if poll.poll(0):
    char = sys.stdin.read(1)
    if char:  # Any keypress (Space, Enter, etc.)
      jump_triggered = True
  return jump_triggered


# ------------------------------------------------------------------
# Main Game Loop
# ------------------------------------------------------------------
async def game_loop():
  global dino_y, velocity_y, is_jumping, cactus_x, score, speed, game_over

  reset_game()

  print("\n" + "=" * 40)
  print("GAME STARTED!")
  print("Click inside this Thonny Shell and press SPACE or ENTER to Jump!")
  print("=" * 40 + "\n")

  while True:
    jump_input = check_serial_jump()

    if game_over:
      oled.fill(0)
      oled.text("GAME OVER", 28, 15)
      oled.text("Score: {}".format(score), 30, 32)
      oled.text("Press Key (REPL)", 0, 48)
      oled.show()

      if jump_input:
        reset_game()
        await asyncio.sleep_ms(300)
      await asyncio.sleep_ms(50)
      continue

    # Jump Trigger
    if jump_input and not is_jumping:
      velocity_y = JUMP_STRENGTH
      is_jumping = True

    # Physics Update
    dino_y += velocity_y
    if is_jumping:
      velocity_y += GRAVITY

    if dino_y >= GROUND_Y - DINO_H:
      dino_y = GROUND_Y - DINO_H
      is_jumping = False
      velocity_y = 0

    # Obstacle Update
    cactus_x -= speed
    if cactus_x < -cactus_w:
      cactus_x = 128
      score += 1
      if score % 5 == 0 and speed < 8:
        speed += 1

    # Collision Check
    dino_box = (DINO_X, dino_y, DINO_W, DINO_H)
    cactus_box = (cactus_x, cactus_y, cactus_w, cactus_h)

    if (
        dino_box[0] < cactus_box[0] + cactus_box[2]
        and dino_box[0] + dino_box[2] > cactus_box[0]
        and dino_box[1] < cactus_box[1] + cactus_box[3]
        and dino_box[1] + dino_box[3] > cactus_box[1]
    ):
      game_over = True

    # Render
    oled.fill(0)
    oled.hline(0, GROUND_Y, 128, 1)
    oled.fill_rect(DINO_X, int(dino_y), DINO_W, DINO_H, 1)
    oled.pixel(DINO_X + 5, int(dino_y) + 2, 0)
    oled.fill_rect(cactus_x, cactus_y, cactus_w, cactus_h, 1)
    oled.text("{}".format(score), 105, 0)
    oled.show()

    await asyncio.sleep_ms(25)  # ~40 FPS frame rate


asyncio.run(game_loop())