import threading
from pathlib import Path
import sys
import hashlib
import random
import struct
import zlib

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from karufile_gui import controller as c


def test_request_only_adds_explicit_permissions():
    request = c.Request('input', 'output')
    argv = request.argv()
    assert '--excel-pattern' not in argv and '--video-remove-audio' not in argv
    assert '--pdf-font-replace-pattern' not in argv
    selected = c.Request('input', 'output', preset='compact', excel=('部署/写真[1].xlsx',), remove_audio=True)
    argv = selected.argv(dry_run=True)
    assert '--dry-run' in argv and '--video-remove-audio' in argv
    pattern = next(a.split('=',1)[1] for a in argv if a.startswith('--excel-pattern='))
    from orchestrator import shrink_all
    import fnmatch
    assert fnmatch.fnmatchcase('部署/写真[1].xlsx', pattern)
    assert not fnmatch.fnmatchcase('部署/写真1.xlsx', pattern)


def test_duplicate_start_reconnect_and_failure_clear_previous_result(tmp_path):
    entered, release = threading.Event(), threading.Event()
    def execute(argv, *, on_event, prepared):
        assert prepared
        on_event({'kind':'stage', 'stage':'image'})
        entered.set(); assert release.wait(5)
        on_event({'kind':'result', 'exit_code':0, 'dry_run':False, 'components':{}})
        return 0
    controller = c.Controller(execute=execute)
    try:
        request = c.Request(str(tmp_path), str(tmp_path/'out'))
        assert controller.start(request)
        assert entered.wait(5)
        assert not controller.start(request)
        assert controller.snapshot()['stage'] == 'image'
        release.set(); controller.future.result(5)
        state = controller.snapshot()
        assert not state['busy'] and state['result']['exit_code'] == 0
        state['result']['exit_code'] = 999
        assert controller.snapshot()['result']['exit_code'] == 0
        def broken(*args, **kwargs):
            raise OSError('private path and personal information')
        controller.execute = broken
        assert controller.start(request)
        controller.future.result(5)
        state = controller.snapshot()
        assert state['result'] is None
        assert 'private' not in state['error']
        assert not state['busy']
    finally:
        release.set(); controller.close()


def test_missing_result_is_failure_even_when_exit_zero(tmp_path):
    controller = c.Controller(execute=lambda *a, **k: 0)
    try:
        assert controller.start(c.Request(str(tmp_path)))
        controller.future.result(5)
        assert controller.snapshot()['result'] is None
        assert '確認' in controller.snapshot()['error']
    finally:
        controller.close()


def test_results_distinguish_recovery_copies_unknown_and_dry_run():
    result = {'dry_run':False, 'exit_code':1, 'source_integrity_ok':True, 'components':{
        'image':{'count':2,'rows':[
            {'source_path':'a.png','action':'CONVERTED','error':'','source_size':100,'output_size':50},
            {'source_path':'b.png','action':'COPIED_ENCODE_FAILED','error':'cannot decode','source_size':100,'output_size':100},
            {'source_path':'c.png','action':'COPIED_ORIGINAL','error':'','source_size':100,'output_size':100}]},
        'pdf':{'count':None}, 'excel':{'count':0}, 'video':{'count':0}}}
    view = c.present_result(result)
    assert view['counts'] == {'success':1, 'protected':1, 'error':1, 'unknown':1, 'planned':0}
    assert '復旧' in view['rows'][1]['status']
    assert '未確認' in view['rows'][-1]['status']
    result['dry_run'] = True
    view = c.present_result(result)
    assert view['size_text'] == '完成ファイルは作成していません'


def test_larger_output_is_reported_as_growth_instead_of_reduction():
    result={'dry_run':False,'exit_code':0,'components':{'image':{'count':1,'orig_size':100,
        'new_size':200,'rows':[{'source_path':'a.png','action':'CONVERTED','error':'',
                              'source_size':100,'output_size':200}]}}}
    view=c.present_result(result)
    assert '100.0%増加' in view['size_text']
    assert '増加' in view['rows'][0]['status'] and view['rows'][0]['message']


def test_unknown_component_never_produces_a_known_total():
    result={'dry_run':False,'exit_code':1,'components':{'pdf':{'count':None},
        'image':{'count':1,'orig_size':100,'new_size':50,'rows':[]}}}
    assert c.present_result(result)['size_text']=='容量は未確認です'


