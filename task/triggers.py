"""EEG triggers.

open_port() returns a port with set(code) and reset(). The task schedules them with
win.callOnFlip(), so a code goes out at the same screen flip as the stimulus it marks.
Which port is used is set by config.TRIGGER_PORT; "none" does nothing, so the task also runs
on a computer without trigger hardware.
"""
import config


# Each class below is one kind of port. They all have the same three methods (set, reset,
# close), so the rest of the task does not need to know which kind is used.

class NoPort:
    """No trigger hardware: codes are only remembered (for checking)."""

    def __init__(self):
        self.sent = []

    def set(self, code):
        self.sent.append(code)

    def reset(self):
        pass

    def close(self):
        pass


class ParallelPort:
    """A parallel port: the code appears on its 8 data pins until it is changed."""

    def __init__(self):
        from psychopy import parallel   # only needed (and only available) in the EEG lab
        self.port = parallel.ParallelPort(address=config.PARALLEL_ADDRESS)
        self.port.setData(0)                     # start with all pins at 0

    def set(self, code):
        self.port.setData(code)

    def reset(self):
        self.port.setData(0)

    def close(self):
        self.port.setData(0)


class SerialPort:
    """A serial/USB trigger box: each code is sent as one byte."""

    def __init__(self):
        import serial                    # pyserial
        self.port = serial.Serial(config.SERIAL_PORT, config.SERIAL_BAUDRATE, timeout=0)
        self.port.write(bytes([0]))

    def set(self, code):
        self.port.write(bytes([code]))

    def reset(self):
        self.port.write(bytes([0]))

    def close(self):
        self.port.write(bytes([0]))
        self.port.close()


# which class to use for each value of config.TRIGGER_PORT
PORTS = {"none": NoPort, "parallel": ParallelPort, "serial": SerialPort}


def open_port():
    """Open the port chosen in config.TRIGGER_PORT."""
    if config.TRIGGER_PORT not in PORTS:
        raise ValueError(f"TRIGGER_PORT must be one of {list(PORTS)}, not {config.TRIGGER_PORT!r}")
    return PORTS[config.TRIGGER_PORT]()


def target_code(position):
    """Trigger code for the target onset: the position (1-16), or TRIGGER_ABSENT (None = none)."""
    code = config.TRIGGER_ABSENT if position is None else position
    # a code must fit in one byte, and 0 means "no trigger"
    if code is not None and not 1 <= code <= 255:
        raise ValueError(f"trigger code {code} is not between 1 and 255")
    return code
