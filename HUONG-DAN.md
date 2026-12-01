# Hòa Xiaomi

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
- 3 (Reset cứng TV): chỉ dùng sau kết nối. Hiện model/IP; chọn 1 để khởi động TV vào Recovery hoặc 0 để hủy. Không tự xóa dữ liệu.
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

## Recovery

Mục 3 gửi `adb reboot recovery` tới đúng IP đã kết nối, sau khi xác nhận bằng số 1. TV sẽ được yêu cầu khởi động vào menu Recovery như ảnh người dùng cung cấp. Lệnh không tự xóa dữ liệu và không tự chọn mục trong Recovery. Các mục/menu cụ thể phụ thuộc firmware.

Kết nối ADB qua Wi-Fi có thể ngắt khi vào Recovery. Việc lựa chọn xóa dữ liệu trong Recovery có thể cần remote hoặc nút trên TV. Không cam kết điều khiển Recovery qua điện thoại. Nếu chọn xóa dữ liệu, phải thiết lập TV và bật lại ADB sau đó; IP có thể thay đổi.

Tài liệu: https://android.googlesource.com/platform/packages/modules/adb/+/refs/heads/main/docs/user/adb.1.md

## Phạm vi kiểm tra

Kiểm tra byte của toàn bộ tệp gốc, CRC ZIP, SHA256 tài nguyên và thử menu bằng ADB giả lập. Không chạy Recovery hay cài đặt trên TV thật trong quá trình đóng gói. Các cảnh báo quyền không hỗ trợ Android cũ vẫn theo cách xử lý của bản 2.0.
