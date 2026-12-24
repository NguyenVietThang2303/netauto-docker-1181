# Báo cáo Đồ án 3 - Nhóm 1181 (bản nháp)

K = 1181, X = 11, Y = 81

File này gồm hướng dẫn chạy từ đầu, rồi đến cách làm, output và số liệu của từng phần. Output gốc nằm trong thư mục `evidence/`. Những chỗ nhóm còn phải bổ sung được liệt kê ở cuối file.

## Bảng địa chỉ của nhóm

| Mạng | Dải địa chỉ | Địa chỉ trong mạng |
|---|---|---|
| mgmt | 172.20.81.0/24 | netauto .10, R1 .11, R2 .12, R3 .13, gateway .254 |
| l12 (R1–R2) | 10.11.81.0/29 | R1 .1, R2 .2, gateway .6 |
| l13 (R1–R3) | 10.11.81.8/29 | R1 .9, R3 .10, gateway .14 |
| l23 (R2–R3) | 10.11.81.16/29 | R2 .17, R3 .18, gateway .22 |
| lan1 | 10.111.181.0/26 | R1 .1, h1 .10, gateway .62 |
| lan2 | 10.111.181.64/26 | R2 .65, h2 .74, gateway .126 |
| lan3 | 10.111.181.128/26 | R3 .129, srv3 .138, gateway .190 |

Loopback: R1 10.111.81.1/32, R2 10.111.81.2/32, R3 10.111.81.3/32.

## Hướng dẫn chạy

Các lệnh chạy trong Ubuntu (WSL) trên Windows. `echo $?` in mã thoát của lệnh vừa chạy: 0 là thành công, khác 0 là lỗi.

### Bước 1. Đặt mật khẩu và dựng mô hình

```bash
cd /mnt/c/Users/USER/netauto-docker-1181
export NET_PASS='<mật khẩu nhóm tự chọn>'
docker compose up -d --build
docker compose ps
```

- **Ra kết quả gì:** 7 container đều `Up`: r1, r2, r3, h1, h2, srv3, netauto.
- **Tại sao:** Mật khẩu router truyền qua biến môi trường, không ghi trong file nào. Thiếu biến này thì router không khởi động.

### Bước 2. Kiểm tra route ban đầu

```bash
docker compose exec h1 ip route
docker compose exec r1 ip route
```

- **Ra kết quả gì:** h1 có `default via 10.111.181.1`. R1 không có dòng `default` và chưa có đường tới LAN của R2, R3.
- **Tại sao:** h1 phải gửi gói tin qua R1. R1 không được có default route, nếu không gói tin sẽ đi tắt qua Docker khi OSPF hỏng. Đường tới LAN khác chưa có vì chưa cấu hình OSPF.

### Bước 3. Xem trước cấu hình

```bash
docker compose exec netauto python deploy.py --dry-run
```

- **Ra kết quả gì:** In cấu hình của R1, R2, R3, mỗi router 4 dòng `network`.
- **Tại sao:** Xem cấu hình sinh ra từ inventory và template có đúng không trước khi đẩy thật. Lệnh này không kết nối router.

### Bước 4. Sao lưu

```bash
docker compose exec netauto python backup.py
```

- **Ra kết quả gì:** 3 dòng `saved ... lines`, 3 file mới trong `scripts/backups/`.
- **Tại sao:** Sao lưu trước mỗi lần thay đổi để còn bản cũ đối chiếu khi sửa hỏng.

### Bước 5. Đẩy cấu hình, chạy hai lần

```bash
docker compose exec netauto python deploy.py
echo $?
docker compose exec netauto python deploy.py
echo $?
```

- **Ra kết quả gì:** Không có dòng `[FAIL]`, mã thoát 0 cả hai lần.
- **Tại sao:** Chạy lại lần hai để chứng minh gửi lại cấu hình đã có không gây lỗi. Script chưa lưu cấu hình, chỉ lưu sau khi kiểm tra đạt.

### Bước 6. Kiểm tra và lưu

```bash
docker compose exec netauto python verify.py --save
echo $?
```

- **Ra kết quả gì:** 18 mục `[PASS]`, `RESULT: PASS`, 3 dòng lưu cấu hình, mã thoát 0. Vài lần thử đầu có thể FAIL.
- **Tại sao:** OSPF cần khoảng 40 giây để hội tụ nên script thử tối đa 8 lần. Chỉ lưu khi PASS để không lưu nhầm cấu hình hỏng.

### Bước 7. Thử từ máy trạm h1

```bash
docker compose exec h1 ping -c 3 10.111.181.74
docker compose exec h1 wget -qO- http://10.111.181.138
docker compose exec h1 traceroute -n 10.111.181.138
```

- **Ra kết quả gì:** Ping 0% mất gói, trang web có "Nhóm 1181", traceroute đi R1 → R3 → srv3.
- **Tại sao:** Chứng minh người dùng thật ở các LAN khác nhau liên lạc được, không chỉ router thấy nhau.

### Bước 8. Ca cố ý sai

```bash
# Sửa lan của r3 trong scripts/inventory.yaml thành 10.111.181.192/26, lưu file
docker compose exec netauto python verify.py
echo $?
# Sửa lại thành 10.111.181.128/26, lưu file, chạy lại verify.py
```

- **Ra kết quả gì:** Khi sai: R1 và R2 `[FAIL]` ở mục LAN của R3, `RESULT: FAIL`, mã thoát 1, mất khoảng 2–3 phút. Sau khi sửa lại: `RESULT: PASS`.
- **Tại sao:** Chứng minh script phát hiện được sai lệch giữa inventory và mạng thật. Không chạy `deploy.py` khi inventory đang sai.

### Bước 9. D1: đứt link L13

```bash
docker compose exec h1 ping 10.111.181.138      # để chạy ở cửa sổ khác
docker network disconnect da3-1181_l13 da3-1181-r1-1
docker compose exec r1 vtysh -c "show ip ospf neighbor"
docker compose exec h1 traceroute -n 10.111.181.138
```

- **Ra kết quả gì:** R1 mất neighbor R3 sau khoảng 1,7 giây, ping không mất gói, traceroute đi vòng R1 → R2 → R3.
- **Tại sao:** Ba router nối thành tam giác nên OSPF có đường dự phòng. Không nối lại L13 được bằng `docker network connect` (Docker báo trùng route), link được khôi phục ở bước 10.

### Bước 10. D2: tạo lại R1

