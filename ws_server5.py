import asyncio
import websockets
import json
import time
import sqlite3

conn = sqlite3.connect("world.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS identities (
    user_id TEXT PRIMARY KEY,
    name TEXT,
    room TEXT,
    created_at REAL
)
""")

conn.commit()

HOST = "0.0.0.0"
PORT = 4000

identities = {}
sessions = {}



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
        # ---- HANDSHAKE PHASE ----
        raw = await websocket.recv()

        try:
            message = json.loads(raw)
        except json.JSONDecodeError:
            await websocket.send(json.dumps({
                "type": "error",
                "message": "Invalid JSON"
            }))
            return


            user_id = message.get("user_id")
            if not user_id:
                await websocket.send(json.dumps({"type":"error", "message":"missing user_id"}))
                return


            # Create or fetch identity
            if user_id not in identities:
                identities[user_id] = {
                    "name": None,
                    "room": "town",
                    "created_at": time.time()
                }

                is_new = True
            else:
                is_new = False

            identity = identities[user_id]


        user_id = message.get("user_id")

        if not user_id:
            await websocket.send(json.dumps({
                "type": "error",
                "message": "Missing user_id"
            }))
            return

        # ---- IDENTITY LAYER (DB-backed) ----

        cursor.execute(
            "SELECT name, room, created_at FROM identities WHERE user_id = ?",
            (user_id,)
        )
        row = cursor.fetchone()

        if row:
            identities[user_id] = {
                "name": row[0],
                "room": row[1],
                "created_at": row[2]
            }
        else:
            identities[user_id] = {
                "name": None,
                "room": "town",
                "created_at": time.time()
            }

            cursor.execute(
                "INSERT INTO identities (user_id, name, room, created_at) VALUES (?,?,?,?)",
                (user_id, None, "town", identities[user_id]["created_at"])
            )
            conn.commit()

        identity = identities[user_id]


        # ---- SESSION LAYER ----
        sessions[websocket] = {
            "user_id": user_id,
            "connected_at": time.time(),
            "last_seen": time.time()
        }

        # ---- NAME CHECK ----
        if identity["name"] is None:
            await websocket.send(json.dumps({
                "type": "system",
                "message": "What is your name?"
            }))

            raw = await websocket.recv()
            message = json.loads(raw)

            if message.get("type") == "set_name":
                identity["name"] = message.get("name")

                cursor.execute(
                    "UPDATE identities SET name = ? WHERE user_id = ?",
                    (identity["name"], user_id)
                )
                conn.commit()

                identity["name"] = message.get("name")

                await websocket.send(json.dumps({
                    "type": "system",
                    "message": f"Welcome, {identity['name']}."
                }))
        else:
            await websocket.send(json.dumps({
                "type": "system",
                "message": f"Welcome back, {identity['name']}."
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

            print("Incoming message:", message)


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
                    # online = []

                    print("current room:", current_room)
                    print("---- sessions ----")

                    for s in sessions.values():
                        uid = s["user_id"]
                        ident = identities[uid]
                        print("user:", uid,
                              "Name:", ident["name"] if ident else None,
                              "Room:", ident["room"] if ident else None,
                        )
                        
                        
                    online = []

                    for s in sessions.values():
                        uid = s["user_id"]
                        if uid in identities:
                            ident = identities[uid]
                            if ident["name"] and ident["room"] == current_room:
                                online.append(ident["name"])



                    await websocket.send(json.dumps({
                        "type": "system",
                        "message": f"In {current_room}: " + ", ".join(online)
                    }))


                elif command and command.startswith("join "):
                    new_room = command.split(" ", 1)[1].strip()
                    old_room = identity["room"]

                    identity["room"] = new_room

                    cursor.execute(
                        "UPDATE identities SET room = ? WHERE user_id = ?",
                        (new_room, user_id)
                    )
                    conn.commit()

                    await websocket.send(json.dumps({
                        "type": "system",
                        "message": f"you moved from {old_room} to {new_room}."
                    }))


                elif command and command.startswith("say "):
                    text = command.split(" ", 1)[1].strip()
                    room = identity["room"]
                    name = identity["name"]

                    await broadcast_to_room(room, {
                        "type": "chat", 
                        "message": f"{name}:{text}"
                    })  

                elif message.get("type") == "ping":
                    await websocket.send(json.dumps({"type": "pong"}))

                else:
                    await websocket.send(json.dumps({
                        "type": "error",
                        "message": "unkown command"
                    }))



    except websockets.exceptions.ConnectionClosed:
        print("Connection closed")

    finally:
        # sessions.pop(websocket, None)
        session = sessions.get(websocket)
        if session:
            uid = session["user_id"]
            name = identities[uid]["name"]
            room = identities[uid]["room"]

            del sessions[websocket]

            if name:
                await broadcast_to_room(room, {
                    "type": "system",
                    "message": f"{name} has disconnected"
                })



async def main():
    async with websockets.serve(handler, HOST, PORT):
        print(f"Server running on ws://{HOST}:{PORT}")
        await asyncio.Future()  # run forever


if __name__ == "__main__":
    asyncio.run(main())
