import tkinter as tk
from tkinter import messagebox
import uuid

def AND(vals): return int(all(vals))
def OR(vals): return int(any(vals))
def NOT(vals): return int(not vals[0])
def NAND(vals): return int(not all(vals))
def NOR(vals): return int(not any(vals))

GATE_DEFS = {
    'AND': {'fn': AND, 'inputs': 2},
    'OR':  {'fn': OR, 'inputs': 2},
    'NOT': {'fn': NOT, 'inputs': 1},
    'NAND':{'fn': NAND,'inputs': 2},
    'NOR': {'fn': NOR, 'inputs': 2},
}

class Gate:
    def __init__(self, sim, kind, x=50, y=50):
        self.sim = sim
        self.id = str(uuid.uuid4())
        self.kind = kind
        self.fn = GATE_DEFS[kind]['fn']
        self.num_inputs = GATE_DEFS[kind]['inputs']
        self.inputs = [None]*self.num_inputs
        self.value = 0
        self.x = x
        self.y = y
        self.width = 80
        self.height = 48
        self.canvas_items = []

    def eval(self):
        in_vals = [w.src.value if w and w.src else 0 for w in self.inputs]
        try: new = int(self.fn(in_vals))
        except: new = 0
        changed = (new != self.value)
        self.value = new
        return changed

    def ports(self):
        ins = []
        spacing = self.height / (self.num_inputs + 1)
        for i in range(self.num_inputs):
            ins.append((self.x, self.y + spacing*(i+1)))
        out = (self.x + self.width, self.y + self.height/2)
        return ins, out

class InputNode:
    def __init__(self, sim, x=50, y=50, value=0):
        self.sim = sim
        self.id = str(uuid.uuid4())
        self.kind = 'INPUT'
        self.value = int(value)
        self.x = x
        self.y = y
        self.width = 60
        self.height = 36
        self.canvas_items = []

    def eval(self): return False
    def ports(self): return [], (self.x + self.width, self.y + self.height/2)

class OutputNode:
    def __init__(self, sim, x=50, y=50):
        self.sim = sim
        self.id = str(uuid.uuid4())
        self.kind = 'OUTPUT'
        self.input = None
        self.value = 0
        self.x = x
        self.y = y
        self.width = 60
        self.height = 36
        self.canvas_items = []

    def eval(self):
        new = int(self.input.src.value) if self.input and self.input.src else 0
        changed = (new != self.value)
        self.value = new
        return changed

    def ports(self): return [(self.x, self.y + self.height/2)], None

class Wire:
    def __init__(self, sim, src=None, dst=None):
        self.sim = sim
        self.id = str(uuid.uuid4())
        self.src = src
        self.dst = dst
        self.canvas_lines = []

