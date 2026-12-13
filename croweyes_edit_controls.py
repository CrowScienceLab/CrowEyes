"""Context bar controls. Loaded only when opening an editing tool."""
import math
import tkinter as tk
from tkinter import ttk, colorchooser
from PIL import Image
from croweyes_annotation import EFFECTS, FONTS, SHAPES
from croweyes_editing import validate_size, mb_budget


def styles(v):
    t = v._theme()
    style = ttk.Style(v)
    v._edit_parameters.tk.call(v._edit_parameters._w,'configure','-style','Panel.TFrame')
    dark = t['bg']=='#202429'
    accent = '#1877b8' if dark else t['accent_button']
    for name,bg,fg in [('Edit',t['panel_alt'],t['fg']),('Commit',accent,'#ffffff')]:
        style.configure(name+'.TButton',background=bg,foreground=fg,font=('맑은 고딕',9,'bold'),
                        borderwidth=0,relief='flat',lightcolor=bg,darkcolor=bg,bordercolor=bg)
        style.map(name+'.TButton',background=[('active',t['button_active'] if name=='Edit' else t['accent_pressed'])],
                  relief=[('pressed','flat'),('!pressed','flat')])
    style.configure('Edit.TLabel',background=t['panel'],foreground=t['muted'],font=('맑은 고딕',9))
    style.configure('Edit.TCheckbutton',background=t['panel'],foreground=t['fg'],font=('맑은 고딕',9),padding=0)
    for kind in ('TEntry','TCombobox','TSpinbox'):
        style.configure('Edit.'+kind,fieldbackground=t['panel_alt'],background=t['button'],foreground=t['fg'],
                        arrowcolor=t['fg'],padding=(4,2),bordercolor=t['border'],lightcolor=t['panel_alt'],
                        darkcolor=t['panel_alt'],insertcolor=t['fg'])
        style.map('Edit.'+kind,fieldbackground=[('readonly',t['panel_alt'])],
                  foreground=[('readonly',t['fg'])],bordercolor=[('focus',accent)])
    style.configure('Edit.TSpinbox',padding=(3,1))
    style.configure('Edit.Horizontal.TScale',background=accent,troughcolor=t['panel_alt'],borderwidth=0,
                    lightcolor=accent,darkcolor=accent,sliderlength=16)


def recolor(v):
    styles(v)
    t = v._theme()
    frame = v._edit_parameters
    for child in frame.winfo_children()+frame._actions.winfo_children():
        if isinstance(child,tk.Canvas):
            child.configure(bg=t['panel'])
            child.itemconfigure('color',outline=t['border'])
        elif isinstance(child,tk.Checkbutton):
            child.configure(bg=t['button'],fg=t['fg'],selectcolor=t['select'],
                            activebackground=t['button_active'],activeforeground=t['fg'])
        if getattr(child,'_icon_name',None):
            child._icon = v._icons[child._icon_name]
            child.configure(image=child._icon)
    if v._text_box is not None:
        v._text_input.configure(bg=t['panel'],fg=t['fg'],insertbackground=t['fg'])
        for child in v._text_box.winfo_children():
            if isinstance(child,tk.Button) and child.cget('image'):
                child.configure(bg=t['button'],fg=t['fg'],image=v._icons['close'])
    layout_row(frame)


def style_controls(frame):
    # Bypass ttkbootstrap's name translation for the application theme.
    for child in frame.winfo_children():
        if hasattr(frame,'_viewport'):
            child.bind('<FocusIn>',lambda e:reveal(e.widget),add='+')
            child.bind('<MouseWheel>',frame._wheel)
        if getattr(child,'_icon',None):
            icons = frame.winfo_toplevel()._icons.images
            child._icon_name = next((k for k,img in icons.items() if img is child._icon),None)
        kind = child.winfo_class()
        if kind in ('TEntry','TSpinbox','TCombobox'):
            child.configure(font=('맑은 고딕',9))
        if kind in ('TEntry','TSpinbox','TCombobox','TCheckbutton','TLabel','TScale','TButton'):
            name = 'Commit' if getattr(child,'_primary',False) else 'Edit'
            if kind=='TScale':
                kind='Horizontal.TScale'
            child.tk.call(child._w,'configure','-style',name+'.'+kind)


