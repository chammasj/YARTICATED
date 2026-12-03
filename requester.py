import requests
import os
from dotenv import load_dotenv

class Requester:
    def __init__(self):
        # Load our environment variables
        load_dotenv()
        USERNAME = os.getenv("PROXMOX_USERNAME")
        API_TOKEN = os.getenv("PROXMOX_API_TOKEN")
        ENDPOINT = os.getenv("PROXMOX_API_ENDPOINT") # Any cluster node works

        # Validate environment variable format
        if not USERNAME or USERNAME.count("@") != 1 or USERNAME.count("!") != 1:
            raise Exception("No valid PROXMOX_USERNAME found. Format: PROXMOX_USERNAME={USERNAME}@{REALM}!{TOKEN_ID}")
        if not API_TOKEN:
            raise Exception("No PROXMOX_API_TOKEN found. Check your .env file.")
        if not ENDPOINT:
            raise Exception("No PROXMOX_API_ENDPOINT found. Format: PROXMOX_API_ENDPOINT=https://EXAMPLE.COM:8006/api2/json/")

        ENDPOINT = ENDPOINT.lower()
        if ENDPOINT.endswith("/api2/json"):
            ENDPOINT += "/"
        elif not ENDPOINT.endswith("/api2/json/"):
            raise Exception("Endpoint must end with /api2/json/.")

        self.address = ENDPOINT
        self.headers={"Authorization": f"PVEAPIToken={USERNAME}={API_TOKEN}"}
    
    def get_resources(self):
        return self.__request("cluster/resources")

    def get_backups(self):
        response = self.get_resources()
        response.raise_for_status()
        resources = response.json()["data"]

        backups = []
        errors = []
        shared_storages = set()

        for resource in resources:
            if resource.get("type") != "storage":
                continue

            if "backup" not in resource.get("content", "").split(","):
                continue

            node = resource["node"]
            online_nodes = {
                resource["node"] for resource in resources
                if resource.get("type") == "node"
                and resource.get("status") == "online"
            }
    
            storage = resource["storage"]
            shared = resource.get("shared", False)

            # Do not duplicate storages
            if shared and storage in shared_storages:
                continue

            try:
                # Skip offline nodes; we cannot see their backups
                if node not in online_nodes:
                    continue

                response = self.__request(f"nodes/{node}/storage/{storage}/content?content=backup") # Implement separate get_backup method?
                response.raise_for_status()
                content = response.json()["data"]
            except requests.RequestException as e:
                errors.append(f"{node}/{storage}: {e}")
                continue

            # Add each backup and its storage
            for backup in content:
                backups.append({**backup, "node": node, "storage": storage})

            if shared:
                shared_storages.add(storage)

        return backups, errors

    def __request(self, path):
        return requests.get(
            self.address+path,
            headers=self.headers,
            timeout=15,
        )