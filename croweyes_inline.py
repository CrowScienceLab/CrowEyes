"""Non-destructive object editing on the shared image canvas."""
import math
import tkinter as tk
from tkinter import ttk

ORIGIN_MARK = 'Crow Science Lab / CrowEyes / CE-24-6AD8E39B'
DRAW = ('도형','텍스트','형광펜','모자이크','선택')


class InlineEditorMixin:
    def __init__(self,*args,**kwargs):
        self._text_box = self._rotation_preview = self._refresh_rotation = None
        self._annotation_ops = []
        self._annotation_source = None
        self._edit_tool = self._selected = self._editing = None
        self._polyline = []
        self._draw_start = self._ghost_image = None
        super().__init__(*args,**kwargs)

    def _build_ui(self):
        super()._build_ui()
        self._edit_parameters = None
        self.canvas.grid_configure(row=1)
        self._center_panel.rowconfigure(0,weight=0)
        self._center_panel.rowconfigure(1,weight=1)
        self.canvas.bind('<Double-Button-1>',lambda e:self._pan_start(e) if self._edit_tool in DRAW else self.toggle_animation())
        self.canvas.bind('<Return>',self._finish_polyline)
        self.canvas.bind('<Delete>',self._delete_mark_key)
        self.canvas.bind('<Escape>',self._cancel_pointer)

    def _file_shortcut(self,event,command):
        if self._edit_tool in DRAW and event.keysym=='Delete':
            if isinstance(event.widget,(tk.Entry,tk.Text,ttk.Entry,ttk.Spinbox,ttk.Combobox)):
                return None
            return self._delete_mark_key(event)
        return super()._file_shortcut(event,command)

    def _delete_mark_key(self,event):
        if self._edit_tool in DRAW:
            if self._edit_tool=='선택':
                self._change_mark('delete')
            return 'break'

    def _cancel_pointer(self,event=None):
        self._close_text_box()
        self._polyline = []
        self._draw_start = self._ghost_image = None
        self.canvas.delete('mark-preview','polyline')
        if event and self._edit_tool in DRAW:
            self._selected = None
            self.canvas.delete('handles')
            return 'break'

    def _state(self):
        return (*super()._state(),tuple(self._annotation_ops))

    def _restore_state(self,state):
        self._selected = self._editing = None
        self._cancel_pointer()
        self._annotation_ops = list(state[5]) if len(state)>5 else []
        super()._restore_state(state[:5])

    def _apply_current_transforms(self,image):
        source = str(self.source_path)
        if getattr(self,'_edit_tool',None)=='회전' and self._refresh_rotation is not None:
            self.end_edit_tool()
        if source!=self._annotation_source:
            if getattr(self,'_edit_tool',None) in ('회전','크기·비율'):
                self.end_edit_tool()
            if getattr(self,'_text_box',None) is not None:
                self._close_text_box()
            self._annotation_source = source
            self._annotation_ops = []
            self._polyline = []
            self._selected = self._editing = self._draw_start = None
            self._undo_states.clear()
            self._redo_states.clear()
        if self._annotation_ops:
            from croweyes_annotation import render
            image = render(image,self._annotation_ops)
        return super()._apply_current_transforms(image)

    def annotation_dialog(self):
        self.select_edit_tool('도형')

    def show_resize_dialog(self):
        self.select_edit_tool('크기·비율')

    def select_edit_tool(self,tool,editing=None):
        from croweyes_edit_controls import make_strip,layout_row,button,label,resize_controls,draw_controls,rotation_controls,styles,style_controls
        self._clear_rotation_preview()
        self._refresh_rotation = None
        if self._workspace_mode!='editor':
            self.set_workspace('editor')
        self._interrupt_slideshow()
        if self.anim_playing:
            self.toggle_animation()
        if self._region_copy_mode:
            self._cancel_region_copy()
        self._cancel_pointer()
        self.canvas.delete('handles')
        self._editing = editing
        self.canvas.delete('copy-confirmed')
        self._edit_tool = tool = '도형' if tool=='주석' else tool
        if self._edit_parameters is None:
            self._edit_parameters = make_strip(self)
        styles(self)
        frame = self._edit_parameters
        frame._resize_layout = tool=='크기·비율'
        frame._offset = 0
        frame._compact = None
        for child in frame.winfo_children()+frame._actions.winfo_children():
            child.destroy()
        frame._strip.grid(row=0,column=0,sticky='ew')
        self.canvas.configure(cursor='crosshair' if tool in DRAW[:-1] else 'arrow')
        icon = {'도형':'annotation','회전':'rotate_right','텍스트':'text_mark','선택':'select_mark',
                '형광펜':'highlight','크기·비율':'resize','모자이크':'mosaic','밝기·대비':'adjust'}.get(tool)
        label(frame,tool,self._icons[icon] if icon else None)
        if tool in DRAW:
            draw_controls(self,frame,tool)
        elif tool=='밝기·대비':
            for name,var in [('밝기',self.bright_var),('대비',self.contrast_var)]:
                label(frame,name)
                ttk.Scale(frame,from_=.2,to=2,variable=var,command=self._on_adjust,length=130)
        elif tool=='크기·비율':
            resize_controls(self,frame)
        elif tool=='회전':
            rotation_controls(self,frame)
        button(frame._actions,'닫기',self.end_edit_tool,self._icons['close'])
        style_controls(frame._actions)
        style_controls(frame)
        self._update_canvas_navigation_buttons()
        self.after_idle(lambda:layout_row(frame) if frame.winfo_exists() else None)
        self.canvas.focus_set()
        if tool=='선택':
            self._show_handles()

    def _clear_rotation_preview(self):
        if self._rotation_preview is not None:
            self.canvas.delete('angle-preview')
            self.canvas.itemconfigure('display_image',state='normal')
            self._rotation_preview = None

    def end_edit_tool(self):
        self._refresh_rotation = None
        self._clear_rotation_preview()
        if self._edit_parameters is not None:
            for widget in self._edit_parameters.winfo_children()+self._edit_parameters._actions.winfo_children():
                widget.destroy()
            self._edit_parameters._strip.grid_remove()
        self._edit_tool = self._editing = self._selected = None
        self._cancel_pointer()
        self.canvas.delete('handles')
        self._update_canvas_navigation_buttons()
        self.canvas.configure(cursor='arrow')

    def start_region_copy(self,*args,**kwargs):
        self.end_edit_tool()
        return super().start_region_copy(*args,**kwargs)

    def _mapping(self):
        # Use actual raster bounds, including the zoom memory cap and fallback.
        w,h = self.tk_image.width(),self.tk_image.height()
        x = self.canvas.winfo_width()/2+self.offset_x-w/2
        y = self.canvas.winfo_height()/2+self.offset_y-h/2
        return x,y,w/self.display_image.width,h/self.display_image.height

    def _source_point(self,event,clip=False):
        if self.display_image is None or self.pil_image is None or not self.tk_image:
            return None
        left,top,sx,sy = self._mapping()
        x,y = (event.x-left)/sx,(event.y-top)/sy
        w,h = self.pil_image.size
        dx,dy = self._turn_vector(x-self.display_image.width/2,y-self.display_image.height/2,-self.rotation)
        x,y = w/2+dx,h/2+dy
        if self.flip_h:
            x = w-x
        if self.flip_v:
            y = h-y
        if not clip and not (0<=x<=w and 0<=y<=h):
            return None
        return max(0,min(w,x)),max(0,min(h,y))

    def _screen(self,x,y):
        left,top,sx,sy = self._mapping()
        w,h = self.pil_image.size
        if self.flip_h:
            x = w-x
        if self.flip_v:
            y = h-y
        dx,dy = self._turn_vector(x-w/2,y-h/2,self.rotation)
        return left+(self.display_image.width/2+dx)*sx,top+(self.display_image.height/2+dy)*sy

    @staticmethod
    def _turn_vector(dx,dy,degrees):
        rad = math.radians(degrees)
        c,s = math.cos(rad),math.sin(rad)
        return c*dx-s*dy,s*dx+c*dy

    def _close_text_box(self):
        if self._text_box is not None:
            self._text_box.destroy()
            self._text_box = None

    def _open_text_box(self,point):
        self._close_text_box()
        self._text_anchor = point
        if self._editing is None:
            self._draw_text.set('')
        theme = self._theme()
        self._text_box = box = tk.Frame(self.canvas,bg='#359deb',padx=2,pady=2)
        self._text_input = entry = tk.Entry(box,textvariable=self._draw_text,relief='flat',
            bg=theme['panel'],fg=theme['fg'],insertbackground=theme['fg'],font=('맑은 고딕',11))
        entry.pack(side='left',fill='both',expand=True)
        tk.Button(box,text='✓',command=self._finish_text,bg='#176fae',fg='white',
                  relief='flat',cursor='hand2',width=3).pack(side='left')
        tk.Button(box,image=self._icons['close'],command=self._cancel_text,bg=theme['button'],fg=theme['fg'],
                  relief='flat',cursor='hand2',width=30).pack(side='left')
        entry.bind('<Return>',self._finish_text)
        entry.bind('<Escape>',self._cancel_text)
        self._place_text_box()
        entry.focus_set()
        entry.icursor('end')

    def _place_text_box(self):
        op = self._active() if self._editing is not None else None
        x,y = self._box_on_screen(op)[:2] if op else self._screen(*self._text_anchor)
        cw,ch = self.canvas.winfo_width(),self.canvas.winfo_height()
        width = min(350,max(100,cw-8))
        self._text_box.place(x=max(0,min(x,cw-width-4)),y=max(0,min(y,ch-48)),width=width)
        self._text_box.lift()

    def _cancel_text(self,event=None):
        self._close_text_box()
        self.canvas.focus_set()
        if self._editing is not None:
            self.select_edit_tool('선택')
        return 'break'

    def _finish_text(self,event=None):
        if self._editing is not None:
            self._apply_style()
            return 'break'
        try:
            from croweyes_annotation import lettering
            op = self._style_mark(())
            w,h = lettering(op).size
            x,y = self._text_anchor
            dx,dy = self._turn_vector(w/2,h/2,-self.rotation)
            x += -dx if self.flip_h else dx
            y += -dy if self.flip_v else dy
            op = op._replace(box=(x-w/2,y-h/2,x+w/2,y+h/2),
                angle=self.rotation if self.flip_h!=self.flip_v else -self.rotation,
                mirror=self.flip_h,flip=self.flip_v)
            if self._commit_marks([*self._annotation_ops,op],len(self._annotation_ops)):
                self._close_text_box()
                self.canvas.focus_set()
        except (ValueError,OSError,MemoryError,OverflowError) as exc:
            self.status.configure(text=str(exc))
        return 'break'

    def _style_mark(self,box):
        from croweyes_annotation import Mark
        try:
            s,size,opacity = int(self._stroke.get()),int(self._font_size.get()),100-int(self._transparency.get())
        except ValueError:
            raise ValueError('굵기·글자 크기·투명도에 숫자를 입력하세요.') from None
        if not 1<=s<=256 or not 0<=opacity<=100:
            raise ValueError('굵기 1~256, 투명도 0~100% 범위로 입력하세요.')
        kind = self._draw_kind.get()
        text = self._draw_text.get()
        return Mark(kind,box,self._draw_color.get(),text,width=s,filled=self._filled.get(),
                    size=size,font=self._font_name.get(),opacity=opacity,basis=self.pil_image.size,
                    effects=tuple(k for k,var in self._effects.items() if var.get()))

    def _new_mark(self,end,shift):
        from croweyes_annotation import INK,LINES,lettering
        x,y = self._draw_start
        a,b = end
        op = self._style_mark(())
        k = op.kind
        if k in INK+LINES:
            points = [self._draw_start,end] if shift or k in LINES else [*self._path,end]
            if len(points)==2 and points[0]==points[1] and k in LINES:
                return None
            xs,ys = zip(*points)
            x,y,a,b = min(xs),min(ys),max(xs),max(ys)
            op = op._replace(points=tuple(((u-x)/max(1,a-x),(v-y)/max(1,b-y)) for u,v in points))
        else:
            if shift:
                side = min(abs(a-x),abs(b-y))
                a,b = x+math.copysign(side,a-x),y+math.copysign(side,b-y)
            if min(abs(a-x),abs(b-y))<1:
                return None
        return op._replace(box=(min(x,a),min(y,b),max(x,a),max(y,b)))

    def _active(self):
        if self._selected is not None and self._selected<len(self._annotation_ops) and self.pil_image:
            return self._annotation_ops[self._selected].scaled(self.pil_image.size)

    def _box_on_screen(self,op):
        x,y,r,b = op.box
        rad = math.radians(self.rotation+(-op.angle if self.flip_h!=self.flip_v else op.angle))
        c,s = abs(math.cos(rad)),abs(math.sin(rad))
        w,h = (r-x)*c+(b-y)*s,(r-x)*s+(b-y)*c
        u,v = self._screen((x+r)/2,(y+b)/2)
        sx,sy = self._mapping()[2:]
        return u-w*sx/2,v-h*sy/2,u+w*sx/2,v+h*sy/2

    def _show_handles(self):
        self.canvas.delete('handles')
        if self._edit_tool!='선택' or not self.display_image:
            return
        op = self._active()
        if op is None:
            return
        x,y,r,b = self._box_on_screen(op)
        color = '#32b9ff'
        self.canvas.create_rectangle(x,y,r,b,outline=color,dash=(4,2),tags='handles')
        if op.kind not in ('흐림','모자이크'):
            cx = (x+r)/2
            self.canvas.create_line(cx,y,cx,y-21,fill=color,tags='handles')
            self.canvas.create_oval(cx-6,y-27,cx+6,y-15,fill=color,outline='white',tags='handles')
        for a,d in ((x,y),(r,y),(x,b),(r,b)):
            self.canvas.create_rectangle(a-4,d-4,a+4,d+4,fill='white',outline=color,tags='handles')

    def redraw(self):
        super().redraw()
        if getattr(self,'_text_box',None) is not None and self.display_image:
            self._place_text_box()
        if getattr(self,'_refresh_rotation',None):
            self._refresh_rotation()
        if getattr(self,'_edit_tool',None)=='선택':
            self._show_handles()
        if getattr(self,'_polyline',None) and self.display_image:
            self._show_polyline()

    def _commit_marks(self,items,index):
        previous = self._annotation_ops
        self._annotation_ops = items
        try:
            # Appending to an untransformed raster only needs the new mark.
            if (len(items)==len(previous)+1 and items[-1].kind!="지우개" and not self.rotation and not self.flip_h
                    and not self.flip_v and self.brightness==self.contrast==1
                    and self.display_image is not None and self.display_image.size==self.pil_image.size):
                from croweyes_annotation import render
                result = render(self.display_image,items[-1:])
            else:
                result = self._apply_current_transforms(self.pil_image)
        except (ValueError,OSError,OverflowError,MemoryError) as exc:
            self.status.configure(text=f'객체 적용 실패 · {exc}')
            return False
        finally:
            self._annotation_ops = previous
        self._record()
        self._annotation_ops = items
        self._selected = index
        self.display_image = result
        self.redraw()
        self._update_info()
        return True

    def _replace_mark(self,op):
        items = self._annotation_ops.copy()
        items[self._selected] = op
        return self._commit_marks(items,self._selected)

    def _edit_style(self,op):
        tool = {'흐림':'모자이크','모자이크 펜':'모자이크','흐림 펜':'모자이크'}.get(op.kind,op.kind if op.kind in DRAW else '도형')
        self.select_edit_tool(tool,editing=self._selected)
        for var,val in ((self._draw_kind,op.kind),(self._draw_text,op.text),(self._draw_color,op.color),
                        (self._font_name,op.font),(self._font_size,op.size),(self._stroke,op.width),
                        (self._transparency,100-op.opacity),(self._filled,op.filled)):
            var.set(val)
        for name,var in self._effects.items():
            var.set(name in op.effects)
        if op.kind=='텍스트':
            self._open_text_box(op.box[:2])

    def _apply_style(self):
        from croweyes_annotation import lettering,LINES,INK
        op = self._active()
        if op is None or self._editing!=self._selected:
            return
        try:
            new = self._style_mark(op.box)
            if new.kind!=op.kind and (new.kind in INK+LINES or op.kind in INK+LINES):
                raise ValueError('선과 펜은 같은 종류에서만 수정할 수 있습니다.')
            if new.kind=='텍스트':
                w,h = lettering(new).size
                ow,oh = lettering(op).size
                x,y,r,b = op.box
                cx,cy = (x+r)/2,(y+b)/2
                dx,dy = (r-x)*w/(2*ow),(b-y)*h/(2*oh)
                new = new._replace(box=(cx-dx,cy-dy,cx+dx,cy+dy))
            new = new._replace(points=op.points,angle=op.angle,mirror=op.mirror,flip=op.flip)
            if self._replace_mark(new):
                self.select_edit_tool('선택')
        except (ValueError,OSError,OverflowError) as exc:
            self.status.configure(text=str(exc))

    @staticmethod
    def _scale_mark(op,factor,cx,cy):
        return op._replace(box=tuple(o+(v-o)*factor for v,o in zip(op.box,(cx,cy,cx,cy))))

    def _change_mark(self,action):
        op = self._active()
        if op is None:
            self.status.configure(text='사진 위의 객체를 먼저 선택하세요.')
            return
        items = self._annotation_ops.copy()
        i = self._selected
        x,y,r,b = op.box
        if action=='edit':
            self._edit_style(op)
            return
        if action=='delete':
            items.pop(i)
            i = None
        elif action=='copy':
            items.append(op._replace(box=tuple(v+12 for v in op.box)))
            i = len(items)-1
        elif action in ('front','back'):
            items.pop(i)
            i = len(items) if action=='front' else 0
            items.insert(i,op)
        elif action in ('grow','shrink'):
            items[i] = self._scale_mark(op,1.2 if action=='grow' else 1/1.2,(x+r)/2,(y+b)/2)
        elif op.kind in ('모자이크','흐림'):
            self.status.configure(text='모자이크·흐림은 이동과 크기 변경을 지원합니다.')
            return
        elif action in ('mirror','flip'):
            offset = 2*self.rotation*(1 if self.flip_h!=self.flip_v else -1)
            items[i] = op._replace(angle=(offset-op.angle)%360,**{action:not getattr(op,action)})
        else:
            delta = {'left':-15,'right':15,'rotate':90}[action]
            items[i] = op._replace(angle=(op.angle+(-delta if self.flip_h!=self.flip_v else delta))%360)
        self._commit_marks(items,i)
        self.canvas.focus_set()

    def _pick(self,event):
        self._anchor = self._turn = None
        op = self._active()
        if op:
            x,y,r,b = self._box_on_screen(op)
            if op.kind not in ('흐림','모자이크') and math.hypot(event.x-(x+r)/2,event.y-y+21)<10:
                self._turn = ((x+r)/2,(y+b)/2)
                return
            for a,d in ((x,y),(r,y),(x,b),(r,b)):
                if math.hypot(event.x-a,event.y-d)<9:
                    self._anchor = (x+r-a,y+b-d)
                    self._handle = (a,d)
                    return
        self._selected = None
        for i in reversed(range(len(self._annotation_ops))):
            op = self._annotation_ops[i].scaled(self.pil_image.size)
            x,y,r,b = self._box_on_screen(op)
            if x-6<=event.x<=r+6 and y-6<=event.y<=b+6:
                self._selected = i
                break
        self._show_handles()

    def _drag_mark(self,event,end):
        op = self._active()
        if self._turn:
            x,y = self._turn
            angle = math.degrees(math.atan2(event.x-x,y-event.y))
            if getattr(event,'state',0)&1:
                angle = 15*round(angle/15)
            return op._replace(angle=(op.angle+(-angle if self.flip_h!=self.flip_v else angle))%360)
        if self._anchor:
            a,b = self._anchor
            factor = math.dist(self._anchor,(event.x,event.y))/max(1,math.dist(self._anchor,self._handle))
            x,y,r,d = op.box
            cx,cy = (x+r)/2,(y+d)/2
            u,v = self._screen(cx,cy)
            sx,sy = self._mapping()[2:]
            dx,dy = (a-u)/sx,(b-v)/sy
            dx,dy = self._turn_vector(dx,dy,-self.rotation)
            return self._scale_mark(op,max(.05,min(20,factor)),cx+(-dx if self.flip_h else dx),cy+(-dy if self.flip_v else dy))
        dx,dy = (a-b for a,b in zip(end,self._draw_start))
        return op._replace(box=tuple(v+offset for v,offset in zip(op.box,(dx,dy,dx,dy))))

    def _show_polyline(self):
        self.canvas.delete('polyline')
        points = [self._screen(*p) for p in self._polyline]
        if points:
            x,y = points[-1]
            self.canvas.create_oval(x-3,y-3,x+3,y+3,fill=self._draw_color.get(),tags='polyline')
        if len(points)>1:
            self.canvas.create_line(*points,fill=self._draw_color.get(),width=2,tags='polyline')

    def _finish_polyline(self,event):
        if not self._polyline:
            return
        if len(self._polyline)>1:
            self._draw_start = self._polyline[0]
            self._path = self._polyline[:-1]
            try:
                op = self._new_mark(self._polyline[-1],False)
                self._commit_marks([*self._annotation_ops,op],len(self._annotation_ops))
            except ValueError as exc:
                self.status.configure(text=str(exc))
        self._cancel_pointer()
        return 'break'

    def _pan_start(self,event):
        if self._edit_tool not in DRAW:
            if self._region_copy_mode or self._edit_tool!='회전':
                return super()._pan_start(event)
            return 'break'
        if self._edit_tool=='텍스트':
            point = self._source_point(event)
            if point is not None and self._editing is None:
                if self._text_box is not None and self._draw_text.get().strip():
                    self._finish_text()
                    if self._text_box is not None:
                        return 'break'
                self._open_text_box(point)
            return 'break'
        if self._edit_tool=='도형' and self._draw_kind.get()=='꺾은선' and self._editing is None:
            self.canvas.focus_set()
            point = self._source_point(event)
            if point and len(self._polyline)<2048:
                self._polyline.append(point)
                self._show_polyline()
            return 'break'
        self._cancel_pointer()
        self.canvas.focus_set()
        if self._editing is not None:
            self.status.configure(text='변경 적용 또는 완료를 눌러 주세요.')
            return 'break'
        point = self._source_point(event,self._edit_tool=='선택')
        if point is not None:
            if self._edit_tool=='선택':
                self._pick(event)
                if self._selected is None:
                    return 'break'
            self._draw_start = point
            self._path = [point]
            self._ink_preview = False
        return 'break'

    def _preview(self,op):
        from croweyes_annotation import patch
        from PIL import ImageTk,ImageOps
        self.canvas.delete('mark-preview')
        if op is None:
            return
        x,y,r,b = self._box_on_screen(op)
        if op.kind in ('모자이크','흐림') or (r-x)*(b-y)>2_000_000 or max(r-x,b-y)>4096:
            self.canvas.create_rectangle(x,y,r,b,outline='#32b9ff',dash=(3,2),tags='mark-preview')
            return
        sx,sy = self._mapping()[2:]
        if self.rotation%180==90:
            sx,sy = sy,sx
        scaled = op._replace(box=tuple(v*k for v,k in zip(op.box,(sx,sy,sx,sy))),
                             width=max(1,min(256,round(op.width*sx))))
        if op.kind=='지우개':
            scaled = scaled._replace(color='#909090',opacity=60)
        layer,_ = patch(scaled)
        if self.flip_h:
            layer = ImageOps.mirror(layer)
        if self.flip_v:
            layer = ImageOps.flip(layer)
        if self.rotation:
            layer = layer.rotate(-self.rotation,expand=True)
        self._ghost_image = ImageTk.PhotoImage(layer,master=self)
        self.canvas.create_image((x+r)/2,(y+b)/2,image=self._ghost_image,tags='mark-preview')

    def _pan_move(self,event):
        if self._edit_tool not in DRAW:
            return super()._pan_move(event)
        end = self._source_point(event,True)
        if self._draw_start is None or end is None:
            return 'break'
        shift = getattr(event,'state',0)&1
        try:
            if self._edit_tool=='선택':
                self._preview(self._drag_mark(event,end))
            else:
                from croweyes_annotation import INK
                if self._draw_kind.get() in INK:
                    if len(self._path)<16384 and end!=self._path[-1]:
                        self._path.append(end)
                    if not shift:
                        op = self._style_mark(())
                        if not self._ink_preview:
                            self.canvas.delete('mark-preview')
                        points = self._path[-2:] if self._ink_preview else self._path
                        if len(points)>1:
                            self.canvas.create_line(*[self._screen(*pt) for pt in points],
                                width=max(1,op.width*self._mapping()[2]),fill='#909090' if op.kind=='지우개' else op.color,
                                capstyle='round',joinstyle='round',tags='mark-preview',
                                stipple='gray50' if op.kind=='지우개' or op.opacity<70 else '')
                        self._ink_preview = True
                        return 'break'
                    self._ink_preview = False
                self._preview(self._new_mark(end,shift))
        except (ValueError,OverflowError,OSError,MemoryError) as exc:
            self.status.configure(text=str(exc))
        return 'break'

    def _pan_end(self,event):
        if self._edit_tool not in DRAW:
            return super()._pan_end(event)
        if self._polyline or self._edit_tool=='텍스트':
            return 'break'
        try:
            end = self._source_point(event,True)
            if self._draw_start is not None and end is not None:
                if self._edit_tool=='선택':
                    if self._turn or end!=self._draw_start:
                        self._replace_mark(self._drag_mark(event,end))
                else:
                    op = self._new_mark(end,getattr(event,'state',0)&1)
                    if op:
                        self._commit_marks([*self._annotation_ops,op],len(self._annotation_ops))
        except (ValueError,OSError,OverflowError,MemoryError) as exc:
            self.status.configure(text=str(exc))
        finally:
            self._cancel_pointer()
        return 'break'
