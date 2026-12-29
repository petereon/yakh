import select
import sys
from typing import List, Optional
from yakh.key._key import Key

try:

    import termios
    import tty
    import fcntl
    import os
    import re

    __ANSICODE = re.compile(r"\x1B[@-_][0-?]*[ -/]*[@-~]")

    __unconsumed_chars: List[str] = []

    # Adapted from: https://stackoverflow.com/a/59159112/9019559
    def __break_on_char(input_str: str) -> List[str]:
        pos = 0
        result = []
        for m in __ANSICODE.finditer(input_str):
            text = input_str[pos : m.start()]
            result.extend(list(text))
            result.append(m.group())
            pos = m.end()

        text = input_str[pos:]
        result.extend(list(text))
        return result

    def __get_key(blocking: bool) -> Optional[str]:
        fd_input = sys.stdin.fileno()
        term_attr = termios.tcgetattr(fd_input)
        fl = fcntl.fcntl(fd_input, fcntl.F_GETFL)
        fcntl.fcntl(fd_input, fcntl.F_SETFL, fl | os.O_NONBLOCK)
        ch_str = ""
        try:
            # Preserve keypresses already queued before switching to raw mode.
            tty.setraw(fd_input, termios.TCSANOW)
            ready, _, _ = select.select([sys.stdin], [], [], None if blocking else 0)
            if not ready:
                return None
            while True:
                ch_stri = sys.stdin.read(1)
                if ch_stri == "":
                    break
                ch_str += ch_stri
        except Exception:
            pass
        finally:
            termios.tcsetattr(fd_input, termios.TCSADRAIN, term_attr)
            fcntl.fcntl(fd_input, fcntl.F_SETFL, fl)
        keys = __break_on_char(ch_str)
        if not keys:
            return None
        first, *rest = keys
        __unconsumed_chars.extend(rest)
        return first

    def __read_key(blocking: bool) -> Optional[Key]:
        if __unconsumed_chars:
            ch_str = __unconsumed_chars.pop(0)
        else:
            ch_str = __get_key(blocking)
        if ch_str is None:
            return None

        ch_ord = tuple(map(ord, ch_str))
        return Key(ch_str, ch_ord, ch_str.isprintable() or ch_ord in [(13,), (27, 13)])

except ImportError:

    import msvcrt

    def __read_key(blocking: bool) -> Optional[Key]:
        if not blocking and not msvcrt.kbhit():
            return None
        ch_str = msvcrt.getwch()
        if ch_str in ["à", "\x00"]:
            ch_str += msvcrt.getwch()
        ch_ord = tuple(map(ord, ch_str))
        return Key(ch_str, ch_ord, ch_str.isprintable())


def get_key() -> Key:
    """Wait for and return the next keypress."""
    key = __read_key(blocking=True)
    if key is None:
        raise EOFError("standard input closed before a keypress was read")
    return key


def poll_key() -> Optional[Key]:
    """Return the next available keypress, or None if there is no input."""
    return __read_key(blocking=False)
