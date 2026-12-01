import requests
import os
from dotenv import load_dotenv



class Requester:
    # Endpoint may be any cluster node
    def __init__(self):
        load_dotenv()
        USERNAME = os.getenv("PROXMOX_USERNAME")
        API_TOKEN = os.getenv("PROXMOX_API_TOKEN")
        ENDPOINT = os.getenv("PROXMOX_API_ENDPOINT")

        if not USERNAME or USERNAME.count("@") != 1 or USERNAME.count("!") != 1:
            raise Exception("No valid USERNAME found. Format: USERNAME={USERNAME}@{REALM}!{TOKEN_ID}")

        if not API_TOKEN:
            raise Exception("No API_TOKEN found. Check your .env file format.")
        # global ENDPOINT
        ENDPOINT = ENDPOINT.lower()
        if ENDPOINT.startswith("http:"):
            raise Exception("Endpoint base URL may not use HTTP.")
        elif ENDPOINT.endswith("/api2/json"):
            ENDPOINT += "/"
        elif not ENDPOINT.endswith("/api2/json/"):
            raise Exception("Endpoint must end with /api2/json/.")

        self.address = ENDPOINT
        self.headers={"Authorization": f"PVEAPIToken={USERNAME}={API_TOKEN}"}
    
    def set_endpoint(self, address):
        self.endpoint = address.strip()
    
    def get_resources(self):
        return self.__request("cluster/resources")

    def __request(self, path):
        return requests.get(
            self.address+path,
            headers=self.headers,
            timeout=15,
        )