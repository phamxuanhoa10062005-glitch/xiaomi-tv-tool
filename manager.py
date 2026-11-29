#!/usr/bin/env python3
"""Replay the observed Windows-tool workflow with target-specific mobile ADB."""
import argparse, hashlib, ipaddress, json, pathlib, re, shutil, subprocess, sys, time

ROOT=pathlib.Path(__file__).resolve().parent
PORT='15039'
LOG=ROOT/'logs'/('auto-'+time.strftime('%Y%m%d-%H%M%S')+'.jsonl')

def record(kind,**data):
    LOG.parent.mkdir(exist_ok=True)
    with LOG.open('a',encoding='utf-8') as f:
        f.write(json.dumps({'time':time.time(),'kind':kind,**data},ensure_ascii=False)+'\n')

def endpoint(text):
    parts=text.strip().split(':')
    if len(parts) not in (1,2):raise ValueError('Dùng IPv4:cổng của TV.')
    ip=ipaddress.IPv4Address(parts[0]);port=int(parts[1]) if len(parts)==2 else 5555
    if not 1<=port<=65535:raise ValueError('Cổng không hợp lệ.')
    return str(ip)+':'+str(port)

def load_plan(sdk):
    workflow=json.loads((ROOT/'workflow.json').read_text(encoding='utf-8'))
    variant=workflow['sdk_variants'].get(str(sdk))
    if not variant:raise ValueError('SDK '+str(sdk)+' chưa được đối chiếu với tool gốc. Dừng trước khi thay đổi TV.')
    steps=[[part.format(**variant) for part in row] for row in workflow['steps']]
    if len(steps)!=119:raise ValueError('Quy trình không đúng 119 bước đã ghi nhận.')
    return workflow,variant,steps

def preflight(steps):
    hashes=json.loads((ROOT/'payload-hashes.json').read_text())
    required=set()
    for args in steps:
        if args[0]=='install':required.add(args[-1])
        if args[0]=='push' and args[1]!='8.jpg':required.add(args[1])
    for name in sorted(required):
        if not re.fullmatch(r'[A-Za-z0-9_.-]+',name) or name not in hashes:
            raise ValueError('Tài nguyên không có trong danh mục: '+name)
        h=hashlib.sha256()
        with (ROOT/name).open('rb') as f:
            for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
        if h.hexdigest()!=hashes[name]:raise ValueError('Tài nguyên bị thay đổi: '+name)

class Runner:
    def __init__(self,adb):self.adb=adb;self.serial=''
    def call(self,args,target=True,timeout=300):
        if target and not self.serial:raise RuntimeError('Chưa có TV được chọn.')
        command=[self.adb,'-P',PORT]+(['-s',self.serial] if target else [])+list(args)
        p=subprocess.run(command,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
            encoding='utf-8',errors='replace',timeout=timeout)
        record('adb',args=args,target=self.serial if target else None,code=p.returncode,output=p.stdout)
        return p.returncode,p.stdout.strip()
    def checked(self,args,target=True):
        code,text=self.call(args,target)
        if code:raise RuntimeError(text or 'ADB không thực hiện được lệnh.')
        return text
    def connect(self,address):
        self.serial=''
        self.checked(['start-server'],False)
        self.checked(['connect',endpoint(address)],False)
        target=endpoint(address)
        code,state=self.call(['-s',target,'get-state'],False)
        if code or state!='device':raise RuntimeError('Chưa kết nối/ủy quyền TV. Chấp nhận khóa ADB trên TV rồi thử lại.')
        self.serial=target
    def info(self):
        props={}
        for key in ('ro.product.manufacturer','ro.product.model','ro.product.name','ro.serialno',
            'ro.build.display.id','ro.build.version.release','ro.build.version.sdk',
            'ro.soc.manufacturer','ro.soc.model','ro.hardware','ro.board.platform'):
            props[key]=self.checked(['shell','getprop',key])
        return props

def snapshot(runner,steps):
    code,disabled=runner.call(['shell','pm','list','packages','-d'])
    if code:raise RuntimeError('Không đọc được trạng thái ứng dụng; chưa thay đổi TV.')
    code,home=runner.call(['shell','cmd','package','resolve-activity','--brief','-a','android.intent.action.MAIN','-c','android.intent.category.HOME'])
    settings={}
    for args in steps:
        if args[:3] in (['shell','settings','put'],['shell','settings','delete']):
            key=args[3]+':'+args[4]
            if key not in settings:
                rc,value=runner.call(['shell','settings','get',args[3],args[4]])
                if rc==0:settings[key]=value
    result={'serial':runner.serial,'disabled':[line[8:] for line in disabled.splitlines() if line.startswith('package:')],
        'home':home.splitlines()[-1] if home else '', 'settings':settings}
    record('snapshot',data=result)
    return result

def recovery(runner,before,touched):
    print('Đang thử khôi phục ứng dụng và thiết lập đã ghi nhận trước khi cài...')
    results=[]
    actions=[['shell','pm','enable','--user','0',p] for p in touched if p not in before['disabled']]
    if re.fullmatch(r'[A-Za-z0-9_.$]+/[A-Za-z0-9_.$]+',before['home']):
        actions.append(['shell','cmd','package','set-home-activity',before['home']])
    for key,value in before['settings'].items():
        scope,name=key.split(':',1)
        actions.append(['shell','settings','delete',scope,name] if value=='null' else ['shell','settings','put',scope,name,value])
    for args in actions:
        try:results.append(runner.call(args))
        except Exception as e:record('recovery_error',error=str(e))
    print('Đã thử khôi phục; đây không phải hoàn tác toàn bộ. APK đã cài, ảnh, appops và dữ liệu app có thể vẫn còn.')
    return results

