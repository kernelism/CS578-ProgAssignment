import socket
import threading
import time
import sys

BUFFER_SIZE = 256

def now_ms():
    return int(time.time() * 1000)

class TSClient:
    def __init__(self, serverHost, serverPort=16809):
        self.serverAddr = (serverHost, serverPort)
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.local_time = now_ms()
        self.remote_time = None
        self.offsets = []
        self.rtts = []
        self.running = True

    def send_register(self):
        msg = f"REGISTER {now_ms()}"
        try:
            self.sock.sendto(msg.encode(), self.serverAddr)
        except Exception as e:
            print(f"Failed: {e}")

    def listen(self):
        while self.running:
            try:
                self.sock.settimeout(5)
                data, _ = self.sock.recvfrom(BUFFER_SIZE)
            except socket.timeout:
                continue

            msg = data.decode(errors="ignore").split()
            if not msg:
                continue

            if msg[0] == "POLL":
                ts = now_ms()
                resp = f"POLLRESP {ts}"
                self.sock.sendto(resp.encode(), self.serverAddr)

            elif msg[0] == "OFFSET":
                offset = int(msg[1])
                self.local_time = now_ms()
                self.remote_time = self.local_time + offset
                self.offsets.append(offset)
                self.rtts.append(abs(offset))

                if len(self.offsets) >= 5:
                    avg_offset = sum(self.offsets[2:]) // len(self.offsets[2:])
                    avg_rtt = sum(self.rtts[2:]) // len(self.rtts[2:])
                    final_remote = self.local_time + avg_offset
                    print(f"REMOTE_TIME {final_remote}")
                    print(f"LOCAL_TIME {self.local_time}")
                    print(f"RTT_ESTIMATE {avg_rtt}")
                    self.running = False 
    def run(self):
        self.send_register()
        listener = threading.Thread(target=self.listen, daemon=True)
        listener.start()
        try:
            while self.running:
                self.local_time = now_ms()
                time.sleep(1)
        except KeyboardInterrupt:
            self.running = False

def main():
    if len(sys.argv) < 2:
        print("Please provide SERVER ADDRESS")
        sys.exit(0)
    
    host = sys.argv[1]
    print(host)
    client = TSClient(serverHost=host, serverPort=16809)
    client.run()

if __name__ == "__main__":
    main()
