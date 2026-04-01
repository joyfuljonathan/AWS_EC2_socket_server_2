import asyncio
import websockets
import json
import time
import bcrypt
from db import *

HOST = "0.0.0.0"
PORT = 4000

sessions = {}
identities = {}

init_db()


async def broadcast_to_room(room, message):
    for ws, session in sessions.items():
        uid = session["user_id"]
        ident = identities.get(uid)
        if ident and ident["room"] == room:
            try:
                await ws.send(json.dumps(message))
            except:
                pass


async def handler(websocket):
    try:
        await websocket.send(json.dumps({
            "type": "system",
            "message": "Login with: login <username> <password>"
        }))

        raw = await websocket.recv()
        data = json.loads(raw)

        if data.get("type") != "login":
            await websocket.close()
            return

        username = data["username"]
        password = data["password"]

        user = get_user_by_username(username)
        if not user:
            await websocket.send(json.dumps({"type": "error", "message": "User not found"}))
            return

        user_id, _, password_hash = user

        if not bcrypt.checkpw(password.encode(), password_hash.encode()):
            await websocket.send(json.dumps({"type": "error", "message": "Wrong password"}))
            return

        # Load world state
        world = get_world_state(user_id)
        if not world:
            world = create_world_state(user_id)

        identities[user_id] = world
        sessions[websocket] = {
            "user_id": user_id,
            "connected_at": time.time()
        }

        await websocket.send(json.dumps({
            "type": "system",
            "message": f"Welcome {username}!"
        }))

        # Main loop
        async for raw in websocket:
            data = json.loads(raw)

            if data.get("type") != "command":
                continue

            command = data.get("command")
            identity = identities[user_id]

            if command == "look":
                await websocket.send(json.dumps({
                    "type": "system",
                    "message": f"You are in {identity['room']}"
                }))

            elif command.startswith("join "):
                new_room = command.split(" ", 1)[1]
                identity["room"] = new_room
                update_room(user_id, new_room)

                await websocket.send(json.dumps({
                    "type": "system",
                    "message": f"You moved to {new_room}"
                }))

            elif command.startswith("say "):
                text = command.split(" ", 1)[1]
                await broadcast_to_room(identity["room"], {
                    "type": "chat",
                    "message": f"{identity['name'] or username}: {text}"
                })

    except websockets.exceptions.ConnectionClosed:
        pass

    finally:
        sessions.pop(websocket, None)


async def main():
    async with websockets.serve(handler, HOST, PORT):
        await asyncio.Future()


if __name__ == "__main__":
    asyncio.run(main())