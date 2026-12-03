# YARTICATED

CSI3680 Project

A Python-based resource tracker for a [Proxmox VE](https://www.proxmox.com/) cluster that runs on a [QDevice](https://pve.proxmox.com/pve-docs/pve-admin-guide.html#_qdevice_technical_overview).

<br><br>

# Setup

### OPTIONAL: Create a new read-only user
Should you choose to skip this step, go to [create an API token.](#create-an-api-token)

Within the Proxmox web management console, navigate to `Datacenter` > `Permissions` > `Users`

Add a new user, noting down the username. We will set the permissions later.

<br>

### Create an API token
Within `Permissions` > `API Tokens`, add an API token for your user. Set token ID to a descriptive identifier such as *readonly*.

Keep `Privilege Separation` enabled and set expiry date according to your own use. **This is especially important if the token is assigned to a more privileged user.**

**Copy this token someplace safe, it will not be shown again!**

Then, we must assign permissions.

<br>

### Assigning permissions
There is no default role with all of the permissions we need, so we have to manually provision a few.

Go to `Permissions` > `Roles`, create a new role with Name: VMBackup, Privileges: VM.Backup.

The first permission is PVEAuditor. The permissions you will need for both the user and API token are:
| Path | Role | Propagate |
|---|---|---|
| / | PVEAuditor | true |
| /vms | PVEAuditor | true |
| /vms | VMBackup | true |
| /storage/YOURBACKUPSTORAGE | PVEAuditor | false |
| /storage/YOURBACKUPSTORAGE | PVEDatastoreUser | false |

<br>

When everything is configured, it should look like:

![Permissions screenshot](./docs/permissions.png)

<br>

### .env configuration
After completing the above steps, we can create our .env in the project root directory.

Your .env will look like:
```
PROXMOX_USERNAME={USERNAME}@{REALM}!{TOKEN_ID}
PROXMOX_API_TOKEN={UUID}
PROXMOX_API_ENDPOINT={API ENDPOINT URL}
```
For example:
```
PROXMOX_USERNAME=bobbytables@pam!readonly
PROXMOX_API_TOKEN=aabbccdd-d34d-b33f-1010-fafaddf12345
PROXMOX_API_ENDPOINT=https://example.com:8006/api2/json/
```

<br>

### Running the server
Install the dependencies with `pip install -r requirements.txt`.
Then, start the server with `streamlit run web.py`. It runs on port 8501 by default.

*Ensure the device running YARTICATED is allowed to send traffic to the target node's management endpoint (port 8006 by default.)*

### FAQ:
Q: Can I use an API token belonging to a more privileged user, enabling privilege separation and only assigning minimal permissions to this token?

A: Yes. However, the described setup is purposely more restrictive.

<br>

Q: Is it safe to expose this to the internet?

A: No, since it uses HTTP by default. You risk exposing sensitive data from your cluster as well.