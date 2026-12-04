"""Small Win32 helpers: find a game's window, give it PitStop's icon and title, keep PitStop in front."""
import ctypes
import os
from ctypes import wintypes as w

user32 = ctypes.WinDLL("user32", use_last_error=True)
WNDENUMPROC = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)

user32.EnumWindows.argtypes = [WNDENUMPROC, w.LPARAM]
user32.GetWindowThreadProcessId.argtypes = [w.HWND, ctypes.POINTER(w.DWORD)]
user32.IsWindowVisible.argtypes = [w.HWND]
user32.GetWindow.argtypes = [w.HWND, w.UINT]
user32.GetWindow.restype = w.HWND
user32.GetWindowRect.argtypes = [w.HWND, ctypes.POINTER(w.RECT)]
user32.GetWindowTextLengthW.argtypes = [w.HWND]
user32.GetWindowTextW.argtypes = [w.HWND, w.LPWSTR, ctypes.c_int]
user32.SetWindowTextW.argtypes = [w.HWND, w.LPCWSTR]
user32.LoadImageW.argtypes = [w.HINSTANCE, w.LPCWSTR, w.UINT, ctypes.c_int, ctypes.c_int, w.UINT]
user32.LoadImageW.restype = w.HANDLE
user32.SendMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
user32.SendMessageW.restype = ctypes.c_ssize_t
user32.SetWindowPos.argtypes = [w.HWND, w.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, w.UINT]
user32.SetForegroundWindow.argtypes = [w.HWND]
user32.ShowWindow.argtypes = [w.HWND, ctypes.c_int]
user32.IsIconic.argtypes = [w.HWND]
user32.GetSystemMetrics.argtypes = [ctypes.c_int]

GW_OWNER, WM_SETICON, ICON_SMALL, ICON_BIG = 4, 0x0080, 0, 1
IMAGE_ICON, LR_LOADFROMFILE = 1, 0x10
SM_CXICON, SM_CXSMICON = 11, 49
HWND_TOPMOST, HWND_NOTOPMOST = w.HWND(-1), w.HWND(-2)
SWP_NOSIZE, SWP_NOMOVE, SWP_NOACTIVATE = 0x1, 0x2, 0x10
SW_RESTORE = 9
MIN_GAME_W, MIN_GAME_H = 480, 270  # smaller windows are consoles or helpers, not the game


kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)


class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [("dwSize", w.DWORD), ("cntUsage", w.DWORD), ("th32ProcessID", w.DWORD),
                ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", w.DWORD), ("cntThreads", w.DWORD),
                ("th32ParentProcessID", w.DWORD), ("pcPriClassBase", ctypes.c_long), ("dwFlags", w.DWORD),
                ("szExeFile", ctypes.c_wchar * 260)]


