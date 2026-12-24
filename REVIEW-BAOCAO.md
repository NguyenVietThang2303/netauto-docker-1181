# Góp ý báo cáo tạm "Báo cáo Internet Network Automation.pdf" (bản 24/12, 16 trang)

Người rà soát: Nhân. Đối chiếu với đề `Do-an-3-Container-Network-Automation-CSC11004.pdf`, code trên `main` (50305c8) và các file trong `evidence/`.

**Tóm tắt:** Báo cáo đã đủ A–D, địa chỉ đúng mã nhóm, số liệu khớp với `evidence/`. Chỉ cần sửa các mục dưới đây, không cần viết lại. File này không nộp kèm bài.

## 1. Bắt buộc sửa (đề yêu cầu hoặc có thể mất điểm)

| # | Vị trí | Vấn đề | Cách sửa |
|---|---|---|---|
| 1.1 | Trang bìa | Thiếu mã nhóm K và giá trị X, Y. Đề ghi: "Trang bìa: họ tên, MSSV, mã nhóm K, giá trị X và Y". Hiện chúng chỉ có ở mục 1.3. | Thêm dòng dưới danh sách thành viên: **Mã nhóm: K = 1181 (X = 11, Y = 81)** |
| 1.2 | Mục 7, Bảng 6 | Cả ba người đều ghi "100%". Đề hỏi "tỷ lệ đóng góp (%) của từng thành viên", thường hiểu là chia phần trăm, tổng bằng 100%. Ghi 100% cho tất cả dễ bị hiểu là chưa khai. | Nhóm thống nhất tỷ lệ có tổng 100%. Bỏ câu "Tỷ lệ trong bảng được tính riêng cho từng thành viên". Cập nhật lại phần việc của Nhân (xem mục 4). Cột "Xác nhận" nên có tên hoặc chữ ký từng người. |
| 1.3 | Mục 5.4, Bảng 4 | Đề D3 hỏi riêng 3 mốc: ping **còn thông bao lâu sau pause**, mất bao lâu, thông lại bao lâu sau unpause. Bảng 4 thiếu dòng thứ nhất, mốc này chỉ nằm trong đoạn văn. | Thêm dòng "Ping còn thông sau pause". Con số xem mục 2.1. |
| 1.4 | Mục 3.2 (Hình 6), mục 5.2 (Hình 14) | Output `deploy.py` bị lọc bằng `grep -E "router output\|FAIL"`, nên chỉ còn dòng tiêu đề. Không thấy router đã nhận lệnh. Đề yêu cầu "output của deploy.py". | Giữ Hình 6, thêm trích đoạn output thật của ít nhất một router, lấy từ `evidence/B-deploy.txt` (các dòng `R1-1181(config-router)# network ...`). Ghi rõ toàn bộ output nằm trong `evidence/B-deploy.txt`. |
| 1.5 | Mục 4.1 hoặc 4.2 | Đề yêu cầu bằng chứng "danh sách file backup". Hình 5 chỉ là output của `backup.py`. | Thêm output `ls scripts/backups/`. |

## 2. Nên sửa (số liệu hoặc giải thích chưa chặt)

### 2.1 D3: "ping còn thông khoảng 32 giây" mâu thuẫn với "R1 phát hiện sau 35,2 giây"

Mục 5.4 viết: gói 39 là phản hồi cuối, nên ping còn thông khoảng 32 giây sau pause. Con số này giả định mỗi gói đúng 1 giây. Người đọc sẽ hỏi: tại sao ping mất **trước** khi R1 phát hiện, trong khi theo cơ chế thì ping chỉ mất khi R1 rút route?

Lấy số từ `evidence/D3-timeline.txt`: ping bắt đầu lúc 17:12:43.886, gói 69 được ghi nhận lúc 17:13:56.228, tức 69 gói trong 72,3 giây, khoảng 1,05 giây mỗi gói. Tính lại thì gói 39 vào khoảng 17:13:24.8, tức **khoảng 35 giây sau pause**, trùng với lúc R1 mất R2 (17:13:25.4). Bản `BAOCAO-NHAP.md` cũng ghi "khoảng 34 giây".