@pytest.mark.parametrize('reason,category', [('reused ADOPTED','success'),
    ('reused UNCHANGED','protected'),('reused SKIPPED_COMPLEX','protected'),
    ('reused SKIPPED_UNSUPPORTED','protected')])
def test_reused_video_original_copy_is_still_protected(reason,category):
    result={'dry_run':False,'exit_code':0,'components':{'video':{'count':1,'orig_size':100,
        'new_size':100,'rows':[{'source_path':'a.mp4','status':'SKIPPED_COMPLETE',
                             'reason':reason,'source_size':100,'output_size':100}]}}}
    view=c.present_result(result)
    assert view['counts'][category]==1
    assert view['counts']['success' if category=='protected' else 'protected']==0


def test_broken_image_error_gives_a_japanese_next_step():
    result={'dry_run':False,'exit_code':1,'components':{'image':{'count':0,'rows':[
        {'source_path':'bad.png','action':'ERROR',
         'error':"UnidentifiedImageError: cannot identify image file 'private/path'"}]}}}
    message=c.present_result(result)['rows'][0]['message']
    assert '読み込めません' in message and '形式' in message
    assert 'private/path' not in message


def test_real_prepared_image_run_reuses_and_rejects_changed_output(tmp_path):
    if not (c.ROOT/'media-shrink-tool/.venv').is_dir():
        pytest.skip('prepared processor environment unavailable')
    root=tmp_path/'日本語 入力'; root.mkdir()
    source=root/'写真[1].png'
    rng=random.Random(1)
    def chunk(kind,data):
        return struct.pack('!I',len(data))+kind+data+struct.pack('!I',zlib.crc32(kind+data))
    pixels=b''.join(b'\x00'+rng.randbytes(600*3) for _ in range(400))
    source.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('!IIBBBBB',600,400,8,2,0,0,0))
        +chunk(b'IDAT',zlib.compress(pixels))+chunk(b'IEND',b''))
    (root/'ignored.mp4').write_bytes(b'unselected video')
    (root/'ignored.xlsx').write_bytes(b'unselected Excel')
    source_sha=hashlib.sha256(source.read_bytes()).hexdigest()
    output=tmp_path/'out'
    request=c.Request(str(root),str(output))
    controller=c.Controller()
    try:
        plan=c.inspect_request(request)
        assert plan['counts']=={'pdf':0,'image':1,'excel':0,'video':0}
        assert controller.start(request,dry_run=True)
        controller.future.result(30)
        assert controller.snapshot()['result']['exit_code']==0
        assert not output.exists() and controller.output_to_open() is None
        assert controller.start(request)
        controller.future.result(30)
        result=controller.snapshot()['result']
        assert result['exit_code']==0
        assert c.present_result(result)['counts']['success']==1
        assert controller.output_to_open()==output
        assert not (output/'ignored.mp4').exists() and not (output/'ignored.xlsx').exists()
        assert hashlib.sha256(source.read_bytes()).hexdigest()==source_sha
        assert controller.start(request)
        controller.future.result(30)
        assert controller.snapshot()['result']['components']['image']['rows'][0]['action']=='SKIPPED_COMPLETE'
        target=Path(result['components']['image']['rows'][0]['output_path'])
        target.write_bytes(b'changed since validation')
        assert controller.output_to_open() is None
    finally:
        controller.close()


def test_close_waits_for_started_job(tmp_path):
    entered,release,closed=threading.Event(),threading.Event(),threading.Event()
    def execute(*args,**kwargs):
        entered.set(); assert release.wait(5)
        return 1
    controller=c.Controller(execute=execute)
    assert controller.start(c.Request(str(tmp_path)))
    assert entered.wait(5)
    def close():
        controller.close();closed.set()
    thread=threading.Thread(target=close)
    thread.start()
    assert not closed.wait(.05)
    release.set(); thread.join(5)
    assert closed.is_set() and not controller.start(c.Request(str(tmp_path)))


@pytest.mark.parametrize('host,origin,allowed', [
    ('127.0.0.1:8090',None,True),('localhost:8090','http://localhost:8090',True),
    ('attacker:8090',None,False),('127.0.0.1:8090','https://evil.example',False),
    ('127.0.0.1:8090','null',False)])
def test_local_request_boundary(host,origin,allowed):
    assert c.local_request_allowed(host,origin,8090) is allowed
