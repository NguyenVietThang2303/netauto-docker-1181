# Đồ án 3: Tự động hóa mạng trên nền container (`da3-1181`)

**CSC11004, Nhóm 1181** (`K = 1181`, `X = 11`, `Y = 81`)

Mô hình gồm 7 container (3 router FRRouting, h1, h2, web server srv3, máy điều khiển `netauto`) và 7 mạng Docker.
Router chạy OSPF area 0, `netauto` SSH vào router qua mạng `mgmt` để cấu hình, kiểm tra, sao lưu.

## Bảng địa chỉ

| Mạng Docker | Dải địa chỉ | Gateway Docker | Thiết bị |
|---|---|---|---|
| `mgmt` | `172.20.81.0/24` | `.254` | netauto `.10`, R1 `.11`, R2 `.12`, R3 `.13` |
| `l12` (R1–R2) | `10.11.81.0/29` | `.6` | R1 `.1`, R2 `.2` |
| `l13` (R1–R3) | `10.11.81.8/29` | `.14` | R1 `.9`, R3 `.10` |
| `l23` (R2–R3) | `10.11.81.16/29` | `.22` | R2 `.17`, R3 `.18` |
| `lan1` (R1) | `10.111.181.0/26` | `.62` | R1 `.1`, h1 `.10` |
| `lan2` (R2) | `10.111.181.64/26` | `.126` | R2 `.65`, h2 `.74` |
| `lan3` (R3) | `10.111.181.128/26` | `.190` | R3 `.129`, srv3 `.138` |

| Router | Hostname | Loopback (/32), cũng là OSPF router ID |
|---|---|---|
| r1 | `R1-1181` | `10.111.81.1` |
| r2 | `R2-1181` | `10.111.81.2` |
| r3 | `R3-1181` | `10.111.81.3` |

## Cấu trúc thư mục

| Đường dẫn | Vai trò |
|---|---|
| `compose.yaml` | Project `da3-1181`: 7 service, 7 mạng, địa chỉ cố định |
| `router/` | Image FRRouting 8.4.4 + SSH (dùng lại từ bộ `netauto-lab`) |
| `netauto/` | Image Python + Netmiko, Jinja2, PyYAML (dùng lại từ bộ `netauto-lab`) |
| `web/index.html` | Trang của srv3, có dòng `Nhóm 1181` |
| `scripts/inventory.yaml` | Toàn bộ dữ liệu riêng của từng router: mgmt, hostname, loopback, LAN, link |
| `scripts/templates/frr.j2` | Template Jinja2: interface `lo` và OSPF area 0 |
| `scripts/devices.py` | Đọc inventory, tạo thông số kết nối Netmiko (dùng lại từ bộ lab) |
| `scripts/backup.py` | Lưu `show running-config` vào `scripts/backups/<hostname>-<thời gian>.cfg` |
| `scripts/deploy.py` | Đẩy cấu hình xuống 3 router, không lưu; `--dry-run` chỉ in; gặp dòng `%` thì `[FAIL]`, mã thoát 1 |
| `scripts/verify.py` | Kiểm tra 18 mục (hostname, neighbor Full, route OSPF), thử lại 8 lần; `--save` chỉ lưu khi PASS |
| `evidence/` | Output gốc dùng trong báo cáo |

## Yêu cầu

- Docker Engine 28 trở lên, Docker Compose v2 (`docker version`, `docker compose version`).
- Chạy các lệnh dưới đây trong thư mục dự án, trên Linux, macOS hoặc Ubuntu (WSL).
- `echo $?` in mã thoát của lệnh vừa chạy: 0 là thành công, khác 0 là lỗi.

## Chạy từ đầu

### 1. Đặt mật khẩu router và dựng mô hình (Phần A)

Mật khẩu chỉ nằm trong biến môi trường `NET_PASS` của cửa sổ terminal, không ghi vào file nào.

```bash
read -rsp "NET_PASS: " NET_PASS && export NET_PASS && echo
docker compose up -d --build        # lần đầu build image mất vài phút
docker compose ps                   # 7 container đều Up
docker network ls --filter name=da3-1181
docker compose exec h1 ip route     # default via 10.111.181.1 (R1)
docker compose exec r1 ip route     # không có dòng default
```

### 2. Xem trước, sao lưu, đẩy cấu hình (Phần B)

```bash
docker compose exec netauto python deploy.py --dry-run   # chỉ in cấu hình, không kết nối router
docker compose exec netauto python backup.py             # luôn sao lưu trước khi thay đổi
docker compose exec netauto python deploy.py; echo $?    # 0, không có [FAIL]
docker compose exec netauto python deploy.py; echo $?    # chạy lần hai vẫn 0
for r in r1 r2 r3; do docker compose exec $r vtysh -c "show running-config"; done
```

