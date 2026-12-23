"""Verify all routers against inventory: hostname, Full OSPF neighbors, and OSPF routes.

Retries up to 8 times (10 seconds apart) because OSPF needs ~40 seconds to converge.
Exits with code 0 on RESULT: PASS, or 1 on RESULT: FAIL.
With --save, saves running-config on all routers only when the result is PASS.
"""
import re
import sys
import time

from netmiko import ConnectHandler

from devices import connection, load_routers

ATTEMPTS = 8
DELAY_SECONDS = 10
save = "--save" in sys.argv
routers = load_routers()


def full_neighbor_ids(neighbor_output):
    """Return sorted list of OSPF router IDs in Full state."""
    ids = []
    for line in neighbor_output.splitlines():
        parts = line.split()
        if len(parts) >= 3 and re.match(r"^\d+\.\d+\.\d+\.\d+$", parts[0]):
            if "Full/" in parts[2] or parts[2] == "Full":
                ids.append(parts[0])
    return sorted(ids)


def has_active_ospf_route(route_output, prefix):
    """Return True if an active OSPF route (line starting with 'O>') exists for prefix."""
    for line in route_output.splitlines():
        stripped = line.strip()
        if stripped.startswith("O>") and f" {prefix} " in f" {stripped} ":
            return True
    return False


def check_once():
    all_ok = True
    for name, info in routers.items():
        expected_hostname = info["hostname"]
        expected_neighbors = sorted(
            routers[link["peer"]]["loopback"] for link in info["links"]
        )
        print(f"========== {expected_hostname} ==========")
        try:
            with ConnectHandler(**connection(info)) as conn:
                actual_hostname = conn.find_prompt().strip().rstrip("#>").strip()
                neighbors_raw = conn.send_command("show ip ospf neighbor")
                routes_raw = conn.send_command("show ip route ospf")
        except Exception as exc:
            print(f"[FAIL] {expected_hostname} SSH connection error: {exc}")
            all_ok = False
            continue

        # 1. Hostname check
        host_ok = actual_hostname == expected_hostname
        all_ok = all_ok and host_ok
        print(f"[{'PASS' if host_ok else 'FAIL'}] {expected_hostname} hostname: {actual_hostname}")

        # 2. Full OSPF neighbor router-ID check
        actual_neighbors = full_neighbor_ids(neighbors_raw)
        nbr_ok = actual_neighbors == expected_neighbors
        all_ok = all_ok and nbr_ok
        print(
            f"[{'PASS' if nbr_ok else 'FAIL'}] {expected_hostname} neighbor Full: "
            f"{actual_neighbors}, cần {expected_neighbors}"
        )

        # 3. Active OSPF routes to other routers' loopback and LAN
        for other, other_info in routers.items():
            if other == name:
                continue
            other_host = other_info["hostname"]
            lo_prefix = f"{other_info['loopback']}/32"
            lan_prefix = other_info["lan"]

            lo_ok = has_active_ospf_route(routes_raw, lo_prefix)
            all_ok = all_ok and lo_ok
            print(
                f"[{'PASS' if lo_ok else 'FAIL'}] {expected_hostname} route OSPF tới "
                f"loopback của {other_host}: {lo_prefix}"
            )

            lan_ok = has_active_ospf_route(routes_raw, lan_prefix)
            all_ok = all_ok and lan_ok
            print(
                f"[{'PASS' if lan_ok else 'FAIL'}] {expected_hostname} route OSPF tới "
                f"LAN của {other_host}: {lan_prefix}"
            )

    return all_ok


def save_all():
    print("\nSaving configuration on all routers...")
    for name, info in routers.items():
        hostname = info["hostname"]
        with ConnectHandler(**connection(info)) as conn:
            output = conn.save_config()
        print(f"{hostname}: saved ({output.strip().splitlines()[-1] if output.strip() else 'OK'})")


passed = False
for attempt in range(1, ATTEMPTS + 1):
    print(f"\n##### Lần {attempt}/{ATTEMPTS}")
    if check_once():
        passed = True
        break
    if attempt < ATTEMPTS:
        print(f"Not ready yet, waiting {DELAY_SECONDS} seconds...")
        time.sleep(DELAY_SECONDS)

if passed:
    print("\nRESULT: PASS")
    if save:
        save_all()
    sys.exit(0)
else:
    print("\nRESULT: FAIL")
    sys.exit(1)
