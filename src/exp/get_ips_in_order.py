import json
import sys

# east to west order
# lowercase no spaces
order = [
    "california",
    "oregon",
    "canada(calgary)",
    "mexico",
    "ohio",
    "virginia",
    "canada(central)",
    "saopaulo",
    "ireland",
    "spain",
    "london",
    "paris",
    "zurich",
    "milan",
    "frankfurt",
    "stockholm",
    "capetown",
    "telaviv",
    "bahrain",
    "uae",
    "mumbai",
    "hyderabad",
    "thailand",
    "malaysia",
    "singapore",
    "jakarta",
    "hongkong",
    "taipei",
    "seoul",
    "osaka",
    "tokyo",
    "melbourne",
    "sydney",
    "newzealand",
]


def get_n_ips(start_city, n):
    start_city = start_city.replace(" ", "").lower()

    with open("remote_machines.json", "r") as f:
        data = json.load(f)

    # Find the starting index
    try:
        start_index = order.index(start_city)
    except ValueError:
        print(f"City {start_city} not found in order list.")
        return []

    ips_seen = set()
    servers_chosen = []
    current_index = start_index

    while len(servers_chosen) < n:
        city = order[current_index % len(order)]
        found_ip = None
        found_location = None
        # Get the first IP matching the city
        for obj in data:
            ip = obj["ip"]
            location = obj["location"]
            print("checking ", city, location.replace(" ", "").lower())
            if city in location.replace(" ", "").lower():
                print("  found ", ip)
                # Check if we've already seen this IP
                if ip in ips_seen:
                    print("  already seen ", ip, len(ips_seen))
                    continue

                ips_seen.add(ip)
                found_ip = ip
                found_location = location
                break

        # Add to results if found and not repeating IP
        if found_ip:
            servers_chosen.append({"ip": found_ip, "location": found_location})
        else:
            print(f"No server found for city: {city}")

        current_index += 1

    return servers_chosen


city = sys.argv[1]
n = int(sys.argv[2])
print(json.dumps(get_n_ips(city, n)))
