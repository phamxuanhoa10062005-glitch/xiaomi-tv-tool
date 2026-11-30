# Xiaomi TV 2.0 Menu 1

Bộ máy cài manager.py, workflow và toàn bộ APK/tài nguyên giữ nguyên từng byte từ outputs/auto-update/xiaomi-phone.zip (bản 2.0). Chủ tool đã báo thử thành công trên Android 9, 10, 11 sau reset gốc; đây không phải cam kết tương thích mọi model.

## Cài lần đầu hoặc cập nhật

Android: mở Termux, dán cả dòng:

```sh
pkg update -y && pkg install -y curl ca-certificates && curl -fsSL https://raw.githubusercontent.com/phamxuanhoa10062005-glitch/xiaomi-tv-tool/main/start.sh -o tv-start.sh && sh tv-start.sh phamxuanhoa10062005-glitch/xiaomi-tv-tool
```

iPhone: mở iSH, dán cả dòng:

```sh
apk add curl ca-certificates && curl -fsSL https://raw.githubusercontent.com/phamxuanhoa10062005-glitch/xiaomi-tv-tool/main/start.sh -o tv-start.sh && sh tv-start.sh phamxuanhoa10062005-glitch/xiaomi-tv-tool
```

Điện thoại và TV phải cùng mạng có thể liên lạc. Bật gỡ lỗi ADB trên TV; trên iPhone cho phép iSH truy cập mạng cục bộ nếu được hỏi. Lần đầu cần Internet để tải công cụ và gói phụ thuộc.

## Dùng menu

- 1 khi chưa kết nối: nhập IP TV, mặc định cổng 5555. Sau yêu cầu ADB, chờ 3 giây để tích Cho phép trên TV. Nếu chưa được, menu hiện 1 để thử lại cùng IP. Khi mạng chậm, thao tác ADB có thể mất thêm thời gian.
- 1 khi đã kết nối: xem model/phiên bản và chọn 1 lần nữa để bắt đầu cài 119 bước của bản 2.0. Chọn 0 tại xác nhận để quay lại.
- 2: bỏ lựa chọn TV cũ, nhập IP khác và kết nối.
- 3: chỉ dùng sau kết nối. Hiện model/IP và cảnh báo xóa dữ liệu; chọn 9 để xác nhận hoặc 0 hủy. Không tự reset khi cài.
- 0 ở menu chính: thoát.

Cài kết thúc: Enter để về menu, 0 để thoát. Nếu cài lỗi, giữ nhật ký trong ~/.xiaomi-tv-tool/logs để kiểm tra.

## Mở lại không tải

```sh
sh ~/tv
```

Lệnh dự phòng:

```sh
python3 "$HOME/.xiaomi-tv-tool/menu.py"
```

Không cần dán link hoặc tải lại gói cho lần mở sau. Nếu xóa ứng dụng iSH/Termux hoặc dữ liệu của nó thì phải cài lại.

## Reset gốc

Mục 3 gửi yêu cầu FACTORY_RESET tới hệ thống Android qua ADB. Thao tác xóa ứng dụng, tài khoản, cấu hình và Wi-Fi TV. Không tắt điện khi TV đang reset. Sau reset phải thiết lập TV, bật lại ADB và cho phép kết nối mới; IP có thể đổi.

Quyền MASTER_CLEAR phụ thuộc firmware. Nếu bị từ chối hoặc TV không bắt đầu reset, dùng mục Khôi phục cài đặt gốc trên TV. Không tự thử thêm lệnh xóa hoặc coi “Broadcast completed” là bằng chứng đã xóa dữ liệu.

Nguồn quyền reset: https://android.googlesource.com/platform/frameworks/base/+/android10-release/core/java/android/content/Intent.java

## Phạm vi kiểm tra

Kiểm tra byte của toàn bộ tệp gốc, CRC ZIP, SHA256 tài nguyên và thử menu bằng ADB giả lập. Không chạy reset hay cài đặt trên TV thật trong quá trình đóng gói. Các cảnh báo quyền không hỗ trợ Android cũ vẫn theo cách xử lý của bản 2.0.
