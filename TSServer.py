import socket
import threading
import time

def now_ms():
    return int(time.time() * 1000)

BUFFER_SIZE = 256

class TSServer:
    def __init__(self, serverPort: int, verbose: bool = True):
        self.clients = {}
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(('', serverPort))
        self.verbose = verbose
        if self.verbose:
            print(f"[SERVER] Listening on port {serverPort}")
        self.running = True
        self.lock = threading.Lock()

    def register_client(self, client_addr):
        if client_addr not in self.clients:
            if self.verbose:
                print(f"[SERVER] Registering {client_addr}")
            self.clients[client_addr] = {
                "SEND_TIME": None,
                "RECV_TIME": None,
                "RTT_DELAY": None,
                "LAST_TIME": None,
                "LAST_SEEN": now_ms()
            }

    def handle_requests(self):
        while self.running:
            try:
                message, client_addr = self.sock.recvfrom(BUFFER_SIZE)
                items = message.decode(errors="ignore").split()
                if not items:
                    continue

                with self.lock:
                    if client_addr in self.clients:
                        self.clients[client_addr]["LAST_SEEN"] = now_ms()

                if items[0].upper() == "REGISTER":
                    with self.lock:
                        self.register_client(client_addr)
                        if self.verbose:
                            print(f"[SERVER] Registered client {client_addr}")

                elif items[0].upper() == "POLLRESP":
                    if client_addr not in self.clients:
                        continue
                    recv_time = int(items[1])
                    with self.lock:
                        self.clients[client_addr]["RECV_TIME"] = recv_time
                        self.clients[client_addr]["RTT_DELAY"] = (
                            recv_time - self.clients[client_addr]["SEND_TIME"]
                        )
                        self.clients[client_addr]["LAST_TIME"] = recv_time

                else:
                    if self.verbose:
                        print(f"[SERVER] Invalid message: {items}")

            except Exception as e:
                if self.verbose:
                    print(f"[SERVER] Error receiving: {e}")

    def synchronize_time(self):
        while self.running:
            time.sleep(5)
            with self.lock:
                if not self.clients:
                    continue

                for client_addr in list(self.clients.keys()):
                    msg = f"POLL {now_ms()}"
                    self.clients[client_addr]["SEND_TIME"] = now_ms()
                    try:
                        self.sock.sendto(msg.encode(), client_addr)
                        if self.verbose:
                            print(f"[SERVER] Sent {msg} to {client_addr}")
                    except Exception as e:
                        print(f"[SERVER] Failed poll {client_addr}: {e}")

            time.sleep(2)

            with self.lock:
                times = [now_ms()]
                for c in self.clients.values():
                    if c["LAST_TIME"] is not None:
                        times.append(c["LAST_TIME"])

                if len(times) < 2:
                    continue

                avg_time = sum(times) // len(times)
                if self.verbose:
                    print(f"[SERVER] Average time: {avg_time}")

                for client_addr, data in self.clients.items():
                    if data["LAST_TIME"] is None:
                        continue
                    offset = avg_time - data["LAST_TIME"]
                    msg = f"OFFSET {offset}"
                    try:
                        self.sock.sendto(msg.encode(), client_addr)
                        if self.verbose:
                            print(f"[SERVER] Sent {msg} to {client_addr}")
                    except Exception as e:
                        print(f"[SERVER] Failed offset {client_addr}: {e}")
            
            with self.lock:
                to_remove = [addr for addr, data in self.clients.items() 
                            if now_ms() - data["LAST_SEEN"] > 15000]
                for addr in to_remove:
                    if self.verbose:
                        print(f"[SERVER] Removing inactive client {addr}")
                    del self.clients[addr]


def main():
    PORT = 16809
    VERBOSE = True

    server = TSServer(PORT, VERBOSE)
    t1 = threading.Thread(target=server.handle_requests, daemon=True)
    t2 = threading.Thread(target=server.synchronize_time, daemon=True)
    t1.start()
    t2.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        server.running = False

if __name__ == "__main__":
    main()
