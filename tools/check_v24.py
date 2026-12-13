"""Pixel checks for CrowEyes 2.4 editing."""
from PIL import Image
from croweyes_annotation import render

base = Image.new('RGB', (200, 140), 'white')
ellipse = render(base, [('타원',(10,10,90,90),'#ff0000','')])
assert ellipse.getpixel((10,10))[:3] == (255,255,255), 'ellipse corner painted'
assert ellipse.getpixel((50,10))[:3] == (255,0,0)

from croweyes_annotation import SHAPES, Mark, EFFECTS, lettering
from croweyes_workflows import encode
for k in SHAPES:
    op = Mark(k,(20,20,105,95),'#2266ff','1',filled=True)
    out = render(base,[op])
    if k=='지우개':
        block = Mark('사각형',(0,0,160,110),'#ff0000',filled=True)
        out = render(base,[block,op])
        assert out.getpixel((20,20))[:3]==(255,255,255)
        assert out.getpixel((20,70))[:3]==(255,0,0)
    else:
        assert out.convert('RGB').tobytes()!=base.tobytes(), k
    render(base,[op._replace(mirror=True,flip=True,angle=15)])
op = Mark('텍스트',(0,0,100,60),'#ee5544','한글 24')
for name in EFFECTS:
    assert lettering(op).tobytes()!=lettering(op._replace(effects=(name,))).tobytes()
assert base.getpixel((50,10))==(255,255,255)
noise=Image.effect_noise((480,320),80).convert('RGB')
assert len(encode(noise,'.jpg',95,40))<=40960
assert encode(noise,'.jpg',90,1024)==encode(noise,'.jpg',90)
print('PASS shape pixels, styles and compression')
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import sys,time
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
folder=ROOT/'tmp/v24/fixture';folder.mkdir(parents=True,exist_ok=True)
for i in range(3):
    image=Image.new('RGB',(640,400),'#2266aa');draw=ImageDraw.Draw(image)
    for x in range(0,640,8):
        for y in range(0,400,8):draw.rectangle((x,y,x+7,y+7),fill=(x%256,y%256,(x+y)%256))
    image.save(folder/f'photo-{i}.png')
spec=importlib.util.spec_from_file_location('inline_test',ROOT/'CrowEyes_Image_Viewer_2.0.py')
module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
module.load_settings=lambda:{**module.DEFAULT_SETTINGS,'auto_check_updates':False,'auto_register_associations':False,'window_geometry':'1280x850'}
module.save_settings=lambda values:None
module.CrowEyes20._auto_register_file_associations=lambda self:None
viewer=module.CrowEyes20(str(folder/'photo-0.png'));errors=[]
viewer.report_callback_exception=lambda *args:errors.append(str(args))
def pump(ms=150):
    end=time.monotonic()+ms/1000
    while time.monotonic()<end:viewer.update();time.sleep(.01)
pump(1000);assert viewer.display_image is not None
import math
v=viewer
def tool(name):
    v.select_edit_tool(name)
    pump(100)
    assert not errors, errors
    for child in v._edit_parameters.winfo_children():
        assert child.winfo_ismapped(),child
        assert child.winfo_x()+child.winfo_width()<=v._edit_parameters.winfo_width()
        assert child.winfo_y()+child.winfo_height()<=v._edit_parameters.winfo_height()
def drag(start,end,middle=None,shift=False):
    for event,point in [('<ButtonPress-1>',start),('<B1-Motion>',middle or end),('<ButtonRelease-1>',end)]:
        v.canvas.event_generate(event,x=round(point[0]),y=round(point[1]),state=(1 if shift else 0)|(256 if 'Motion' in event else 0))
    pump(45)
    assert not errors,errors
def center():
    return v.canvas.winfo_width()//2,v.canvas.winfo_height()//2
tool('도형')
x,y=center()
for k in ('직선','타원','사각형','오각형'):
    v._draw_kind.set(k)
    v._filled.set(True)
    drag((x-100,y-45),(x+50,y-45 if k=='직선' else y+60),shift=True)
    op=v._annotation_ops[-1]
    assert op.kind==k,(k,op,v._edit_tool,v.status.cget("text"))
    if k!='직선':
        a,b,c,d=op.box
        assert abs(c-a-d+b)<.01
v._draw_kind.set('꺾은선')
for pt in ((x-50,y),(x,y-50),(x+50,y)):
    drag(pt,pt)
v._finish_polyline(None)
assert len(v._active().points)==3
for k in ('모자이크 펜','흐림 펜'):
    tool('모자이크')
    v._draw_kind.set(k)
    x,y=center()
    before=v.display_image.tobytes()
    drag((x-60,y),(x+60,y),(x,y-50))
    assert v._active().kind==k and before!=v.display_image.tobytes()
tool('형광펜')
x,y=center()
for shift in (False,True):
    drag((x-60,y),(x+60,y),(x,y-50),shift)
    op=v._annotation_ops[-1]
    assert len(op.points)==(2 if shift else 3),op
    if not shift:
        assert op.points[1][1]==0