```bash
docker compose up -d --force-recreate --no-deps r1
docker compose exec r1 vtysh -c "show running-config"
docker compose exec netauto python backup.py
docker compose exec netauto python deploy.py
docker compose exec netauto python verify.py --save
```

- **Ra kết quả gì:** R1 mất `router ospf`, sau đó `RESULT: PASS` trong khoảng 27 giây kể từ lệnh `backup.py`.
- **Tại sao:** Cấu hình nằm trong container nên tạo lại là mất. Inventory và template giúp dựng lại tự động. Cửa sổ Ubuntu phải còn biến `NET_PASS`.

### Bước 11. D3: treo R2

```bash
docker compose exec h1 ping 10.111.181.74       # để chạy ở cửa sổ khác
docker pause da3-1181-r2-1
docker compose exec r1 vtysh -c "show ip ospf neighbor"   # lặp lại tới khi mất R2
docker unpause da3-1181-r2-1
```

- **Ra kết quả gì:** Ping còn thông khoảng 34 giây, sau đó mất, và thông lại khoảng 21–23 giây sau khi unpause.
- **Tại sao:** Pause chỉ dừng FRR, kernel của R2 vẫn chuyển gói. Hết dead timer thì R1 mới xóa route tới LAN của R2.

## Phần A - Dựng mô hình bằng container

### Cách làm

`compose.yaml` có tên project `da3-1181`, gồm 7 container và 7 mạng Docker, mỗi container có địa chỉ cố định.

| Thiết lập | Lý do |
|---|---|
| `hostname: R1-1181` (tương tự R2, R3) | FRR lấy tên này làm tên router |
| `ip route del default` trên router | Để gói tin không đi tắt qua Docker host khi thiếu route OSPF |
| `ip route replace default via ...` trên h1, h2, srv3 | Máy trạm phải đi qua router, không đi qua gateway của Docker |
| `nat-unprotected` trên 3 link và 3 LAN | Docker 28 trở lên chặn gói tin đi qua router tới container ở mạng khác |
| `NET_PASS: ${NET_PASS:-}` | Mật khẩu lấy từ biến môi trường, không ghi trong file |
| Gắn `./web` vào srv3 | Trang web có dòng "Nhóm 1181" |

### Bằng chứng

**1. Bảy container đang chạy**

Lệnh: `docker compose ps`

```text
NAME                 IMAGE                  COMMAND                  SERVICE   CREATED          STATUS          PORTS
da3-1181-h1-1        alpine:3.20            "sh -c 'ip route rep…"   h1        53 minutes ago   Up 53 minutes   
da3-1181-h2-1        alpine:3.20            "sh -c 'ip route rep…"   h2        53 minutes ago   Up 53 minutes   
da3-1181-netauto-1   da3-1181-netauto:1.0   "sleep infinity"         netauto   53 minutes ago   Up 53 minutes   
da3-1181-r1-1        da3-1181-router:1.0    "sh -c 'ip route del…"   r1        53 minutes ago   Up 53 minutes   22/tcp
da3-1181-r2-1        da3-1181-router:1.0    "sh -c 'ip route del…"   r2        53 minutes ago   Up 53 minutes   22/tcp
da3-1181-r3-1        da3-1181-router:1.0    "sh -c 'ip route del…"   r3        53 minutes ago   Up 53 minutes   22/tcp
da3-1181-srv3-1      nginx:1.27-alpine      "/docker-entrypoint.…"   srv3      53 minutes ago   Up 53 minutes   80/tcp
```

**2. Bảy mạng của nhóm**

Lệnh: `docker network ls`. Mạng của nhóm bắt đầu bằng `da3-1181_`; các mạng khác thuộc dự án khác trên cùng máy hoặc là mạng mặc định của Docker.

```text
NETWORK ID     NAME                                       DRIVER    SCOPE
7c50f16b2333   53xmeo1ssmakflr9x0qg_file_upload_default   bridge    local
00fc586c6f30   bridge                                     bridge    local
3eed48288b84   da3-1181_l12                               bridge    local
b853903d28a8   da3-1181_l13                               bridge    local
f46d1545562b   da3-1181_l23                               bridge    local
e0191f2ec1af   da3-1181_lan1                              bridge    local
44b9c56aa710   da3-1181_lan2                              bridge    local
95170078a466   da3-1181_lan3                              bridge    local
894fda8b6c59   da3-1181_mgmt                              bridge    local
0f7c4d72388c   host                                       host      local
120713587d62   none                                       null      local
28e674044885   wikistock_app_network                      bridge    local
```

**3. h1 có default route qua R1**

Lệnh: `docker compose exec h1 ip route`

```text
default via 10.111.181.1 dev eth0 
10.111.181.0/26 dev eth0 scope link  src 10.111.181.10
```

**4. R1 không có default route**

Lệnh: `docker compose exec r1 ip route`

```text
10.11.81.0/29 dev eth3 proto kernel scope link src 10.11.81.1 
10.11.81.8/29 dev eth0 proto kernel scope link src 10.11.81.9 
10.111.181.0/26 dev eth1 proto kernel scope link src 10.111.181.1 
172.20.81.0/24 dev eth2 proto kernel scope link src 172.20.81.11
```

Output này lấy trước khi cấu hình OSPF nên R1 mới có 4 mạng nối trực tiếp.

## Phần B - Cấu hình tự động

### Cách làm

Cấu hình được tách thành ba phần:

| File | Vai trò |
|---|---|
| `scripts/inventory.yaml` | Dữ liệu riêng của từng router: địa chỉ mgmt, hostname, loopback, LAN, các link |
| `scripts/templates/frr.j2` | Khuôn cấu hình dùng chung cho cả ba router |
| `scripts/deploy.py` | Ghép inventory với template, đẩy xuống router qua SSH; không ghi cứng địa chỉ nào |

Dữ liệu chính trong inventory:

| Router | mgmt | Loopback / router ID | LAN | Link |
|---|---|---|---|---|
| R1-1181 | 172.20.81.11 | 10.111.81.1 | 10.111.181.0/26 | 10.11.81.0/29 (R2), 10.11.81.8/29 (R3) |
| R2-1181 | 172.20.81.12 | 10.111.81.2 | 10.111.181.64/26 | 10.11.81.0/29 (R1), 10.11.81.16/29 (R3) |
| R3-1181 | 172.20.81.13 | 10.111.81.3 | 10.111.181.128/26 | 10.11.81.8/29 (R1), 10.11.81.16/29 (R2) |