def make_strip(v):
    """Clip the single row at the ends on small screens, keeping actions reachable."""
    strip = ttk.Frame(v._center_panel,style='Panel.TFrame',height=1)
    viewport = ttk.Frame(strip,style='Panel.TFrame')
    frame = ttk.Frame(viewport,style='Panel.TFrame')
    frame._resize_layout = False
    frame._offset = 0
    frame._viewport = viewport
    frame._strip = strip
    frame._actions = ttk.Frame(strip,style='Panel.TFrame')
    frame._arrows = []
    def wheel(event):
        if frame.winfo_width()>viewport.winfo_width() and event.delta:
            frame._offset += -96 if event.delta>0 else 96
            layout_row(frame)
            return 'break'
    frame._wheel = wheel
    for target in (frame,viewport,strip):
        target.bind('<MouseWheel>',wheel)
    def scroll(direction):
        page = max(64,viewport.winfo_width()-64)
        frame._offset += page*direction
        layout_row(frame)
    for direction,glyph in ((-1,'‹'),(1,'›')):
        arrow = ttk.Button(strip,text=glyph,width=2,padding=(1,1),command=lambda d=direction:scroll(d))
        frame._arrows.append(arrow)
    strip.bind('<Configure>',lambda e:layout_row(frame))
    return frame


def reveal(child):
    frame = child.master
    left = child.winfo_x()
    right = left+child.winfo_width()
    size = frame._viewport.winfo_width()
    if left<frame._offset or right>frame._offset+size:
        frame._offset = max(0,left-8)
        layout_row(frame)


