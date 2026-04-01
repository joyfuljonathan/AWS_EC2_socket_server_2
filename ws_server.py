import asyncio
import websockets

PORT = 4000

clients = set()

async def handler(websocket):
    clients.add(websocket)
    print("Client connected")

    try:
        async for message in websocket:
            print("Received:", message)
            await websocket.send(f"echo: {message}")

    except websockets.exceptions.ConnectionClosed:
        pass

    finally:
        clients.remove(websocket)
        print("Client disconnected")


async def main():
    async with websockets.serve(handler, "0.0.0.0", PORT):
        print(f"WebSocket server listening on port {PORT}")
        await asyncio.Future()  # run forever


if __name__ == "__main__":
    asyncio.run(main())
