
import sys


class USBSerialOutput:

    def __init__(self):
        self.records_sent = 0
        self.last_error = None

    def send(self, record):
        try:
            if not isinstance(record, str):
                record = str(record)

            # Write directly to MicroPython's USB serial output.
            sys.stdout.write(record)

            self.records_sent += 1
            self.last_error = None
            return True

        except Exception as error:
            self.last_error = str(error)
            return False

    def get_status(self):
        return {
            "active": True,
            "records_sent": self.records_sent,
            "last_error": self.last_error
        }

