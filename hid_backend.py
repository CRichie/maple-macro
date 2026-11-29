"""HIDMaestro subprocess transport; never falls back to synthetic Win32 input."""
import ctypes
import queue
import subprocess
import threading
from pathlib import Path


class HidBackend:
    def __init__(self):
        if not ctypes.windll.shell32.IsUserAnAdmin():
            raise RuntimeError('虚拟键盘需要管理员权限，请以管理员身份启动程序')
        root = Path(__file__).resolve().parent.parent / 'tools'
        dotnet = root / 'dotnet10' / 'dotnet.exe'
        bridge = Path(__file__).resolve().parent / 'hid_bridge' / 'bin' / 'Release' / 'net10.0-windows' / 'HIDBridge.dll'
        if not dotnet.is_file() or not bridge.is_file():
            raise RuntimeError('找不到虚拟键盘桥接程序或 .NET 运行环境')
        self.lines = queue.Queue()
        self.process = subprocess.Popen([str(dotnet), str(bridge), 'serve'], stdin=subprocess.PIPE,
                                        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                                        encoding='utf-8', creationflags=subprocess.CREATE_NO_WINDOW)
        def read_output():
            try:
                for line in self.process.stdout:
                    self.lines.put(line.strip())
            finally:
                self.lines.put(None)
        threading.Thread(target=read_output, daemon=True).start()
        try:
            if self._read(30) != 'READY':
                raise RuntimeError('虚拟键盘启动失败，请检查驱动和管理员权限')
        except Exception:
            self.close()
            raise

    def _read(self, timeout):
        try:
            return self.lines.get(timeout=timeout)
        except queue.Empty as exc:
            raise RuntimeError('虚拟键盘响应超时') from exc

    def send(self, command):
        if self.process.poll() is not None:
            raise RuntimeError('虚拟键盘桥接程序已退出')
        try:
            self.process.stdin.write(command + '\n')
            self.process.stdin.flush()
        except (BrokenPipeError, OSError) as exc:
            raise RuntimeError('无法连接虚拟键盘') from exc
        if self._read(5) != 'OK':
            raise RuntimeError('虚拟键盘发送失败')

    def close(self):
        process = self.process
        if process.poll() is None:
            try:
                process.stdin.write('quit\n')
                process.stdin.flush()
                process.wait(timeout=3)
            except (OSError, subprocess.TimeoutExpired):
                process.kill()
                process.wait(timeout=3)
        for stream in (process.stdin, process.stdout):
            if stream:
                stream.close()
