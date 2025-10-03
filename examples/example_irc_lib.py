from ircarus import IRCarusClient
import time

def main():
    server = "irc.rizon.net"
    port = 6667
    channel = "#ircarusengine"

    client = IRCarusClient(server, port, channel, nick="IRCarusLibTest")
    client.connect()
    client.start_keep_alive()
    client.run_in_background() # Run the reactor in background thread

    client.connected.wait(10) # Wait for connection for up to 10 seconds
    if client.connected.is_set():
        print("Successfully connected in library mode.")
        client.send_message("Hello from IRCarus library mode!", target=channel)
        time.sleep(5) # Keep the script alive to receive messages
        client.send_message("Sending another message after 5 seconds.", target=channel)
        time.sleep(10) # Keep alive for more messages
    else:
        print("Failed to connect in library mode.")

    client.disconnect()
    client.stop_reactor() # Stop the reactor explicitly
    time.sleep(1) # Give a moment for daemon threads to exit
    print("Disconnected from IRC.")

if __name__ == "__main__":
    main()
