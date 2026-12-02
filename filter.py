# Remove unwanted output from API response
def filter_resources(resources):
    allowed_types = ["node", "qdevice", "qemu", "lxc"]
    filtered = []

    # Create a new filtered array consisting of only allowed types
    for resource in resources:
        if resource.get("type") in allowed_types:
            filtered.append(resource)
    
    # Sort our array by vmid, then node if vmid does not exist/matches
    filtered.sort(key=lambda r: (r.get("vmid") or 0, r.get("node") or ""))
    
    allowed_resources = ["name", "node", "type", "vmid", "status", "mem", "maxcpu", "cpu"]
    for resources in filtered:
        # Nodes/qdevices themselves have no node; they ARE a node
        if resources["id"].split("/")[0] in ["node", "qdevice"]:
            resources["node"] = None
        
        # If name does not exist, we must resolve it from the id
        # id is in the form "name/vmid" for all VMs/containers
        # otherwise it is:  "type/name" for nodes/etc.
        first, second = resources["id"].split("/")
        if not second.isdecimal():
            resources["name"] = second
            resources["vmid"] = None

        # Filter/format resources
        for resource in list(resources):
            if resource not in allowed_resources:
                # Remove unwanted resources (disk read/write, network, etc.)
                del resources[resource]
            elif resource == "mem":
                # Convert from bytes to GB
                resources[resource] /= 1000 ** 3
            elif resource == "cpu":
                # Convert from decimal to percent
                resources[resource] *= 100

    return filtered