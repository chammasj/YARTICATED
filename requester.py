import requests
import os
from dotenv import load_dotenv

class Requester:
    # Endpoint may be any cluster node
    def __init__(self):
        # Load our environment variables
        load_dotenv()
        USERNAME = os.getenv("PROXMOX_USERNAME")
        API_TOKEN = os.getenv("PROXMOX_API_TOKEN")
        ENDPOINT = os.getenv("PROXMOX_API_ENDPOINT")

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

    def __request(self, path):
        return requests.get(
            self.address+path,
            headers=self.headers,
            timeout=15,
        )