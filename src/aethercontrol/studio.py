"""Native offline workbench, all runs executed by the public numerical kernel."""
import json
import threading
from pathlib import Path
import numpy as np
from PySide6.QtCore import Qt,QThread,Signal,QTimer,Slot
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,QComboBox,QPushButton,QPlainTextEdit,QFileDialog,QInputDialog,QLabel,QSlider,QTabWidget,QTableWidget,QTableWidgetItem,QCheckBox,QDockWidget,QToolBar)
import pyqtgraph as pg
from matplotlib.figure import Figure
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from .experiments import names,example
from .schema import Project,load_project,save_project,parse_model,unique,reject_constant
from .graph import compile_graph,simulate,validate_draft
from .export import export_run,channel_label
from .diagram import Diagram
from .visual import descriptor,draw_scene
from .analysis import frequency_response,stability,root_locus,zeros
from .inspection import derived_signals
from time import monotonic

class Worker(QThread):
    completed=Signal(object,int)
    failed=Signal(str,int)
    progress=Signal(float,int)
    def __init__(self,project,request,output=None,result=None,formats=None):
        super().__init__();self.project=project;self.request=request;self.stop=threading.Event()
        self.output=output;self.result=result;self.formats=formats
    def run(self):
        try:
            if self.output is None:
                result=simulate(compile_graph(self.project),progress=lambda x:self.progress.emit(x,self.request),cancel=self.stop.is_set)
            else:
                result=export_run(self.result,self.output,self.formats,cancel=self.stop.is_set)
            self.completed.emit(result,self.request)
        except Exception as e: self.failed.emit(str(e),self.request)

