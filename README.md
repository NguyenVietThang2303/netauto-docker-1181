# Đồ án 3 — Tự động hóa mạng trên nền container (`da3-1181`)

**CSC11004 — Nhóm 1181** (`K = 1181`, `X = 11`, `Y = 81`)

Gồm 7 container (3 router FRRouting, 3 máy trạm, 1 máy điều khiển `netauto`) và 7 mạng Docker.

## Bảng địa chỉ

| Mạng Docker | Dải địa chỉ | Gateway | Thiết bị |
|---|---|---|---|
| `mgmt` | `172.20.81.0/24` | `.254` | `netauto` `.10`, `r1` `.11`, `r2` `.12`, `r3` `.13` |
| `l12` (R1–R2) | `10.11.81.0/29` | `.6` | `r1` `.1`, `r2` `.2` |
| `l13` (R1–R3) | `10.11.81.8/29` | `.14` | `r1` `.9`, `r3` `.10` |
| `l23` (R2–R3) | `10.11.81.16/29` | `.22` | `r2` `.17`, `r3` `.18` |
| `lan1` | `10.111.181.0/26` | `.62` | `r1` `.1`, `h1` `.10` |
| `lan2` | `10.111.181.64/26` | `.126` | `r2` `.65`, `h2` `.74` |
| `lan3` | `10.111.181.128/26` | `.190` | `r3` `.129`, `srv3` `.138` |

Loopback (`/32`): `R1-1181` `10.111.81.1`, `R2-1181` `10.111.81.2`, `R3-1181` `10.111.81.3`.

## Cấu trúc thư mục

| Đường dẫn | Vai trò |
|---|---|
| `compose.yaml` | Topology `da3-1181`: 7 service và 7 mạng Docker |
| `router/` | Image FRRouting + SSH (dùng lại từ bộ `netauto-lab`) |
| `netauto/` | Image Python + Netmiko, Jinja2, PyYAML (dùng lại từ bộ `netauto-lab`) |
| `web/index.html` | Trang web của `srv3` có dòng `Nhóm 1181` |
| `scripts/inventory.yaml` | Toàn bộ dữ liệu địa chỉ, hostname, loopback, LAN và link của 3 router |
| `scripts/templates/frr.j2` | Template Jinja2 sinh cấu hình loopback và OSPF area 0 |
| `scripts/devices.py` | Helper đọc inventory và tạo kết nối Netmiko (dùng lại từ bộ lab) |
| `scripts/backup.py` | Sao lưu `show running-config` vào `scripts/backups/<hostname>-<timestamp>.cfg` |
| `scripts/deploy.py` | Đẩy cấu hình từ inventory + template (không lưu, hỗ trợ `--dry-run`, bắt lỗi `%`) |
| `scripts/verify.py` | Kiểm tra 18 mục (hostname, neighbor Full, route OSPF), hỗ trợ `--save` |

## Chạy từ đầu (WSL / Linux / macOS)

```bash
# 1. Đặt mật khẩu (không lưu trong file) và dựng mô hình
export NET_PASS='Lab@2026'          # PowerShell: $env:NET_PASS = 'Lab@2026'
docker compose up -d --build
docker compose ps
docker network ls

# 2. Kiểm tra route ban đầu
docker compose exec h1 ip route     # default via 10.111.181.1
docker compose exec r1 ip route     # không có default route

# 3. Xem trước cấu hình
docker compose exec netauto python deploy.py --dry-run

# 4. Sao lưu trước khi thay đổi
docker compose exec netauto python backup.py

# 5. Đẩy cấu hình (chạy 2 lần liền, đều trả mã thoát 0)
docker compose exec netauto python deploy.py
echo $?
docker compose exec netauto python deploy.py
echo $?

# 6. Kiểm tra và lưu khi PASS
docker compose exec netauto python verify.py --save
echo $?

# 7. Kiểm tra đầu-cuối từ h1
docker compose exec h1 ping -c 3 10.111.181.74
docker compose exec h1 wget -qO- http://10.111.181.138
docker compose exec h1 traceroute -n 10.111.181.138

# 8. Gỡ mô hình khi hoàn tất
docker compose down
```