"""Kiểm tra mạng theo inventory: hostname, neighbor OSPF, route tới loopback và LAN.

OSPF cần khoảng 40 giây để hội tụ nên script thử lại nhiều lần.
Mã thoát: 0 khi RESULT: PASS, 1 khi RESULT: FAIL.
--save: lưu cấu hình trên các router, chỉ khi kết quả là PASS.
"""
import sys
import time

from netmiko import ConnectHandler
from netmiko.exceptions import (
    NetmikoAuthenticationException,
    NetmikoTimeoutException,
    ReadTimeout,
)

from devices import connection, load_routers

ATTEMPTS = 8      # 8 lần x 10 giây
WAIT = 10
SSH_ERRORS = (NetmikoTimeoutException, NetmikoAuthenticationException, ReadTimeout)
routers = load_routers()


def report(ok, text):
    print(f"[{'PASS' if ok else 'FAIL'}] {text}")
    return ok


def full_neighbors(output):
    """Router ID của các neighbor ở trạng thái Full."""
    rows = [line.split() for line in output.splitlines()]
    return {row[0] for row in rows if len(row) > 2 and row[2].startswith("Full")}


def ospf_routes(output):
    """Các dải mạng học qua OSPF và đang được dùng (dòng bắt đầu bằng O>)."""
    return {line.split()[1] for line in output.splitlines() if line.startswith("O>")}


def check_router(name, info):
    label = info["hostname"]
    print(f"========== {label} ==========")
    try:
        with ConnectHandler(**connection(info)) as conn:
            hostname = conn.find_prompt().rstrip("#>")
            neighbors = full_neighbors(conn.send_command("show ip ospf neighbor"))
            routes = ospf_routes(conn.send_command("show ip route ospf"))
    except SSH_ERRORS as error:
        return report(False, f"{label} SSH: {type(error).__name__}")

    results = [report(hostname == label, f"{label} hostname: {hostname}")]

    # So router ID chứ không chỉ đếm: đủ số lượng nhưng sai router vẫn là FAIL
    expected = {routers[link["neighbor"]]["loopback"] for link in info["links"]}
    results.append(report(
        neighbors == expected,
        f"{label} neighbor Full: {sorted(neighbors)}, cần {sorted(expected)}",
    ))

    for other, other_info in routers.items():
        if other == name:
            continue
        for kind, prefix in (("loopback", f"{other_info['loopback']}/32"),
                             ("LAN", other_info["lan"])):
            results.append(report(
                prefix in routes,
                f"{label} route OSPF tới {kind} của {other_info['hostname']}: {prefix}",
            ))
    return all(results)


def check_all():
    # Dùng danh sách để luôn kiểm tra đủ các router, kể cả khi router đầu đã FAIL
    return all([check_router(name, info) for name, info in routers.items()])


def save_all():
    results = []
    for info in routers.values():
        try:
            with ConnectHandler(**connection(info)) as conn:
                saved = "[OK]" in conn.save_config()
        except SSH_ERRORS:
            saved = False
        results.append(report(saved, f"{info['hostname']} lưu cấu hình"))
    return all(results)


passed = False
for attempt in range(1, ATTEMPTS + 1):
    print(f"\n##### Lần {attempt}/{ATTEMPTS}")
    passed = check_all()
    if passed:
        break
    if attempt < ATTEMPTS:
        print(f"Chưa đạt, đợi {WAIT} giây...")
        time.sleep(WAIT)

print(f"\nRESULT: {'PASS' if passed else 'FAIL'}")
if passed and "--save" in sys.argv:
    passed = save_all()
sys.exit(0 if passed else 1)
