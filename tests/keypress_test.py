from pathlib import Path
from runpy import run_path
from unittest import mock
import pytest
from yakh import get_key
from sys import platform

from yakh.key import Keys

if platform.startswith(("linux", "darwin", "freebsd", "android")):

    keys_mapping = {
        "\x01": Keys.CTRL_A,
        "\x02": Keys.CTRL_B,
        "\x03": Keys.CTRL_C,
        "\x04": Keys.CTRL_D,
        "\x05": Keys.CTRL_E,
        "\x06": Keys.CTRL_F,
        "\x07": Keys.CTRL_G,
        "\x08": Keys.CTRL_H,
        "\x09": Keys.CTRL_I,
        "\x0a": Keys.CTRL_J,
        "\x0b": Keys.CTRL_K,
        "\x0c": Keys.CTRL_L,
        "\x0d": Keys.CTRL_M,
        "\x0e": Keys.CTRL_N,
        "\x0f": Keys.CTRL_O,
        "\x10": Keys.CTRL_P,
        "\x11": Keys.CTRL_Q,
        "\x12": Keys.CTRL_R,
        "\x13": Keys.CTRL_S,
        "\x14": Keys.CTRL_T,
        "\x15": Keys.CTRL_U,
        "\x16": Keys.CTRL_V,
        "\x17": Keys.CTRL_W,
        "\x18": Keys.CTRL_X,
        "\x19": Keys.CTRL_Y,
        "\x1a": Keys.CTRL_Z,
        "\r": Keys.ENTER,
        "\x1b": Keys.ESC,
        "\t": Keys.TAB,
        "\x1b[A": Keys.UP_ARROW,
        "\x1b[B": Keys.DOWN_ARROW,
        "\x1b[C": Keys.RIGHT_ARROW,
        "\x1b[D": Keys.LEFT_ARROW,
        "\x1b[A": Keys.NUMPAD_UP_ARROW,
        "\x1b[B": Keys.NUMPAD_DOWN_ARROW,
        "\x1b[C": Keys.NUMPAD_RIGHT_ARROW,
        "\x1b[D": Keys.NUMPAD_LEFT_ARROW,
        "\x7f": Keys.BACKSPACE,
        "\x1b[3~": Keys.DELETE,
        "\x1b[H": Keys.HOME,
        "\x1b[F": Keys.END,
        "\x1b\r": Keys.OPTION_ENTER,
    }

    @pytest.mark.parametrize("stdin_repr, key_repr", keys_mapping.items())
    def test_key_capture(stdin_repr, key_repr):
        with mock.patch(
            "yakh._yakh.__get_key",
            lambda *_, **__: stdin_repr,
        ):
            assert get_key() == key_repr

elif platform in ("win32", "cygwin"):
    keys_mapping = [
        (("\x01",), Keys.CTRL_A),
        (("\x02",), Keys.CTRL_B),
        (("\x03",), Keys.CTRL_C),
        (("\x04",), Keys.CTRL_D),
        (("\x05",), Keys.CTRL_E),
        (("\x06",), Keys.CTRL_F),
        (("\x07",), Keys.CTRL_G),
        (("\x08",), Keys.CTRL_H),
        (("\x09",), Keys.CTRL_I),
        (("\x0a",), Keys.CTRL_J),
        (("\x0b",), Keys.CTRL_K),
        (("\x0c",), Keys.CTRL_L),
        (("\x0d",), Keys.CTRL_M),
        (("\x0e",), Keys.CTRL_N),
        (("\x0f",), Keys.CTRL_O),
        (("\x10",), Keys.CTRL_P),
        (("\x11",), Keys.CTRL_Q),
        (("\x12",), Keys.CTRL_R),
        (("\x13",), Keys.CTRL_S),
        (("\x14",), Keys.CTRL_T),
        (("\x15",), Keys.CTRL_U),
        (("\x16",), Keys.CTRL_V),
        (("\x17",), Keys.CTRL_W),
        (("\x18",), Keys.CTRL_X),
        (("\x19",), Keys.CTRL_Y),
        (("\x1a",), Keys.CTRL_Z),
        (("\r",), Keys.ENTER),
        (("\x1b",), Keys.ESC),
        (("\t",), Keys.TAB),
        (("à", "H"), Keys.UP_ARROW),
        (("à", "P"), Keys.DOWN_ARROW),
        (("à", "M"), Keys.RIGHT_ARROW),
        (("à", "K"), Keys.LEFT_ARROW),
        (("\x08",), Keys.BACKSPACE),
        (("à", "S"), Keys.DELETE),
        (("à", "G"), Keys.HOME),
        (("à", "O"), Keys.END),
        (("\n",), Keys.CTRL_ENTER),

        (("\x00", "H"), Keys.NUMPAD_UP_ARROW),
        (("\x00", "P"), Keys.NUMPAD_DOWN_ARROW),
        (("\x00", "M"), Keys.NUMPAD_RIGHT_ARROW),
        (("\x00", "K"), Keys.NUMPAD_LEFT_ARROW),
    ]

    @pytest.mark.parametrize("stdin_repr, key_repr", keys_mapping)
    def test_key_capture(stdin_repr, key_repr):
        with mock.patch(
            "yakh._yakh.msvcrt.getwch",
            side_effect=stdin_repr,
        ):
            assert get_key() == key_repr