class Simulator:
    def __init__(self, root):
        self.root = root
        self.root.title("Logic Gates Simulator")
        self.canvas = tk.Canvas(root, bg='#f7f7f7', width=1000, height=600)
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.toolbar = tk.Frame(root)
        self.toolbar.pack(fill=tk.X)

        self.gates = {}
        self.wires = {}
        self.pending_wire_src = None
        self.selected_outport_item = None
        self.dragging = None
        self.offset_x = 0
        self.offset_y = 0
        self.next_x = 20
        self.next_y = 20
        self.add_offset = 70

        for text, cmd in [
            ("Input", lambda: self.add_input()),
            ("Output", lambda: self.add_output()),
            ("AND", lambda: self.add_gate('AND')),
            ("OR", lambda: self.add_gate('OR')),
            ("NOT", lambda: self.add_gate('NOT')),
            ("NAND", lambda: self.add_gate('NAND')),
            ("NOR", lambda: self.add_gate('NOR')),
            ("Step", self.step),
            ("Evaluate", self.evaluate_network),
            ("Clear", self.clear_all)
        ]:
            tk.Button(self.toolbar, text=text, command=cmd).pack(side=tk.LEFT, padx=4, pady=4)

        self.canvas.bind("<ButtonRelease-3>", self.on_release)
        self.canvas.bind("<Motion>", self.on_motion)

        self.status = tk.Label(root, text="Double-click Input to toggle. Right-drag to move. Click outport then inport to connect wires.")
        self.status.pack(fill=tk.X)

        self.add_input(120, 80)
        self.add_gate('NOT', 260, 70)
        self.add_gate('AND', 420, 60)
        self.add_output(600, 80)

    def _next_place(self):
        x, y = self.next_x, self.next_y
        self.next_x += self.add_offset
        if self.next_x > 700:
            self.next_x = 20
            self.next_y += self.add_offset
        return x, y

    def add_gate(self, kind, x=None, y=None):
        if x is None: x, y = self._next_place()
        g = Gate(self, kind, x, y)
        self.gates[g.id] = g
        self.draw_gate(g)
        return g

    def add_input(self, x=None, y=None):
        if x is None: x, y = self._next_place()
        n = InputNode(self, x, y)
        self.gates[n.id] = n
        self.draw_input(n)
        return n

    def add_output(self, x=None, y=None):
        if x is None: x, y = self._next_place()
        o = OutputNode(self, x, y)
        self.gates[o.id] = o
        self.draw_output(o)
        return o

    def clear_all(self):
        if messagebox.askyesno("Clear", "Удалить все элементы?"):
            self.canvas.delete("all")
            self.gates.clear()
            self.wires.clear()

    def draw_gate(self, g):
        x, y, w, h = g.x, g.y, g.width, g.height
        rect = self.canvas.create_rectangle(x,y,x+w,y+h, fill=self._color_for_val(g.value), tags=(g.id,"gate"))
        text = self.canvas.create_text(x+w/2, y+h/2, text=g.kind, tags=(g.id,))
        g.canvas_items = [rect, text]
        ins, out = g.ports()
        for px, py in ins:
            c = self.canvas.create_oval(px-4,py-4,px+4,py+4, fill='white', outline='black', tags=("inport", g.id))
            g.canvas_items.append(c)
        if out:
            px, py = out
            c = self.canvas.create_oval(px-4,py-4,px+4,py+4, fill='white', outline='black', tags=("outport", g.id))
            g.canvas_items.append(c)
        self._bind_object_tag(g.id)

    def draw_input(self, n):
        x, y, w, h = n.x, n.y, n.width, n.height
        rect = self.canvas.create_rectangle(x,y,x+w,y+h, fill=self._color_for_val(n.value), tags=(n.id,"input"))
        text = self.canvas.create_text(x+w/2,y+h/2, text=f"IN\n{n.value}", tags=(n.id,))
        n.canvas_items = [rect,text]
        px, py = n.ports()[1]
        c = self.canvas.create_oval(px-4,py-4,px+4,py+4, fill='white', outline='black', tags=("outport", n.id))
        n.canvas_items.append(c)
        self._bind_object_tag(n.id)

    def draw_output(self, n):
        x, y, w, h = n.x, n.y, n.width, n.height
        rect = self.canvas.create_rectangle(x,y,x+w,y+h, fill=self._color_for_val(n.value), tags=(n.id,"output"))
        text = self.canvas.create_text(x+w/2,y+h/2, text=f"OUT\n{n.value}", tags=(n.id,))
        n.canvas_items = [rect,text]
        px, py = n.ports()[0][0]
        c = self.canvas.create_oval(px-4,py-4,px+4,py+4, fill='white', outline='black', tags=("inport", n.id))
        n.canvas_items.append(c)
        self._bind_object_tag(n.id)

    def _bind_object_tag(self, tag):
        self.canvas.tag_bind(tag, "<Button-3>", lambda e,t=tag:self.start_drag(e,t))
        self.canvas.tag_bind(tag, "<Double-1>", lambda e,t=tag:self.on_object_doubleclick(e,t))
        self.canvas.tag_bind("outport", "<Button-1>", self.on_outport_click)
        self.canvas.tag_bind("inport", "<Button-1>", self.on_inport_click)

    def start_drag(self, event, obj_tag):
        obj = self.gates.get(obj_tag)
        if not obj: return
        self.dragging = obj
        self.offset_x = event.x - obj.x
        self.offset_y = event.y - obj.y

    def on_motion(self, event):
        if self.dragging:
            obj = self.dragging
            obj.x = event.x - self.offset_x
            obj.y = event.y - self.offset_y
            self.redraw_object(obj)

    def redraw_object(self, obj):
        for item in obj.canvas_items:
            self.canvas.delete(item)
        if isinstance(obj, Gate): self.draw_gate(obj)
        elif isinstance(obj, InputNode): self.draw_input(obj)
        elif isinstance(obj, OutputNode): self.draw_output(obj)
        for w in self.wires.values(): self.update_wire_visual(w)

    def on_release(self, event):
        self.dragging = None

    def _draw_wire(self, w):
        dst_obj, idx = w.dst
        if not w.src or not w.dst: return
        _, src_out = w.src.ports()
        dst_ins, _ = dst_obj.ports()
        x1,y1 = src_out
        x2,y2 = dst_ins[idx]
        midx = (x1+x2)/2
        w.canvas_lines = [
            self.canvas.create_line(x1,y1,midx,y1, width=3, fill="purple", tags=("wire", w.id)),
            self.canvas.create_line(midx,y1,midx,y2, width=3, fill="purple", tags=("wire", w.id)),
            self.canvas.create_line(midx,y2,x2,y2, width=3, fill="purple", tags=("wire", w.id))
        ]

    def update_wire_visual(self, w):
        dst_obj, idx = w.dst
        _, src_out = w.src.ports()
        dst_ins, _ = dst_obj.ports()
        x1,y1 = src_out
        x2,y2 = dst_ins[idx]
        midx = (x1+x2)/2
        for i,line in enumerate(w.canvas_lines):
            if i==0: self.canvas.coords(line,x1,y1,midx,y1)
            elif i==1: self.canvas.coords(line,midx,y1,midx,y2)
            else: self.canvas.coords(line,midx,y2,x2,y2)

    
    def on_outport_click(self, event):
        items = self.canvas.find_withtag("current")
        if not items: return
        item = items[0]
        if self.selected_outport_item:
            self.canvas.itemconfigure(self.selected_outport_item, fill="white")
        self.canvas.itemconfigure(item, fill="black")
        self.selected_outport_item = item
        tags = self.canvas.gettags(item)
        obj_ids = [t for t in tags if t in self.gates]
        if obj_ids:
            self.pending_wire_src = self.gates[obj_ids[0]]
            self.status.configure(text=f"Wire: выбран источник {self.pending_wire_src.kind}")

    def on_inport_click(self, event):
        items = self.canvas.find_withtag("current")
        if not items: return
        item = items[0]
        tags = self.canvas.gettags(item)
        obj_ids = [t for t in tags if t in self.gates]
        if not obj_ids: return
        dst_obj = self.gates[obj_ids[0]]
        ins,_ = dst_obj.ports()
        idx = 0 if len(ins)==0 else min(range(len(ins)), key=lambda i:(ins[i][0]-event.x)**2+(ins[i][1]-event.y)**2)
        if self.pending_wire_src:
            self.create_wire(self.pending_wire_src, (dst_obj, idx))
            self.pending_wire_src = None
            if self.selected_outport_item:
                self.canvas.itemconfigure(self.selected_outport_item, fill="white")
                self.selected_outport_item = None
            self.status.configure(text="Wire создан")

    def create_wire(self, src_obj, dst_tuple):
        dst_obj, idx = dst_tuple
        if isinstance(dst_obj, OutputNode):
            if dst_obj.input: self.remove_wire(dst_obj.input)
        else:
            if dst_obj.inputs[idx]: self.remove_wire(dst_obj.inputs[idx])

        w = Wire(self, src_obj, dst_tuple)
        if isinstance(dst_obj, OutputNode):
            dst_obj.input = w
        else:
            dst_obj.inputs[idx] = w

        self.wires[w.id] = w
        self._draw_wire(w)
        self.evaluate_network()

    def remove_wire(self, w):
        if w.id in self.wires:
            dst_obj, idx = w.dst
            if isinstance(dst_obj, OutputNode):
                if dst_obj.input == w: dst_obj.input = None
            else:
                if dst_obj.inputs[idx] == w: dst_obj.inputs[idx] = None
            for l in w.canvas_lines: self.canvas.delete(l)
            del self.wires[w.id]

    def step(self):
        changed=False
        for g in self.gates.values():
            if isinstance(g,(Gate,OutputNode)): changed|=g.eval()
        for g in self.gates.values():
            for item in g.canvas_items:
                t=self.canvas.type(item)
                if t=='rectangle': self.canvas.itemconfigure(item, fill=self._color_for_val(g.value))
                elif t=='text':
                    if getattr(g,'kind','')=='INPUT': self.canvas.itemconfigure(item,text=f"IN\n{g.value}")
                    elif getattr(g,'kind','')=='OUTPUT': self.canvas.itemconfigure(item,text=f"OUT\n{g.value}")
        for w in self.wires.values(): self.update_wire_visual(w)
        return changed

    def evaluate_network(self, max_iters=50):
        for i in range(max_iters):
            if not self.step(): break
        self.status.configure(text=f"Evaluated ({i+1} iterations)")

    def _color_for_val(self,val): return "#9be39b" if val else "#f7f7f7"

    def on_object_doubleclick(self,event,obj_tag):
        obj=self.gates.get(obj_tag)
        if isinstance(obj,InputNode):
            obj.value = 1-obj.value
            self.evaluate_network()

if __name__=='__main__':
    root=tk.Tk()
    sim=Simulator(root)
    root.mainloop()
