"""Build each router's FRR config from inventory + template and push it without saving.

Run with --dry-run to print the generated configurations without connecting.
Exits with code 1 immediately if any router returns an error line starting with '%'.
"""
import sys

from jinja2 import Environment, FileSystemLoader
from netmiko import ConnectHandler

from devices import connection, load_routers

dry_run = "--dry-run" in sys.argv
env = Environment(loader=FileSystemLoader("templates"), trim_blocks=True, lstrip_blocks=True)
template = env.get_template("frr.j2")

for name, info in load_routers().items():
    hostname = info.get("hostname", name)
    config = template.render(**info)
    print(f"========== {hostname}: configuration ==========")
    print(config)
    if dry_run:
        continue

    with ConnectHandler(**connection(info)) as conn:
        output = conn.send_config_set(config.splitlines())
    print(f"---------- {hostname}: router output ----------")
    print(output)

    for line in output.splitlines():
        stripped = line.strip()
        if stripped.startswith("%"):
            print(f"[FAIL] {hostname}: {stripped}")
            sys.exit(1)
