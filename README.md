# FlexOS
### A lightweight operating environment for ESP32

**FlexOS** is an experimental, lightweight operating environment built for the ESP32, designed to bring desktop-inspired interaction, modular applications, and hardware integration to resource-constrained embedded systems.

Built with MicroPython, FlexOS explores the intersection of embedded software, human-computer interaction, and hardware abstraction. It aims to transform a microcontroller into an interactive computing platform with its own desktop environment, application ecosystem, and hardware utilities.

---

## Overview

FlexOS is an attempt to rethink what an embedded microcontroller can do.

Instead of treating the ESP32 as a device that executes a single isolated script, FlexOS provides a structured environment in which different applications and hardware components can coexist.

The project combines a lightweight desktop interface with an embedded execution environment, allowing users to interact with applications, experiment with hardware, and monitor system functionality.

**The underlying philosophy is simple: an embedded system should be more than its firmware.**

## Features

### Desktop Environment
- Desktop-inspired graphical interface.
- Application-based interaction and window management.
- Taskbar for accessing running applications and system utilities.
- Modular application architecture.
- Web-based desktop interface.

### Hardware Integration
- Designed around the ESP32 microcontroller.
- GPIO-based hardware interaction.
- I²C peripheral support.
- SSD1306 OLED display integration.
- Serial communication for external system integration.

### Toolbox
A dedicated hardware experimentation environment for working with different sensor types and simulated inputs.

Planned and experimental modules include:

- DHT temperature and humidity sensors.
- Ultrasonic and distance sensors.
- Ambient light sensors.
- Motion detection.
- Laser scanning and distance visualization.
- Digital and analog inputs.
- Rotary encoders and input controls.

### System Interface
- Dedicated startup and boot sequence.
- OLED-based system visualization.
- Custom boot animation featuring the FlexOS dual-ring emblem.
- System telemetry and initialization feedback.

---

## Architecture

FlexOS follows a lightweight, modular architecture that separates the user interface, application logic, and hardware interaction.

```text
                    FLEXOS
                       |
          +------------+------------+
          |                         |
     Desktop Layer             Hardware Layer
          |                         |
    +-----+------+            +-----+------+
    |            |            |            |
  Taskbar     Window       GPIO / I²C    Serial
              Manager      Peripherals  Interface
    |            |            |
    +-----+------+            |
          |                   |
    Applications         Hardware Drivers
          |
    +-----+----------------------+
    |                            |
  Toolbox                  System Utilities
    |
    +-- Temperature / Humidity
    +-- Distance Sensors
    +-- Light Sensors
    +-- Motion Sensors
    +-- Digital Inputs
    +-- Rotary Encoders
```

The architecture is intended to keep applications independent from the underlying hardware implementation wherever practical.

## Hardware

### Primary Development Platform

| Component | Specification |
|---|---|
| Microcontroller | ESP32 DevKit V1 |
| Firmware | MicroPython |
| Display | SSD1306 OLED |
| Resolution | 128 × 64 pixels |
| Display Interface | I²C |
| I²C Controller | I²C0 |
| SDA | GPIO 21 |
| SCL | GPIO 22 |
| I²C Frequency | 400 kHz |
| Communication | USB Serial |

### Development Environment

- Python / MicroPython
- HTML, CSS and JavaScript
- ESP32 MicroPython firmware
- USB serial communication
- macOS development environment

---

## Getting Started

### Requirements

Before running FlexOS, you will need:

- An ESP32 DevKit V1.
- An SSD1306-compatible 128 × 64 OLED display.
- A USB data cable.
- MicroPython firmware installed on the ESP32.
- A serial terminal or MicroPython-compatible development environment.

### Hardware Connections

Connect the OLED display to the ESP32:

| OLED | ESP32 |
|---|---|
| VCC | 3.3V |
| GND | GND |
| SDA | GPIO 21 |
| SCL | GPIO 22 |

### Installation

1. Flash compatible MicroPython firmware onto the ESP32.
2. Connect the ESP32 through USB.
3. Upload the FlexOS source files to the device.
4. Verify the OLED connections.
5. Execute the main startup script.

```python
import main
```

*Note: The exact upload procedure and entry-point filename may change as the project develops.*

---

## Project Structure

The intended logical organization of FlexOS is:

```text
FlexOS/
│
├── boot.py
├── main.py
│
├── core/
│   ├── system.py
│   ├── window_manager.py
│   └── hardware.py
│
├── applications/
│   ├── toolbox/
│   └── system_utilities/
│
├── drivers/
│   ├── ssd1306.py
│   └── sensors/
│
├── desktop/
│   ├── index.html
│   ├── css/
│   └── js/
│
├── assets/
│
└── README.md
```

This represents a logical architectural layout, not necessarily the exact current repository structure.

---

## Design Philosophy

FlexOS is guided by four principles:

**1. Lightweight by Design**

Embedded resources are limited. Every feature must justify its memory, processing, and storage requirements.

**2. Modularity**

Applications and hardware modules should be independently extendable without requiring a complete rewrite of the system.

**3. Hardware Independence**

Where possible, applications should interact with hardware through reusable interfaces rather than being tightly coupled to individual peripherals.

**4. Human-Centred Interaction**

Even a microcontroller can provide an intuitive computing experience. The interface should make experimentation and system interaction accessible.

---

## Development Status

<badge color="warning">Experimental · Active Development</badge>

FlexOS is an ongoing engineering project. Features are being developed and tested incrementally on physical ESP32 hardware.

| Component | Status |
|---|---|
| ESP32 platform | In development |
| OLED integration | Implemented |
| Boot animation | Implemented / experimental |
| Desktop interface | In development |
| Window management | In development |
| Application framework | In development |
| Hardware toolbox | Experimental |
| Sensor integrations | In development |
| Serial communication | Experimental |
| System telemetry | In development |

---

## Roadmap

- [ ] Complete the desktop environment.
- [ ] Improve application lifecycle management.
- [ ] Implement a more robust window management system.
- [ ] Expand the hardware toolbox.
- [ ] Introduce reusable sensor drivers.
- [ ] Improve USB serial communication.
- [ ] Optimize memory allocation and resource management.
- [ ] Implement system-wide resource monitoring.
- [ ] Develop a more comprehensive application framework.
- [ ] Improve system stability and recovery mechanisms.

---

## Contributing

FlexOS is an experimental project, and ideas, improvements, and technical contributions are welcome.

Potential areas of contribution include:

- Embedded systems development.
- MicroPython optimization.
- UI/UX design.
- Hardware abstraction.
- Sensor integration.
- Serial communication.
- Memory management.

If you have an idea that could make embedded computing more interesting, feel free to contribute.

---

## Author

**Samien Shrestha**

Computer Science | Embedded Systems | Software Engineering

GitHub: [@samien204811](https://github.com/samien204811)

---

## License

The licensing terms for FlexOS are to be defined.

---

*FlexOS — Rethinking the possibilities of embedded computing.*
