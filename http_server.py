import asyncio
import json
import bcrypt
from db import create_user  # your db.py function
from db import get_user_by_username


HTTP_PORT = 8080

def build_response(status_code, data):
    """
    Returns an HTTP response in bytes that can be written to the writer.
    `data` should be a dict or string.
    """
    if isinstance(data, dict):
        body = json.dumps(data)
    else:
        body = str(data)

    response = f"HTTP/1.1 {status_code} OK\r\n" \
               "Content-Type: application/json\r\n" \
               f"Content-Length: {len(body.encode())}\r\n" \
               "Connection: close\r\n" \
               "\r\n" \
               f"{body}"

    return response.encode()  # <-- return bytes

async def handle_client(reader, writer):
    try:
        request_line = await reader.readline()
        headers = {}
        while True:
            line = await reader.readline()
            if line in (b"\r\n", b""):
                break
            key, value = line.decode().split(":", 1)
            headers[key.strip()] = value.strip()

        method, path, _ = request_line.decode().split()
        content_length = int(headers.get("Content-Length", 0))
        body = await reader.readexactly(content_length) if content_length else b""
        body_text = body.decode()

        response = None  # default

        # ---------- REGISTER ----------
        if path == "/register" and method == "POST":
            try:
                data = json.loads(body_text)
                username = data.get("username")
                password = data.get("password")

                if not username or not password:
                    response = build_response(400, {"status": "error", "message": "Missing username or password"})
                else:
                    password_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
                    user_id = create_user(username, password_hash)
                    if not user_id:
                        response = build_response(400, {"status": "error", "message": "Username already exists"})
                    else:
                        response = build_response(200, {"status": "success", "message": "User created successfully"})
            except json.JSONDecodeError:
                response = build_response(400, {"status": "error", "message": "Invalid JSON"})
        
        # ---------- LOGIN ----------
        elif path == "/login" and method == "POST":
            try:
                data = json.loads(body_text)
                username = data.get("username")
                password = data.get("password")

                if not username or not password:
                    response = build_response(400, {"status": "error", "message": "Missing username or password"})
                else:
                    user = get_user_by_username(username)
                    if not user:
                        response = build_response(404, {"status": "error", "message": "User not found"})
                    else:
                        # user could be a dict or tuple depending on your DB helper
                        stored_hash = user["password_hash"] if isinstance(user, dict) else user[2]

                        if bcrypt.checkpw(password.encode(), stored_hash.encode()):
                            user_id = user["id"] if isinstance(user, dict) else user[0]
                            response = build_response(200, {"status": "success", "message": "Login OK", "user_id": user_id})
                        else:
                            response = build_response(401, {"status": "error", "message": "Invalid password"})
            except json.JSONDecodeError:
                response = build_response(400, {"status": "error", "message": "Invalid JSON"})
            except Exception as e:
                response = build_response(500, {"status": "error", "message": f"HTTP error: {str(e)}"})

        else:
            response = build_response(404, {"status": "error", "message": "Not Found"})

        # send the response
        writer.write(response)
        await writer.drain()
        writer.close()
        await writer.wait_closed()

    except Exception as e:
        print("HTTP error:", e)




async def http_server():
    server = await asyncio.start_server(handle_client, '0.0.0.0', HTTP_PORT) 
    print(f"HTTP server running on http://0.0.0.0:{HTTP_PORT}") 
    async with server: 
        await server.serve_forever()
