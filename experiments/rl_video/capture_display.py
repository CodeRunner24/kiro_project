"""Place a capture window on a verified Windows monitor using physical pixels."""

import ctypes as ct
from ctypes.wintypes import BOOL, DWORD, HWND, POINT, RECT, WCHAR


class DisplayDevice(ct.Structure):
    _fields_ = [("size", DWORD), ("name", WCHAR * 32), ("label", WCHAR * 128),
                ("flags", DWORD), ("device_id", WCHAR * 128), ("key", WCHAR * 128)]


class MonitorInfo(ct.Structure):
    _fields_ = [("size", DWORD), ("bounds", RECT), ("work", RECT),
                ("flags", DWORD), ("name", WCHAR * 32)]


def find_display(device_name, manufacturer):
    user32 = ct.windll.user32
    user32.SetThreadDpiAwarenessContext(ct.c_void_p(-4))
    matches = []

    @ct.WINFUNCTYPE(BOOL, ct.c_void_p, ct.c_void_p, ct.POINTER(RECT), ct.c_ssize_t)
    def visit(handle, _hdc, _rect, _data):
        monitor = MonitorInfo()
        monitor.size = ct.sizeof(monitor)
        if not user32.GetMonitorInfoW(ct.c_void_p(handle), ct.byref(monitor)) or monitor.name != device_name:
            return True
        display = DisplayDevice()
        display.size = ct.sizeof(display)
        if user32.EnumDisplayDevicesW(monitor.name, 0, ct.byref(display), 0):
            vendor = display.device_id.split("\\")[1][:3]
            if vendor == manufacturer and not (monitor.flags & 1):
                b = monitor.bounds
                matches.append((b.left, b.top, b.right - b.left, b.bottom - b.top))
        return True

    user32.EnumDisplayMonitors(None, None, visit, 0)
    if len(matches) != 1:
        raise RuntimeError(f"{device_name} was not found as a secondary {manufacturer} monitor")
    return matches[0]


def verify_window(pid, bounds):
    user32 = ct.windll.user32
    windows = []

    @ct.WINFUNCTYPE(BOOL, HWND, ct.c_ssize_t)
    def visit(hwnd, _data):
        owner = DWORD()
        user32.GetWindowThreadProcessId(HWND(hwnd), ct.byref(owner))
        client = RECT()
        if owner.value == pid and user32.IsWindowVisible(HWND(hwnd)) and user32.GetClientRect(HWND(hwnd), ct.byref(client)):
            if client.right >= 640 and client.bottom >= 480:
                origin = POINT()
                if user32.ClientToScreen(HWND(hwnd), ct.byref(origin)):
                    windows.append((client.right * client.bottom, (origin.x, origin.y, client.right, client.bottom)))
        return True

    user32.EnumWindows(visit, 0)
    if not windows:
        raise ValueError(f"No visible Unreal game window for PID {pid}")
    client_bounds = max(windows)[1]
    if client_bounds != bounds:
        raise ValueError(f"Unreal client window is {client_bounds}; expected {bounds}")
