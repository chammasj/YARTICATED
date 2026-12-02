import requests
import streamlit as st
from requester import Requester
from filter import filter_resources
import psutil
import socket
from pathlib import Path
import json
import datetime
import pandas as pd
import traceback

st.set_page_config(page_title="YARTICATED", layout="wide")
st.title("YARTICATED", anchor=False)

logs_folder = Path("logs/")
logs_folder.mkdir(parents=True, exist_ok=True)

@st.fragment(run_every="1s")
def show_resources():
    try:
        # Request resources from the API
        response = Requester().get_resources()
        response.raise_for_status() # Will raise exception
        resources = response.json()["data"]

        # Add the web server's own data, then filter
        resources.append(get_server_info())
        resources = filter_resources(resources)

        st.text(f"Updated {datetime.datetime.now():%H:%M:%S}")

        write_logs({"data": resources})
    except Exception:
        print(f"\n----- AN ERROR OCCURRED ------")
        traceback.print_exc()
        st.error("Failed to load resources.")
        return

    # Dynamically set column colors, only in the status column
    styled = pd.DataFrame(resources).style.map(
        lambda status: "color: #ff0800" if status in ("offline", "stopped") else "color: #008800",
        subset=["status"],
    )

    # Style our table
    st.dataframe(
        styled,
        hide_index=True,
        column_order=["name", "node", "type", "vmid", "status", "uptime", "mem", "maxcpu", "cpu"],
        column_config={
            "vmid": st.column_config.NumberColumn(format="%d", alignment="left"),
            "mem": st.column_config.NumberColumn(format="%.2f GB", alignment="left"),
            "maxcpu": st.column_config.NumberColumn(format="%d cores", alignment="left"),
            "cpu": st.column_config.ProgressColumn("cpu", min_value=0, max_value=100, format="%.1f%%", color="auto-inverse")
        }
    )

# Return stats of the web server and format like the API
# We assume the web server is running on a qdevice
def get_server_info():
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
        "uptime": int(datetime.datetime.now().timestamp() - psutil.boot_time())
    }

def write_logs(result, LOG_PERIOD_SEC=15):
    # Do not write log file if we have a recent one
    now = datetime.datetime.now()
    cutoff = now.timestamp() - LOG_PERIOD_SEC
    for log in logs_folder.glob("*.json"):
        # If the last modified time is less than our minimum log period
        if log.stat().st_mtime > cutoff:
            return

    with open(logs_folder / f"{now.isoformat()}.json", "w") as f:
        json.dump(result, f)
        
        # Delete oldest 1_000 logs if we have at least 10_000
        logs = sorted(logs_folder.glob("*.json"))
        if len(logs) >= 10_000:
            for old_log in logs[:1000]:
                old_log.unlink()

if __name__ == "__main__":
    show_resources()