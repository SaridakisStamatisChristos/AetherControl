"""Qt diagram editor with typed ports, transactional connections and moving wires."""
from PySide6.QtCore import Qt,Signal,QPointF
from PySide6.QtGui import QPen,QBrush,QColor,QPainterPath,QPolygonF,QPainter
from PySide6.QtWidgets import QGraphicsView,QGraphicsScene,QGraphicsRectItem,QGraphicsEllipseItem,QGraphicsPathItem,QGraphicsSimpleTextItem,QGraphicsItem
from .graph import describe_ports

class Port(QGraphicsEllipseItem):
    def __init__(self,node,name,output,x,y):
        super().__init__(-5,-5,10,10,node)
        self.name=name;self.output=output
        self.setPos(x,y);self.setBrush(QBrush(QColor("#21a5bb" if output else "#e2a04b")))
        self.setPen(QPen(QColor("#24374a"),1))
        self.setZValue(3);self.setToolTip(name)

class Node(QGraphicsRectItem):
    def __init__(self,block,inputs,outputs,view):
        self.block=block;self.view=view
        height=max(82,40+24*max(len(inputs),len(outputs)))
        super().__init__(0,0,180,height)
        self.setPen(QPen(QColor("#7fa8bd"),1.4));self.setBrush(QBrush(QColor("#253a50")))
        self.setFlags(QGraphicsItem.GraphicsItemFlag.ItemIsMovable|QGraphicsItem.GraphicsItemFlag.ItemIsSelectable|QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges)
        title=QGraphicsSimpleTextItem(block["id"]+"  ·  "+block["kind"],self);title.setPos(10,9);title.setBrush(QBrush(QColor("#eaf3f8")))
        for output,ports in ((False,inputs),(True,outputs)):
            for i,name in enumerate(ports):
                y=40+24*i;p=Port(self,name,output,180 if output else 0,y);view.ports[name]=p
                text=QGraphicsSimpleTextItem(name.split(".")[1],self)
                text.setBrush(QBrush(QColor("#c9dce6")))
                text.setPos(170-text.boundingRect().width() if output else 10,y-9)
    def itemChange(self,change,value):
        if change==QGraphicsItem.GraphicsItemChange.ItemPositionHasChanged and hasattr(self,"view"):
            self.view.update_wires()
        return super().itemChange(change,value)
    def mouseReleaseEvent(self,event):
        super().mouseReleaseEvent(event);self.view.layout_changed.emit(self.view.positions())

class Wire(QGraphicsPathItem):
    def __init__(self,a,b):
        super().__init__();self.a=a;self.b=b
        self.setPen(QPen(QColor("#79b4c6"),2));self.setZValue(-1);self.update_path()
    def update_path(self):
        a,b=self.a.scenePos(),self.b.scenePos()
        mid=(a.x()+b.x())/2 if b.x()>=a.x() else max(a.x(),b.x())+45
        path=QPainterPath(a);path.lineTo(mid,a.y());path.lineTo(mid,b.y());path.lineTo(b.x()-8,b.y())
        self.setPath(path)
    def paint(self,painter,option,widget=None):
        super().paint(painter,option,widget)
        b=self.b.scenePos();painter.setBrush(QBrush(QColor("#79b4c6")));painter.setPen(Qt.PenStyle.NoPen)
        painter.drawPolygon(QPolygonF([b,QPointF(b.x()-10,b.y()-5),QPointF(b.x()-10,b.y()+5)]))