- OSPF area 0 chạy trên loopback, LAN và hai link của mỗi router. Template không có dải mgmt nên OSPF không chạy trên mạng quản trị.
- OSPF được bật theo dải địa chỉ (`network ... area 0`), không theo tên interface, vì Docker đặt tên `eth` khác nhau trên mỗi router.
- `deploy.py` chỉ sửa running-config, không lưu. Việc lưu do `verify.py --save` thực hiện khi kết quả PASS.
- Khi router trả về dòng bắt đầu bằng `%`, script in `[FAIL]` kèm dòng lỗi, thoát với mã 1 và không làm các router còn lại. Các dòng đúng đã gửi trước đó không được hoàn tác.

Phần dùng lại từ bộ netauto-lab: `router/`, `netauto/`, `devices.py` giữ nguyên; `inventory.yaml`, `frr.j2` và `deploy.py` sửa từ `inventory.yaml`, `ospf.j2` và `b1_config.py`.

### Bằng chứng

**1. Chạy thử, không kết nối router**

Lệnh: `docker compose exec netauto python deploy.py --dry-run`

```text
========== R1-1181: configuration ==========
interface lo
 ip address 10.111.81.1/32
exit
router ospf
 ospf router-id 10.111.81.1
 network 10.111.81.1/32 area 0
 network 10.111.181.0/26 area 0
 network 10.11.81.0/29 area 0
 network 10.11.81.8/29 area 0
exit
========== R2-1181: configuration ==========
interface lo
 ip address 10.111.81.2/32
exit
router ospf
 ospf router-id 10.111.81.2
 network 10.111.81.2/32 area 0
 network 10.111.181.64/26 area 0
 network 10.11.81.0/29 area 0
 network 10.11.81.16/29 area 0
exit
========== R3-1181: configuration ==========
interface lo
 ip address 10.111.81.3/32
exit
router ospf
 ospf router-id 10.111.81.3
 network 10.111.81.3/32 area 0
 network 10.111.181.128/26 area 0
 network 10.11.81.8/29 area 0
 network 10.11.81.16/29 area 0
exit
```

Mỗi router có bốn dòng `network`: loopback, LAN và hai link.

**2. Chạy thật hai lần liền**

Lệnh: `docker compose exec netauto python deploy.py`

```text
##### deploy.py - lan 1
========== R1-1181: configuration ==========
interface lo
 ip address 10.111.81.1/32
exit
router ospf
 ospf router-id 10.111.81.1
 network 10.111.81.1/32 area 0
 network 10.111.181.0/26 area 0
 network 10.11.81.0/29 area 0
 network 10.11.81.8/29 area 0
exit
---------- R1-1181: router output ----------
 configure terminal
R1-1181(config)#  interface lo
R1-1181(config-if)#  ip address 10.111.81.1/32
R1-1181(config-if)# exit
R1-1181(config)# router ospf
R1-1181(config-router)#  ospf router-id 10.111.81.1
R1-1181(config-router)#  network 10.111.81.1/32 area 0
R1-1181(config-router)#  network 10.111.181.0/26 area 0
R1-1181(config-router)#  network 10.11.81.0/29 area 0
R1-1181(config-router)#  network 10.11.81.8/29 area 0
R1-1181(config-router)# exit
R1-1181(config)#  end
R1-1181# 
========== R2-1181: configuration ==========
interface lo
 ip address 10.111.81.2/32
exit
router ospf
 ospf router-id 10.111.81.2
 network 10.111.81.2/32 area 0
 network 10.111.181.64/26 area 0
 network 10.11.81.0/29 area 0
 network 10.11.81.16/29 area 0
exit
---------- R2-1181: router output ----------
 configure terminal
R2-1181(config)#  interface lo
R2-1181(config-if)#  ip address 10.111.81.2/32
R2-1181(config-if)# exit
R2-1181(config)# router ospf
R2-1181(config-router)#  ospf router-id 10.111.81.2
R2-1181(config-router)#  network 10.111.81.2/32 area 0
R2-1181(config-router)#  network 10.111.181.64/26 area 0
R2-1181(config-router)#  network 10.11.81.0/29 area 0
R2-1181(config-router)#  network 10.11.81.16/29 area 0
R2-1181(config-router)# exit
R2-1181(config)#  end
R2-1181# 
========== R3-1181: configuration ==========
interface lo
 ip address 10.111.81.3/32
exit
router ospf
 ospf router-id 10.111.81.3
 network 10.111.81.3/32 area 0
 network 10.111.181.128/26 area 0
 network 10.11.81.8/29 area 0
 network 10.11.81.16/29 area 0
exit
---------- R3-1181: router output ----------
 configure terminal
R3-1181(config)#  interface lo
R3-1181(config-if)#  ip address 10.111.81.3/32
R3-1181(config-if)# exit
R3-1181(config)# router ospf
R3-1181(config-router)#  ospf router-id 10.111.81.3
R3-1181(config-router)#  network 10.111.81.3/32 area 0
R3-1181(config-router)#  network 10.111.181.128/26 area 0
R3-1181(config-router)#  network 10.11.81.8/29 area 0
R3-1181(config-router)#  network 10.11.81.16/29 area 0
R3-1181(config-router)# exit
R3-1181(config)#  end
R3-1181# 
exit code: 0

##### deploy.py - lan 2
========== R1-1181: configuration ==========
interface lo
 ip address 10.111.81.1/32
exit
router ospf
 ospf router-id 10.111.81.1
 network 10.111.81.1/32 area 0
 network 10.111.181.0/26 area 0
 network 10.11.81.0/29 area 0
 network 10.11.81.8/29 area 0
exit
---------- R1-1181: router output ----------
 configure terminal
R1-1181(config)#  interface lo
R1-1181(config-if)#  ip address 10.111.81.1/32
R1-1181(config-if)# exit
R1-1181(config)# router ospf
R1-1181(config-router)#  ospf router-id 10.111.81.1
R1-1181(config-router)#  network 10.111.81.1/32 area 0
R1-1181(config-router)#  network 10.111.181.0/26 area 0
R1-1181(config-router)#  network 10.11.81.0/29 area 0
R1-1181(config-router)#  network 10.11.81.8/29 area 0
R1-1181(config-router)# exit
R1-1181(config)#  end
R1-1181# 
========== R2-1181: configuration ==========
interface lo
 ip address 10.111.81.2/32
exit
router ospf
 ospf router-id 10.111.81.2
 network 10.111.81.2/32 area 0
 network 10.111.181.64/26 area 0
 network 10.11.81.0/29 area 0
 network 10.11.81.16/29 area 0
exit
---------- R2-1181: router output ----------
 configure terminal
R2-1181(config)#  interface lo
R2-1181(config-if)#  ip address 10.111.81.2/32
R2-1181(config-if)# exit
R2-1181(config)# router ospf
R2-1181(config-router)#  ospf router-id 10.111.81.2
R2-1181(config-router)#  network 10.111.81.2/32 area 0
R2-1181(config-router)#  network 10.111.181.64/26 area 0
R2-1181(config-router)#  network 10.11.81.0/29 area 0
R2-1181(config-router)#  network 10.11.81.16/29 area 0
R2-1181(config-router)# exit
R2-1181(config)#  end
R2-1181# 
========== R3-1181: configuration ==========
interface lo
 ip address 10.111.81.3/32
exit
router ospf
 ospf router-id 10.111.81.3
 network 10.111.81.3/32 area 0
 network 10.111.181.128/26 area 0
 network 10.11.81.8/29 area 0
 network 10.11.81.16/29 area 0
exit
---------- R3-1181: router output ----------
 configure terminal
R3-1181(config)#  interface lo
R3-1181(config-if)#  ip address 10.111.81.3/32
R3-1181(config-if)# exit
R3-1181(config)# router ospf
R3-1181(config-router)#  ospf router-id 10.111.81.3
R3-1181(config-router)#  network 10.111.81.3/32 area 0
R3-1181(config-router)#  network 10.111.181.128/26 area 0
R3-1181(config-router)#  network 10.11.81.8/29 area 0
R3-1181(config-router)#  network 10.11.81.16/29 area 0
R3-1181(config-router)# exit
R3-1181(config)#  end
R3-1181# 
exit code: 0
```