def layout_row(frame):
    widgets = frame.winfo_children()
    strip = frame._strip
    width = strip.winfo_width()
    if not widgets or width<16:
        return
    actions = frame._actions
    width -= actions.winfo_reqwidth()+4
    compact = width<1250
    gap = 2 if compact else 4
    if getattr(frame,'_compact',None)!=compact:
        frame._compact = compact
        for child in widgets:
            if child is widgets[0] and child.cget('image'):
                child.tk.call(child._w,'configure','-compound','none' if compact else 'left')
            if isinstance(child,ttk.Label):
                child.tk.call(child._w,'configure','-padding',(1,1) if compact else (3,2),
                              '-font',('맑은 고딕',8 if compact else 9))
                if getattr(child,'_ratio_label',False):
                    child.configure(text='' if compact else '배율')
            if getattr(child,'_lock_ratio',False):
                child.configure(text='비율' if compact else '비율 유지')
            if isinstance(child,ttk.Spinbox):
                child.tk.call(child._w,'configure','-font',('맑은 고딕',8 if compact else 9))
            if isinstance(child,ttk.Button) and not child.cget('image'):
                child.tk.call(child._w,'configure','-padding',(2 if compact else 7,3))
    natural = sum(c.winfo_reqwidth()+gap for c in widgets)+12-gap
    if compact and natural>width and frame._resize_layout:
        gap = 1
        natural = sum(c.winfo_reqwidth()+gap for c in widgets)+12-gap
    height = max(actions.winfo_reqheight(),*(c.winfo_reqheight() for c in widgets))+8
    actions.place(x=width,y=(height-actions.winfo_reqheight())//2)
    side = 30 if natural>width else 0
    visible = max(1,width-2*side)
    total = max(natural,visible)
    frame._offset = min(max(frame._offset,0),total-visible)
    strip.configure(height=height)
    frame._viewport.place(x=side,y=0,width=visible,height=height)
    frame.place(x=-frame._offset,y=0,width=total,height=height)
    for i,arrow in enumerate(frame._arrows):
        if side:
            arrow.place(x=(width-side)*i,y=3,width=side,height=height-6)
            arrow.state(['disabled' if frame._offset==i*(total-visible) else '!disabled'])
        else:
            arrow.place_forget()
    x = 6
    extra = total-natural
    stretch = next((c for c in widgets if getattr(c,'_stretch',False)),None)
    grow = min(330,extra) if stretch else 0
    gaps = sum(getattr(c,'_start_group',True) for c in widgets)
    spacing = min(10,(extra-grow)//max(1,gaps))
    for child in widgets:
        if x>6 and getattr(child,'_start_group',True):
            x += spacing
        w = child.winfo_reqwidth()+(grow if child is stretch else 0)
        child.place(x=x,y=(height-child.winfo_reqheight())//2,width=w,height=child.winfo_reqheight())
        x += w+gap


def mb_from_position(pos):
    pos = min(1.0,max(0.0,float(pos)))
    if pos<.01:
        return 0.0
    return round(10 ** (-2+3*(pos-.01)/.99),2)


def position_from_mb(mb):
    return 0 if mb<=0 else max(.01,min(1,.01+.99*(math.log10(mb)+2)/3))


def together(*widgets):
    for widget in widgets[1:]:
        widget._start_group = False


def button(frame,text,command,icon=None,primary=False):
    kwargs = dict(image=icon,compound='left') if icon else {}
    widget = ttk.Button(frame,text=text,command=command,padding=(7,3),width=0,**kwargs)
    if icon:
        widget._icon = icon
        owner = frame.winfo_toplevel()
        widget.configure(compound='none',padding=(4,2))
        owner._icon_tip(widget,text)
    if not hasattr(frame,'_viewport'):
        widget.pack(side='left',padx=2)
    widget._primary = primary
    return widget


def label(frame,text,icon=None):
    kwargs = dict(image=icon,compound='left') if icon else {}
    widget = ttk.Label(frame,text=text,style='Section.TLabel',padding=(3,2),**kwargs)
    widget._icon = icon
    return widget


def rotation_controls(v,frame):
    from PIL import ImageTk
    if v.display_image is None:
        label(frame,'먼저 사진을 열어 주세요.')
        return
    original = v.display_image
    angle = v._angle_entry = tk.StringVar(value='0')
    preview = original.resize(tuple(max(1,round(a*min(1,1200/max(original.size)))) for a in original.size),
                              Image.Resampling.BILINEAR)
    pending = None
    def value():
        n = float(angle.get())
        if not -180<=n<=180:
            raise ValueError('−180°에서 180° 사이의 값을 입력하세요.')
        return round(n,2)
    def show():
        nonlocal pending
        pending = None
        if original is not v.display_image or v._edit_tool!='회전' or v._refresh_rotation is not queue:
            return
        try:
            n = value()
        except ValueError:
            return
        v._clear_rotation_preview()
        if n:
            layer = preview.rotate(-n,expand=True,resample=Image.Resampling.BILINEAR)
            layer.thumbnail((max(1,v.canvas.winfo_width()-16),max(1,v.canvas.winfo_height()-16)))
            v._rotation_preview = ImageTk.PhotoImage(layer,master=v)
            v.canvas.itemconfigure('display_image',state='hidden')
            v.canvas.create_image(v.canvas.winfo_width()/2,v.canvas.winfo_height()/2,
                                  image=v._rotation_preview,tags='angle-preview')
    def queue(*_):
        nonlocal pending
        if v._refresh_rotation is not queue:
            return
        if v.display_image is not original:
            v.end_edit_tool()
            return
        try:
            slider.configure(value=value())
        except ValueError:
            v._clear_rotation_preview()
            return
        if pending is None:
            pending = v.after(35,show)
    def apply():
        try:
            n = value()
            if v.display_image is not original:
                raise ValueError('사진이 변경되었습니다. 회전 도구를 다시 열어 주세요.')
            if n and (n+v.rotation)%90:
                c,s = abs(math.cos(math.radians(n+v.rotation))),abs(math.sin(math.radians(n+v.rotation)))
                w,h = v.pil_image.size
                if (c*w+s*h+2)*(s*w+c*h+2)>80_000_000:
                    raise ValueError('회전 결과가 너무 큽니다. 이미지 크기를 먼저 줄여 주세요.')
            v.end_edit_tool()
            if n:
                v.rotate(n)
        except (ValueError,MemoryError,OSError) as exc:
            v.status.configure(text=str(exc))
    slider = ttk.Scale(frame,from_=-180,to=180,length=195,command=lambda n:angle.set(f'{float(n):.2f}'))
    entry = ttk.Spinbox(frame,textvariable=angle,from_=-180,to=180,increment=.01,width=7)
    slider._stretch = True
    together(slider,entry,label(frame,'°'))
    entry.bind('<Return>',lambda e:apply())
    angle.trace_add('write',queue)
    button(frame,'초기화',lambda:angle.set('0'))
    button(frame._actions,'적용',apply,primary=True)
    v._refresh_rotation = queue
    v.status.configure(text='슬라이더로 미리 보기 · 각도 직접 입력 · Enter로 적용')


def resize_controls(v,frame):
    ow,oh = v.display_image.size if v.display_image else (1,1)
    width,height = tk.StringVar(value=ow),tk.StringVar(value=oh)
    percent,mb = tk.StringVar(value='100'),tk.StringVar(value='0')
    lock = tk.BooleanVar(value=True)
    busy = False

    def sync(origin):
        nonlocal busy
        if busy:
            return
        busy = True
        try:
            value = float(origin.get())
            if not 0<value<=1e7:
                return
            if origin is percent:
                width.set(max(1,round(ow*value/100)))
                height.set(max(1,round(oh*value/100)))
            elif lock.get():
                scale = value/(ow if origin is width else oh)
                (height if origin is width else width).set(max(1,round((oh if origin is width else ow)*scale)))
                percent.set(f'{scale*100:.3f}'.rstrip('0').rstrip('.'))
            else:
                percent.set('')
        except (ValueError,OverflowError):
            pass
        finally:
            busy = False

    together(ttk.Spinbox(frame,textvariable=width,width=5,from_=1,to=32768),label(frame,'×'),
             ttk.Spinbox(frame,textvariable=height,width=5,from_=1,to=32768),label(frame,'px'),
             ratio_lock := ttk.Checkbutton(frame,text='비율 유지',variable=lock,command=lambda:sync(width)))
    ratio_lock._lock_ratio = True
    ratio_label = label(frame,'배율')
    ratio_label._ratio_label = True
    together(ratio_label,ttk.Spinbox(frame,textvariable=percent,width=4,from_=.01,to=1e7,increment=1),label(frame,'%'))
    for var in (width,height,percent):
        var.trace_add('write',lambda *_,var=var:sync(var))
    presets = [button(frame,f'{n}%',lambda n=n:percent.set(n)) for n in (70,50,35)]
    together(*presets)
    def mark_preset(*_):
        for widget,n in zip(presets,(70,50,35)):
            widget.tk.call(widget._w,'configure','-style','Commit.TButton' if percent.get()==str(n) else 'Edit.TButton')
    percent.trace_add('write',mark_preset)
    limit = label(frame,'그림 최대 용량')
    slider = ttk.Scale(frame,from_=0,to=1,length=64,
                       command=lambda pos:mb.set(f'{mb_from_position(pos):.2f}'))
    slider._stretch = True
    entry = ttk.Spinbox(frame,textvariable=mb,width=5,from_=0,to=10,increment=.01,format='%.2f')
    together(limit,slider,entry,label(frame,'MB'))
    def reflect(*_):
        try:
            val = float(mb.get())
            if math.isfinite(val) and val>=0:
                slider.configure(value=position_from_mb(val))
        except ValueError:
            pass
    mb.trace_add('write',reflect)
    v.status.configure(text='가로 × 세로 픽셀 · 그림 최대 용량 0 MB는 제한 없음')

    def save():
        if v.display_image is None or v.display_image.size!=(ow,oh):
            v.status.configure(text='이미지가 바뀌었습니다. 크기 도구를 다시 열어 주세요.')
            return
        try:
            w,h = validate_size(int(width.get()),int(height.get()))
            if lock.get() and (not 0<float(percent.get())<=1e7):
                raise ValueError('배율을 확인하세요.')
            value = float(mb.get())
            if not 0<=value<=10:
                raise ValueError('그림 최대 용량은 0~10 MB입니다.')
            mb_budget(value)
            source = v.display_image
            if (w,h)!=source.size:
                source = source.resize((w,h),Image.Resampling.LANCZOS)
            v.quality_dialog(image=source,target_mb=value)
        except (ValueError,OverflowError,OSError,MemoryError) as exc:
            v.status.configure(text=f'크기·용량 입력 확인 · {exc}')
    button(frame._actions,'저장',save,v._icons['save'],primary=True)


def draw_controls(v,frame,tool):
    v._draw_kind = tk.StringVar(value='화살표' if tool=='도형' else tool)
    v._draw_color = tk.StringVar(value='#facc15' if tool=='형광펜' else '#ef4444')
    v._draw_text = tk.StringVar()
    v._font_name = tk.StringVar(value='맑은 고딕')
    v._font_size = tk.StringVar(value='36')
    v._effects = {k:tk.BooleanVar() for k in EFFECTS}
    v._filled = tk.BooleanVar()
    v._transparency = tk.StringVar(value='60' if tool=='형광펜' else '0')
    v._stroke = tk.StringVar(value={'형광펜':'24','모자이크':'12'}.get(tool,'4'))
    if tool=='선택':
        v.status.configure(text='드래그로 이동 · 모서리로 크기 조절 · 파란 원으로 회전')
        for name,action in [('↶ 15°','left'),('↷ 15°','right'),('좌우','mirror'),
                            ('상하','flip'),('−','shrink'),('＋','grow'),('복제','copy'),
                            ('앞으로','front'),('뒤로','back'),('수정','edit'),('삭제','delete')]:
            icon = {'edit':'edit_mark','delete':'delete','copy':'copy','mirror':'flip_h','flip':'flip_v'}.get(action)
            control = button(frame,name,lambda a=action:v._change_mark(a),v._icons[icon] if icon else None,action=='edit')

        return
    button(frame,'선택',lambda:v.select_edit_tool('선택'),v._icons['select_mark'])
    if tool=='텍스트':
        family = ttk.Combobox(frame,textvariable=v._font_name,values=tuple(FONTS),state='readonly',width=12)
        together(family,ttk.Spinbox(frame,textvariable=v._font_size,from_=4,to=512,width=4),label(frame,'px'))
        import sys
        tip = sys.modules[v.__class__.__module__].ToolTip
        effects = []
        for (name,var),symbol,style in zip(v._effects.items(),('B','I','U','외곽','그림자'),
                                            ('bold','italic','underline','normal','normal')):
            theme = v._theme()
            toggle = tk.Checkbutton(frame,indicatoron=False,text=symbol,variable=var,
                        font=('맑은 고딕',9,style),width=max(2,len(symbol)*2),relief='flat',
                        activebackground=theme['button_active'],activeforeground=theme['fg'],cursor='hand2')
            toggle.configure(bg=theme['button'],fg=theme['fg'],selectcolor=theme['select'],
                             relief='flat',bd=1,padx=1,pady=1)
            tip(toggle,name)
            effects.append(toggle)
        together(*effects)
    else:
        if tool=='도형':
            picker = ttk.Combobox(frame,textvariable=v._draw_kind,values=SHAPES,state='readonly',width=11)
            def select_shape(event):
                v._cancel_pointer()
                kind = v._draw_kind.get()
                v._stroke.set(24 if kind=='지우개' else 4)
                v.status.configure(text={'꺾은선':'꼭짓점을 차례로 클릭 · Enter로 마침 · Esc로 취소',
                                         '지우개':'주석을 지워 원본을 드러냅니다. 모자이크도 지워집니다.'}.get(
                                         kind,'Shift · 정비율 도형 또는 직선'))
            picker.bind('<<ComboboxSelected>>',select_shape)
            ttk.Checkbutton(frame,text='채우기',variable=v._filled)
        if tool=='모자이크':
            ttk.Combobox(frame,textvariable=v._draw_kind,values=('모자이크','흐림','모자이크 펜','흐림 펜'),state='readonly',width=11)
        together(label(frame,'굵기' if tool!='모자이크' else '강도'),
                 ttk.Spinbox(frame,textvariable=v._stroke,from_=1,to=256,width=4))
    if tool!='모자이크':
        def pick():
            color = colorchooser.askcolor(color=v._draw_color.get(),parent=v)[1]
            if color:
                v._draw_color.set(color)
        colors = [label(frame,'색상')]

        def dot(code,custom=False):
            size = 27 if custom else 19
            chip = tk.Canvas(frame,width=size,height=size,bd=0,highlightthickness=0,cursor='hand2')
            chip.configure(bg=v._theme()['panel'])
            chip.create_oval(2,2,size-2,size-2,fill=code,outline=v._theme()['border'],tags='color')
            if custom:
                chip.create_text(size/2,size/2,text='+',fill='white',font=('Segoe UI',10,'bold'),tags='plus')
            chip.bind('<Button-1>',lambda e:pick() if custom else v._draw_color.set(code))
            colors.append(chip)
            return chip
        swatch = dot(v._draw_color.get(),True)
        def paint(*_):
            color = v._draw_color.get()
            swatch.itemconfigure('color',fill=color)
            rgb = v.winfo_rgb(color)
            swatch.itemconfigure('plus',fill='#111111' if sum(rgb)>105000 else 'white')
        v._draw_color.trace_add('write',paint)
        paint()
        for code in ('#ef4444','#facc15','#19ba8b','#3296ff','#ffffff','#17191e'):
            dot(code)
        together(*colors)
        together(label(frame,'투명도'),ttk.Spinbox(frame,textvariable=v._transparency,from_=0,to=100,width=4),
                 label(frame,'%'))
    if v._editing is not None:
        button(frame._actions,'변경 적용',v._apply_style,v._icons['edit_mark'],primary=True)
    elif tool=='텍스트':
        v.status.configure(text='사진을 클릭해 글자 입력 · Enter로 적용 · Esc로 취소')
    elif tool!='모자이크':
        v.status.configure(text='Shift를 누른 채 그리면 정비율 도형 또는 직선이 됩니다.')