`deploy.py` không lưu cấu hình. Cấu hình chỉ được lưu ở bước 3, khi kiểm tra đạt.

### 3. Kiểm tra, lưu và thử đầu-cuối (Phần C)

```bash
docker compose exec netauto python verify.py --save; echo $?   # RESULT: PASS, mã thoát 0
ls scripts/backups/

docker compose exec h1 ping -c 3 10.111.181.74                 # h1 -> h2
docker compose exec h1 wget -qO- http://10.111.181.138         # trang có "Nhóm 1181"
docker compose exec h1 traceroute -n 10.111.181.138            # R1 -> R3 (qua L13) -> srv3
```

OSPF cần khoảng 40 giây để hội tụ, nên vài lần thử đầu của `verify.py` có thể FAIL. Script thử tối đa 8 lần, mỗi lần cách nhau 10 giây.

### 4. Ca kiểm tra cố ý sai

1. Trong `scripts/inventory.yaml`, sửa `lan` của `r3` từ `10.111.181.128/26` thành `10.111.181.192/26`.
2. Chạy `docker compose exec netauto python verify.py; echo $?`. R1 và R2 báo `[FAIL]` ở mục LAN của R3-1181, kết quả `RESULT: FAIL`, mã thoát 1. Chạy hết 8 lần thử mất khoảng 2 phút.
3. Sửa lại `lan` của `r3` thành `10.111.181.128/26`, chạy lại `verify.py` đến khi có `RESULT: PASS`.

Không chạy `deploy.py` khi inventory đang sai.

### 5. Sự cố và khôi phục (Phần D)

Ghi mốc thời gian bằng `date +%T` ngay trước lệnh gây sự cố. Ping liên tục chạy ở một cửa sổ khác, dừng bằng Ctrl+C để xem thống kê.

**D1: đứt link L13**

```bash
docker compose exec h1 ping 10.111.181.138                      # cửa sổ 2
date +%T; docker network disconnect da3-1181_l13 da3-1181-r1-1
docker compose exec r1 vtysh -c "show ip ospf neighbor"         # chỉ còn R2 (10.111.81.2)
docker compose exec h1 traceroute -n 10.111.181.138             # đi vòng R1 -> R2 -> R3
docker compose exec netauto python verify.py                    # FAIL ở mục neighbor của R1 và R3
```

`docker network connect` không nối lại được L13, vì Docker báo trùng route `10.11.81.8/29` mà R1 đã học qua R2. Muốn khôi phục L13 thì tạo lại R1 như ở D2.

**D2: tái triển khai R1 từ inventory và template**

```bash
date +%T; docker compose up -d --force-recreate --no-deps r1
docker compose exec r1 vtysh -c "show running-config"           # không còn router ospf
date +%T
docker compose exec netauto python backup.py
docker compose exec netauto python deploy.py
docker compose exec netauto python verify.py --save; date +%T   # thời gian khôi phục: từ backup.py đến RESULT: PASS
```

**D3: control plane của R2 bị treo**

```bash
docker compose exec h1 ping 10.111.181.74                       # cửa sổ 2
date +%T; docker pause da3-1181-r2-1
docker compose exec r1 vtysh -c "show ip ospf neighbor"         # lặp lại đến khi R2 biến mất (khoảng 35 giây)
date +%T; docker unpause da3-1181-r2-1
docker compose exec netauto python verify.py                    # đến khi RESULT: PASS
```

### 6. Gỡ mô hình

```bash
docker compose down
```

## Lỗi thường gặp

| Hiện tượng | Nguyên nhân và cách xử lý |
|---|---|
| `NET_PASS is empty` hoặc router dừng ngay với `NET_PASS is not set` | Terminal hiện tại chưa có biến `NET_PASS`. Đặt lại như bước 1 rồi chạy `docker compose up -d`. Nhớ điều này khi tạo lại R1 ở D2 trong một cửa sổ mới. |
| `Pool overlaps with other one on this address space` khi `docker compose up` | Một mạng Docker khác đã dùng dải trùng, thường là `172.20.0.0/16` do Docker tự cấp cho project khác. Xem bằng `docker network inspect $(docker network ls -q) --format '{{.Name}} {{range .IPAM.Config}}{{.Subnet}}{{end}}'`, rồi dừng project đó. Không đổi địa chỉ của đồ án vì địa chỉ tính từ mã nhóm. |
| Gói tin không đi qua router tới mạng khác | Thiếu `com.docker.network.bridge.gateway_mode_ipv4: nat-unprotected` trên mạng link hoặc LAN (Docker 28 trở lên). |
