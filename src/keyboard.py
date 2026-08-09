"""
Cross-platform non-blocking keyboard input listener for terminal controls.
"""
import sys
import os
from typing import Optional

# Platform specific imports
IS_WINDOWS = os.name == "nt"

if IS_WINDOWS:
    import msvcrt
else:
    import select
    import termios
    import tty


class NonBlockingKeyboard:
    """
    Listens for single non-blocking keypresses without requiring enter key.
    """

    def __init__(self):
        self._old_settings = None

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.stop()

    def start(self) -> None:
        """Sets terminal to raw non-canonical mode on Unix."""
        if not IS_WINDOWS:
            try:
                self._old_settings = termios.tcgetattr(sys.stdin.fileno())
                tty.setcbreak(sys.stdin.fileno())
            except Exception:
                pass

    def stop(self) -> None:
        """Restores original terminal settings on Unix."""
        if not IS_WINDOWS and self._old_settings is not None:
            try:
                termios.tcsetattr(sys.stdin, termios.TCSADRAIN, self._old_settings)
            except Exception:
                pass

    def poll_key(self) -> Optional[str]:
        """
        Polls for a keypress. Non-blocking.
        Returns key string ('q', 'p', 'r', 'left', 'right', 'space') or None.
        """
        if IS_WINDOWS:
            if not msvcrt.kbhit():
                return None
            
            try:
                ch = msvcrt.getch()
                if ch in (b"\x00", b"\xe0"):
                    # Extended key byte (arrow keys, function keys, etc.)
                    ch2 = msvcrt.getch()
                    if ch2 == b"K":
                        return "left"
                    elif ch2 == b"M":
                        return "right"
                    return None

                decoded = ch.decode("utf-8", errors="ignore").lower()
                if decoded == " ":
                    return "p"  # Space bar acts as pause/play toggle
                return decoded
            except Exception:
                return None
        else:
            # Unix / macOS implementation
            try:
                dr, _, _ = select.select([sys.stdin], [], [], 0)
                if dr:
                    ch = sys.stdin.read(1)
                    if ch == "\x1b":  # Escape sequence start
                        # Read potential arrow key sequence
                        dr2, _, _ = select.select([sys.stdin], [], [], 0.05)
                        if dr2:
                            seq = sys.stdin.read(2)
                            if seq == "[D":
                                return "left"
                            elif seq == "[C":
                                return "right"
                        return None
                    elif ch == " ":
                        return "p"
                    return ch.lower()
            except Exception:
                return None
            return None
