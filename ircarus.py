import irc.client
import random
import string
import threading
import time
import sys
from prompt_toolkit import PromptSession
from prompt_toolkit.patch_stdout import patch_stdout

class IRCarusClient:
    def __init__(self, server, port, channel, nick=None, is_live_shell=False):
        self.server = server
        self.port = port
        self.channel = channel
        self.nick = nick if nick else self._random_nick()
        self.reactor = irc.client.Reactor()
        self.client = None
        self.connected = threading.Event()
        self.message_callbacks = []
        self._is_live_shell = is_live_shell

    def _random_nick(self, length=8):
        return random.choice(string.ascii_letters) + ''.join(
            random.choices(string.ascii_letters + string.digits, k=length-1)
        )

    def _timestamp(self):
        return time.strftime("[%H:%M:%S]")

    def on_connect(self, connection, event):
        print(f"{self._timestamp()} Connected as {self.nick}")
        connection.join(self.channel)
        self.connected.set()

    def on_disconnect(self, connection, event):
        print(f"{self._timestamp()} Disconnected.")
        self.connected.clear()
        if self.client:
            self.client = None
        if self._is_live_shell:
            # Only exit the system in live shell mode, not library mode.
            # In library mode, the calling script should handle program termination.
            sys.exit(0)

    def on_pubmsg(self, connection, event):
        message = event.arguments[0]
        sender_nick = event.source.nick
        print(f"{self._timestamp()} <{sender_nick}> {message}")
        for callback in self.message_callbacks:
            callback(sender_nick, message)

    def connect(self):
        try:
            self.client = self.reactor.server().connect(self.server, self.port, self.nick)
        except irc.client.ServerConnectionError as x:
            print(x)
            sys.exit(1)

        self.client.add_global_handler("welcome", self.on_connect)
        self.client.add_global_handler("disconnect", self.on_disconnect)
        self.client.add_global_handler("pubmsg", self.on_pubmsg)

        threading.Thread(target=self.reactor.process_forever, daemon=True).start()

    def run_in_background(self):
        # This method is for library mode to run the reactor without blocking
        threading.Thread(target=self.reactor.process_forever, daemon=True).start()

    def stop_reactor(self):
        self.reactor.disconnect_all("Client exiting")
        self.reactor.remove_global_handler("welcome", self.on_connect)
        self.reactor.remove_global_handler("disconnect", self.on_disconnect)
        self.reactor.remove_global_handler("pubmsg", self.on_pubmsg)

    def disconnect(self):
        if self.client:
            self.client.disconnect()

    def send_message(self, message, target=None):
        if not target:
            target = self.channel
        if self.client and self.connected.is_set():
            self.client.privmsg(target, message)
        else:
            print(f"{self._timestamp()} Not connected. Message not sent.")

    def register_message_callback(self, callback):
        self.message_callbacks.append(callback)

    def _keep_alive(self):
        self.connected.wait()
        while self.connected.is_set():
            try:
                if self.client:
                    self.client.send_raw(f"PING :keepalive")
            except Exception:
                break
            time.sleep(60)

    def start_keep_alive(self):
        threading.Thread(target=self._keep_alive, daemon=True).start()

def main():
    server = "irc.rizon.net"
    port = 6667
    channel = "#testroom"
    
    client = IRCarusClient(server, port, channel, is_live_shell=True)
    client.connect()
    client.start_keep_alive()

    # Input loop using prompt_toolkit
    session = PromptSession(lambda: f"{client._timestamp()} <{client.nick}> ")

    def clock_updater():
        while True:
            time.sleep(1)
            try:
                session.app.invalidate()
            except Exception:
                break

    threading.Thread(target=clock_updater, daemon=True).start()

    client.connected.wait()
    with patch_stdout():
        while True:
            try:
                msg = session.prompt()
                if msg.startswith("/"):
                    if msg.startswith("/join "):
                        client.client.join(msg.split(" ", 1)[1])
                    elif msg.startswith("/quit"):
                        client.disconnect()
                        break
                else:
                    client.send_message(msg)
            except (EOFError, KeyboardInterrupt):
                client.disconnect()
                break

    # ---- Main loop with Ctrl+C handler for the live shell ----
    try:
        # The reactor is already running in a daemon thread. We just need to keep the main thread alive.
        while True:
            time.sleep(0.1)
    except KeyboardInterrupt:
        print(f"\n{client._timestamp()} Interrupted. Quitting...")
        client.disconnect()
        client.stop_reactor()
        sys.exit(0)

if __name__ == "__main__":
    main()