kernel32.CreateToolhelp32Snapshot.argtypes = [w.DWORD, w.DWORD]
kernel32.CreateToolhelp32Snapshot.restype = w.HANDLE
kernel32.Process32FirstW.argtypes = [w.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
kernel32.Process32NextW.argtypes = [w.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
kernel32.CloseHandle.argtypes = [w.HANDLE]
TH32CS_SNAPPROCESS = 0x2


def process_tree(pid):
    """pid and all the processes it started (a launcher may open the game's window from a child)."""
    parents = {}
    snap = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    e = PROCESSENTRY32W()
    e.dwSize = ctypes.sizeof(e)
    ok = kernel32.Process32FirstW(snap, ctypes.byref(e))
    while ok:
        parents[e.th32ProcessID] = e.th32ParentProcessID
        ok = kernel32.Process32NextW(snap, ctypes.byref(e))
    kernel32.CloseHandle(snap)
    tree, grew = {pid}, True
    while grew:
        kids = {c for c, p in parents.items() if p in tree and c not in tree}
        tree |= kids
        grew = bool(kids)
    return tree


def windows_of(pids):
    """Visible top-level windows of a set of processes: [(hwnd, width, height)]."""
    found = []

    def on_window(hwnd, _):
        owner = w.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
        if owner.value in pids and user32.IsWindowVisible(hwnd) and not user32.GetWindow(hwnd, GW_OWNER):
            r = w.RECT()
            user32.GetWindowRect(hwnd, ctypes.byref(r))
            found.append((hwnd, r.right - r.left, r.bottom - r.top))
        return True

    user32.EnumWindows(WNDENUMPROC(on_window), 0)
    return found


def main_window(pid, with_children=True):
    """The biggest visible window of the process (and its children), if big enough to be the game; else None."""
    pids = process_tree(pid) if with_children else {pid}
    wins = [x for x in windows_of(pids) if x[1] >= MIN_GAME_W and x[2] >= MIN_GAME_H]
    return max(wins, key=lambda x: x[1] * x[2])[0] if wins else None


def title(hwnd):
    n = user32.GetWindowTextLengthW(hwnd)
    buf = ctypes.create_unicode_buffer(n + 1)
    user32.GetWindowTextW(hwnd, buf, n + 1)
    return buf.value


_icons = {}


def dress(hwnd, text, ico_path):
    """PitStop's icon and the game's name on a window (title bar, taskbar, Alt+Tab)."""
    if title(hwnd) != text:
        user32.SetWindowTextW(hwnd, text)
    if ico_path not in _icons:
        big = user32.LoadImageW(None, ico_path, IMAGE_ICON, user32.GetSystemMetrics(SM_CXICON),
                                user32.GetSystemMetrics(SM_CXICON), LR_LOADFROMFILE)
        small = user32.LoadImageW(None, ico_path, IMAGE_ICON, user32.GetSystemMetrics(SM_CXSMICON),
                                  user32.GetSystemMetrics(SM_CXSMICON), LR_LOADFROMFILE)
        _icons[ico_path] = (big, small)
    big, small = _icons[ico_path]
    if big:
        user32.SendMessageW(hwnd, WM_SETICON, ICON_BIG, big)
    if small:
        user32.SendMessageW(hwnd, WM_SETICON, ICON_SMALL, small)


def own_window():
    """PitStop's own window."""
    return main_window(os.getpid(), with_children=False)  # not the game PitStop started


def set_topmost(hwnd, on):
    user32.SetWindowPos(hwnd, HWND_TOPMOST if on else HWND_NOTOPMOST, 0, 0, 0, 0,
                        SWP_NOSIZE | SWP_NOMOVE | SWP_NOACTIVATE)


class MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", w.DWORD), ("rcMonitor", w.RECT), ("rcWork", w.RECT), ("dwFlags", w.DWORD)]


user32.MonitorFromWindow.argtypes = [w.HWND, w.DWORD]
user32.MonitorFromWindow.restype = w.HANDLE
user32.GetMonitorInfoW.argtypes = [w.HANDLE, ctypes.POINTER(MONITORINFO)]
user32.GetWindowLongPtrW.argtypes = [w.HWND, ctypes.c_int]
user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
user32.SetWindowLongPtrW.argtypes = [w.HWND, ctypes.c_int, ctypes.c_ssize_t]
user32.SetWindowLongPtrW.restype = ctypes.c_ssize_t
user32.IsZoomed.argtypes = [w.HWND]

GWL_STYLE, GWL_EXSTYLE, MONITOR_DEFAULTTONEAREST = -16, -20, 2
FRAME_STYLES = 0x00C00000 | 0x00040000 | 0x00080000 | 0x00020000 | 0x00010000  # caption, sizing border, system menu, min, max
FRAME_EX_STYLES = 0x1 | 0x100 | 0x200 | 0x20000  # dialog frame, window edge, client edge, static edge
SWP_FRAMECHANGED, SWP_NOOWNERZORDER, SWP_SHOWWINDOW = 0x20, 0x200, 0x40


def _rect(r):
    return r.left, r.top, r.right, r.bottom


def is_fullscreen(hwnd):
    """True when the window has no frame and covers its whole monitor."""
    mi = MONITORINFO(cbSize=ctypes.sizeof(MONITORINFO))
    user32.GetMonitorInfoW(user32.MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST), ctypes.byref(mi))
    r = w.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    framed = user32.GetWindowLongPtrW(hwnd, GWL_STYLE) & FRAME_STYLES
    return not framed and _rect(r) == _rect(mi.rcMonitor)


def make_fullscreen(hwnd):
    """Borderless fullscreen on the window's monitor, for a game that opened in a window. False if it already was."""
    if is_fullscreen(hwnd):
        return False
    mi = MONITORINFO(cbSize=ctypes.sizeof(MONITORINFO))
    user32.GetMonitorInfoW(user32.MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST), ctypes.byref(mi))
    if user32.IsZoomed(hwnd):
        user32.ShowWindow(hwnd, SW_RESTORE)
    user32.SetWindowLongPtrW(hwnd, GWL_STYLE, user32.GetWindowLongPtrW(hwnd, GWL_STYLE) & ~FRAME_STYLES)
    user32.SetWindowLongPtrW(hwnd, GWL_EXSTYLE, user32.GetWindowLongPtrW(hwnd, GWL_EXSTYLE) & ~FRAME_EX_STYLES)
    m = mi.rcMonitor
    user32.SetWindowPos(hwnd, None, m.left, m.top, m.right - m.left, m.bottom - m.top,
                        SWP_FRAMECHANGED | SWP_NOOWNERZORDER | SWP_SHOWWINDOW | SWP_NOACTIVATE)
    return True


user32.PostMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
kernel32.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
kernel32.OpenProcess.restype = w.HANDLE
kernel32.TerminateProcess.argtypes = [w.HANDLE, w.UINT]
kernel32.QueryFullProcessImageNameW.argtypes = [w.HANDLE, w.DWORD, w.LPWSTR, ctypes.POINTER(w.DWORD)]
WM_CLOSE, PROCESS_TERMINATE, PROCESS_QUERY_LIMITED_INFORMATION = 0x0010, 0x0001, 0x1000


def close_windows(pids):
    """Asks every window of these processes to close, as its X button would."""
    for h, _, _ in windows_of(pids):
        user32.PostMessageW(h, WM_CLOSE, 0, 0)


def exe_path(h):
    buf, n = ctypes.create_unicode_buffer(1024), w.DWORD(1024)
    return buf.value if kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)) else ""


def terminate(pids, folder):
    """Stops the processes among pids whose program is inside folder (never another program that took a reused pid)."""
    prefix = os.path.normcase(os.path.abspath(folder)).rstrip("\\") + "\\"
    for pid in pids:
        h = kernel32.OpenProcess(PROCESS_TERMINATE | PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if h:
            if os.path.normcase(exe_path(h)).startswith(prefix):
                kernel32.TerminateProcess(h, 1)
            kernel32.CloseHandle(h)


def bring_front(hwnd):
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, SW_RESTORE)
    user32.SetForegroundWindow(hwnd)
