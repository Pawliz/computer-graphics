#!/usr/bin/env python3
# ЛР №12: просмотр OBJ-моделей с материалами MTL (Tkinter, стандартная библиотека).
from __future__ import annotations
import math
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path

PALETTE = ["#5B8DEF", "#E0A344", "#58A98C", "#BC79C9", "#D86C6C", "#7B91A8"]

def clamp(x): return max(0.0, min(1.0, x))
def kd_hex(kd): return "#{:02X}{:02X}{:02X}".format(*(round(clamp(c)*255) for c in kd))
def sub(a,b): return tuple(a[i]-b[i] for i in range(3))
def dot(a,b): return sum(a[i]*b[i] for i in range(3))
def cross(a,b): return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])

def parse_mtl(path):
    mats, current = {}, None
    with path.open(encoding="utf-8", errors="replace") as f:
        for ln, raw in enumerate(f, 1):
            parts = raw.split("#",1)[0].split()
            if not parts: continue
            tag, vals = parts[0], parts[1:]
            if tag.lower() == "newmtl":
                if not vals: raise ValueError(f"{path.name}:{ln}: не задано имя материала")
                current = {"name":" ".join(vals), "Ka":None, "Kd":(0.72,0.72,0.72), "Ks":None, "Ns":None, "d":1.0, "illum":2}
                mats[current["name"]] = current
            elif current is not None:
                try:
                    if tag in ("Ka","Kd","Ks","Tf") and len(vals)>=3: current[tag] = tuple(map(float, vals[:3]))
                    elif tag == "Ns" and vals: current[tag] = float(vals[0])
                    elif tag == "d" and vals: current["d"] = clamp(float(vals[0]))
                    elif tag == "Tr" and vals: current["d"] = 1.0-clamp(float(vals[0]))
                    elif tag == "illum" and vals: current[tag] = int(vals[0])
                except ValueError as e: raise ValueError(f"{path.name}:{ln}: неверное значение {tag}") from e
    return mats

def obj_index(token, count, path, ln):
    raw = token.split("/",1)[0]
    try: idx = int(raw)
    except ValueError as e: raise ValueError(f"{path.name}:{ln}: неверный индекс вершины {raw!r}") from e
    if idx == 0: raise ValueError(f"{path.name}:{ln}: OBJ индексация начинается с 1")
    idx = idx-1 if idx>0 else count+idx
    if not 0 <= idx < count: raise ValueError(f"{path.name}:{ln}: индекс вершины вне диапазона")
    return idx

def load_obj(path):
    vertices, faces, libs, current = [], [], [], None
    with path.open(encoding="utf-8", errors="replace") as f:
        for ln, raw in enumerate(f,1):
            parts = raw.split("#",1)[0].split()
            if not parts: continue
            tag, vals = parts[0], parts[1:]
            if tag == "v":
                if len(vals)<3: raise ValueError(f"{path.name}:{ln}: вершина должна иметь x y z")
                try: vertices.append(tuple(map(float, vals[:3])))
                except ValueError as e: raise ValueError(f"{path.name}:{ln}: неверные координаты") from e
            elif tag == "mtllib": libs.extend(vals)
            elif tag == "usemtl": current = " ".join(vals) if vals else None
            elif tag == "f":
                if len(vals)<3: raise ValueError(f"{path.name}:{ln}: грань должна иметь минимум 3 вершины")
                faces.append(([obj_index(v,len(vertices),path,ln) for v in vals], current))
    if not vertices: raise ValueError("В OBJ не найдены вершины (v)")
    if not faces: raise ValueError("В OBJ не найдены грани (f)")
    materials = {}
    for lib in libs:
        mtl = path.parent / lib
        if mtl.is_file(): materials.update(parse_mtl(mtl))
    return vertices, faces, materials, libs

def load_model(path):
    v, f, m, libs = load_obj(path)
    names = list(dict.fromkeys(mat for _,mat in f if mat))
    palette = {n:PALETTE[i%len(PALETTE)] for i,n in enumerate(names)}
    return {"path":path,"vertices":v,"faces":f,"materials":m,"libraries":libs,"palette":palette}

def color_for(name, mats, palette):
    if name in mats and mats[name].get("Kd"):
        return kd_hex(mats[name]["Kd"])
    return palette.get(name, "#B8C2CC")

def rotate(p, ax, ay, az):
    x,y,z=p
    c,s=math.cos(ax),math.sin(ax); y,z=y*c-z*s,y*s+z*c
    c,s=math.cos(ay),math.sin(ay); x,z=x*c+z*s,-x*s+z*c
    c,s=math.cos(az),math.sin(az); x,y=x*c-y*s,x*s+y*c
    return x,y,z