Cả hai lần có mã thoát 0 và không có dòng `%`. Gửi lại cấu hình đã có không gây lỗi.

**3. Cấu hình trên ba router sau khi deploy**

Lệnh: `docker compose exec r1 vtysh -c "show running-config"` (tương tự với r2, r3)

```text
Building configuration...

Current configuration:
!
frr version 8.4.4
frr defaults traditional
hostname R1-1181
domainname localdomain
no ipv6 forwarding
service integrated-vtysh-config
!
interface lo
 ip address 10.111.81.1/32
exit
!
router ospf
 ospf router-id 10.111.81.1
 network 10.11.81.0/29 area 0
 network 10.11.81.8/29 area 0
 network 10.111.81.1/32 area 0
 network 10.111.181.0/26 area 0
exit
!
end
```

```text
Building configuration...

Current configuration:
!
frr version 8.4.4
frr defaults traditional
hostname R2-1181
domainname localdomain
no ipv6 forwarding
service integrated-vtysh-config
!
interface lo
 ip address 10.111.81.2/32
exit
!
router ospf
 ospf router-id 10.111.81.2
 network 10.11.81.0/29 area 0
 network 10.11.81.16/29 area 0
 network 10.111.81.2/32 area 0
 network 10.111.181.64/26 area 0
exit
!
end
```

```text
Building configuration...

Current configuration:
!
frr version 8.4.4
frr defaults traditional
hostname R3-1181
domainname localdomain
no ipv6 forwarding
service integrated-vtysh-config
!
interface lo
 ip address 10.111.81.3/32
exit
!
router ospf
 ospf router-id 10.111.81.3
 network 10.11.81.8/29 area 0
 network 10.11.81.16/29 area 0
 network 10.111.81.3/32 area 0
 network 10.111.181.128/26 area 0
exit
!
end
```

**4. Ca lỗi có chủ đích**

Trên một bản sao tạm của template, `network` ở dòng LAN được sửa thành `netwrk`.

```text
##### Ca loi co chu dich: sua 'network' cua LAN thanh 'netwrk' trong ban sao template
========== R1-1181: configuration ==========
interface lo
 ip address 10.111.81.1/32
exit
router ospf
 ospf router-id 10.111.81.1
 network 10.111.81.1/32 area 0
 netwrk 10.111.181.0/26 area 0
 network 10.11.81.0/29 area 0
 network 10.11.81.8/29 area 0
exit
---------- R1-1181: router output ----------
 configure terminal
R1-1181(config)#  interface lo
R1-1181(config-if)#  ip address 10.111.81.1/32
R1-1181(config-if)# exit
R1-1181(config)# router ospf
R1-1181(config-router)#  ospf router-id 10.111.81.1
For this router-id change to take effect, use "clear ip ospf process" command
R1-1181(config-router)#  network 10.111.81.1/32 area 0
R1-1181(config-router)#  netwrk 10.111.181.0/26 area 0
% Unknown command:  netwrk 10.111.181.0/26 area 0
R1-1181(config-router)#  network 10.11.81.0/29 area 0
R1-1181(config-router)#  network 10.11.81.8/29 area 0
R1-1181(config-router)# exit
R1-1181(config)#  end
R1-1181# 
[FAIL] R1-1181: % Unknown command:  netwrk 10.111.181.0/26 area 0
exit code: 1
```

Script báo đúng dòng sai, dừng ở R1 và trả mã thoát 1.

## Phần C - Kiểm tra và sao lưu

### Cách làm

`scripts/verify.py` đọc inventory rồi kiểm tra 6 mục trên mỗi router, tổng cộng 18 mục:

| Mục | Cách kiểm tra |
|---|---|
| Hostname (1 mục) | So dấu nhắc của router với `hostname` trong inventory |
| Neighbor OSPF (1 mục) | So router ID ở trạng thái Full với loopback của các router có chung link; thiếu, thừa hoặc sai router đều là FAIL |
| Route (4 mục) | Phải có route OSPF đang dùng (dòng `O>`) tới loopback và LAN của hai router còn lại |

- Script thử tối đa 8 lần, cách nhau 10 giây, vì OSPF cần khoảng 40 giây để hội tụ.
- Mã thoát là 0 khi `RESULT: PASS`, 1 khi `RESULT: FAIL`. Không SSH được vào router cũng là FAIL.
- `--save` chỉ lưu cấu hình khi kết quả là PASS.

`scripts/backup.py` lưu `show running-config` vào `scripts/backups/<hostname>-<thời gian>.cfg`. Thời gian trong tên file là giờ Việt Nam.