Đề xuất câu thay thế:
> Ping còn thông khoảng 32–35 giây sau lệnh pause (32 giây nếu tính mỗi gói 1 giây, khoảng 35 giây nếu tính theo chu kỳ thực tế khoảng 1,05 giây suy ra từ mốc gói 69). Ping mất đúng lúc R1 loại R2 và rút route tới LAN2, chứ không phải lúc R2 bị pause.

Nhóm cũng nên ghi một câu về sai số chung: thời gian phát hiện được đo bằng cách chạy `show ip ospf neighbor` lặp lại, nên sai số khoảng 1 giây.

### 2.2 D3: giải thích "vì sao R2 vẫn chuyển tiếp gói tin khi FRR đã dừng" chưa đủ rõ

Mục 5.4 hiện chỉ có một câu: "Kernel của R2 tiếp tục chuyển gói theo những tuyến đã cài". Đề chấm "giải thích đúng cơ chế", nên bổ sung đủ chuỗi nguyên nhân:
> `docker pause` dùng cgroup freezer để đóng băng các tiến trình trong container R2 (zebra, ospfd, sshd). Việc chuyển tiếp gói lại do network stack của kernel làm, theo bảng route đã cài trong network namespace của R2. Phần này không phải tiến trình nên không bị đóng băng. Vì vậy R2 vẫn chuyển gói, nhưng không gửi Hello. Sau dead interval (40 giây, tính từ Hello cuối), R1 và R3 loại R2 và rút route tới LAN2. LAN2 chỉ nối với R2 và R1 không có default route, nên gói h1 → h2 bị bỏ tại R1. Mất kết nối là do quyết định của control plane ở R1, không phải do data plane của R2 hỏng. Sau unpause, R2 phải thiết lập lại adjacency và chạy lại SPF, nên ping mất thêm khoảng 23 giây mới thông lại.

### 2.3 D1: thời gian phát hiện và bằng chứng không mất gói

- `evidence/D1-timeline.txt`: mốc `date +%T` = 17:06:26, lệnh disconnect bắt đầu lúc 17:06:26.187, R1 mất R3 lúc 17:06:28.025. Tính từ lệnh gây sự cố là **khoảng 1,8 giây** (khoảng 2,0 giây nếu tính từ mốc `date`). Con số 1,7 giây trong Bảng 4 hơi lệch. Nên ghi "khoảng 2 giây" và nêu sai số như mục 2.1.
- Có một bằng chứng tốt chưa dùng: trong `evidence/D1-ping.txt`, TTL đổi từ 62 sang **61 tại seq=7**, đúng lúc ngắt L13. Gói tin đã đi thêm một router (qua R2) mà không mất gói nào. Nên thêm một câu vào mục 5.1, phần giải thích "vì sao dịch vụ vẫn chạy qua đường dự phòng".

### 2.4 Các chỗ thiếu nhỏ khác

| Vị trí | Vấn đề | Cách sửa |
|---|---|---|
| Mục 5.2, Hình 13 | Ảnh có output `ip route` của R1, nhưng khối lệnh phía trên không có lệnh này. | Thêm `docker compose exec r1 ip route` vào khối lệnh. |
| Mục 3.4 | "Trên một bản sao của mẫu Jinja2" chưa nói cách làm. `deploy.py` luôn đọc `templates/frr.j2`, nên giảng viên có thể hỏi làm lại thế nào. | Ghi rõ từng bước, ví dụ: sao lưu `frr.j2`, sửa `network` của LAN thành `netwrk`, chạy `deploy.py`, chép lại bản gốc, chạy lại `deploy.py` và `verify.py`. |
| Mục 3.1 | Chưa nói thẳng tiêu chí chấm "script không ghi cứng địa chỉ". | Thêm câu: "`deploy.py`, `verify.py`, `backup.py` không chứa địa chỉ IP nào, mọi địa chỉ đều đọc từ `inventory.yaml`." |
| Mục 4.3 | "Đường qua L13 có tổng chi phí OSPF thấp hơn" chưa có số. | Hình 3 cho thấy route tới `10.111.181.128/26` có `metric 20` (10 cho L13, 10 cho LAN3). Đường qua R2 là 30. |
| Mục 1.2 | Đề yêu cầu Docker Engine 28 trở lên, mà tùy chọn `nat-unprotected` chỉ cần từ bản 28. Báo cáo chưa ghi phiên bản. | Thêm phiên bản lấy từ `docker version`. |

