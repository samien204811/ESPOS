from machine import TouchPad, Pin
import time

# Wire must be on GPIO 4
sensor = TouchPad(Pin(4))

print("Calibrating background air...")
# Get a baseline value of your room's dry air
baseline = sum([sensor.read() for _ in range(50)]) / 50

while True:
    current = sensor.read()
    # Track the difference from baseline
    moisture_index = baseline - current
    
    # Open Thonny's Plotter view to watch this!
    print((moisture_index,))
    
    # Lean over and blow a wet breath of air directly onto the bare copper wire
    if moisture_index > 80:
        print("-> High Humidity/Breath Detected! <-")
        
    time.sleep_ms(50)