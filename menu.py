#!/usr/bin/env python3
"""Connection menu around the unchanged, owner-tested 2.0 engine."""
import pathlib
import shutil
import subprocess
import time
import manager as engine


def connect(runner, address):
    target = engine.endpoint(address)
    runner.serial = ''
    runner.call(['start-server'], False, timeout=15)
    print('Đang kết nối ' + target + '. Hãy chọn Cho phép ADB trên TV.')
    runner.call(['connect', target], False, timeout=8)
    print('Chờ 3 giây để chấp nhận trên TV...')
    time.sleep(3)
    code, state = runner.call(['-s', target, 'get-state'], False, timeout=8)
    if code or state != 'device':
        print('Chưa được ủy quyền/kết nối. Bấm 1 để kết nối lại cùng IP.')
        return False
    runner.serial = target
    print('Đã kết nối: ' + target)
    return True


def identify(runner):
    info = runner.info()
    if info['ro.product.manufacturer'].strip().lower() not in ('xiaomi', 'redmi'):
        raise RuntimeError('Thiết bị không được nhận dạng là Xiaomi/Redmi.')
    print('TV: ' + info['ro.product.model'] + ' | Android ' + info['ro.build.version.release'])
    return info


def install(runner):
    info = identify(runner)
    _, variant, steps = engine.load_plan(int(info['ro.build.version.sdk']))
    engine.preflight(steps)
    print('Quy trình 2.0 nguyên bản: 119 bước, giữ nguyên APK và tài nguyên.')
    print('Launcher: ' + variant['launcher'] + ' | Giọng nói: ' + variant['voice'])
    print('Sẽ thay giao diện, tắt các app theo bản 2.0 và khởi động lại TV.')
    if input('1 = Bắt đầu cài | 0 = Quay lại: ').strip() != '1':
        return
    engine.execute(runner, steps)
    print('Đã kết thúc quy trình. Kiểm tra giao diện và tính năng trên TV sau khi khởi động.')
    input('Nhấn Enter để về menu: ')
    runner.serial = ''


def reset(runner):
    info = identify(runner)
    target = runner.serial
    print('TV được chọn: ' + info['ro.product.model'] + ' — ' + target)
    print('TV sẽ khởi động vào Recovery (menu khôi phục của TV).')
    print('Lệnh này KHÔNG tự xóa dữ liệu. Chọn mục xóa trong Recovery nếu cần.')
    if input('1 = Vào Recovery | 0 = Hủy: ').strip() != '1':
        print('Đã hủy.'); return
    try:
        code, out = runner.call(['reboot', 'recovery'], timeout=20)
    except subprocess.TimeoutExpired:
        print('Chưa xác nhận kết quả. Kiểm tra màn hình TV trước khi thử lại.')
        runner.serial = ''; return
    engine.record('recovery_requested', code=code, output=out)
    if code or any(s in out.lower() for s in ('denial', 'exception', 'permission', 'error')):
        print('Chưa xác nhận vào Recovery: ' + out)
        print('Kiểm tra màn hình TV; không tự gửi lại lệnh.')
    else:
        print('Đã gửi lệnh vào Recovery. Chờ và kiểm tra màn hình TV.')
        print('ADB qua Wi-Fi có thể ngắt trong Recovery. Tool không tự chọn xóa dữ liệu.')
    runner.serial = ''


def main():
    adb = shutil.which('adb')
    if not adb: raise RuntimeError('Thiếu ADB; chạy bộ cài start.sh trước.')
    runner = engine.Runner(adb)
    address = ''
    print('\n=== XIAOMI TV — 2.0 MENU 1 ===')
    print('Giữ nguyên bộ máy cài 2.0; chỉ thêm menu kết nối và Recovery riêng.')
    while True:
        print('\nTV: ' + (runner.serial or address or 'chưa chọn'))
        print('1) ' + ('Cài TV bằng quy trình 2.0' if runner.serial else ('Kết nối lại IP ' + address if address else 'Nhập IP và kết nối TV')))
        print('2) Kết nối với IP khác\n3) Khởi động TV vào Recovery (menu khôi phục)\n0) Thoát')
        choice = input('Chọn số: ').strip()
        if choice == '0': return
        try:
            if choice == '2':
                # Clear old target before input so cancel/error cannot reset old TV.
                runner.serial = ''; address = ''
                value = input('IP TV (ví dụ 192.168.1.70), 0 = Hủy: ').strip()
                if value == '0': continue
                address = engine.endpoint(value); connect(runner, address)
            elif choice == '1':
                if runner.serial:
                    install(runner)
                else:
                    if not address:
                        value = input('IP TV, 0 = Hủy: ').strip()
                        if value == '0': continue
                        address = engine.endpoint(value)
                    connect(runner, address)
            elif choice == '3':
                if not runner.serial: print('Hãy chọn 1 hoặc 2 để kết nối TV trước.'); continue
                reset(runner)
            else: print('Chỉ chọn 1, 2, 3 hoặc 0.')
        except (ValueError, RuntimeError, subprocess.TimeoutExpired) as e:
            engine.record('menu_error', error=str(e))
            print('Đã dừng thao tác: ' + str(e))
            runner.serial = ''


if __name__ == '__main__':
    try: main()
    except (KeyboardInterrupt, EOFError): print('\nĐã thoát.')
