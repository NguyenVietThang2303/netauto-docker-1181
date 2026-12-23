"""Sinh cấu hình OSPF từ inventory + template rồi đẩy xuống từng router.

--dry-run: chỉ in cấu hình, không kết nối.
Script không lưu cấu hình; việc lưu do verify.py --save làm khi kết quả PASS.
"""
import sys

from jinja2 import Environment, FileSystemLoader
from netmiko import ConnectHandler

from devices import connection, load_routers

dry_run = "--dry-run" in sys.argv
env = Environment(loader=FileSystemLoader("templates"), trim_blocks=True, lstrip_blocks=True)
template = env.get_template("frr.j2")

for name, info in load_routers().items():
    config = template.render(**info)
    print(f"========== {info['hostname']}: configuration ==========")
    print(config)
    if dry_run:
        continue
    with ConnectHandler(**connection(info)) as conn:
        output = conn.send_config_set(config.splitlines())
    print(f"---------- {info['hostname']}: router output ----------")
    print(output)

    # Router báo lỗi bằng dòng bắt đầu bằng %: dừng ngay, không làm router sau
    errors = [line for line in output.splitlines() if line.startswith("%")]
    if errors:
        for line in errors:
            print(f"[FAIL] {info['hostname']}: {line}")
        sys.exit(1)