class Viewer(tk.Tk):
    def __init__(self):
        super().__init__(); self.title("Лабораторная работа №12 — OBJ / MTL")
        self.geometry("1180x780"); self.minsize(900,620); self.model=None
        self.proj=tk.StringVar(value="orthographic"); self.ax=tk.DoubleVar(value=20); self.ay=tk.DoubleVar(value=-25); self.az=tk.DoubleVar(value=0)
        self.dist=tk.StringVar(value="5.0"); self.edges=tk.BooleanVar(value=True); self.vertices=tk.BooleanVar(value=False); self.hidden=tk.BooleanVar(value=False)
        self.status=tk.StringVar(value="Загрузите OBJ-файл или откройте пример икосаэдра.")
        self.build_ui(); self.load_sample()

    def build_ui(self):
        ttk.Label(self,text="Просмотр 3D-модели OBJ с материалами MTL",font=("TkDefaultFont",16,"bold")).pack(pady=(10,5))
        split=ttk.Panedwindow(self,orient="horizontal"); split.pack(fill="both",expand=True,padx=10,pady=5)
        left=ttk.Frame(split,padding=8); right=ttk.Frame(split,padding=5); split.add(left,weight=0); split.add(right,weight=1)
        ttk.Button(left,text="Открыть OBJ-файл",command=self.open_obj).pack(fill="x",pady=3)
        ttk.Button(left,text="Загрузить пример икосаэдра",command=self.load_sample).pack(fill="x",pady=3)
        p=ttk.LabelFrame(left,text="Проекция",padding=8); p.pack(fill="x",pady=7)
        ttk.Radiobutton(p,text="Ортогональная",variable=self.proj,value="orthographic",command=self.draw).pack(anchor="w")
        ttk.Radiobutton(p,text="Центральная",variable=self.proj,value="central",command=self.draw).pack(anchor="w")
        c=ttk.LabelFrame(left,text="Центральная проекция",padding=8); c.pack(fill="x",pady=5)
        ttk.Label(c,text="Расстояние до камеры D:").pack(anchor="w"); ttk.Entry(c,textvariable=self.dist,width=12).pack(anchor="w",pady=3)
        ttk.Label(c,text="D должно превышать глубину модели.",wraplength=230).pack(anchor="w")
        r=ttk.LabelFrame(left,text="Поворот модели (градусы)",padding=8); r.pack(fill="x",pady=5)
        for label,var in (("Вокруг X:",self.ax),("Вокруг Y:",self.ay),("Вокруг Z:",self.az)):
            row=ttk.Frame(r); row.pack(fill="x",pady=2); ttk.Label(row,text=label,width=12).pack(side="left")
            spin=ttk.Spinbox(row,from_=-180,to=180,increment=5,width=8,textvariable=var); spin.pack(side="right")
            spin.bind("<Return>",lambda e:self.draw()); spin.bind("<FocusOut>",lambda e:self.draw())
        d=ttk.LabelFrame(left,text="Отображение",padding=8); d.pack(fill="x",pady=5)
        ttk.Checkbutton(d,text="Показывать рёбра",variable=self.edges,command=self.draw).pack(anchor="w")
        ttk.Checkbutton(d,text="Показывать вершины",variable=self.vertices,command=self.draw).pack(anchor="w")
        ttk.Checkbutton(d,text="Показывать невидимые рёбра",variable=self.hidden,command=self.draw).pack(anchor="w")
        ttk.Button(left,text="Построить",command=self.draw).pack(fill="x",pady=(8,3))
        ttk.Button(left,text="Сбросить поворот",command=self.reset).pack(fill="x",pady=3)
        self.info=tk.Text(left,width=32,height=10,wrap="word",font=("TkFixedFont",9)); self.info.pack(fill="both",expand=True,pady=(8,0)); self.info.configure(state="disabled")
        ttk.Label(right,text="Визуализация модели",font=("TkDefaultFont",11,"bold")).pack(anchor="w",pady=(0,5))
        self.canvas=tk.Canvas(right,bg="white",highlightthickness=1,highlightbackground="#999"); self.canvas.pack(fill="both",expand=True); self.canvas.bind("<Configure>",lambda e:self.draw())
        ttk.Label(self,textvariable=self.status,relief="sunken",anchor="w",padding=5).pack(fill="x")

    def set_info(self):
        m=self.model; used=sorted({mat for _,mat in m["faces"] if mat}); loaded=[n for n in used if n in m["materials"]]
        lines=[f"Файл: {m['path'].name}",f"Вершин: {len(m['vertices'])}",f"Граней: {len(m['faces'])}",f"Материалов назначено: {len(used)}",f"Материалов загружено: {len(loaded)}","","Материалы:"]
        for n in used:
            if n in m["materials"]:
                kd=m["materials"][n].get("Kd",(.72,.72,.72)); lines.append(f"• {n}: Kd {kd[0]:.2f} {kd[1]:.2f} {kd[2]:.2f}")
            else: lines.append(f"• {n}: MTL не найден; цвет-заполнитель")
        if not used: lines.append("В гранях нет usemtl.")
        self.info.configure(state="normal"); self.info.delete("1.0","end"); self.info.insert("1.0","\n".join(lines)); self.info.configure(state="disabled")

    def open_obj(self):
        name=filedialog.askopenfilename(title="Выберите OBJ-файл",filetypes=[("Wavefront OBJ","*.obj"),("Все файлы","*.*")])
        if not name: return
        try:
            new=load_model(Path(name)); self.model=new; self.set_info(); self.reset(); self.status.set(f"Загружена модель: {Path(name).name}")
        except Exception as e: messagebox.showerror("Ошибка загрузки OBJ",str(e))

    def load_sample(self):
        path=Path(__file__).resolve().parent/"icosahedron.obj"
        try:
            self.model=load_model(path); self.set_info(); self.reset(); self.status.set("Загружен пример: икосаэдр с двумя материалами MTL.")
        except Exception as e: messagebox.showerror("Ошибка примера",f"{e}\nПоложите icosahedron.obj и .mtl рядом с main.py.")

    def reset(self): self.ax.set(20); self.ay.set(-25); self.az.set(0); self.draw()

    def draw(self):
        if not hasattr(self,"canvas") or not self.model: return
        self.canvas.delete("all"); w=max(self.canvas.winfo_width(),2); h=max(self.canvas.winfo_height(),2)
        if w<100 or h<100: return
        try:
            ax,ay,az=[math.radians(float(v.get())) for v in (self.ax,self.ay,self.az)]
            D=float(self.dist.get().replace(",",".")); original=self.model["vertices"]
            center=tuple(sum(p[i] for p in original)/len(original) for i in range(3))
            pts=[rotate(sub(p,center),ax,ay,az) for p in original]
            if self.proj.get()=="central" and D<=max(p[2] for p in pts)+.1: raise ValueError(f"Увеличьте D: требуется больше {max(p[2] for p in pts)+.1:.2f}.")
            projected=[]
            for x,y,z in pts:
                if self.proj.get()=="central":
                    dep=D-z
                    if dep<=1e-8: raise ValueError("Камера слишком близко к модели.")
                    projected.append((3*x/dep,3*y/dep))
                else: projected.append((x,y))
        except (ValueError,TypeError) as e: self.status.set(f"Ошибка параметров: {e}"); return
        xs=[p[0] for p in projected]; ys=[p[1] for p in projected]
        rx=max(max(xs)-min(xs),1e-6); ry=max(max(ys)-min(ys),1e-6); scale=min((w-100)/rx,(h-100)/ry)
        cx=(max(xs)+min(xs))/2; cy=(max(ys)+min(ys))/2
        screen=[(w/2+(x-cx)*scale,h/2-(y-cy)*scale) for x,y in projected]
        face_data=[]; front_edges=set(); all_edges=set()
        for indices,mat in self.model["faces"]:
            fp=[pts[i] for i in indices]; centroid=tuple(sum(p[k] for p in fp)/len(fp) for k in range(3))
            if len(fp)>=3:
                normal=cross(sub(fp[1],fp[0]),sub(fp[2],fp[0])); toward=( -centroid[0],-centroid[1],D-centroid[2])
                front=dot(normal,toward)>1e-9
            else: front=True
            depth=sum(p[2] for p in fp)/len(fp); face_data.append((depth,indices,mat))
            for a,b in zip(indices,indices[1:]+indices[:1]):
                edge=(min(a,b),max(a,b)); all_edges.add(edge)
                if front: front_edges.add(edge)
        for _,indices,mat in sorted(face_data,key=lambda item:item[0]):
            coords=[]
            for i in indices: coords.extend(screen[i])
            self.canvas.create_polygon(*coords,fill=color_for(mat,self.model["materials"],self.model["palette"]),outline="#4A5560",width=1)
        if self.hidden.get():
            for i,j in all_edges-front_edges:
                self.canvas.create_line(*screen[i],*screen[j],fill="#7D8790",width=1,dash=(4,4))
        if self.edges.get():
            for i,j in front_edges: self.canvas.create_line(*screen[i],*screen[j],fill="#273746",width=2)
        if self.vertices.get():
            for x,y in screen: self.canvas.create_oval(x-3,y-3,x+3,y+3,fill="#202020",outline="white")
        proj_name="Центральная" if self.proj.get()=="central" else "Ортогональная"
        self.canvas.create_text(12,12,anchor="nw",text=f"{self.model['path'].name} | {proj_name} проекция",fill="#222",font=("TkDefaultFont",10,"bold"))
        y=34
        for name in sorted({mat for _,mat in self.model["faces"] if mat}):
            col=color_for(name,self.model["materials"],self.model["palette"]); self.canvas.create_rectangle(12,y,26,y+12,fill=col,outline="#444"); self.canvas.create_text(32,y+6,anchor="w",text=name,fill="#333"); y+=18
        used={mat for _,mat in self.model["faces"] if mat}; nloaded=sum(1 for n in used if n in self.model["materials"])
        self.status.set(f"{self.model['path'].name}: {len(self.model['vertices'])} вершин, {len(self.model['faces'])} граней, {nloaded}/{len(used)} материалов загружено.")

if __name__ == "__main__":
    Viewer().mainloop()
