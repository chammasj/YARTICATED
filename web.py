import requests
import streamlit as st
from requester import Requester
from filter import filter_resources, filter_backups
import psutil
import socket
from pathlib import Path
import json
import datetime
import pandas as pd
import traceback

st.set_page_config(page_title="YARTICATED", layout="wide")

st.html("""
    <style>
    /*
        Source - https://stackoverflow.com/a/54702294
        Posted by Austen Holland, modified by community. See post 'Timeline' for change history
        Retrieved 2026-12-02, License - CC BY-SA 4.0
    */

    #shadowBox {
        background-color: rgb(0, 0, 0);
        /* Fallback color */
        background-color: rgba(0, 0, 0, 0.2);
        /* Black w/opacity/see-through */
        border: 3px solid;
    }

    .rainbow {
        text-align: center;
        text-decoration: underline;
        font-size: 32px;
        font-family: monospace;
        letter-spacing: 5px;
    }
    .rainbow_text_animated {
        background: linear-gradient(to right, #6666ff, #0099ff , #00ff00, #ff3399, #6666ff);
        -webkit-background-clip: text;
        background-clip: text;
        color: transparent;
        animation: rainbow_animation 10s ease-in-out infinite;
        background-size: 400% 100%;
    }

    @keyframes rainbow_animation {
        0%,100% {
            background-position: 0 0;
        }

        50% {
            background-position: 100% 0;
        }
    }
    </style>
    <h1 class="rainbow rainbow_text_animated">YARTICATED</h1>
""")

# Decrease dead space on top of page
st.html("""
    <style>
        .stMainBlockContainer {
            padding-top: 3rem;
        }
    </style>
""")

logs_folder = Path("logs/")
logs_folder.mkdir(parents=True, exist_ok=True)

@st.fragment(run_every="1s")
def show_resources():
    st.subheader("Resources")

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

    ### Resources table
    # Dynamically set column colors, only in the status column
    styled = pd.DataFrame(resources).style.map(
        lambda status: "color: #ff0800" if status in ("offline", "stopped") else "color: #008800",
        subset=["status"],
    )

    # Table config/styles
    st.dataframe(
        styled,
        hide_index=True,
        column_order=["name", "node", "type", "vmid", "status", "uptime", "mem", "maxmem", "maxcpu", "cpu"],
        column_config={
            "vmid": st.column_config.NumberColumn(format="%d", alignment="left"),
            "mem": st.column_config.NumberColumn(format="%.2f GB", alignment="left"),
            "maxmem": st.column_config.NumberColumn(format="%.2f GB", alignment="left"),
            "maxcpu": st.column_config.NumberColumn(format="%d cores", alignment="left"),
            "cpu": st.column_config.ProgressColumn("cpu", min_value=0, max_value=100, format="%.1f%%", color="auto-inverse")
        }
    )

@st.fragment(run_every="60s")
def show_backups():
    st.subheader("Backups")

    try:
        backups, errors = Requester().get_backups()
        rows = filter_backups(backups)[:64]
    except Exception:
        print(f"\n----- AN ERROR OCCURRED ------")
        traceback.print_exc()
        st.error("Failed to load backups.")
        return

    # Multiple requests can throw multiple errors
    for error in errors:
        st.warning(f"Could not read backup storage: {error}")

    st.text(f"Updated {datetime.datetime.now():%H:%M:%S}")

    if not rows:
        st.info("No backups found.")
        return

    # Table config/styles
    st.dataframe(
        pd.DataFrame(rows),
        height=280,
        row_height=40,
        hide_index=True,
        column_config={
            "vmid": st.column_config.NumberColumn("VMID", format="%d"),
            "storage": "Storage",
            "created": st.column_config.DatetimeColumn("Created (UTC)", timezone="UTC", format="YYYY-MM-DD HH:mm:ss"),
            "size": st.column_config.NumberColumn("Size", format="%.2f GB"),
            "volid": "Backup volume",
        },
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
        "maxmem": memory.total,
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
    show_backups()