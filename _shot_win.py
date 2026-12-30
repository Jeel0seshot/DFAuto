# -*- coding: utf-8 -*-
"""直接渲染窗口内容截图（PrintWindow + PW_RENDERFULLCONTENT）。

为什么不复用 winio.capture_window_np：那个是 ImageGrab 抓屏幕区域，
窗口被别的程序盖住就会拍到盖住它的东西（改 UI 时反复踩这个坑）。
"""
import ctypes
import sys
from ctypes import wintypes

import cv2
import numpy as np

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG),
                ("biHeight", wintypes.LONG), ("biPlanes", wintypes.WORD),
                ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
                ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD),
                ("biClrImportant", wintypes.DWORD)]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wintypes.DWORD * 3)]


def grab(hwnd: int) -> np.ndarray:
    rect = wintypes.RECT()
    user32.GetClientRect(hwnd, ctypes.byref(rect))
    w, h = rect.right, rect.bottom
    hdc = user32.GetDC(hwnd)
    mdc = gdi32.CreateCompatibleDC(hdc)
    bmp = gdi32.CreateCompatibleBitmap(hdc, w, h)
    gdi32.SelectObject(mdc, bmp)
    user32.PrintWindow(hwnd, mdc, 2)          # 2 = PW_RENDERFULLCONTENT
    bi = BITMAPINFO()
    bi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bi.bmiHeader.biWidth = w
    bi.bmiHeader.biHeight = -h                # 负数 = 自上而下
    bi.bmiHeader.biPlanes = 1
    bi.bmiHeader.biBitCount = 32
    bi.bmiHeader.biCompression = 0
    buf = ctypes.create_string_buffer(w * h * 4)
    gdi32.GetDIBits(mdc, bmp, 0, h, buf, ctypes.byref(bi), 0)
    img = np.frombuffer(buf, dtype=np.uint8).reshape(h, w, 4)[:, :, :3].copy()
    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(mdc)
    user32.ReleaseDC(hwnd, hdc)
    return img


def main() -> int:
    out = sys.argv[1] if len(sys.argv) > 1 else "_shots/shot.png"
    sys.path.insert(0, "src")
    from dfauto import winio
    win = next((w for w in winio.iter_windows()
                if "DFAuto" in (w.title or "") and "·" in (w.title or "")), None)
    if win is None:
        print("没找到 DFAuto 窗口")
        return 1
    img = grab(win.hwnd)
    cv2.imwrite(out, img)
    print(f"pid {win.pid} | {img.shape[1]}x{img.shape[0]} -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
