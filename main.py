from os import ESP32OS

WIFI_SSID = "Vodafone-6464"
WIFI_PASS = "VbGDtuUMQBnK84YE"

def boot():
    os_system = ESP32OS()

    if os_system.connect_wifi(WIFI_SSID, WIFI_PASS):
        os_system.start_server()

boot()