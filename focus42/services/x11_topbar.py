"""XInput2 raw pointer listener and GNOME ScreenSaver/fullscreen detector."""

import ctypes
from typing import Callable, Optional, Tuple

from focus42.services.x11_bindings import (
    BUTTON1_MASK,
    BUTTON2_MASK,
    GENERIC_EVENT,
    XI_ALL_MASTER_DEVICES,
    XI_RAW_BUTTON_PRESS,
    XI_RAW_BUTTON_RELEASE,
    XI_RAW_MOTION,
    X_SUCCESS,
    XEvent,
    XIEventMask,
    XIRawEvent,
    is_x11_session,
    load_x11_libs,
    query_fullscreen_active,
    set_xi_mask,
)

try:
    import gi

    gi.require_version("GLib", "2.0")
    gi.require_version("Gio", "2.0")
    from gi.repository import Gio, GLib
except (ImportError, ValueError):
    Gio = None
    GLib = None

__all__ = [
    "BUTTON1_MASK",
    "BUTTON2_MASK",
    "X11TopBarInputMonitor",
    "is_x11_session",
]


class X11TopBarInputMonitor:
    """Receives clicks, drags, and hover events over the GNOME top bar on X11."""

    def __init__(
        self,
        on_button_press: Callable[[int, int, int], None],
        on_button_release: Callable[[int, int, int], None],
        on_motion: Callable[[int, int, int], None],
        on_screensaver_changed: Optional[Callable[[bool], None]] = None,
        listen_pointer: bool = True,
    ) -> None:
        self._on_button_press = on_button_press
        self._on_button_release = on_button_release
        self._on_motion = on_motion
        self._on_screensaver_changed = on_screensaver_changed
        self._listen_pointer = bool(listen_pointer)

        self._libx11: Optional[ctypes.CDLL] = None
        self._libxi: Optional[ctypes.CDLL] = None
        self._dpy: Optional[int] = None
        self._root: int = 0
        self._xi_opcode: int = 0
        self._io_watch_id: Optional[int] = None

        self._atom_active_win: int = 0
        self._atom_wm_state: int = 0
        self._atom_fullscreen: int = 0

        self._dbus: Optional[object] = None
        self._dbus_sub_id: Optional[int] = None
        self._screensaver_active: bool = False

    @property
    def screensaver_active(self) -> bool:
        return self._screensaver_active

    def start(self) -> bool:
        if GLib is None:
            return False
        self._setup_screensaver_watch()
        if not self._listen_pointer or not is_x11_session():
            return self._dbus is not None

        libx11, libxi = load_x11_libs()
        if not libx11 or not libxi:
            return False

        dpy = libx11.XOpenDisplay(None)
        if not dpy:
            return False

        xi_opcode = ctypes.c_int(0)
        ev_base = ctypes.c_int(0)
        err_base = ctypes.c_int(0)
        if not libx11.XQueryExtension(
            dpy,
            b"XInputExtension",
            ctypes.byref(xi_opcode),
            ctypes.byref(ev_base),
            ctypes.byref(err_base),
        ):
            libx11.XCloseDisplay(dpy)
            return False

        major = ctypes.c_int(2)
        minor = ctypes.c_int(2)
        if (
            libxi.XIQueryVersion(dpy, ctypes.byref(major), ctypes.byref(minor))
            != X_SUCCESS
            or major.value < 2
        ):
            libx11.XCloseDisplay(dpy)
            return False

        root = libx11.XDefaultRootWindow(dpy)
        mask_buf = (ctypes.c_ubyte * 4)()
        set_xi_mask(mask_buf, XI_RAW_BUTTON_PRESS)
        set_xi_mask(mask_buf, XI_RAW_BUTTON_RELEASE)
        set_xi_mask(mask_buf, XI_RAW_MOTION)

        evmask = XIEventMask()
        evmask.deviceid = XI_ALL_MASTER_DEVICES
        evmask.mask_len = 4
        evmask.mask = ctypes.cast(mask_buf, ctypes.POINTER(ctypes.c_ubyte))

        libxi.XISelectEvents(dpy, root, ctypes.byref(evmask), 1)
        libx11.XFlush(dpy)

        self._libx11 = libx11
        self._libxi = libxi
        self._dpy = dpy
        self._root = root
        self._xi_opcode = xi_opcode.value

        self._atom_active_win = libx11.XInternAtom(dpy, b"_NET_ACTIVE_WINDOW", 0)
        self._atom_wm_state = libx11.XInternAtom(dpy, b"_NET_WM_STATE", 0)
        self._atom_fullscreen = libx11.XInternAtom(dpy, b"_NET_WM_STATE_FULLSCREEN", 0)

        fd = libx11.XConnectionNumber(dpy)
        self._io_watch_id = GLib.io_add_watch(
            fd,
            GLib.PRIORITY_DEFAULT,
            GLib.IO_IN | GLib.IO_HUP | GLib.IO_ERR,
            self._on_x11_io,
        )
        return True

    def _setup_screensaver_watch(self) -> None:
        if Gio is None:
            return
        try:
            self._dbus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
            self._dbus_sub_id = self._dbus.signal_subscribe(
                "org.gnome.ScreenSaver",
                "org.gnome.ScreenSaver",
                "ActiveChanged",
                "/org/gnome/ScreenSaver",
                None,
                Gio.DBusSignalFlags.NONE,
                self._on_dbus_screensaver_signal,
            )
        except Exception:
            self._dbus = None
            self._dbus_sub_id = None

    def _on_dbus_screensaver_signal(
        self, _conn, _sender, _obj_path, _iface, _signal, params
    ) -> None:
        try:
            is_active = bool(params.unpack()[0])
            self._screensaver_active = is_active
            if self._on_screensaver_changed is not None:
                self._on_screensaver_changed(is_active)
        except Exception:
            pass

    def query_pointer(self) -> Optional[Tuple[int, int, int]]:
        if not self._dpy or not self._libx11:
            return None
        root_ret, child_ret = ctypes.c_ulong(0), ctypes.c_ulong(0)
        rx, ry, wx, wy = (
            ctypes.c_int(0),
            ctypes.c_int(0),
            ctypes.c_int(0),
            ctypes.c_int(0),
        )
        mask = ctypes.c_uint(0)
        ok = self._libx11.XQueryPointer(
            self._dpy,
            self._root,
            ctypes.byref(root_ret),
            ctypes.byref(child_ret),
            ctypes.byref(rx),
            ctypes.byref(ry),
            ctypes.byref(wx),
            ctypes.byref(wy),
            ctypes.byref(mask),
        )
        return (rx.value, ry.value, mask.value) if ok else None

    def is_fullscreen_active(self) -> bool:
        if not self._dpy or not self._libx11 or not self._atom_active_win:
            return False
        return query_fullscreen_active(
            self._libx11,
            self._dpy,
            self._root,
            self._atom_active_win,
            self._atom_wm_state,
            self._atom_fullscreen,
        )

    def _on_x11_io(self, _source, condition) -> bool:
        if not self._dpy or not self._libx11:
            return False
        if GLib is not None and (condition & (GLib.IO_HUP | GLib.IO_ERR)):
            self.stop()
            return False

        libx11 = self._libx11
        dpy = self._dpy
        event = XEvent()
        pending_motion = False

        while self._dpy is not None and libx11.XPending(dpy) > 0:
            libx11.XNextEvent(dpy, ctypes.byref(event))
            if event.type != GENERIC_EVENT:
                continue
            cookie = event.xcookie
            if cookie.extension != self._xi_opcode:
                continue
            evtype = cookie.evtype
            if evtype == XI_RAW_MOTION:
                pending_motion = True
                continue
            if evtype not in (XI_RAW_BUTTON_PRESS, XI_RAW_BUTTON_RELEASE):
                continue
            if not libx11.XGetEventData(dpy, ctypes.byref(event.xcookie)):
                continue
            try:
                raw_ptr = ctypes.cast(event.xcookie.data, ctypes.POINTER(XIRawEvent))
                button = raw_ptr.contents.detail
            finally:
                libx11.XFreeEventData(dpy, ctypes.byref(event.xcookie))

            if button not in (1, 2, 3):
                continue
            pos = self.query_pointer()
            if pos is None:
                continue
            rx, ry, mask = pos
            if pending_motion:
                pending_motion = False
                self._on_motion(rx, ry, mask)
                if self._dpy is None:
                    return False
            if evtype == XI_RAW_BUTTON_PRESS:
                self._on_button_press(button, rx, ry)
            else:
                self._on_button_release(button, rx, ry)
            if self._dpy is None:
                return False

        if pending_motion and self._dpy is not None:
            pos = self.query_pointer()
            if pos is not None:
                rx, ry, mask = pos
                self._on_motion(rx, ry, mask)

        return self._dpy is not None

    def stop(self) -> None:
        if self._io_watch_id is not None and GLib is not None:
            try:
                GLib.source_remove(self._io_watch_id)
            except Exception:
                pass
            self._io_watch_id = None
        if self._dbus is not None and self._dbus_sub_id is not None:
            try:
                self._dbus.signal_unsubscribe(self._dbus_sub_id)
            except Exception:
                pass
            self._dbus_sub_id = None
            self._dbus = None
        if self._dpy is not None and self._libx11 is not None:
            try:
                self._libx11.XCloseDisplay(self._dpy)
            except Exception:
                pass
            self._dpy = None
