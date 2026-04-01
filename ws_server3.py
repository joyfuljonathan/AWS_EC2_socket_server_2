import asyncio
import websockets
import random
import time
import boto3
from datetime import datetime, timezone


sns = boto3.client(
    "sns",
    region_name="ap-northeast-3"  # <-- MUST match topic region
)
TOPIC_ARN = "arn:aws:sns:ap-northeast-3:620424810186:websocket-user-connected"

# VERIFIED_EMAIL = "jhhandwerk@gmail.com"

users = {}

PORT = 4000

clients = set()

players = {}

MAX_USERS = 6

server_start_time = time.time()

stats = {
    "connections": 0,
    "messages_received": 0,
    "commands_received": 0
    }


rooms = {
    "town": "You are standing in a quiet town square.",
    "forest": "Tall trees surround you. It's quiet.",
    "cave": "A dark, damp cave. You hear dripping water.",
    "under_a_waterfall": "You are behind a powefull waterfull. the sound of water is deafening"
}


async def handler(websocket):
    users[websocket] = {
    "ip": websocket.remote_address[0],
    "port": websocket.remote_address[1],
    "connected_at": time.time(),
    "last_seen": time.time()    
    }

    print("CONNECTED:", users[websocket])


    # email notification when user connects
    def notify_master(remote_addr):
        print(repr(TOPIC_ARN))
        sns.publish(
            TopicArn=TOPIC_ARN,
            Subject="New user connected",
            Message=f"A user connected from {remote_addr}"
    )

    notify_master(websocket.remote_address)


    clients.add(websocket)
    stats["connections"] += 1
    print(stats["connections"])



    if len(players) >= MAX_USERS:
        await websocket.send("Server is full. Try again later.")
        await websocket.close()
        return

    try:
        await websocket.send("who are you?")
        name = await websocket.recv()

        players[websocket] = {
            "name": name,
            "room": "town"
        }

        await websocket.send(f"Welcome, {name}. You are standing in the town square. type /help and hit enter to see a list of commands.")


   

        async for msg in websocket:
            users[websocket]["last_seen"] = time.time() 
            msg = msg.strip()


            if msg.startswith("/"):
                await handle_command(msg, websocket)
                continue

                name = players[websocket]["name"]
            message = f"{name}: {msg}"


            sender  = players[websocket]
            room = sender["room"]

            for client, data in players.items():
                if data["room"] == room:
                    await client.send(f'{sender["name"]}: {msg}')


    except websockets.exceptions.ConnectionClosed:
        pass

    finally:
        clients.discard(websocket)
        players.pop(websocket, None)
        users.pop(websocket, None)
        print("Client disconnected")



async def handle_command(msg, websocket):
    parts = msg[1:].split()


    if not parts:
        await websocket.send("Empty command")
        return


    cmd = parts[0]
    args = parts[1:]

    if cmd == "help":
        await websocket.send(
            # " /look\n /rooms\n /join <room>\n /wait <number>\n /roll <number>\n /who\n /quit\n /nick <nickname>"
                "Available commands:\n"
    "-------------------\n"
    "/look            – look around\n"
    "/rooms           – list rooms\n"
    "/join <room>     – move to another room\n"
    "/wait <number>   – wait for a bit\n"
    "/roll <number>   – roll a die\n"
    "/who             – who is online\n"
    "/nick <nickname> – change your name\n"
    "/quit            – disconnect"
            )
        return

    if cmd == "time?":
        await websocket.send("time to kick ass and chew bubble gum... and were all outa gum")
        return

    if cmd in ("quit", "exit", "disconnect"):
        await websocket.send("goodbye mr Bond")
        await websocket.close()
        return
    

    if cmd == "wait":
        if len(args) != 1:
            await websocket.send("Usage: /wait <seconds>")
            return

        try:
            seconds = int(args[0])
        except ValueError:
            await websocket.send("seconds must be a number.")
            return

        await websocket.send(f"you start waiting {seconds} seconds...")
        await asyncio.sleep(seconds)
        await websocket.send("you are done waiting")
        return

        # await websocket.send("unkown command")

    if cmd == "roll":
        if len(args) != 1:
            await websocket.send("Usage: /roll <sides>")
            return

        try:
            sides = int(args[0])
        except ValueError:
            await websocket.send("sides must be a number")
            return

        if sides <= 0:
            await websocket.send("Sides must be greater than 0")
            return

        result = random.randint(1, sides)
        await websocket.send(f"You roll a {result} (1-{sides})")
        return

    if cmd == "nick":
        if len(args) != 1:
            await websocket.send("Usage: /nick <name>")
            return

        new_name = args[0]

        if len(new_name) < 2:
            await websocket.send("Name too short")
            return

        players[websocket]["name"] = new_name
        await websocket.send(f"you are now known as {new_name}")
        return

    
    if cmd  == "who":
        # names = []

        # for data in players.values():
        #     name = data.get("name")
        #     if name:
        #         names.append(name)

        # if not names:
        #     await websocket.send("No users online")
        #     return

        
        # text = "users online:\n" + "\n".join(f"- {name}" for name in names)
        # await websocket.send(text)
        # return

        now = time.time()
        lines = ["Online users:"]

        for ws, pdata in players.items():
            udata = users.get(ws)
            if not udata:
                continue
            
            idle = int(now - udata["last_seen"])
            room = pdata["room"]
            name = pdata["name"]

            lines.append(f"{name} | {room} | idle {idle}s")

        await websocket.send("\n".join(lines))

    if cmd == "look":
        room = players[websocket]["room"]
        desc = rooms.get(room, "nothing special here")
        await websocket.send(desc)
        return

    if cmd == "rooms":
        await websocket.send(
            "available rooms:\n" + 
            "\n".join(f"-{r}" for r in rooms)
        )
        return

    if cmd == "join":
        if not args:
            await websocket.send("Usage: /join <room>")
            return

        room = args[0]

        if room not in rooms:
            await websocket.send("that room does not exist")
            return

        old = players[websocket]["room"]
        players[websocket]["room"] = room

        await websocket.send(f"you move from {old} to {room}.")
        await websocket.send(rooms[room])

        return

    if cmd == "stats":
        uptime = int(time.time() - server_start_time)

        await websocket.send(
            "server stats\n"
            f"- Uptime: {uptime} seconds\n"
            f"- Total connections: {stats['connections']}\n"
        )
        return


async def main():
    async with websockets.serve(handler, "0.0.0.0", PORT):
        print(f"WebSocket server listening on port {PORT}")
        await asyncio.Future()  # run forever


if __name__ == "__main__":
    asyncio.run(main())
