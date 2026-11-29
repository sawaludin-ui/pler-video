# Python 3 / local Blender MCP socket client / standard library only.
import argparse
import json
import socket

def send_command(command_type, params=None, timeout=30):
    payload = json.dumps({"type": command_type, "params": params or {}}).encode("utf-8")
    with socket.create_connection(("127.0.0.1", 9876), timeout=timeout) as sock:
        sock.settimeout(timeout)
        sock.sendall(payload)
        buffer = bytearray()
        while len(buffer) < 32 * 1024 * 1024:
            chunk = sock.recv(65536)
            if not chunk:
                raise ConnectionError("Blender closed before returning complete JSON")
            buffer.extend(chunk)
            try:
                return json.loads(buffer.decode("utf-8"))
            except (json.JSONDecodeError, UnicodeDecodeError):
                continue
        raise ValueError("Blender response exceeded 32 MiB")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Send a local Blender MCP addon command")
    parser.add_argument("command", nargs="?", default="get_scene_info")
    parser.add_argument("--params", default="{}", help="JSON object of command parameters")
    parser.add_argument("--timeout", type=float, default=30)
    args = parser.parse_args()
    try:
        params = json.loads(args.params)
        if not isinstance(params, dict):
            raise ValueError("--params must be a JSON object")
        result = send_command(args.command, params, args.timeout)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        raise SystemExit(0 if result.get("status") == "success" else 1)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"MCP error: {exc}\n")
