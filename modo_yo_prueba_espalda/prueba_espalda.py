import tkinter as tk
from tkinter import messagebox, filedialog
import math, json

class BackViewer:
    def __init__(self, root):
        self.root=root; root.title("Modo YO — Prueba de espalda"); root.geometry("1000x720"); root.minsize(720,520)
        self.yaw=0.0; self.pitch=0.0; self.zoom=1.0; self.panx=0; self.pany=0; self.points=[]; self.drag=None; self.mode=False
        bar=tk.Frame(root); bar.pack(fill="x", padx=8,pady=8)
        for label,cmd in [("Frontal",lambda:self.view(0)),("Lateral",lambda:self.view(math.pi/2)),("Espalda",lambda:self.view(math.pi)),("Colocar peculiaridad",self.place),("Guardar posiciones",self.save)]:
            tk.Button(bar,text=label,command=cmd).pack(side="left",padx=3)
        tk.Label(bar,text="Rueda: zoom · Arrastrar: girar · Colocar: clic").pack(side="left",padx=12)
        self.canvas=tk.Canvas(root,bg="#f3f4f6",highlightthickness=0); self.canvas.pack(fill="both",expand=True,padx=8,pady=(0,8))
        self.canvas.bind("<Configure>",lambda e:self.draw()); self.canvas.bind("<ButtonPress-1>",self.down); self.canvas.bind("<B1-Motion>",self.move); self.canvas.bind("<ButtonRelease-1>",self.up)
        self.canvas.bind("<MouseWheel>",self.wheel); self.canvas.bind("<Button-4>",lambda e:self.zoom_by(1.1)); self.canvas.bind("<Button-5>",lambda e:self.zoom_by(.9))
        self.draw()
    def view(self,a): self.yaw=a; self.pitch=0; self.draw()
    def place(self): self.mode=True; self.canvas.config(cursor="crosshair"); messagebox.showinfo("Colocar peculiaridad","Haz clic en el punto aproximado de la espalda.")
    def save(self):
        path=filedialog.asksaveasfilename(defaultextension=".json",filetypes=[("JSON","*.json")],initialfile="peculiaridades_espalda.json")
        if path:
            with open(path,"w",encoding="utf-8") as f: json.dump({"zona":"espalda","puntos":self.points},f,ensure_ascii=False,indent=2)
            messagebox.showinfo("Guardado","Posiciones guardadas.")
    def down(self,e): self.drag=(e.x,e.y,self.yaw,self.pitch)
    def move(self,e):
        if self.drag and not self.mode:
            x,y,a,p=self.drag; self.yaw=a+(e.x-x)*.01; self.pitch=max(-1.1,min(1.1,p+(e.y-y)*.01)); self.draw()
    def up(self,e):
        if self.mode:
            self.points.append({"x":round((e.x-self.cx)/self.scale,4),"y":round((e.y-self.cy)/self.scale,4),"yaw":round(self.yaw,3),"pitch":round(self.pitch,3)})
            self.mode=False; self.canvas.config(cursor=""); self.draw()
    def wheel(self,e): self.zoom_by(1.1 if e.delta>0 else .9)
    def zoom_by(self,f): self.zoom=max(.55,min(3.0,self.zoom*f)); self.draw()
    def project(self,x,y,z):
        ca,sa=math.cos(self.yaw),math.sin(self.yaw); x,z=x*ca-z*sa,x*sa+z*ca
        cp,sp=math.cos(self.pitch),math.sin(self.pitch); y,z=y*cp-z*sp,y*sp+z*cp
        return self.cx+x*self.scale, self.cy+y*self.scale,z
    def draw(self):
        c=self.canvas; c.delete("all"); w=max(c.winfo_width(),1); h=max(c.winfo_height(),1); self.cx=w/2+self.panx; self.cy=h/2+self.pany; self.scale=min(w/3.2,h/2.5)*self.zoom
        sections=[(-1.35,.30,.23),(-1.15,.42,.25),(-.78,.53,.27),(-.35,.48,.22),(0,.39,.20),(.35,.43,.22),(.65,.55,.24),(.90,.48,.21),(1.05,.28,.16)]
        left=[]; right=[]
        for y,rx,rz in sections: left.append(self.project(-rx,y,0)); right.append(self.project(rx,y,0))
        pts=[(p[0],p[1]) for p in left+right[::-1]]
        if len(pts)>2: c.create_polygon(pts,fill="#d7b6a0",outline="#725d52",width=2,smooth=True)
        for a,b in [((-.25,1.05,0),(.25,1.05,0)),((-.45,.65,0),(.45,.65,0)),((-.32,-.85,0),(.32,-.85,0))]:
            p=self.project(*a); q=self.project(*b); c.create_line(p[0],p[1],q[0],q[1],fill="#a17f6b",dash=(4,3),width=2)
        for idx,pt in enumerate(self.points):
            x=self.cx+pt["x"]*self.scale; y=self.cy+pt["y"]*self.scale
            c.create_oval(x-7,y-7,x+7,y+7,fill="#d62828",outline="white",width=2); c.create_text(x+12,y-10,text=str(idx+1),fill="#8b1111",anchor="w")
        c.create_text(16,16,text="MODELO ESQUEMÁTICO DE ESPALDA · prueba técnica",anchor="nw",fill="#555")
if __name__=="__main__":
    root=tk.Tk(); BackViewer(root); root.mainloop()
