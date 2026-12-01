import requests
import streamlit as st
from requester import Requester
import psutil
import socket
from pathlib import Path
import json
import datetime
import socket

st.set_page_config(page_title="YARTICATED", layout="wide")
st.title("YARTICATED")

# Fix for 'deploy' button showing up (from https://discuss.streamlit.io/t/how-to-hide-or-remove-the-deploy-button-that-appears-at-the-top-right-corner-of-the-streamlit-app/55325)
st.markdown(
    """
    <style>
    #MainMenu {visibility: hidden;}
    .stAppHeader {visibility: hidden;}
    footer {visibility: hidden;}
    </style>
    """,
    unsafe_allow_html=True
)

logs_folder = Path("logs")
logs_folder.mkdir(parents=True, exist_ok=True)

@st.fragment(run_every="1s")
def show_resources():
    try:
        response = Requester().get_resources()
        response.raise_for_status()
        resources = response.json()["data"]

        resources.append(get_qdevice())
        resources = filter_resources(resources)

        st.caption(f"Updated {datetime.datetime.now():%H:%M:%S}")

        write_logs({"data": resources})

    except:
        st.error("Failed to load resources.")
        return

    st.dataframe(resources, hide_index=True)

# Sort by VM ID, then node if VM ID is the same/does not exist
def filter_key(resource):
    vmid = resource.get("vmid") or 0
    node = resource.get("node") or ""
    return vmid, node

# Remove unwanted output from API response
def filter_resources(resources):
    allowed_types = ["node", "qdevice", "qemu", "lxc"]
    filtered = []

    for resource in resources:
        if resource.get("type") in allowed_types:
            filtered.append(resource)
    filtered.sort(key=filter_key)
    
    allowed_resources = ["name", "id", "type", "node", "status", "vmid", "mem", "maxcpu", "cpu"]
    for resources in filtered:
        for resource in list(resources):
            if resource not in allowed_resources:
                del resources[resource]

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

previous_time = datetime.datetime.now() # Get start time of script
def write_logs(result, LOG_PERIOD_SEC=15):
    global previous_time
    if ((datetime.datetime.now() - previous_time).total_seconds() > LOG_PERIOD_SEC):
        with open(logs_folder / f"{previous_time.strftime("%Y-%m-%dT%H-%M-%S.%f")}.json", "w") as f:
            json.dump(result, f)
        
        # Delete oldest 1_000 logs if we have at least 10_000
        # 1 log = ~4kb -> 10k logs = ~40mb
        logs = sorted(logs_folder.glob("*.json"))
        if len(logs) >= 10_000:
            for old_log in logs[:1000]:
                old_log.unlink()
        previous_time = datetime.datetime.now()

if __name__ == "__main__":
    show_resources()