`verify.py` sửa từ `b2_verify.py`, `backup.py` sửa từ `a2_backup.py` của bộ netauto-lab.

### Bằng chứng

**1. Sao lưu**

Lệnh: `docker compose exec netauto python backup.py`

```text
R1-1181: saved 24 lines to backups/R1-1181-20261219-193426.cfg
R2-1181: saved 24 lines to backups/R2-1181-20261219-193426.cfg
R3-1181: saved 24 lines to backups/R3-1181-20261219-193426.cfg
exit code: 0

scripts/backups/R1-1181-20261219-193426.cfg
scripts/backups/R2-1181-20261219-193426.cfg
scripts/backups/R3-1181-20261219-193426.cfg
```

**2. Kiểm tra và lưu khi PASS**

Lệnh: `docker compose exec netauto python verify.py --save`

```text
##### Lần 1/8
========== R1-1181 ==========
[PASS] R1-1181 hostname: R1-1181
[PASS] R1-1181 neighbor Full: ['10.111.81.2', '10.111.81.3'], cần ['10.111.81.2', '10.111.81.3']
[PASS] R1-1181 route OSPF tới loopback của R2-1181: 10.111.81.2/32
[PASS] R1-1181 route OSPF tới LAN của R2-1181: 10.111.181.64/26
[PASS] R1-1181 route OSPF tới loopback của R3-1181: 10.111.81.3/32
[PASS] R1-1181 route OSPF tới LAN của R3-1181: 10.111.181.128/26
========== R2-1181 ==========
[PASS] R2-1181 hostname: R2-1181
[PASS] R2-1181 neighbor Full: ['10.111.81.1', '10.111.81.3'], cần ['10.111.81.1', '10.111.81.3']
[PASS] R2-1181 route OSPF tới loopback của R1-1181: 10.111.81.1/32
[PASS] R2-1181 route OSPF tới LAN của R1-1181: 10.111.181.0/26
[PASS] R2-1181 route OSPF tới loopback của R3-1181: 10.111.81.3/32
[PASS] R2-1181 route OSPF tới LAN của R3-1181: 10.111.181.128/26
========== R3-1181 ==========
[PASS] R3-1181 hostname: R3-1181
[PASS] R3-1181 neighbor Full: ['10.111.81.1', '10.111.81.2'], cần ['10.111.81.1', '10.111.81.2']
[PASS] R3-1181 route OSPF tới loopback của R1-1181: 10.111.81.1/32
[PASS] R3-1181 route OSPF tới LAN của R1-1181: 10.111.181.0/26
[PASS] R3-1181 route OSPF tới loopback của R2-1181: 10.111.81.2/32
[PASS] R3-1181 route OSPF tới LAN của R2-1181: 10.111.181.64/26

RESULT: PASS
[PASS] R1-1181 lưu cấu hình
[PASS] R2-1181 lưu cấu hình
[PASS] R3-1181 lưu cấu hình
exit code: 0
```

**3. Ca cố ý sai**

LAN của r3 trong inventory được đổi từ `10.111.181.128/26` thành `10.111.181.192/26`. Cấu hình trên router không thay đổi. Cả 8 lần thử cho kết quả giống nhau, dưới đây là lần cuối:

```text
##### Lần 8/8
========== R1-1181 ==========
[PASS] R1-1181 hostname: R1-1181
[PASS] R1-1181 neighbor Full: ['10.111.81.2', '10.111.81.3'], cần ['10.111.81.2', '10.111.81.3']
[PASS] R1-1181 route OSPF tới loopback của R2-1181: 10.111.81.2/32
[PASS] R1-1181 route OSPF tới LAN của R2-1181: 10.111.181.64/26
[PASS] R1-1181 route OSPF tới loopback của R3-1181: 10.111.81.3/32
[FAIL] R1-1181 route OSPF tới LAN của R3-1181: 10.111.181.192/26
========== R2-1181 ==========
[PASS] R2-1181 hostname: R2-1181
[PASS] R2-1181 neighbor Full: ['10.111.81.1', '10.111.81.3'], cần ['10.111.81.1', '10.111.81.3']
[PASS] R2-1181 route OSPF tới loopback của R1-1181: 10.111.81.1/32
[PASS] R2-1181 route OSPF tới LAN của R1-1181: 10.111.181.0/26
[PASS] R2-1181 route OSPF tới loopback của R3-1181: 10.111.81.3/32
[FAIL] R2-1181 route OSPF tới LAN của R3-1181: 10.111.181.192/26
========== R3-1181 ==========
[PASS] R3-1181 hostname: R3-1181
[PASS] R3-1181 neighbor Full: ['10.111.81.1', '10.111.81.2'], cần ['10.111.81.1', '10.111.81.2']
[PASS] R3-1181 route OSPF tới loopback của R1-1181: 10.111.81.1/32
[PASS] R3-1181 route OSPF tới LAN của R1-1181: 10.111.181.0/26
[PASS] R3-1181 route OSPF tới loopback của R2-1181: 10.111.81.2/32
[PASS] R3-1181 route OSPF tới LAN của R2-1181: 10.111.181.64/26

RESULT: FAIL
exit code: 1
```

R1 và R2 báo FAIL vì chỉ có route tới LAN thật là `.128/26`. R3 không báo lỗi vì mỗi router chỉ kiểm tra LAN của router khác.

Sau khi sửa lại thành `.128/26`:

```text
##### Lần 1/8
========== R1-1181 ==========
[PASS] R1-1181 hostname: R1-1181
[PASS] R1-1181 neighbor Full: ['10.111.81.2', '10.111.81.3'], cần ['10.111.81.2', '10.111.81.3']
[PASS] R1-1181 route OSPF tới loopback của R2-1181: 10.111.81.2/32
[PASS] R1-1181 route OSPF tới LAN của R2-1181: 10.111.181.64/26
[PASS] R1-1181 route OSPF tới loopback của R3-1181: 10.111.81.3/32
[PASS] R1-1181 route OSPF tới LAN của R3-1181: 10.111.181.128/26
========== R2-1181 ==========
[PASS] R2-1181 hostname: R2-1181
[PASS] R2-1181 neighbor Full: ['10.111.81.1', '10.111.81.3'], cần ['10.111.81.1', '10.111.81.3']
[PASS] R2-1181 route OSPF tới loopback của R1-1181: 10.111.81.1/32
[PASS] R2-1181 route OSPF tới LAN của R1-1181: 10.111.181.0/26
[PASS] R2-1181 route OSPF tới loopback của R3-1181: 10.111.81.3/32
[PASS] R2-1181 route OSPF tới LAN của R3-1181: 10.111.181.128/26
========== R3-1181 ==========
[PASS] R3-1181 hostname: R3-1181
[PASS] R3-1181 neighbor Full: ['10.111.81.1', '10.111.81.2'], cần ['10.111.81.1', '10.111.81.2']
[PASS] R3-1181 route OSPF tới loopback của R1-1181: 10.111.81.1/32
[PASS] R3-1181 route OSPF tới LAN của R1-1181: 10.111.181.0/26
[PASS] R3-1181 route OSPF tới loopback của R2-1181: 10.111.81.2/32
[PASS] R3-1181 route OSPF tới LAN của R2-1181: 10.111.181.64/26

RESULT: PASS
exit code: 0
```

