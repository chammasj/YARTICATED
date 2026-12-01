from http.server import SimpleHTTPRequestHandler, HTTPServer
from pathlib import Path
import json
import requests
import datetime
from requester import Requester
import psutil
import socket

query_node = Requester()
HTML_FILE = Path() / "index.html"

logs_folder = Path("logs")
logs_folder.mkdir(parents=True, exist_ok=True)

previous_time = datetime.datetime.now()
class Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        global previous_time
        global logs_folder

        if self.path != "/resources":
            # Automatically serve HTML, JS, CSS with super method
            return super().do_GET()

        try:
            response = query_node.get_resources()
            response.raise_for_status()
            result = response.json()

            result["data"].append(get_qdevice())
            result["data"] = filter_resources(result["data"]) 

        except requests.RequestException as error:
            self.send_error(502, f"Request error: {error}")
            return

        # Convert request to json string
        body = json.dumps(result).encode("utf-8")

        LOG_PERIOD_SEC = 15
        if ((datetime.datetime.now() - previous_time).total_seconds() > LOG_PERIOD_SEC):
            with open(logs_folder / f"{previous_time.strftime("%Y-%m-%dT%H-%M-%S.%f")}.json", "w") as f:
                json.dump(result, f)
            
            # Delete oldest 1_000 logs if we have at least 10_000
            logs = sorted(logs_folder.glob("*.json"))
            if len(logs) >= 1_000:
                for old_log in logs[:1000]:
                    old_log.unlink()
            previous_time = datetime.datetime.now()

        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

def filter_key(resource):
    vmid = resource.get("vmid") or 0
    node = resource.get("node") or ""
    return vmid, node

def filter_resources(resources):
    allowed_types = ["node", "qdevice", "qemu", "lxc"]
    filtered = []

    for resource in resources:
        if resource.get("type") in allowed_types:
            filtered.append(resource)

    filtered.sort(key=filter_key)
    return filtered

# Return stats of qdevice from psutil and format similar to PVE API
def get_qdevice():
    name = socket.gethostname()
    memory = psutil.virtual_memory()

    return {
        "id": f"qdevice/{name}",
        "name": name,
        "type": "qdevice",
        "status": "online",
        "mem": memory.total - memory.available,
        "maxcpu": psutil.cpu_count(),
        "cpu": psutil.cpu_percent(interval=None) / 100,
    }

if __name__ == "__main__":
    print("Server running at http://0.0.0.0:8077")
    HTTPServer(("0.0.0.0", 8077), Handler).serve_forever()