else:
    raise NotImplementedError(f"Platform `{platform}` is not supported")


@pytest.mark.skipif(not platform.startswith(("linux", "darwin", "freebsd")),
                    reason="requires a Unix pseudo-terminal")
def test_poll_key_reads_ready_input_and_restores_the_terminal():
    import fcntl
    import os
    import pty
    import termios

    from yakh import poll_key

    master, slave = pty.openpty()
    try:
        with os.fdopen(slave, encoding="utf-8") as terminal:
            original_settings = termios.tcgetattr(terminal.fileno())
            original_flags = fcntl.fcntl(terminal.fileno(), fcntl.F_GETFL)
            with mock.patch("yakh._yakh.sys.stdin", terminal):
                assert poll_key() is None
                os.write(master, b"x\x1b[A")
                assert poll_key() == "x"
                assert get_key() == Keys.UP_ARROW
                assert poll_key() is None
            assert termios.tcgetattr(terminal.fileno()) == original_settings
            assert fcntl.fcntl(terminal.fileno(), fcntl.F_GETFL) == original_flags
    finally:
        os.close(master)


@pytest.mark.skipif(platform not in ("win32", "cygwin"),
                    reason="requires the Windows console backend")
def test_poll_key_checks_windows_console_before_reading():
    from yakh import poll_key

    with mock.patch("yakh._yakh.msvcrt.kbhit", side_effect=[False, True]), mock.patch(
        "yakh._yakh.msvcrt.getwch", side_effect=["à", "H"]
    ) as read_key:
        assert poll_key() is None
        read_key.assert_not_called()
        assert poll_key() == Keys.UP_ARROW


@pytest.mark.parametrize("platform_name", ["android", "linux", "darwin", "freebsd13"])
def test_unix_key_mapping_for_platform(platform_name):
    # Execute an isolated copy of the module so the real Keys class and the
    # host platform's key capture tests are not modified.
    key_module = Path(__file__).resolve().parents[1] / "yakh" / "key" / "_key.py"
    with mock.patch("sys.platform", platform_name):
        keys = run_path(str(key_module))["Keys"]

    assert keys.UP_ARROW == (27, 91, 65)
    assert keys.DOWN_ARROW == (27, 91, 66)
    assert keys.BACKSPACE == (127,)
    assert keys.DELETE == (27, 91, 51, 126)
    assert keys.ENTER == (13,)


@pytest.mark.parametrize("platform_name", ["win32", "cygwin"])
def test_windows_key_mapping_for_platform(platform_name):
    key_module = Path(__file__).resolve().parents[1] / "yakh" / "key" / "_key.py"
    with mock.patch("sys.platform", platform_name):
        keys = run_path(str(key_module))["Keys"]

    assert keys.UP_ARROW == (224, 72)
    assert keys.BACKSPACE == (8,)
    assert keys.ENTER == (13,)


def test_unknown_platform_is_unsupported():
    key_module = Path(__file__).resolve().parents[1] / "yakh" / "key" / "_key.py"
    with mock.patch("sys.platform", "unknown"), pytest.raises(NotImplementedError):
        run_path(str(key_module))