## 3. Trình bày (không bắt buộc)

- Mục 1.1 chỉ nêu 2 câu hỏi (mất liên kết, mất cấu hình), thiếu D3 (control plane bị treo trong khi data plane vẫn chạy).
- Hình 1: chữ "mgmt" cạnh netauto bị che, chỉ còn "nt".
- Mục 2.2: ba dòng `lan1`–`lan3` trong output `docker network ls` bị lệch cột. Chỉnh font monospace hoặc dán lại.
- Tài liệu tham khảo [3]: "netauto-lap" sửa thành "netauto-lab".
- Đồng bộ số liệu giữa `BAOCAO-NHAP.md` và bản PDF (ví dụ 34 và 32 giây ở D3), hoặc ghi rõ bản PDF là bản chính thức.

## 4. Đã sửa trong code (nhánh `nhan`)

Báo cáo nên cập nhật phần việc của Nhân ở Bảng 6 theo các mục này:

- `README.md` trước chỉ có 1 dòng, nhưng đề yêu cầu "các lệnh để dựng mô hình, cấu hình và kiểm tra từ đầu, theo đúng thứ tự", và mục này được chấm. Đã viết lại dựa trên README của Khanh (commit `4aaed4d`, bị mất khi merge) và mục "Hướng dẫn chạy" trong `BAOCAO-NHAP.md`. Đã bỏ dòng `export NET_PASS='Lab@2026'` vì đề cấm file chứa mật khẩu. Thêm Phần D và bảng lỗi thường gặp.
- Xóa `scripts/backups/r1-20261223-035929.cfg` và `r2-...`. Hai file này có `hostname r1`/`r2` của bộ lab cũ, sai quy tắc tên `<hostname>-<thời gian>.cfg` và không khớp mã nhóm. Đề ghi rõ phần có hostname không khớp mã nhóm được 0 điểm.
- `compose.yaml`: chỉ sửa comment (r3 ghi nhầm "dấu nhắc R1-1181#", `lan3` ghi nhầm "h3", lỗi chính tả). Không đổi cấu hình nào.
- `scripts/backup.py`: xóa 2 dòng code cũ đã bị comment.

## 5. Ngoài báo cáo nhưng ảnh hưởng điểm

- **Repo GitHub đang PUBLIC.** Đề yêu cầu "repository để private". Nhóm khác có thể chép code, và quy định chống sao chép có thể cho 0 điểm cả hai nhóm. Người sở hữu repo (Thắng) nên chuyển sang private: Settings → Danger Zone → Change visibility. Tài liệu tham khảo [2] trong báo cáo đang dẫn link tới repo này.
- **Trùng subnet khi vấn đáp:** nếu laptop đang chạy project Docker khác dùng `172.20.0.0/16`, mạng `mgmt` (`172.20.81.0/24`) sẽ không tạo được. Kiểm tra trước buổi vấn đáp (README có hướng dẫn).
- **File zip nộp bài:** đề liệt kê `compose.yaml`, `router/`, `netauto/`, `web/`, `scripts/`, `README.md` và báo cáo PDF. Không cần đưa vào zip: `REVIEW-BAOCAO.md`, `BAOCAO-NHAP.md`, file PDF đề, `netconf/` và các script của bộ lab không dùng trong đồ án 3 (`a1_show.py`, `a2_backup.py`, `b1_config.py`, `b2_verify.py`, `c1`–`c4`, `nc_devices.py`, `templates/ospf.j2`, `templates/interfaces.xml.j2`). Nhóm thống nhất trước khi xóa khỏi repo.
