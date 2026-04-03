import socket
import threading
import time
import queue
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

COMMON_PORTS = {
    21: 'FTP', 22: 'SSH', 23: 'Telnet', 25: 'SMTP',
    53: 'DNS', 80: 'HTTP', 110: 'POP3', 143: 'IMAP',
    443: 'HTTPS', 3306: 'MySQL', 3389: 'RDP',
    5900: 'VNC', 8080: 'HTTP-Alt'
}

class PortScanner:
    def __init__(self, target, start_port, end_port, result_queue):
        self.target = target
        self.start_port = start_port
        self.end_port = end_port
        self.result_queue = result_queue
        self.stop_flag = threading.Event()
        self.timeout = 0.5

    def scan_port(self, port):
        if self.stop_flag.is_set():
            return

        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(self.timeout)
            result = s.connect_ex((self.target, port))
            if result == 0:
                service = COMMON_PORTS.get(port, "Unknown")
                self.result_queue.put((port, service))
            s.close()
        except:
            pass

    def run(self):
        threads = []
        sem = threading.Semaphore(100)

        for port in range(self.start_port, self.end_port + 1):
            if self.stop_flag.is_set():
                break

            sem.acquire()

            t = threading.Thread(
                target=self.worker,
                args=(port, sem),
                daemon=True
            )
            t.start()
            threads.append(t)

        for t in threads:
            t.join()

    def worker(self, port, sem):
        try:
            self.scan_port(port)
        finally:
            sem.release()


class ScannerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Network Port Scanner")
        self.root.geometry("700x500")

        self.result_queue = queue.Queue()
        self.scanner = None
        self.start_time = None

        self.build_ui()
        self.poll_results()

    def build_ui(self):
        frame = tk.Frame(self.root)
        frame.pack(pady=10)

        tk.Label(frame, text="Target").grid(row=0, column=0)
        self.target_entry = tk.Entry(frame, width=20)
        self.target_entry.grid(row=0, column=1)

        tk.Label(frame, text="Start Port").grid(row=0, column=2)
        self.start_entry = tk.Entry(frame, width=10)
        self.start_entry.insert(0, "1")
        self.start_entry.grid(row=0, column=3)

        tk.Label(frame, text="End Port").grid(row=0, column=4)
        self.end_entry = tk.Entry(frame, width=10)
        self.end_entry.insert(0, "1024")
        self.end_entry.grid(row=0, column=5)

        self.start_btn = tk.Button(frame, text="Start", command=self.start_scan)
        self.start_btn.grid(row=1, column=1, pady=5)

        self.stop_btn = tk.Button(frame, text="Stop", command=self.stop_scan)
        self.stop_btn.grid(row=1, column=2)

        self.save_btn = tk.Button(frame, text="Save", command=self.save_results, state=tk.DISABLED)
        self.save_btn.grid(row=1, column=3)

        self.progress = ttk.Progressbar(self.root, length=600)
        self.progress.pack(pady=5)

        self.status_label = tk.Label(self.root, text="Idle")
        self.status_label.pack()

        self.output = tk.Text(self.root, height=20, width=85)
        self.output.pack()

    def start_scan(self):
        target = self.target_entry.get()
        try:
            start_port = int(self.start_entry.get())
            end_port = int(self.end_entry.get())
        except:
            messagebox.showerror("Error", "Invalid port range")
            return

        self.output.delete(1.0, tk.END)
        self.progress["value"] = 0
        self.status_label.config(text="Scanning...")

        try:
            ip = socket.gethostbyname(target)
        except:
            messagebox.showerror("Error", "Invalid target")
            return

        self.output.insert(tk.END, f"Target: {target} ({ip})\n")
        self.output.insert(tk.END, f"Range: {start_port}-{end_port}\n\n")

        self.total_ports = end_port - start_port + 1
        self.scanned_ports = 0

        self.scanner = PortScanner(ip, start_port, end_port, self.result_queue)
        threading.Thread(target=self.scanner.run, daemon=True).start()

        self.start_time = time.time()

    def stop_scan(self):
        if self.scanner:
            self.scanner.stop_flag.set()
            self.status_label.config(text="Stopped")

    def poll_results(self):
        while not self.result_queue.empty():
            port, service = self.result_queue.get()
            self.output.insert(tk.END, f"[+] Port {port} ({service}) is OPEN\n")

        if self.scanner:
            self.scanned_ports += 1
            progress = (self.scanned_ports / self.total_ports) * 100
            self.progress["value"] = progress

        self.root.after(100, self.poll_results)

    def save_results(self):
        file = filedialog.asksaveasfilename(defaultextension=".txt")
        if file:
            with open(file, "w") as f:
                f.write(self.output.get(1.0, tk.END))


if __name__ == "__main__":
    root = tk.Tk()
    app = ScannerGUI(root)
    root.mainloop()