"""2.4 refresh: first-click selection, angle, inline text, themes."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import sys,time
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
folder=ROOT/'tmp/v24/refresh-fixture';folder.mkdir(parents=True,exist_ok=True)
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
    frame=v._edit_parameters
    assert frame.winfo_height()<65,(name,frame.winfo_height())
    for child in frame.winfo_children():
        assert abs(child.winfo_y()+child.winfo_height()/2-frame.winfo_height()/2)<=1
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
next(b for b in v._toolbar_buttons if b._croweyes_action=='copy').invoke()
pump(300)
assert v._region_copy_mode, 'first press lost on canvas resize'
copies=[]
v._copy_pil_to_windows_clipboard=lambda image:copies.append(image)
x,y=center()
offset=v.offset_x,v.offset_y
v.canvas.event_generate('<ButtonPress-1>',x=x-45,y=y-15)
v.canvas.event_generate('<B1-Motion>',x=x+90,y=y+30,state=256)
assert v.canvas.find_withtag('region_selection')
assert any('px' in v.canvas.itemcget(i,'text') for i in v.canvas.find_withtag('region_outline') if v.canvas.type(i)=='text')
v.canvas.event_generate('<ButtonRelease-1>',x=x+90,y=y+30)
pump()
assert len(copies)==1 and v.canvas.find_withtag('copy-confirmed') and offset==(v.offset_x,v.offset_y),errors
v._escape()
assert not v.canvas.find_withtag('copy-confirmed')
v.toggle_flip_h()
for key in ('z','y','l','r'):
    assert v._file_shortcut(SimpleNamespace(widget=v._top_search,keysym=key),v.undo_edit) is None
    v._top_search.focus_force()
    v._top_search.event_generate('<Control-'+key+'>')
    pump(30)
    assert v.flip_h and v.rotation==0
v.undo_edit()
tool('회전')
next(c for c in v._edit_parameters.winfo_children() if isinstance(c,module.ttk.Scale)).set(17.25)
pump()
assert float(v._angle_entry.get())==17.25 and v._rotation_preview
v.rotate(-90)
pump()
assert v._edit_tool is None and v._rotation_preview is None and not v.canvas.find_withtag('angle-preview')
v.undo_edit()
tool('회전')
v._angle_entry.set('27.25')
pump()
assert v._rotation_preview and v.rotation==0
next(c for c in v._edit_parameters._actions.winfo_children() if isinstance(c,module.ttk.Button) and c.cget('text')=='적용').invoke()
pump()
assert v.rotation==27.25 and v.display_image.width>640
for _ in range(2):
    for pt in ((101,143),(251,270),(501,201)):
        a,b=v._screen(*pt)
        assert math.dist(pt,v._source_point(SimpleNamespace(x=a,y=b)))<.01
    v.toggle_flip_h()
v.undo_edit()
v.undo_edit()
v.undo_edit()
assert v.rotation==0
v.redo_edit()
tool('텍스트')
drag(center(),center())
assert v._text_box.winfo_ismapped()
v._text_input.insert(0,'사진 위 입력')
v._transparency.set(30)
v._finish_text()
op=v._active()
assert op.opacity==70 and op.angle==-27.25 and op.text=='사진 위 입력'
tool('선택')
v._change_mark('edit')
pump()
assert v._text_input.get()==op.text and v._transparency.get()=='30'
x,y,r,b=v._box_on_screen(op)
assert abs(v._text_box.winfo_y()-y)<2
v.set_ui_theme('bright_sky_blue')
pump()
assert v._text_input.get()==op.text and v._text_input.cget('bg')==v._theme()['panel']
for c in v._edit_parameters.winfo_children():
    if isinstance(c,module.tk.Canvas):assert c.cget('bg')==v._theme()['panel']
    if isinstance(c,module.tk.Checkbutton):assert c.cget('selectcolor')==v._theme()['select']
v._font_size.set('72')
v._apply_style()
pump()
a=v._active()
assert all(abs(a.box[i]+a.box[i+2]-op.box[i]-op.box[i+2])<.001 for i in (0,1))
from croweyes_annotation import lettering
assert (255,255,255,255) in lettering(a._replace(color='#17191e',effects=('외곽선',))).get_flattened_data()
tool('도형')
v._draw_kind.set('지우개')
x,y=center()
v._pan_start(SimpleNamespace(x=x,y=y,state=0))
v._pan_move(SimpleNamespace(x=x+20,y=y+5,state=256))
assert v.canvas.itemcget('mark-preview','fill')=='#909090'
v._pan_move(SimpleNamespace(x=x+23,y=y+8,state=257))
assert v.canvas.type('mark-preview')=='image'
v._cancel_pointer()
from croweyes_annotation import SHAPES
assert '번호' not in SHAPES
for theme in ('bright_sky_blue','white_light_pink','croweyes_dark'):
    v.set_ui_theme(theme)
    v.geometry('800x600')
    pump()
    for name in ('크기·비율','텍스트','도형','형광펜','선택','회전'):
        tool(name)
        assert v.canvas.winfo_height()>90,(theme,name,v.canvas.winfo_height())
        f=v._edit_parameters
        assert f._actions.winfo_ismapped() and f._actions.winfo_x()+f._actions.winfo_width()<=f._strip.winfo_width()
        if f.winfo_width()>f._viewport.winfo_width():
            f.event_generate('<MouseWheel>',delta=-120)
            pump(25)
            assert f._offset>0
            assert f._arrows[1].winfo_ismapped()
            for _ in range(8):
                f._arrows[1].invoke()
                pump(12)
                if f._arrows[1].instate(['disabled']):
                    break
            assert f.winfo_width()-f._offset<=f._viewport.winfo_width()
    buttons=[b for b,_ in v._browser_menu_buttons]
    assert all(b.master==v._playlist_close_btn.master and b.winfo_ismapped() for b in buttons)
    v._playlist_count_var.set('1234장')
    for width in (180,160,215):
        v.paned.sashpos(0,width)
        pump(40)
        assert all(b.winfo_width()==b.winfo_reqwidth() and b._croweyes_tooltip for b in buttons)
        assert all(c.winfo_width()>=c.winfo_reqwidth() for c in buttons[0].master.winfo_children())
    assert buttons[0].winfo_x()<buttons[1].winfo_x()<v._playlist_close_btn.winfo_x()
tool('크기·비율')
spin=[c for c in v._edit_parameters.winfo_children() if isinstance(c,module.ttk.Spinbox)][-1]
assert int(v.style.lookup('Edit.TSpinbox','arrowsize'))==max(8,round(v.winfo_fpixels('9p'))-1)
for y,expect in [(6,.01),(spin.winfo_height()-6,0)]:
    for event in ('<ButtonPress-1>','<ButtonRelease-1>'):
        spin.event_generate(event,x=spin.winfo_width()-6,y=y)
    pump(20)
    assert float(spin.get())==expect,spin.get()
assert not errors,errors
v._on_close()
print('PASS region, arbitrary rotation, point mapping, inline text, transparency, 3 themes')
from unittest.mock import patch
from tempfile import TemporaryDirectory
from stamp_origin import make_receipt
assert make_receipt()==module.resource_path('assets','croweyes.origin').read_bytes().replace(b'\r\n',b'\n')
with TemporaryDirectory() as td, patch.object(module.messagebox,'showwarning') as warn:
    assert module.check_origin(None) and not warn.called
    path=Path(td)/'croweyes.origin'
    with patch.object(module,'resource_path',return_value=path):
        assert not module.check_origin(None)
        path.write_bytes(b'modified')
        assert not module.check_origin(None)
    with patch.object(module,'ORIGIN_MARK',None):
        assert not module.check_origin(None)
    assert warn.call_count==3
print('PASS original, missing, changed receipt and missing code marker')
