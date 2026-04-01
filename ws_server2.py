import asyncio
import websockets

PORT = 4000


clients = set()


async def handler(websocket):
    print("client connected")
    clients.add(websocket)


    try:
        await websocket.send("who are you?")
        name = await websocket.recv()

        async for msg in websocket:
                msg = msg.strip()

                # if msg.startswith("/"):
                #     await handle_command(msg, websocket, name)
                #     continue

                if msg.startswith("wait "):
                    seconds = int(msg.split()[1])

                    await websocket.send(f"you start waiting {seconds} seconds")
                    await asyncio.sleep(seconds)
                    await websocket.send("you are done waiting...")
                    continue

                if msg == "oh" or msg.startswith("oh ") :
                    await websocket.send("oh, i know")
                    continue

                message = f"{name}: {msg}"

                for client in clients:
                    await client.send(message)   


                # for client in clients:
                #     await client.send(message)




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
