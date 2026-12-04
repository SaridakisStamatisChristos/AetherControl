"""Native Qt workspace: project editing, causal diagram and recorded trace playback."""
import json
import threading
from pathlib import Path
import numpy as np
from PySide6.QtCore import Qt,QThread,Signal,QTimer
from PySide6.QtGui import QPen,QBrush,QColor,QAction
from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,QComboBox,QPushButton,QPlainTextEdit,QSplitter,QGraphicsScene,QGraphicsView,QGraphicsItem,QFileDialog,QLabel,QSlider)
import pyqtgraph as pg
from .experiments import names,example
from .schema import Project,load_project,save_project
from .graph import compile_graph,simulate
from .export import export_run

class Worker(QThread):
    finished_run=Signal(object)
    failed=Signal(str)
    def __init__(self,project):
        super().__init__();self.project=project;self.stop=threading.Event()
    def run(self):
        try: self.finished_run.emit(simulate(compile_graph(self.project),cancel=self.stop.is_set))
        except Exception as e: self.failed.emit(str(e))

class Studio(QMainWindow):
    def __init__(self,project=None):
        super().__init__();self.setWindowTitle("AetherControl — Scientific Workbench");self.resize(1440,900)
        self.project=project or example("first_order_loop");self.result=None;self.worker=None
        root=QWidget();self.setCentralWidget(root);layout=QVBoxLayout(root)
        row=QHBoxLayout();layout.addLayout(row)
        self.gallery=QComboBox();self.gallery.addItems(names());row.addWidget(self.gallery)
        for label,cb in [("Load example",self.load_example),("Open",self.open),("Save",self.save),("Apply edits",self.apply),("Run",self.run),("Cancel",self.cancel),("Export",self.export),("Play / pause",self.play)]:
            b=QPushButton(label);b.clicked.connect(cb);row.addWidget(b)
        split=QSplitter();layout.addWidget(split,1)
        self.editor=QPlainTextEdit();self.editor.setAccessibleName("Project JSON editor");split.addWidget(self.editor)
        right=QSplitter(Qt.Orientation.Vertical);split.addWidget(right)
        self.scene=QGraphicsScene();self.view=QGraphicsView(self.scene);right.addWidget(self.view)
        self.plot=pg.PlotWidget();self.plot.setLabel("bottom","Time",units="s");self.plot.setLabel("left","Signal (units in legend)");self.plot.addLegend();right.addWidget(self.plot)
        self.cursor=pg.InfiniteLine(angle=90,movable=False);self.plot.addItem(self.cursor)
        split.setSizes([420,1000]);right.setSizes([350,500])
        self.timeline=QSlider(Qt.Orientation.Horizontal);self.timeline.setAccessibleName("Recorded time sample");self.timeline.valueChanged.connect(self.scrub);layout.addWidget(self.timeline)
        self.status=QLabel("Ready — simulation only, not hardware-certified");layout.addWidget(self.status)
        self.timer=QTimer(self);self.timer.timeout.connect(self.advance)
        self.editor.textChanged.connect(self.changed)
        for shortcut,cb in [("Ctrl+O",self.open),("Ctrl+S",self.save),("Ctrl+R",self.run)]:
            action=QAction(self);action.setShortcut(shortcut);action.triggered.connect(cb);self.addAction(action)
        self.refresh()

    def changed(self):
        if self.result is not None: self.status.setText("Edited project — recorded run may be stale")

    def refresh(self):
        self.editor.setPlainText(json.dumps(self.project.as_dict(),indent=2));self.diagram()

    def diagram(self):
        self.scene.clear();d=self.project.as_dict();positions=d.get("layout",{}).get("positions",{});nodes={}
        for i,b in enumerate(d["graph"]["blocks"]):
            x,y=positions.get(b["id"],[(i%5)*150,(i//5)*110])
            item=self.scene.addRect(0,0,110,52,QPen(QColor("#407090")),QBrush(QColor("#dceaf2")));item.setPos(x,y)
            item.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable)
            label=self.scene.addText(b["id"]+" : "+b["kind"]);label.setParentItem(item);label.setTextWidth(108);nodes[b["id"]]=item
        self.nodes=nodes
        for e in d["graph"]["edges"]:
            a=nodes[e["from"].split(".")[0]].pos();b=nodes[e["to"].split(".")[0]].pos();mid=(a.x()+110+b.x())/2
            for x1,y1,x2,y2 in [(a.x()+110,a.y()+26,mid,a.y()+26),(mid,a.y()+26,mid,b.y()+26),(mid,b.y()+26,b.x(),b.y()+26)]:
                self.scene.addLine(x1,y1,x2,y2,QPen(QColor("#65869c"),2)).setZValue(-1)
        self.view.fitInView(self.scene.itemsBoundingRect().adjusted(-30,-30,30,30),Qt.AspectRatioMode.KeepAspectRatio)

    def apply(self):
        try:
            p=Project.from_dict(json.loads(self.editor.toPlainText()));compile_graph(p);self.project=p;self.diagram();self.status.setText("Valid project; run to refresh traces");return True
        except Exception as e: self.status.setText(str(e));return False

    def load_example(self):
        self.project=example(self.gallery.currentText());self.refresh()

    def open(self):
        path,_=QFileDialog.getOpenFileName(self,"Open project","","JSON (*.json)")
        if path:
            try: p=load_project(path);compile_graph(p);self.project=p;self.refresh()
            except Exception as e: self.status.setText(str(e))

    def save(self):
        if not self.apply(): return
        path,_=QFileDialog.getSaveFileName(self,"Save project","","JSON (*.json)")
        if path:
            try: save_project(self.project,path);self.status.setText("Saved "+path)
            except Exception as e: self.status.setText(str(e))

    def run(self):
        if self.worker and self.worker.isRunning(): self.status.setText("Cancel current run before starting another");return
        if not self.apply(): return
        self.worker=Worker(self.project);self.worker.finished_run.connect(self.show_result);self.worker.failed.connect(self.status.setText);self.worker.start();self.status.setText("Simulating…")

    def cancel(self):
        if self.worker: self.worker.stop.set()

    def show_result(self,r):
        if r.project_digest!=self.project.digest:
            self.status.setText("Discarded stale run");return
        self.result=r;self.plot.clear();self.plot.addItem(self.cursor)
        for i,(name,a) in enumerate(r.arrays.items()):
            for j,y in enumerate(a.T):
                curve=self.plot.plot(r.time_s,y,name=f"{name}[{j}] ({r.units[name]})",pen=pg.intColor(i*3+j));curve.setDownsampling(auto=True,method="peak")
        self.timeline.setRange(0,max(0,len(r.time_s)-1));self.timeline.setValue(0)
        self.status.setText(f"{len(r.time_s)} samples; "+("complete" if r.complete else str(r.diagnostics)))

    def scrub(self,k):
        if self.result is None or k>=len(self.result.time_s): return
        t=self.result.time_s[k];self.cursor.setValue(t)
        values=" | ".join(f"{n}={np.array2string(a[k],precision=4)}" for n,a in self.result.arrays.items())
        self.status.setText(f"t={t:.4f} s | "+values)

    def advance(self):
        if self.result is None: return
        self.timeline.setValue((self.timeline.value()+max(1,round(.033/self.result.config.sample_s)))%(self.timeline.maximum()+1))

    def play(self):
        if self.timer.isActive(): self.timer.stop()
        else: self.timer.start(33)

    def export(self):
        if self.result is None or not self.result.complete: self.status.setText("A completed run is required");return
        path,_=QFileDialog.getSaveFileName(self,"New export directory",str(Path.cwd()/"export"))
        if path:
            try: export_run(self.result,path);self.status.setText("Exported "+path)
            except Exception as e: self.status.setText(str(e))

    def closeEvent(self,event):
        if self.worker and self.worker.isRunning():
            self.cancel();self.worker.wait()
        event.accept()

def launch(path=None):
    app=QApplication.instance() or QApplication([])
    win=Studio(load_project(path) if path else None);win.show();return app.exec()