class Diagram(QGraphicsView):
    connect_requested=Signal(str,str)
    layout_changed=Signal(object)
    delete_requested=Signal(str)
    selection_changed=Signal(str)
    def __init__(self):
        super().__init__();self.setScene(QGraphicsScene(self));self.ports={};self.nodes={};self.wires=[]
        self.pending=None;self.preview=None
        self.setRenderHint(QPainter.RenderHint.Antialiasing);self.setBackgroundBrush(QBrush(QColor("#172638")))
        self.setDragMode(QGraphicsView.DragMode.RubberBandDrag);self.pan_origin=None
        self.setAccessibleName("Causal block diagram; middle mouse pans, wheel zooms, Tab selects node")
        self.scene().selectionChanged.connect(self.selected)
    def selected(self):
        items=self.scene().selectedItems()
        self.selection_changed.emit(items[0].block["id"] if items and isinstance(items[0],Node) else "")
    def positions(self):
        return {k:[v.pos().x(),v.pos().y()] for k,v in self.nodes.items()}
    def set_project(self,project,fit=True):
        self.pending=None;self.preview=None;self.wires=[];self.nodes={};self.ports={};self.scene().clear()
        d=project.as_dict();ins,outs=describe_ports(project)
        positions=d.get("layout",{}).get("positions",{})
        for i,b in enumerate(d["graph"]["blocks"]):
            bid=b["id"];node=Node(b,[k for k in ins if k.startswith(bid+".")],[k for k in outs if k.startswith(bid+".")],self)
            self.scene().addItem(node);node.setPos(*positions.get(bid,[(i%4)*240,(i//4)*160]));self.nodes[bid]=node
        for e in d["graph"]["edges"]:
            if e["from"] in self.ports and e["to"] in self.ports:
                wire=Wire(self.ports[e["from"]],self.ports[e["to"]]);self.scene().addItem(wire);self.wires.append(wire)
        self.scene().setSceneRect(self.scene().itemsBoundingRect().adjusted(-100,-100,100,100))
        if fit and self.nodes: self.fitInView(self.sceneRect(),Qt.AspectRatioMode.KeepAspectRatio)
    def update_wires(self):
        for wire in self.wires: wire.update_path()
    def wheelEvent(self,event):
        factor=1.15 if event.angleDelta().y()>0 else 1/1.15
        if .08<self.transform().m11()*factor<8: self.scale(factor,factor)
    def mousePressEvent(self,event):
        if event.button()==Qt.MouseButton.MiddleButton:
            self.pan_origin=event.position().toPoint();event.accept();return
        item=self.itemAt(event.position().toPoint())
        if isinstance(item,Port) and item.output:
            self.pending=item
            self.preview=self.scene().addPath(QPainterPath(item.scenePos()),QPen(QColor("#e2a04b"),2,Qt.PenStyle.DashLine))
            event.accept();return
        super().mousePressEvent(event)
    def mouseMoveEvent(self,event):
        if self.pan_origin is not None:
            point=event.position().toPoint();delta=point-self.pan_origin;self.pan_origin=point
            self.horizontalScrollBar().setValue(self.horizontalScrollBar().value()-delta.x());self.verticalScrollBar().setValue(self.verticalScrollBar().value()-delta.y());event.accept();return
        if self.pending is not None:
            path=QPainterPath(self.pending.scenePos());path.lineTo(self.mapToScene(event.position().toPoint()));self.preview.setPath(path);return
        super().mouseMoveEvent(event)
    def mouseReleaseEvent(self,event):
        if self.pan_origin is not None:
            self.pan_origin=None;event.accept();return
        if self.pending is not None:
            a=self.pending;self.scene().removeItem(self.preview);self.preview=None;self.pending=None
            b=self.itemAt(event.position().toPoint())
            if isinstance(b,Port) and not b.output: self.connect_requested.emit(a.name,b.name)
            event.accept();return
        super().mouseReleaseEvent(event)
    def keyPressEvent(self,event):
        if event.key()==Qt.Key.Key_Tab and self.nodes:
            items=list(self.nodes.values());current=self.scene().selectedItems();i=items.index(current[0]) if current and current[0] in items else -1
            self.scene().clearSelection();items[(i+1)%len(items)].setSelected(True);event.accept();return
        if event.key()==Qt.Key.Key_Delete:
            items=self.scene().selectedItems()
            if items and isinstance(items[0],Node): self.delete_requested.emit(items[0].block["id"])
            return
        super().keyPressEvent(event)
