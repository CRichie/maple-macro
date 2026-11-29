"""Interactive end-to-end test. Run elevated; sends A only to its own focused window."""
import ctypes
import sys
import threading
import time
import tkinter as tk
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from hid_backend import HidBackend
from macro import Macro

result = Path(__file__).resolve().parent / 'hid-window-result.txt'
ctypes.windll.imm32.ImmDisableIME(ctypes.windll.kernel32.GetCurrentThreadId())
root = tk.Tk()
root.title('Maple HID Test')
root.geometry('450x140')
root.attributes('-topmost', True)
entry = tk.Entry(root)
entry.pack(padx=20, pady=25, fill='x')
entry.focus_force()
root.update_idletasks()
hwnd = ctypes.windll.user32.GetAncestor(root.winfo_id(), 2)
ctypes.windll.imm32.ImmAssociateContext(hwnd, 0)
ctypes.windll.imm32.ImmAssociateContext(entry.winfo_id(), 0)
observed = []
root.bind_all('<KeyPress>', lambda e: observed.append(('down', e.keycode)))
root.bind_all('<KeyRelease>', lambda e: observed.append(('up', e.keycode)))

def test():
    outcome = ''
    try:
        with_backend = HidBackend()
        try:
            for _ in range(30):
                if ctypes.windll.user32.GetForegroundWindow() == hwnd:
                    break
                time.sleep(1)
            else:
                raise RuntimeError('test window never gained focus')
            time.sleep(3)
            if ctypes.windll.user32.GetForegroundWindow() != hwnd:
                raise RuntimeError('test window lost focus; no input sent')
            for code in (83, 68, 38):
                if ctypes.windll.user32.GetForegroundWindow() != hwnd:
                    raise RuntimeError('test window lost focus; test stopped')
                with_backend.send(f'down {code}')
                time.sleep(0.1)
                with_backend.send('up')
                time.sleep(0.15)
            macro = object.__new__(Macro)
            macro.stop = threading.Event()
            macro.backend = with_backend
            threading.Timer(0.15, macro.stop.set).start()
            stopped = not macro.press(65, 1.0)
            time.sleep(1)
            outcome = f'stopped={stopped} events={observed!r}'
        finally:
            with_backend.close()
    except Exception as exc:
        outcome = f'ERROR: {exc}'
    result.write_text(outcome, encoding='utf-8')
    root.after(0, root.destroy)

threading.Thread(target=test, daemon=True).start()
root.mainloop()