class Studio(QMainWindow):
    def __init__(self,project=None):
        super().__init__();self.setWindowTitle("AetherControl — Scientific Workbench");self.resize(1440,900)
        self.project=project or example("first_order_loop");self.saved_digest=self.project.file_digest
        self.result=None;self.previous=None;self.worker=None;self.request=0;self.queued=None;self.closing=False
        self.history=[];self.future=[];self.editor_dirty=False;self.updating=False;self.play_origin=0.;self.play_start=0.
        self.setStyleSheet("QMainWindow,QWidget { background:#172638;color:#e0eaf2; } QPlainTextEdit,QTableWidget,QComboBox { background:#203449;color:#e0eaf2; } QPushButton { background:#29435c;border:1px solid #58758b;padding:5px;border-radius:4px; } QPushButton:hover { background:#375772; }")
        toolbar=QToolBar("Project");self.addToolBar(toolbar)
        for label,cb,shortcut in [("New",self.new,"Ctrl+N"),("Open",self.open,"Ctrl+O"),("Save",self.save,"Ctrl+S"),("Undo",self.undo,"Ctrl+Z"),("Redo",self.redo,"Ctrl+Y"),("Run",self.run,"Ctrl+R"),("Cancel",self.cancel,"Esc"),("Export",self.export,None)]:
            action=QAction(label,self)
            if shortcut: action.setShortcut(shortcut)
            action.triggered.connect(cb);toolbar.addAction(action)
        self.gallery=QComboBox();self.gallery.addItems(names());toolbar.addWidget(self.gallery)
        b=QPushButton("Load example");b.clicked.connect(self.load_example);toolbar.addWidget(b)
        main=QWidget();self.setCentralWidget(main);layout=QVBoxLayout(main)
        self.tabs=QTabWidget();layout.addWidget(self.tabs,1)
        self.diagram=Diagram();self.tabs.addTab(self.diagram,"Block diagram")
        self.diagram.connect_requested.connect(self.connect_ports);self.diagram.layout_changed.connect(self.move_nodes);self.diagram.delete_requested.connect(self.delete_block);self.diagram.selection_changed.connect(self.select_block)
        self.scene_figure=Figure(figsize=(7,4),facecolor="#172638",layout="constrained")
        self.scene_ax=self.scene_figure.add_subplot();self.scene_canvas=FigureCanvasQTAgg(self.scene_figure);self.tabs.addTab(self.scene_canvas,"Physical scene")
        analysis=QWidget();al=QVBoxLayout(analysis);row=QHBoxLayout();al.addLayout(row)
        self.analysis_kind=QComboBox();self.analysis_kind.addItems(["Bode","Poles","Root locus","Nyquist"]);row.addWidget(self.analysis_kind)
        b=QPushButton("Analyze selected model");b.clicked.connect(self.analyze);row.addWidget(b)
        self.analysis_figure=Figure(figsize=(7,4),layout="constrained");self.analysis_canvas=FigureCanvasQTAgg(self.analysis_figure);al.addWidget(self.analysis_canvas);self.tabs.addTab(analysis,"Analysis")
        self.timeline=QSlider(Qt.Orientation.Horizontal);self.timeline.setAccessibleName("Recorded time sample");self.timeline.valueChanged.connect(self.scrub);layout.addWidget(self.timeline)
        row=QHBoxLayout();layout.addLayout(row)
        b=QPushButton("Play / pause");b.clicked.connect(self.play);row.addWidget(b)
        self.speed=QComboBox();self.speed.addItems(["0.25","0.5","1","2","4"]);self.speed.setCurrentText("1");row.addWidget(self.speed)
        self.compare=QCheckBox("Compare previous matching run");self.compare.toggled.connect(self.redraw_plots);row.addWidget(self.compare)
        self.freshness=QLabel("No recorded run");layout.addWidget(self.freshness)
        self.status=QLabel("Simulation only — not hardware-certified");self.status.setWordWrap(True);layout.addWidget(self.status)
        left=QWidget();ll=QVBoxLayout(left)
        self.palette=QComboBox();self.palette.addItems(["constant","step","ramp","sine","seeded_noise","gain","sum","saturation","unit_delay","integrator","pid","plant","state_feedback","observer","kalman","pendulum","unicycle"]);ll.addWidget(self.palette)
        b=QPushButton("Add block");b.clicked.connect(self.add_block);ll.addWidget(b)
        ll.addWidget(QLabel("Model matrices / transfer coefficients"))
        self.model_select=QComboBox();self.model_select.currentIndexChanged.connect(self.populate_matrices);ll.addWidget(self.model_select)
        self.matrix_tabs=QTabWidget();ll.addWidget(self.matrix_tabs,1)
        self.model_info=QLabel("");self.model_info.setWordWrap(True);ll.addWidget(self.model_info)
        b=QPushButton("Apply matrix edits");b.clicked.connect(self.apply_matrices);ll.addWidget(b)
        ld=QDockWidget("Models & palette",self);ld.setWidget(left);self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea,ld)
        right=QWidget();rl=QVBoxLayout(right)
        self.inspector_label=QLabel("Select a block");rl.addWidget(self.inspector_label)
        self.inspector=QPlainTextEdit();self.inspector.setAccessibleName("Selected block parameters");rl.addWidget(self.inspector,1)
        b=QPushButton("Apply block parameters");b.clicked.connect(self.apply_inspector);rl.addWidget(b)
        rl.addWidget(QLabel("Full project JSON"))
        self.editor=QPlainTextEdit();self.editor.setAccessibleName("Project JSON editor");rl.addWidget(self.editor,2)
        b=QPushButton("Apply project edits");b.clicked.connect(self.apply);rl.addWidget(b)
        rd=QDockWidget("Inspector & source",self);rd.setWidget(right);self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea,rd)
        bottom=QWidget();bl=QVBoxLayout(bottom)
        self.plot=pg.PlotWidget();self.plot.setLabel("bottom","Time",units="s");self.plot.setLabel("left","Recorded signal");self.plot.addLegend();bl.addWidget(self.plot)
        self.cursor=pg.InfiniteLine(angle=90,movable=False);self.plot.addItem(self.cursor)
        self.detail_plot=pg.PlotWidget();self.detail_plot.setLabel("bottom","Time",units="s");self.detail_plot.setLabel("left","Derived channels (legend units)");self.detail_plot.addLegend();bl.addWidget(self.detail_plot)
        self.detail_cursor=pg.InfiniteLine(angle=90,movable=False);self.detail_plot.addItem(self.detail_cursor)
        self.trace_items={};self.detail_items={};self.detail_fills={}
        # Never use ViewBox.linkView across two separate graphics scenes: its
        # screen-geometry dependent auto-range can recurse during paint.
        self.range_sync=False;self.plot_clock=None
        self.trace_view=self.plot.getViewBox();self.detail_view=self.detail_plot.getViewBox()
        for view in (self.trace_view,self.detail_view): view.enableAutoRange(axis=pg.ViewBox.XAxis,enable=False)
        self.trace_view.sigXRangeChanged.connect(self.sync_trace_range)
        self.detail_view.sigXRangeChanged.connect(self.sync_detail_range)
        bd=QDockWidget("Synchronized traces",self);bd.setWidget(bottom);self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea,bd)
        self.timer=QTimer(self);self.timer.timeout.connect(self.advance)
        self.editor.textChanged.connect(self.changed);self.tabs.currentChanged.connect(lambda _:self.scrub(self.timeline.value()))
        self.selected_id="";self.matrices={}
        self.refresh()

    def update_freshness(self):
        if self.result is None: message="No recorded run"
        elif self.editor_dirty or self.result.project_digest!=self.project.digest: message="STALE — recorded run belongs to an earlier revision"
        elif not self.result.complete: message="PARTIAL — "+str(self.result.diagnostics)
        else: message="Current complete recorded run"
        self.freshness.setText(message)

    def changed(self):
        if not self.updating:
            self.editor_dirty=True;self.status.setText("Unapplied edits — recorded results are stale");self.update_freshness()

    def refresh(self,fit=True):
        self.updating=True
        try:
            self.editor.setPlainText(json.dumps(self.project.as_dict(),indent=2));self.editor_dirty=False
            self.diagram.set_project(self.project,fit=fit)
            selected=self.model_select.currentText();self.model_select.blockSignals(True)
            self.model_select.clear();self.model_select.addItems([m["id"] for m in self.project.as_dict()["models"]])
            if selected: self.model_select.setCurrentText(selected)
            self.model_select.blockSignals(False);self.populate_matrices()
            self.setWindowTitle("AetherControl — "+self.project.as_dict()["title"]+(" *" if self.project.file_digest!=self.saved_digest else ""))
        finally: self.updating=False
        self.update_freshness()

    def commit(self,p,fit=True):
        validate_draft(p)
        if p.file_digest==self.project.file_digest: return
        self.history.append(self.project);self.history=self.history[-100:];self.future.clear()
        old=self.project.digest;self.project=p;self.refresh(fit)
        if self.project.digest!=old:
            self.status.setText("Model changed — run again to refresh scientific traces")

    def undo(self):
        if self.history:
            self.future.append(self.project);self.project=self.history.pop();self.refresh();self.status.setText("Undo — run if model changed")

    def redo(self):
        if self.future:
            self.history.append(self.project);self.project=self.future.pop();self.refresh();self.status.setText("Redo — run if model changed")

    def apply(self):
        try:
            p=Project.from_dict(json.loads(self.editor.toPlainText(),object_pairs_hook=unique,parse_constant=reject_constant));self.commit(p);self.editor_dirty=False
            self.update_freshness();self.status.setText("Project draft accepted; Run requires every input connected");return True
        except Exception as e: self.status.setText(str(e));return False

    def new(self):
        d={"schema":"aether.control.project/1","id":"new_project","title":"New experiment","models":[],"graph":{"blocks":[{"id":"r","kind":"constant","params":{"value":1,"unit":"1"}}],"edges":[],"probes":["r.out"]},"run":{"sample_s":.01,"duration_s":5},"layout":{},"extensions":{}}
        self.commit(Project.from_dict(d))

    def load_example(self):
        try: self.commit(example(self.gallery.currentText()))
        except Exception as e: self.status.setText(str(e))

    def open(self):
        path,_=QFileDialog.getOpenFileName(self,"Open project","","JSON (*.json)")
        if path:
            try: p=load_project(path);validate_draft(p);self.commit(p);self.saved_digest=p.file_digest;self.refresh()
            except Exception as e: self.status.setText(str(e))

    def save(self):
        path,_=QFileDialog.getSaveFileName(self,"Save project","","JSON (*.json)")
        if path:
            if self.editor_dirty and not self.apply(): return
            try: save_project(self.project,path);self.saved_digest=self.project.file_digest;self.refresh(False);self.status.setText("Saved "+path)
            except Exception as e: self.status.setText(str(e))

    def connect_ports(self,source,target):
        try:
            d=self.project.as_dict();g=d["graph"]
            g["edges"]=[e for e in g["edges"] if e["to"]!=target]+[{"from":source,"to":target}]
            self.commit(Project.from_dict(d),False)
        except Exception as e: self.status.setText(str(e))

    def move_nodes(self,positions):
        if self.updating: return
        try:
            d=self.project.as_dict();d.setdefault("layout",{})["positions"]=positions
            # Preserve the live items until the mouse event completes.
            p=Project.from_dict(d)
            if p.file_digest!=self.project.file_digest:
                self.history.append(self.project);self.history=self.history[-100:];self.future.clear();self.project=p
                self.updating=True;self.editor.setPlainText(json.dumps(d,indent=2));self.updating=False
        except Exception as e: self.status.setText(str(e))

    def delete_block(self,bid):
        try:
            d=self.project.as_dict();g=d["graph"]
            g["blocks"]=[b for b in g["blocks"] if b["id"]!=bid]
            g["edges"]=[e for e in g["edges"] if not any(e[k].startswith(bid+".") for k in ("from","to"))]
            g["probes"]=[p for p in g["probes"] if not p.startswith(bid+".")]
            d.setdefault("layout",{}).setdefault("positions",{}).pop(bid,None)
            self.commit(Project.from_dict(d),False)
        except Exception as e: self.status.setText(str(e))

    def add_block(self):
        try:
            d=self.project.as_dict();kind=self.palette.currentText();g=d["graph"]
            params={"constant":{"value":1,"unit":"1"},"step":{"before":0,"after":1,"time_s":0,"unit":"1"},"ramp":{"slope":1,"unit":"1"},"sine":{"amplitude":1,"omega":1,"unit":"1"},"seeded_noise":{"std":.1,"unit":"1"},"gain":{"gain":[[1]],"input_unit":"1","output_unit":"1"},"state_feedback":{"gain":[[1]],"input_unit":"1","output_unit":"1"},"sum":{"signs":[1,-1],"unit":"1","width":1},"saturation":{"min":-1,"max":1,"unit":"1"},"unit_delay":{"initial":[0],"unit":"1"},"integrator":{"initial":[0],"unit":"1","input_unit":"1/s"},"pid":{"kp":1,"ki":.1,"unit":"1"},"pendulum":{"x0":[.2,0]},"unicycle":{"x0":[0,0,0]}}.get(kind)
            if kind in ("pendulum","unicycle") and d["run"].get("solver","zoh")=="zoh": d["run"]["solver"]="RK45"
            if kind in ("plant","observer","kalman"):
                mid=self.model_select.currentText();ms=[m for m in d["models"] if m["id"]==mid]
                if not ms: raise ValueError("Create or select a model first")
                s=parse_model(ms[0]);params={"model_id":mid,"x0":[0]*s.n}
                if kind=="observer": params["L"]=np.zeros((s.n,s.p)).tolist()
                if kind=="kalman": params.update(P=np.eye(s.n).tolist(),Q=(.01*np.eye(s.n)).tolist(),R=np.eye(s.p).tolist())
            used={b["id"] for b in g["blocks"]};i=1
            while f"{kind}_{i}" in used: i+=1
            g["blocks"].append({"id":f"{kind}_{i}","kind":kind,"params":params})
            self.commit(Project.from_dict(d))
        except Exception as e: self.status.setText(str(e))

    def select_block(self,bid):
        self.selected_id=bid
        block=next((b for b in self.project.as_dict()["graph"]["blocks"] if b["id"]==bid),None)
        self.inspector_label.setText(bid or "Select a block");self.inspector.setPlainText(json.dumps(block["params"],indent=2) if block else "")

    def apply_inspector(self):
        try:
            if not self.selected_id: return
            d=self.project.as_dict();b=next(b for b in d["graph"]["blocks"] if b["id"]==self.selected_id)
            b["params"]=json.loads(self.inspector.toPlainText(),object_pairs_hook=unique,parse_constant=reject_constant)
            self.commit(Project.from_dict(d),False)
        except Exception as e: self.status.setText(str(e))

    def populate_matrices(self):
        self.matrix_tabs.clear();self.matrices={}
        mid=self.model_select.currentText();ms=[m for m in self.project.as_dict()["models"] if m["id"]==mid]
        if not ms: self.model_info.setText("Add a model in project JSON");return
        m=ms[0];s=parse_model(m);self.model_info.setText(f"{s.domain} | n={s.n}, m={s.m}, p={s.p} | sample={s.sample_s}")
        for key in ("A","B","C","D") if m["kind"]=="state_space" else ("numerator","denominator"):
            a=np.asarray(m[key]);a=np.atleast_2d(a);table=QTableWidget(*a.shape)
            if key in ("A","B","C","D"):
                rows={"A":"states","B":"states","C":"outputs","D":"outputs"}[key];cols={"A":"states","B":"inputs","C":"states","D":"inputs"}[key]
                def labels(k,count): return [v["name"]+" ("+v["unit"]+")" for v in m[k]] if k in m else [f"{k}[{i}]" for i in range(count)]
                table.setVerticalHeaderLabels(labels(rows,a.shape[0]));table.setHorizontalHeaderLabels(labels(cols,a.shape[1]))
            for i,j in np.ndindex(a.shape): table.setItem(i,j,QTableWidgetItem(str(a[i,j])))
            table.setAccessibleName(key);self.matrix_tabs.addTab(table,key);self.matrices[key]=table

    def apply_matrices(self):
        try:
            d=self.project.as_dict();mid=self.model_select.currentText();m=next(m for m in d["models"] if m["id"]==mid)
            for key,table in self.matrices.items():
                values=[[float(table.item(i,j).text()) for j in range(table.columnCount())] for i in range(table.rowCount())]
                m[key]=values[0] if key in ("numerator","denominator") else values
            self.commit(Project.from_dict(d),False)
        except Exception as e: self.status.setText(str(e))

    def analyze(self):
        try:
            m=next(m for m in self.project.as_dict()["models"] if m["id"]==self.model_select.currentText());s=parse_model(m)
            self.analysis_figure.clear();kind=self.analysis_kind.currentText()
            if kind=="Bode":
                max_w=min(1e3,np.pi/s.sample_s) if s.sample_s else 1e3;w=np.unique(np.r_[np.geomspace(max_w/1e6,max_w,500),[1.] if max_w>=1 else []]);f=frequency_response(s,w)
                a,b=self.analysis_figure.subplots(2,1,sharex=True)
                for i,j in np.ndindex((s.p,s.m)):
                    a.semilogx(w,f["db"][:,i,j],label=f"G{i+1}{j+1}");b.semilogx(w,f["phase_deg"][:,i,j])
                a.set_ylabel("Magnitude (dB)");b.set_ylabel("Phase (deg)");b.set_xlabel("Angular frequency (rad/s)");a.legend()
            elif kind=="Poles":
                a=self.analysis_figure.add_subplot();st=stability(s);p=st["poles"];a.scatter(p.real,p.imag,marker="x",label="Internal poles")
                if (s.m,s.p)==(1,1):
                    z=zeros(s);a.scatter(z.real,z.imag,facecolors="none",edgecolors="C1",label="Zeros")
                a.legend()
                if s.domain=="discrete":
                    theta=np.linspace(0,2*np.pi,200);a.plot(np.cos(theta),np.sin(theta),"--");a.set_aspect("equal")
                else: a.axvline(0,color="black",linestyle="--")
                a.set_title(st["classification"]);a.set_xlabel("Real");a.set_ylabel("Imaginary")
            elif kind=="Root locus":
                a=self.analysis_figure.add_subplot();p=root_locus(s,np.linspace(0,20,200));a.plot(p.real,p.imag);a.set_title("Negative feedback, gain 0–20");a.set_xlabel("Real");a.set_ylabel("Imaginary")
            else:
                if (s.m,s.p)!=(1,1): raise ValueError("Nyquist preview requires SISO")
                max_w=min(1e3,np.pi/s.sample_s) if s.sample_s else 1e3;f=frequency_response(s,np.geomspace(max_w/1e6,max_w,1000));g=f["complex"][:,0,0]
                a=self.analysis_figure.add_subplot();a.plot(g.real,g.imag);a.plot(g.real,-g.imag);a.scatter([-1],[0],marker="x");a.set_title("Finite-grid Nyquist preview — not a certificate");a.set_xlabel("Real");a.set_ylabel("Imaginary")
            for ax in self.analysis_figure.axes: ax.grid(alpha=.25)
            self.analysis_canvas.draw_idle();self.tabs.setCurrentIndex(2)
        except Exception as e: self.status.setText(str(e))

    def run(self):
        if self.editor_dirty and not self.apply(): return
        try: compile_graph(self.project)
        except Exception as e: self.status.setText(str(e));return
        self.request+=1
        if self.worker is not None:
            self.queued=(self.project,self.request);self.worker.stop.set();return
        self.start_worker(self.project,self.request)

    def start_worker(self,project,request,output=None,result=None,formats=None):
        self.worker=Worker(project,request,output,result,formats)
        self.worker.completed.connect(self.worker_result,Qt.ConnectionType.QueuedConnection);self.worker.failed.connect(self.worker_error,Qt.ConnectionType.QueuedConnection)
        self.worker.progress.connect(self.worker_progress,Qt.ConnectionType.QueuedConnection)
        self.worker.finished.connect(self.worker_finished,Qt.ConnectionType.QueuedConnection);self.worker.start();self.status.setText("Working…")

    def cancel(self):
        self.queued=None
        if self.worker: self.worker.stop.set();self.status.setText("Cancellation requested")

    @Slot(float,int)
    def worker_progress(self,p,q):
        if q==self.request: self.status.setText(f"Simulating {p:.0%}")

    @Slot(str,int)
    def worker_error(self,message,request):
        if request==self.request: self.status.setText(message)

    @Slot()
    def worker_finished(self):
        worker=self.sender()
        if worker is not self.worker: return
        self.worker=None;worker.deleteLater()
        if self.closing: QTimer.singleShot(0,self.close);return
        if self.queued:
            p,q=self.queued;self.queued=None;self.start_worker(p,q)

    @Slot(object,int)
    def worker_result(self,r,request):
        if request!=self.request: return
        if isinstance(r,dict): self.status.setText("Export complete");return
        if self.editor_dirty or r.project_digest!=self.project.digest:
            self.status.setText("Discarded stale run");return
        if self.result is not None and self.result.complete: self.previous=self.result
        self.result=r;self.update_freshness();self.redraw_plots();self.timeline.setRange(0,max(0,len(r.time_s)-1));self.timeline.setValue(0)
        self.status.setText(f"{len(r.time_s)} samples; "+("complete" if r.complete else str(r.diagnostics)))
        self.scrub(0)

    def _sync_range(self,target,limits):
        if self.range_sync: return
        lo,hi=map(float,limits)
        if not np.isfinite([lo,hi]).all() or hi<=lo: return
        current=target.viewRange()[0]
        if np.allclose(current,[lo,hi],rtol=1e-12,atol=1e-12): return
        self.range_sync=True
        try: target.setXRange(lo,hi,padding=0)
        finally: self.range_sync=False

    def sync_trace_range(self,view,limits):
        self._sync_range(self.detail_view,limits)

    def sync_detail_range(self,view,limits):
        self._sync_range(self.trace_view,limits)

    def _sync_curves(self,plot,items,series,fills=None,bands=None):
        """Keep curve/legend ownership stable across repeated and partial runs."""
        bands=bands or {}
        if fills is not None:
            for key,fill in list(fills.items()):
                if key not in bands or any(k not in series for k in key):
                    plot.removeItem(fill);del fills[key]
        legend=plot.getPlotItem().legend
        for key in list(items):
            if key not in series:
                curve=items.pop(key)
                # PlotItem.removeItem removes its legend sample before detaching
                # the curve. Do not clear the ViewBox or reparent the cursor.
                plot.removeItem(curve)
        for key,(t,y,label,pen) in series.items():
            if key in items:
                items[key].setData(t,y,connect="finite")
            else:
                curve=plot.plot(t,y,name=label,pen=pen,connect="finite")
                curve.setDownsampling(auto=True,method="peak")
                items[key]=curve
        if fills is not None:
            for key in bands:
                if key not in fills:
                    lo,hi=key
                    fill=pg.FillBetweenItem(items[lo],items[hi],brush=pg.mkBrush(80,160,210,65))
                    plot.addItem(fill);fills[key]=fill
        # A legend only references currently attached named curves.
        if legend is not None and not items: legend.hide()
        elif legend is not None: legend.show()

    def redraw_plots(self,*_):
        if self.result is None: return
        r=self.result;traces={};details={};bands={}
        for i,(name,values,unit) in enumerate(derived_signals(r)):
            if "±1σ" in name:
                lo=(name,0);hi=(name,1)
                details[lo]=(r.time_s,values[:,0],name+" ("+str(unit)+")",pg.intColor(i))
                details[hi]=(r.time_s,values[:,1],None,pg.intColor(i))
                bands[(lo,hi)]=True
            else:
                for j,y in enumerate(values.T):
                    details[(name,j)]=(r.time_s,y,f"{name}[{j}] ({unit})",pg.intColor(i+j))
        for i,(name,a) in enumerate(r.arrays.items()):
            for j,y in enumerate(a.T):
                label=f"{name}[{j}] ({channel_label(r.units,name,j)})"
                traces[("current",label)]=(r.time_s,y,label,pg.intColor(i*3+j))
        p=self.previous
        if self.compare.isChecked() and p and p.complete and r.complete and dict(p.units)==dict(r.units) and np.array_equal(p.time_s,r.time_s):
            for i,(name,a) in enumerate(p.arrays.items()):
                for j,y in enumerate(a.T):
                    label=f"Previous {name}[{j}] ({channel_label(p.units,name,j)})"
                    traces[("previous",label)]=(p.time_s,y,label,pg.mkPen(pg.intColor(i*3+j),style=Qt.PenStyle.DashLine))
        self._sync_curves(self.plot,self.trace_items,traces)
        self._sync_curves(self.detail_plot,self.detail_items,details,self.detail_fills,bands)
        clock=(r.config.sample_s,r.config.duration_s)
        if clock!=self.plot_clock:
            self.plot_clock=clock
            end=max(clock)
            self.trace_view.setXRange(0,end,padding=0)
            self._sync_range(self.detail_view,(0,end))

    def scrub(self,k):
        if self.result is None or k>=len(self.result.time_s): return
        r=self.result;t=r.time_s[k];self.cursor.setValue(t);self.detail_cursor.setValue(t);self.update_freshness()
        values=" | ".join(f"{n}={np.array2string(a[k],precision=4)}" for n,a in r.arrays.items())
        stale="STALE | " if self.editor_dirty or r.project_digest!=self.project.digest else ""
        self.status.setText(f"{stale}t={t:.4f} s | "+values+("" if r.complete else " | PARTIAL"))
        if self.tabs.currentIndex()==1:
            try: draw_scene(self.scene_ax,r.time_s,r.arrays,descriptor(r.project_snapshot),t);self.scene_canvas.draw_idle()
            except Exception as e: self.status.setText(str(e))

    def advance(self):
        if self.result is None: return
        if not len(self.result.time_s): return
        elapsed=(monotonic()-self.play_start)*float(self.speed.currentText())
        now=self.play_origin+elapsed;end=float(self.result.time_s[-1])
        if now>=end: self.timer.stop();now=end
        self.timeline.setValue(min(self.timeline.maximum(),int(now/self.result.config.sample_s+1e-9)))

    def play(self):
        if self.timer.isActive(): self.timer.stop()
        elif self.result is not None and len(self.result.time_s):
            self.play_origin=float(self.result.time_s[self.timeline.value()]);self.play_start=monotonic();self.timer.start(33)

    def export(self):
        if self.worker is not None: self.status.setText("Finish current job first");return
        if self.result is None or not self.result.complete or self.editor_dirty or self.result.project_digest!=self.project.digest:
            self.status.setText("A completed current-revision run is required");return
        path,_=QFileDialog.getSaveFileName(self,"New export directory",str(Path.cwd()/"export"))
        if path:
            choice,ok=QInputDialog.getItem(self,"Export profile","Formats",["Scientific bundle (CSV, NPZ, SVG, PNG)","Scientific bundle + MP4"],0,False)
            if not ok: return
            formats=("npz","csv","json","svg","png")+(("mp4",) if "MP4" in choice else ())
            self.request+=1;self.start_worker(self.project,self.request,path,self.result,formats)

    def closeEvent(self,event):
        if self.worker is not None:
            self.closing=True;self.cancel();event.ignore();return
        self.timer.stop();event.accept()

def launch(path=None):
    app=QApplication.instance() or QApplication([])
    win=Studio(load_project(path) if path else None);win.show();return app.exec()