**4. Kiểm tra từ máy trạm h1**

Lệnh: `docker compose exec h1 ping -c 3 10.111.181.74`

```text
PING 10.111.181.74 (10.111.181.74): 56 data bytes
64 bytes from 10.111.181.74: seq=0 ttl=62 time=0.480 ms
64 bytes from 10.111.181.74: seq=1 ttl=62 time=0.188 ms
64 bytes from 10.111.181.74: seq=2 ttl=62 time=0.206 ms

--- 10.111.181.74 ping statistics ---
3 packets transmitted, 3 packets received, 0% packet loss
round-trip min/avg/max = 0.188/0.291/0.480 ms
exit code: 0
```

Lệnh: `docker compose exec h1 wget -qO- http://10.111.181.138`

```text
<!DOCTYPE html>
<html lang="vi">

<head>
    <meta charset="utf-8">
    <title>Nhóm 1181 - srv3</title>
</head>
<body>
    <h1> Nhóm 1181</h1>
</body>
</html>
exit code: 0
```

Lệnh: `docker compose exec h1 traceroute -n 10.111.181.138`

```text
traceroute to 10.111.181.138 (10.111.181.138), 30 hops max, 46 byte packets
 1  10.111.181.1  0.010 ms  0.004 ms  0.005 ms
 2  10.11.81.10  0.007 ms  0.006 ms  0.007 ms
 3  10.111.181.138  0.007 ms  0.005 ms  0.006 ms
exit code: 0
```

Đường đi: `10.111.181.1` là R1, `10.11.81.10` là R3 trên link L13, `10.111.181.138` là srv3. R1 đi thẳng qua L13 vì đường này có cost thấp hơn đường vòng qua R2.

## Phần D - Sự cố và khôi phục

Thời gian phát hiện được đo bằng cách hỏi `show ip ospf neighbor` liên tục, tính từ ngay trước lệnh gây sự cố, nên số liệu bao gồm cả thời gian chạy lệnh và có sai số khoảng 1 giây.

### Kết quả

| Đại lượng | D1: đứt link L13 | D2: tái triển khai R1 | D3: treo control plane R2 |
|---|---|---|---|
| Thời gian phát hiện trên R1 | khoảng 1,7 giây | không áp dụng (R1 bị tạo lại) | khoảng 35,2 giây |
| Số gói ping mất | 0 trên 104 (h1 → srv3) | không đo | 29 trên 75 (h1 → h2) |
| Thời gian khôi phục bằng tự động hóa | không áp dụng | khoảng 26,7 giây | không áp dụng (OSPF tự khôi phục) |

Bảng trên và các output bên dưới là của lần chạy lúc 17:06 đến 17:14. Nhóm đã chạy lại và chụp ảnh lúc 20:13 đến 20:23, kết quả như sau:

| Đại lượng | Lần 17:06 | Lần chạy lại có ảnh |
|---|---|---|
| D1: gói ping mất | 0 trên 104 | 0 trên 79 |
| D1: R1 phát hiện | khoảng 1,7 giây | không ghi giờ |
| D2: khôi phục, tính từ `backup.py` | khoảng 26,7 giây | khoảng 32 giây, PASS ở lần thử thứ 3 |
| D3: R1 phát hiện | khoảng 35,2 giây | 34 giây |
| D3: gói ping mất | 29 trên 75 | 146 trên 226 |
| D3: `verify.py` PASS sau khi unpause | khoảng 32 giây | 27 giây |

Lần chạy lại mất nhiều gói hơn ở D3 vì R2 bị treo 160 giây, còn lần 17:06 chỉ khoảng 43 giây.

### D1 - Đứt link L13

Lệnh gây sự cố: `docker network disconnect da3-1181_l13 da3-1181-r1-1`

```text
##### D1 - dut link L13 (gio laptop)
17:06:19.679 R1 neighbor Full truoc su co: 10.111.81.2 10.111.81.3 
17:06:19.923 bat dau ping h1 -> srv3
== su co: date +%T = 17:06:26
17:06:26.187 chay: docker network disconnect da3-1181_l13 da3-1181-r1-1
17:06:26.931 lenh disconnect xong
17:06:28.025 R1 khong con neighbor R3 (con: 10.111.81.2 ) sau 1686 ms
17:07:05.498 R3 khong con neighbor R1 (con: 10.111.81.2 ) sau 39144 ms
17:08:05.473 noi lai L13: that bai, Docker bao trung route 10.11.81.8/29 ma R1 hoc qua R2
17:11:37.916 xoa route roi thu lai: van that bai vi FRR cai lai route; L13 duoc khoi phuc khi tao lai R1 o D2
```

Traceroute h1 → srv3 trước sự cố:

```text
traceroute to 10.111.181.138 (10.111.181.138), 30 hops max, 46 byte packets
 1  10.111.181.1  0.009 ms  0.007 ms  0.004 ms
 2  10.11.81.10  0.003 ms  0.009 ms  0.007 ms
 3  10.111.181.138  0.004 ms  0.006 ms  0.007 ms
```

Traceroute h1 → srv3 sau sự cố:

```text
traceroute to 10.111.181.138 (10.111.181.138), 30 hops max, 46 byte packets
 1  10.111.181.1  0.012 ms  0.013 ms  0.007 ms
 2  10.11.81.2  0.011 ms  0.010 ms  0.010 ms
 3  10.11.81.18  0.011 ms  0.009 ms  0.010 ms
 4  10.111.181.138  0.007 ms  0.009 ms  0.009 ms
```

Lần kiểm tra cuối của `verify.py` khi link đang đứt:

