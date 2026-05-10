import roslibpy
import time

# Define the callback function to handle incoming messages
def on_message(message):
    print("Received message:", message['data'])

def main():
    # 1. Connect to the Rosbridge server
    client = roslibpy.Ros(host='localhost', port=9090)
    print("Connecting to Rosbridge server...")
    try:
        client.run()
        print("Connected successfully.")
    except roslibpy.core.RosTimeoutError as e:
        print(f"Connection failed: {e}")
        return

    # 2. Create a topic object
    listener = roslibpy.Topic(client, '/ultrasonic_distance', 'std_msgs/Float32')
    print(f"Subscribing to topic '{listener.name}' with message type '{listener.message_type}'")

    # 3. Subscribe to the topic with the callback function
    listener.subscribe(on_message)

    try:
        # 4. Keep the script running
        while client.is_connected:
            time.sleep(1)
    except KeyboardInterrupt:
        # Handle manual termination (Ctrl+C)
        pass

    # 5. Terminate the connection when done
    print("Shutting down...")
    listener.unsubscribe()
    client.terminate()
    print("Connection terminated.")

if __name__ == '__main__':
    main()
