"""Save the running configuration of every router into backups/<hostname>-<timestamp>.cfg."""
from datetime import datetime
from pathlib import Path

from netmiko import ConnectHandler

from devices import connection, load_routers

backup_dir = Path("backups")
backup_dir.mkdir(exist_ok=True)
stamp = datetime.now().strftime("%Y%m%d-%H%M%S")

for name, info in load_routers().items():
    hostname = info.get("hostname", name)
    with ConnectHandler(**connection(info)) as conn:
        config = conn.send_command("show running-config")
    path = backup_dir / f"{hostname}-{stamp}.cfg"
    path.write_text(config + "\n")
    print(f"{hostname}: saved {len(config.splitlines())} lines to {path}")