```text
##### Lần 8/8
========== R1-1181 ==========
[PASS] R1-1181 hostname: R1-1181
[FAIL] R1-1181 neighbor Full: ['10.111.81.2'], cần ['10.111.81.2', '10.111.81.3']
[PASS] R1-1181 route OSPF tới loopback của R2-1181: 10.111.81.2/32
[PASS] R1-1181 route OSPF tới LAN của R2-1181: 10.111.181.64/26
[PASS] R1-1181 route OSPF tới loopback của R3-1181: 10.111.81.3/32
[PASS] R1-1181 route OSPF tới LAN của R3-1181: 10.111.181.128/26
========== R2-1181 ==========
[PASS] R2-1181 hostname: R2-1181
[PASS] R2-1181 neighbor Full: ['10.111.81.1', '10.111.81.3'], cần ['10.111.81.1', '10.111.81.3']
[PASS] R2-1181 route OSPF tới loopback của R1-1181: 10.111.81.1/32
[PASS] R2-1181 route OSPF tới LAN của R1-1181: 10.111.181.0/26
[PASS] R2-1181 route OSPF tới loopback của R3-1181: 10.111.81.3/32
[PASS] R2-1181 route OSPF tới LAN của R3-1181: 10.111.181.128/26
========== R3-1181 ==========
[PASS] R3-1181 hostname: R3-1181
[FAIL] R3-1181 neighbor Full: ['10.111.81.2'], cần ['10.111.81.1', '10.111.81.2']
[PASS] R3-1181 route OSPF tới loopback của R1-1181: 10.111.81.1/32
[PASS] R3-1181 route OSPF tới LAN của R1-1181: 10.111.181.0/26
[PASS] R3-1181 route OSPF tới loopback của R2-1181: 10.111.81.2/32
[PASS] R3-1181 route OSPF tới LAN của R2-1181: 10.111.181.64/26

RESULT: FAIL
exit code: 1
```

- **Mục FAIL:** neighbor của R1 thiếu R3 và neighbor của R3 thiếu R1. Mọi mục route vẫn PASS.
- **Vì sao dịch vụ vẫn chạy:** ba router nối thành tam giác. Khi L13 mất, OSPF tính lại đường và R1 đi tới LAN của R3 qua R2 (R1 → R2 → R3), nên traceroute dài thêm một chặng.
- **R3 phát hiện chậm hơn R1** (khoảng 39 giây) vì interface của R3 vẫn up và R3 phải chờ hết dead timer. Chiều về vẫn không mất gói: R1 đã báo thay đổi link qua R2, nên R3 bỏ link này khi tính đường.
- **Nối lại L13:** `docker network connect` báo lỗi trùng route, vì R1 đã học route tới `10.11.81.8/29` qua R2. Link được khôi phục khi tạo lại container R1 ở D2.

### D2 - Tái triển khai R1 từ inventory và template

Lệnh: `docker compose up -d --force-recreate --no-deps r1`, sau đó `backup.py`, `deploy.py` và `verify.py --save`.

```text
##### D2 - tai trien khai R1 (gio laptop)
== su co: date +%T = 17:11:51
17:11:51.398 chay: docker compose up -d --force-recreate --no-deps r1
17:11:54.608 R1 tao lai xong, ma thoat 0
17:11:56.674 da luu running-config cua R1 truoc khi deploy
17:11:56.988 bat dau quy trinh: backup.py
17:12:00.982 backup.py ma thoat 0
17:12:05.422 deploy.py ma thoat 0
17:12:23.720 verify.py --save ma thoat 0; thoi gian khoi phuc 26746 ms
```

Cấu hình R1 trước khi deploy, không còn `router ospf`:

```text
Building configuration...

Current configuration:
!
frr version 8.4.4
frr defaults traditional
hostname R1-1181
domainname localdomain
no ipv6 forwarding
service integrated-vtysh-config
!
end
```

Kết quả `verify.py --save`:

```text
##### Lần 1/8
========== R1-1181 ==========
[PASS] R1-1181 hostname: R1-1181
[FAIL] R1-1181 neighbor Full: [], cần ['10.111.81.2', '10.111.81.3']
[FAIL] R1-1181 route OSPF tới loopback của R2-1181: 10.111.81.2/32
[FAIL] R1-1181 route OSPF tới LAN của R2-1181: 10.111.181.64/26
[FAIL] R1-1181 route OSPF tới loopback của R3-1181: 10.111.81.3/32
[FAIL] R1-1181 route OSPF tới LAN của R3-1181: 10.111.181.128/26
========== R2-1181 ==========
[PASS] R2-1181 hostname: R2-1181
[PASS] R2-1181 neighbor Full: ['10.111.81.1', '10.111.81.3'], cần ['10.111.81.1', '10.111.81.3']
[PASS] R2-1181 route OSPF tới loopback của R1-1181: 10.111.81.1/32
[PASS] R2-1181 route OSPF tới LAN của R1-1181: 10.111.181.0/26
[PASS] R2-1181 route OSPF tới loopback của R3-1181: 10.111.81.3/32
[PASS] R2-1181 route OSPF tới LAN của R3-1181: 10.111.181.128/26
========== R3-1181 ==========
[PASS] R3-1181 hostname: R3-1181
[PASS] R3-1181 neighbor Full: ['10.111.81.1', '10.111.81.2'], cần ['10.111.81.1', '10.111.81.2']
[PASS] R3-1181 route OSPF tới loopback của R1-1181: 10.111.81.1/32
[PASS] R3-1181 route OSPF tới LAN của R1-1181: 10.111.181.0/26
[PASS] R3-1181 route OSPF tới loopback của R2-1181: 10.111.81.2/32
[PASS] R3-1181 route OSPF tới LAN của R2-1181: 10.111.181.64/26
Chưa đạt, đợi 10 giây...

##### Lần 2/8
========== R1-1181 ==========
[PASS] R1-1181 hostname: R1-1181
[PASS] R1-1181 neighbor Full: ['10.111.81.2', '10.111.81.3'], cần ['10.111.81.2', '10.111.81.3']
[PASS] R1-1181 route OSPF tới loopback của R2-1181: 10.111.81.2/32
[PASS] R1-1181 route OSPF tới LAN của R2-1181: 10.111.181.64/26
[PASS] R1-1181 route OSPF tới loopback của R3-1181: 10.111.81.3/32
[PASS] R1-1181 route OSPF tới LAN của R3-1181: 10.111.181.128/26
========== R2-1181 ==========
[PASS] R2-1181 hostname: R2-1181
[PASS] R2-1181 neighbor Full: ['10.111.81.1', '10.111.81.3'], cần ['10.111.81.1', '10.111.81.3']
[PASS] R2-1181 route OSPF tới loopback của R1-1181: 10.111.81.1/32
[PASS] R2-1181 route OSPF tới LAN của R1-1181: 10.111.181.0/26
[PASS] R2-1181 route OSPF tới loopback của R3-1181: 10.111.81.3/32
[PASS] R2-1181 route OSPF tới LAN của R3-1181: 10.111.181.128/26
========== R3-1181 ==========
[PASS] R3-1181 hostname: R3-1181
[PASS] R3-1181 neighbor Full: ['10.111.81.1', '10.111.81.2'], cần ['10.111.81.1', '10.111.81.2']
[PASS] R3-1181 route OSPF tới loopback của R1-1181: 10.111.81.1/32
[PASS] R3-1181 route OSPF tới LAN của R1-1181: 10.111.181.0/26
[PASS] R3-1181 route OSPF tới loopback của R2-1181: 10.111.81.2/32
[PASS] R3-1181 route OSPF tới LAN của R2-1181: 10.111.181.64/26

RESULT: PASS
[PASS] R1-1181 lưu cấu hình
[PASS] R2-1181 lưu cấu hình
[PASS] R3-1181 lưu cấu hình
```

