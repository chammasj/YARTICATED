# Sort by VM ID, then node if VM ID is the same/does not exist
def __filter_key(resource):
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
    filtered.sort(key=__filter_key)
    
    allowed_resources = ["name", "node", "type", "vmid", "status", "mem", "maxcpu", "cpu"]
    resources_in_bytes = []
    for resources in filtered:
        # Nodes/qdevices themselves have no node; they ARE a node.
        if resources["id"].split("/")[0] in ["node", "qdevice"]:
            resources["node"] = None
        
        # 'name' is optional in the API spec (for some reason)
        # Ensure we resolve name from id it does not exist
        name, vmid = resources["id"].split("/", 1)
        if not resources.get("name"):
            resources["name"] = vmid
    
        if vmid.isdecimal():
            resources["vmid"] = int(vmid)
        else:
            resources["vmid"] = None

        # Filter/format resources
        for resource in list(resources):
            # Remove unwanted resources (disk read/write, network, etc.)
            if resource not in allowed_resources:
                del resources[resource]
            elif resource == "mem":
                # Convert from bytes to GB
                resources[resource] /= 1000 ** 3
            elif resource == "cpu":
                # Convert from decimal to percent
                resources[resource] *= 100

    return filtered