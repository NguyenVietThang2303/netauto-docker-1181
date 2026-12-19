# Báo cáo Đồ án 3 - Nhóm 1181 (bản nháp)

K = 1181, X = 11, Y = 81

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