R1 mất cấu hình vì file cấu hình FRR nằm trong container và không có volume. Toàn bộ cấu hình được dựng lại từ inventory và template. Lần kiểm tra đầu FAIL vì OSPF chưa hội tụ, lần thứ hai PASS. Thời gian khôi phục tính từ lúc bắt đầu `backup.py` tới khi `verify.py --save` kết thúc, không gồm khoảng 3 giây tạo lại container.

### D3 - Control plane của R2 bị treo

Lệnh gây sự cố: `docker pause da3-1181-r2-1`; khôi phục: `docker unpause da3-1181-r2-1`

```text
##### D3 - control plane cua R2 bi treo (gio laptop)
17:12:42.704 R1 neighbor Full truoc su co: 10.111.81.2 10.111.81.3 
17:12:43.886 bat dau ping h1 -> h2
== su co: date +%T = 17:12:49
17:12:49.963 chay: docker pause da3-1181-r2-1
17:12:51.146 pause xong
17:13:25.436 R1 khong con neighbor R2 (con: 10.111.81.3 ) sau 35236 ms
17:13:25.456 R3 khong con neighbor R2 sau 35260 ms
== R1 route toi LAN2 khi R2 bi treo: []
17:13:32.845 chay: docker unpause da3-1181-r2-1
17:13:33.524 unpause xong
17:13:56.228 h1 ping h2 thong lai sau 23113 ms
17:14:05.019 verify.py sau khi unpause: ma thoat 0
```

Neighbor trên R1 khi R2 đang bị treo:

```text

Neighbor ID     Pri State           Up Time         Dead Time Address         Interface                        RXmtL RqstL DBsmL
10.111.81.3       1 Full/DR         1m15s             39.688s 10.11.81.10     eth3:10.11.81.9                      1     0     0

```

| Giai đoạn | Kết quả |
|---|---|
| Ping còn thông sau khi pause | khoảng 34 giây |
| Ping mất | 29 gói, khoảng 29 giây (`icmp_seq` 40 đến 68) |
| Thông lại sau khi unpause | khoảng 21 đến 23 giây |

- **Vì sao R2 vẫn chuyển tiếp gói tin khi FRR đã dừng:** `docker pause` chỉ đóng băng các tiến trình trong container (control plane). Việc chuyển tiếp do kernel làm (data plane), và kernel vẫn giữ các route FRR đã cài.
- **Vì sao sau đó ping mất:** R2 không gửi hello nữa. Khi hết dead timer, R1 và R3 xóa neighbor R2 và xóa route tới LAN của R2, nên R1 không còn đường tới h2 dù R2 vẫn chuyển tiếp được.
- **Sau khi unpause:** R2 gửi hello trở lại, thiết lập lại quan hệ neighbor, rồi R1 tính lại route. Không cần chạy lại `deploy.py` vì cấu hình không mất.

### Thống kê ping của D1 và D3

D1, h1 → srv3:

```text
--- 10.111.181.138 ping statistics ---
104 packets transmitted, 104 packets received, 0% packet loss
round-trip min/avg/max = 0.152/0.271/0.584 ms
```

D3, h1 → h2:

```text
--- 10.111.181.74 ping statistics ---
75 packets transmitted, 46 packets received, 38% packet loss
round-trip min/avg/max = 0.110/0.256/0.821 ms
```

### So sánh D1 và D3

| | D1 | D3 |
|---|---|---|
| R1 phát hiện bằng | Interface biến mất | Hết dead timer (mặc định 40 giây) |
| Thời gian phát hiện trên R1 | khoảng 1,7 giây | khoảng 35,2 giây |
| Đường dự phòng | Có, qua R2 | Không, LAN của h2 chỉ nối vào R2 |
| Gói ping mất | 0 | 29 |

Ở D1, kernel báo ngay cho FRR rằng interface không còn, nên R1 phản ứng gần như tức thì. Ở D3, mọi interface vẫn up và R1 chỉ biết R2 có vấn đề khi không nhận được hello trong suốt dead interval. Thời gian đo được ngắn hơn 40 giây vì dead timer đếm từ hello cuối cùng, mà hello đó đến trước khi R2 bị pause.

## Những chỗ nhóm cần bổ sung

- Trang bìa: họ tên, MSSV các thành viên.
- Bảng phân công và tỷ lệ đóng góp (%), có cả nhóm xác nhận.
- `README.md`: có thể lấy từ mục "Hướng dẫn chạy".
- Ảnh chụp (đề không bắt buộc, output dạng chữ đã có ở trên):

| Ảnh | Lệnh để hiện lên màn hình | Đặt ở |
|---|---|---|
| 7 container | `docker compose ps` | Phần A |
| Kiểm tra PASS | `docker compose exec netauto python verify.py` | Phần C, mục 2 |
| Ca cố ý sai | `tail -n 25 evidence/C-verify-fail.txt` | Phần C, mục 3 |
| Ping, web, traceroute | Ba lệnh ở bước 7 | Phần C, mục 4 |
| Traceroute khi đứt L13 | `cat evidence/D1-traceroute-after.txt` | Phần D, D1 |
