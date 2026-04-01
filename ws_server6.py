import asyncio
import websockets
import json
import time
from http_server import http_server
from db import (
    init_db,
    get_identity,
    create_identity,
    update_name,
    update_room,
    get_user_by_username,
    create_user

)
import bcrypt

HOST = "0.0.0.0"
PORT = 4000

identities = {}
sessions = {}

init_db()




async def broadcast_to_room(room, message_obj):
    for ws, session in sessions.items():
        uid = session["user_id"]

        if uid in identities:
            ident = identities[uid]

            if ident["room"] == room:
                try:
                    await ws.send(json.dumps(message_obj))
                except:
                    pass


async def handler(websocket):
    print("New connection")

    try:
        # ---- LOGIN PHASE ----
        await websocket.send(json.dumps({
            "type": "system",
            "message": "Please log in with username and password"
        }))

        raw = await websocket.recv()
        try:
            message = json.loads(raw)
        except json.JSONDecodeError:
            await websocket.send(json.dumps({
                "type": "error",
                "message": "Invalid JSON"
            }))
            return

        if message.get("type") != "login":
            await websocket.send(json.dumps({
                "type": "error",
                "message": "Expected login message"
            }))
            return

        username = message.get("username")
        password = message.get("password")

        if not username or not password:
            await websocket.send(json.dumps({
                "type": "error",
                "message": "Missing username or password"
            }))
            return

        # ---- DB AUTHENTICATION ----
        user = get_user_by_username(username)
        if not user:
            await websocket.send(json.dumps({
                "type": "error",
                "message": "User not found"
            }))
            return

        stored_hash = user[2]  # password_hash
        if not bcrypt.checkpw(password.encode(), stored_hash.encode()):
            await websocket.send(json.dumps({
                "type": "error",
                "message": "Invalid password"
            }))
            return

        user_id = user[0]

        # ---- LOAD OR CREATE IDENTITY ----
        identity = get_identity(user_id, username)
        if not identity:
            identity = create_identity(user_id, username)
        identities[user_id] = identity

        # ---- SESSION ----
        sessions[websocket] = {
            "user_id": user_id,
            "connected_at": time.time(),
            "last_seen": time.time()
        }

        await websocket.send(json.dumps({
            "type": "system",
            "message": f"Welcome to the world, {username}!"
        }))

        # ---- MAIN LOOP ----
        async for raw in websocket:
            try:
                message = json.loads(raw)
            except json.JSONDecodeError:
                await websocket.send(json.dumps({
                    "type": "error",
                    "message": "Invalid JSON"
                }))
                continue

            sessions[websocket]["last_seen"] = time.time()
            msg_type = message.get("type")

            if msg_type == "command":
                command = message.get("command")

                if command == "look":
                    await websocket.send(json.dumps({
                        "type": "system",
                        "message": f"You are in {identity['room']}."
                    }))

                elif command == "who":
                    current_room = identity["room"]
                    online = []

                    for s in sessions.values():
                        uid = s["user_id"]
                        ident = identities.get(uid)
                        if ident and ident["name"] and ident["room"] == current_room:
                            online.append(ident["name"])

                    await websocket.send(json.dumps({
                        "type": "system",
                        "message": f"In {current_room}: " + ", ".join(online)
                    }))

                elif command.startswith("join "):
                    new_room = command.split(" ", 1)[1].strip()
                    old_room = identity["room"]

                    identity["room"] = new_room
                    update_room(user_id, new_room)

                    await websocket.send(json.dumps({
                        "type": "system",
                        "message": f"You moved from {old_room} to {new_room}."
                    }))

                elif command.startswith("say "):
                    text = command.split(" ", 1)[1].strip()
                    room = identity["room"]
                    name = identity["name"]

                    await broadcast_to_room(room, {
                        "type": "chat",
                        "message": f"{name}: {text}"
                    })

                else:
                    await websocket.send(json.dumps({
                        "type": "error",
                        "message": "unknown command"
                    }))

    except websockets.exceptions.ConnectionClosed:
        print("Connection closed")

    finally:
        session = sessions.get(websocket)
        if session:
            uid = session["user_id"]
            ident = identities.get(uid)

            del sessions[websocket]

            if ident and ident["name"]:
                await broadcast_to_room(ident["room"], {
                    "type": "system",
                    "message": f"{ident['name']} has disconnected"
                })


async def main():
    ws_server = websockets.serve(handler, HOST, 4000)
    await asyncio.gather(
        ws_server,
        http_server()
    )


if __name__ == "__main__":
    asyncio.run(main())