tool('텍스트')
drag(center(),center())
assert v._text_input.winfo_ismapped()
v._text_input.insert(0,'CrowEyes 한글')
for var in v._effects.values():
    var.set(True)
v._finish_text()
op=v._annotation_ops[-1]
assert op.text=='CrowEyes 한글' and op.effects==EFFECTS
tool('선택')
assert v.canvas.find_withtag('handles')
x,y,r,b=v._box_on_screen(op)
drag(((x+r)/2,y-21),(r,(y+b)/2),shift=True)
assert v._active().angle==90,v._active()
v._change_mark('rotate')
v._change_mark('rotate')
v._change_mark('rotate')
x,y,r,b=v._box_on_screen(op)
drag((x+10,y+10),(x+20,y+20))
assert v._active().box!=op.box
x,y,r,b=v._box_on_screen(v._active())
drag((r,b),(r+20,b+10))
assert v._active().box[2]-v._active().box[0]>op.box[2]-op.box[0]
for action in ('rotate','mirror','flip','grow','shrink','copy','delete'):
    old=v._state()
    v._change_mark(action)
    assert old!=v._state(),action
    if action=='delete':
        v.undo_edit()
        assert old==v._state()
        v.redo_edit()
v._selected=len(v._annotation_ops)-1
v._change_mark('edit')
pump()
v._draw_text.set('수정')
v._apply_style()
pump()
assert v._active().text=='수정'
for i in range(4):
    v.rotate(90)
    v.toggle_flip_h()
    pump(80)
    a,b=v._screen(181,202)
    pt=v._source_point(SimpleNamespace(x=a,y=b))
    assert math.dist(pt,(181,202))<.01
tool('크기·비율')
children=v._edit_parameters.winfo_children()+v._edit_parameters._actions.winfo_children()
def press(name):
    next(c for c in children if isinstance(c,module.ttk.Button) and c.cget('text')==name).invoke()
sizes=[]
v.quality_dialog=lambda image,target_mb:sizes.append((image.size,target_mb))
for n in (70,50,35):
    press(f'{n}%')
    press('저장')
    assert sizes[-1]==((round(640*n/100),round(400*n/100)),0),sizes
mb=[c for c in children if isinstance(c,module.ttk.Entry)][-1]
mb.delete(0,'end')
mb.insert(0,'1.5')
press('저장')
assert sizes[-1][1]==1.5,sizes
scale=next(c for c in children if isinstance(c,module.ttk.Scale))
from croweyes_edit_controls import position_from_mb, mb_from_position
assert mb_from_position(0)==0 and mb_from_position(1)==10 and mb_from_position(.505)==.32
scale.set(position_from_mb(2))
press('저장')
assert sizes[-1][1]==2,sizes
from unittest.mock import patch
from tempfile import TemporaryDirectory
del v.quality_dialog
scale.set(position_from_mb(.01))
press('저장')
pump()
dialog=next(c for c in v.winfo_children() if c.__class__.__name__=='EmbeddedDialog')
def descendants(w):
    for child in w.winfo_children():
        yield child
        yield from descendants(child)
save=next(c for c in descendants(dialog) if isinstance(c,module.ttk.Button) and c.cget('text')=='저장')
with TemporaryDirectory() as td:
    target=Path(td)/'copy.jpg'
    with patch('tkinter.filedialog.asksaveasfilename',return_value=str(target)):
        save.invoke()
        for _ in range(50):
            pump(60)
            if target.exists() and not v._tool_cancels:
                break
    assert target.exists() and target.stat().st_size<=10000,(errors,v.settings.get('export_preset'))
    with Image.open(target) as saved:
        assert saved.size==(224,140)
    print('PASS actual saved JPEG',target.stat().st_size)
assert 'target_mb' not in v.settings['export_preset']
dialog.destroy()
v.settings['export_preset']['target_mb']=.01
v.quality_dialog()
pump()
dialog=next(c for c in v.winfo_children() if c.__class__.__name__=='EmbeddedDialog')
limit=next(c for c in descendants(dialog) if isinstance(c,module.ttk.Spinbox))
fmt=next(c for c in descendants(dialog) if isinstance(c,module.ttk.Combobox))
assert float(limit.get())==0 and float(limit.cget('to'))==10
for suffix in ('.png','.bmp','.tiff'):
    fmt.set('.jpg')
    assert limit.instate(['!disabled'])
    limit.set('0.01')
    fmt.set(suffix)
    assert limit.instate(['disabled']) and float(limit.get())==0
assert all(c._croweyes_tooltip for c in descendants(dialog) if isinstance(c,module.ttk.Button) and c.cget('image'))
dialog.destroy()
v.geometry('800x600')
pump()
for name in ('텍스트','도형','선택','크기·비율','형광펜'):
    tool(name)
    assert v.canvas.winfo_height()>100,(name,v.canvas.winfo_height())
assert not errors,errors
v._on_close()
print('PASS Tk controls, Shift, path, object transforms, edits, history, zoom mapping, MB and presets')