def execute(runner,steps):
    preflight(steps)  # Complete all local checks before disabling anything on TV.
    before=snapshot(runner,steps)
    touched=[];warnings=[]
    try:
        for index,raw in enumerate(steps,1):
            args=list(raw)
            print('[%03d/%03d] %s' % (index,len(steps),' '.join(raw)))
            if args[:2]==['push','8.jpg']:
                message='8.jpg không có trong EXE gốc; bỏ qua đúng tài nguyên đang thiếu, không thay bằng ảnh khác.'
                warnings.append(message);record('missing_original',step=index,message=message)
                continue
            if args[0]=='install':args[-1]=str(ROOT/args[-1])
            elif args[0]=='push':args[1]=str(ROOT/args[1])
            target=args[0] not in ('kill-server','start-server','devices','connect')
            code,out=runner.call(args,target)
            if args[0]=='install' and (code or not re.search(r'^Success\s*$',out,re.M)):
                raise RuntimeError('Cài APK thất bại: '+raw[-1]+' — '+out)
            if code and re.search(r'device .*not found|device offline|no devices/emulators|transport error|connection closed',out,re.I):
                raise RuntimeError('Mất kết nối TV: '+out)
            failed=code or re.search(r'\bError\b|\bFailure\b|Unknown operation|Permission denial|Exception occurred',out,re.I)
            if failed:
                warnings.append('Bước '+str(index)+': '+out);record('step_warning',step=index,output=out)
            if raw[:3]==['shell','pm','disable-user'] and not failed:touched.append(raw[-1])
    except (Exception,KeyboardInterrupt):
        recovery(runner,before,touched)
        raise
    record('finished',warnings=warnings)
    print('\nĐã thực hiện quy trình đã đối chiếu. TV có thể đang khởi động lại.')
    print('Có %s cảnh báo; xem nhật ký: %s' % (len(warnings),LOG))
    print('Kiểm tra giao diện, bàn phím, giọng nói và remote trực tiếp trên TV. Gửi xong lệnh chưa chứng minh mọi chức năng hoạt động.')
    return warnings

def main():
    parser=argparse.ArgumentParser(description='Cài tự động theo quy trình đã ghi từ tool Windows')
    parser.add_argument('--preview',action='store_true',help='Chỉ đọc thông tin TV và hiển thị quy trình, không cài')
    args=parser.parse_args()
    adb=shutil.which('adb')
    if not adb:raise RuntimeError('Thiếu ADB. Hãy chạy bằng start.sh trong Termux/iSH.')
    runner=Runner(adb)
    print('\n=== XIAOMI AUTO SETUP — BẢN ĐIỆN THOẠI 2.0 ===')
    print('Đã đối chiếu lệnh bằng TV mô phỏng; chưa kiểm thử kết quả trên TV thật.')
    while True:
        address=input('Nhập IP:cổng TV; nhập pair để ghép đôi hoặc 0 để thoát: ').strip()
        if address=='0':return
        if address=='pair':
            pairing=endpoint(input('IP:cổng GHÉP ĐÔI hiển thị trên TV: '))
            code=input('Mã ghép đôi 6 số: ').strip()
            if not re.fullmatch(r'\d{6}',code):raise ValueError('Mã phải gồm 6 chữ số.')
            # Do not include pairing secrets in the regular command log.
            result=subprocess.run([adb,'-P',PORT,'pair',pairing,code])
            if result.returncode:print('Ghép đôi thất bại; kiểm tra bản ADB và TV.')
            print('Sau đó dùng cổng KẾT NỐI, khác cổng ghép đôi.')
            continue
        runner.connect(address);break
    info=runner.info()
    for key,title in (('ro.product.manufacturer','Hãng'),('ro.product.model','Model'),
        ('ro.build.display.id','Firmware'),('ro.build.version.release','Android'),
        ('ro.build.version.sdk','SDK'),('ro.board.platform','Nền tảng')):
        print(title+': '+info[key])
    if info['ro.product.manufacturer'].lower() not in ('xiaomi','redmi'):
        raise ValueError('Thiết bị chưa nhận dạng là Xiaomi/Redmi; dừng trước khi thay đổi.')
    workflow,variant,steps=load_plan(int(info['ro.build.version.sdk']))
    preflight(steps)
    print('Launcher: '+variant['launcher']+' | Giọng nói: '+variant['voice'])
    if args.preview:
        for i,row in enumerate(steps,1):print('%03d %s'%(i,' '.join(row)))
        print('Chỉ xem quy trình; chưa thay đổi TV.');return
    print('\nQuy trình sẽ thay launcher, vô hiệu hóa một số ứng dụng/cập nhật Xiaomi,')
    print('đổi ngôn ngữ/múi giờ, cài APK, chép ảnh/cấu hình, đặt bàn phím/trợ năng và khởi động lại TV.')
    print('8.jpg không có trong file gốc nên sẽ được báo thiếu và bỏ qua.')
    if input('Gõ CAI để bắt đầu quy trình 119 bước; nhập khác để thoát: ').strip()!='CAI':return
    execute(runner,steps)

if __name__=='__main__':
    try:main()
    except (Exception,KeyboardInterrupt) as e:
        record('stopped',error=str(e));print('\nĐã dừng: '+str(e),file=sys.stderr);sys.exit(1)
