from ircarus import IRCarusClient
import time

def main():
    server = "irc.rizon.net"
    port = 6667
    channel = "#ircarusengine"

    client = IRCarusClient(server, port, channel, nick="IRCarusTimeBot")
    client.connect()
    client.start_keep_alive()
    client.run_in_background() # Run the reactor in background thread

    client.connected.wait(10) # Wait for connection for up to 10 seconds

    if client.connected.is_set():
        print("Successfully connected in library mode as a time sender.")
        try:
            while True:
                current_time = time.strftime("%H:%M:%S")
                message = f"Current time: {current_time}"
                client.send_message(message, target=channel)
                print(f"Sent: {message}")
                time.sleep(5)
        except KeyboardInterrupt:
            print("\nTime sender interrupted. Disconnecting...")
        finally:
            client.disconnect()
            client.stop_reactor()
            time.sleep(1) # Give a moment for daemon threads to exit
            print("Disconnected from IRC.")
    else:
        print("Failed to connect in library mode as a time sender.")

if __name__ == "__main__":
    main()
