"""Native QWidget trace renderer. No QGraphicsScene or recursive auto-ranging."""
from dataclasses import dataclass
import math
import numpy as np
from PySide6.QtCore import Qt,QPointF,QRectF,Signal
from PySide6.QtGui import QColor,QPainter,QPainterPath,QPen,QImage,QPolygonF
from PySide6.QtWidgets import QWidget,QSizePolicy

PALETTE=("#55d4e4","#f6ba65","#a8d88d","#bba9fa","#f195a5","#7db6ff","#e1dc8a","#9fd5c4")
def trace_color(i):
    return PALETTE[i%len(PALETTE)]

@dataclass
class Trace:
    time: object
    values: object
    label: str | None
    color: str
    dashed: bool=False

def visible_samples(t,y,limits,pixels):
    """Visible interval with adjacent endpoints, extrema in chronological order.
    Invalid samples split finite runs; decimation never bridges a missing interval.
    """
    if not len(t): return []
    lo,hi=limits
    a=max(0,int(np.searchsorted(t,lo,"left"))-1)
    b=min(len(t),int(np.searchsorted(t,hi,"right"))+1)
    if a>=b: return []
    valid=np.isfinite(y[a:b])
    cuts=np.flatnonzero(np.diff(np.r_[False,valid,False]))
    out=[]
    for start,stop in zip(cuts[::2]+a,cuts[1::2]+a):
        if stop-start<=2*pixels:
            indices=np.arange(start,stop)
        else:
            # Time-axis pixel bins, not sample-index bins.
            bins=np.floor((t[start:stop]-lo)/(hi-lo)*pixels).clip(-1,pixels).astype(int)
            edges=np.r_[0,np.flatnonzero(np.diff(bins))+1,stop-start]
            indices=[start,stop-1]
            for i,j in zip(edges[:-1],edges[1:]):
                q=y[start+i:start+j]
                indices.extend((start+i+int(np.argmin(q)),start+i+int(np.argmax(q))))
            indices=np.array(sorted(set(indices)),dtype=int)
        out.append(indices)
    return out

class TraceView(QWidget):
    range_changed=Signal(object)
    time_selected=Signal(float)

    def __init__(self,title):
        super().__init__()
        self.title=title;self.traces={};self.bands={};self.limits=(0.,1.);self._cursor=0.
        self._image=None;self._drag=None
        self.setMinimumHeight(116);self.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Expanding)
        self.setAccessibleName(title+"; wheel zoom, left drag pan, click select time, double click reset")
        self.setMouseTracking(True)

    @property
    def legend_labels(self):
        return tuple(v.label for v in self.traces.values() if v.label is not None)

    def set_series(self,series,bands=()):
        for key in list(self.traces):
            if key not in series: del self.traces[key]
        for key,(t,y,label,color,dashed) in series.items():
            if key in self.traces:
                v=self.traces[key];v.time=t;v.values=y;v.label=label;v.color=color;v.dashed=dashed
            else: self.traces[key]=Trace(t,y,label,color,dashed)
        self.bands={key:True for key in bands if all(k in self.traces for k in key)}
        self.setToolTip("\n".join(self.legend_labels))
        self.invalidate()

    def invalidate(self):
        self._image=None;self.update()

    def set_range(self,lo,hi,notify=True):
        lo,hi=float(lo),float(hi)
        if not math.isfinite(lo) or not math.isfinite(hi) or hi<=lo: return
        if self.limits==(lo,hi): return
        self.limits=(lo,hi);self.invalidate()
        if notify: self.range_changed.emit(self.limits)

    def setValue(self,t):
        self._cursor=float(t);self.update()

    def value(self): return self._cursor

    def _rect(self):
        return QRectF(62,23,max(1,self.width()-77),max(1,self.height()-52))

    def _y_limits(self):
        lo,hi=self.limits;mn=math.inf;mx=-math.inf
        for trace in self.traces.values():
            t,y=trace.time,trace.values
            a=max(0,int(np.searchsorted(t,lo))-1);b=min(len(t),int(np.searchsorted(t,hi,"right"))+1)
            q=y[a:b];q=q[np.isfinite(q)]
            if q.size: mn=min(mn,float(q.min()));mx=max(mx,float(q.max()))
        if not math.isfinite(mn): return -1.,1.
        scale=max(abs(mn),abs(mx),1e-300)
        if mx==mn: return mn-.1*max(1.,scale),mx+.1*max(1.,scale)
        pad=.07*(mx/scale-mn/scale)*scale
        return max(-np.finfo(float).max,mn-pad),min(np.finfo(float).max,mx+pad)

    def _render(self):
        w,h=max(1,self.width()),max(1,self.height());image=QImage(w,h,QImage.Format.Format_ARGB32_Premultiplied)
        image.fill(QColor("#142334"));p=QPainter(image);p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r=self._rect();lo,hi=self.limits;mn,mx=self._y_limits()
        scale=max(abs(mn),abs(mx),1e-300);ys=max(mx/scale-mn/scale,1e-300)
        def xy(t,y):
            return QPointF(r.left()+(float(t)-lo)/(hi-lo)*r.width(),r.bottom()-(float(y)/scale-mn/scale)/ys*r.height())
        p.setPen(QColor("#dce8f4"));p.drawText(10,16,self.title)
        for frac in np.linspace(0,1,5):
            x=r.left()+frac*r.width();y=r.bottom()-frac*r.height()
            p.setPen(QPen(QColor("#30465a"),1));p.drawLine(QPointF(x,r.top()),QPointF(x,r.bottom()));p.drawLine(QPointF(r.left(),y),QPointF(r.right(),y))
            p.setPen(QColor("#a8bdce"));p.drawText(QRectF(x-31,r.bottom()+3,62,18),Qt.AlignmentFlag.AlignHCenter,f"{lo+frac*(hi-lo):.4g}")
            p.drawText(QRectF(1,y-8,56,16),Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter,f"{((1-frac)*mn/scale+frac*mx/scale)*scale:.3g}")
        p.setPen(QColor("#a8bdce"));p.drawText(QRectF(0,h-15,w,14),Qt.AlignmentFlag.AlignHCenter,"Time (s)")
        p.save();p.setClipRect(r);pixels=max(1,int(r.width()))
        for lower,upper in self.bands:
            a,b=self.traces[lower],self.traces[upper]
            if not np.array_equal(a.time,b.time): continue
            # Retain extrema from both band boundaries, using the same sample indices.
            aa=visible_samples(a.time,a.values,self.limits,pixels)
            bb=visible_samples(b.time,b.values,self.limits,pixels)
            if len(aa)==len(bb):
                for i,j in zip(aa,bb):
                    indices=np.union1d(i,j);indices=indices[np.isfinite(a.values[indices])&np.isfinite(b.values[indices])]
                    if len(indices)<2: continue
                    poly=[xy(a.time[k],a.values[k]) for k in indices]+[xy(b.time[k],b.values[k]) for k in indices[::-1]]
                    c=QColor(a.color);c.setAlpha(50);p.setBrush(c);p.setPen(Qt.PenStyle.NoPen);p.drawPolygon(QPolygonF(poly))
        for trace in self.traces.values():
            pen=QPen(QColor(trace.color),1.5)
            if trace.dashed: pen.setStyle(Qt.PenStyle.DashLine)
            p.setPen(pen);p.setBrush(Qt.BrushStyle.NoBrush)
            for indices in visible_samples(trace.time,trace.values,self.limits,pixels):
                if len(indices)==1:
                    k=indices[0];p.drawPoint(xy(trace.time[k],trace.values[k]));continue
                k=indices[0];path=QPainterPath(xy(trace.time[k],trace.values[k]))
                for k in indices[1:]: path.lineTo(xy(trace.time[k],trace.values[k]))
                p.drawPath(path)
        p.restore()
        # Compact legend; the tooltip exposes every channel and unit, even on small viewports.
        x=r.left();y=r.top()+2;metrics=p.fontMetrics();shown=0
        for trace in self.traces.values():
            if trace.label is None: continue
            label=metrics.elidedText(trace.label,Qt.TextElideMode.ElideRight,max(24,int(r.width())-30));width=metrics.horizontalAdvance(label)+25
            if x+width>r.right(): x=r.left();y+=16
            if y+16>r.top()+min(48,r.height()/2): break
            p.fillRect(QRectF(x,y,width,15),QColor(20,35,52,215));p.setPen(QPen(QColor(trace.color),2));p.drawLine(QPointF(x+3,y+8),QPointF(x+16,y+8));p.setPen(QColor("#dce8f4"));p.drawText(QPointF(x+20,y+12),label)
            x+=width+4;shown+=1
        if shown<len(self.legend_labels):
            p.setPen(QColor("#a8bdce"));p.drawText(QRectF(r.left(),r.top(),r.width()-3,17),Qt.AlignmentFlag.AlignRight,"+ more (hover)")
        p.end();return image

    def paintEvent(self,event):
        if self._image is None or self._image.size()!=self.size(): self._image=self._render()
        p=QPainter(self);p.drawImage(0,0,self._image)
        r=self._rect();lo,hi=self.limits
        if lo<=self._cursor<=hi:
            x=r.left()+(self._cursor-lo)/(hi-lo)*r.width()
            p.setPen(QPen(QColor("#f4f7fc"),1,Qt.PenStyle.DashLine));p.drawLine(QPointF(x,r.top()),QPointF(x,r.bottom()))
        p.end()

    def _time_at(self,x):
        r=self._rect();a=np.clip((x-r.left())/r.width(),0.,1.)
        return float(self.limits[0]+a*(self.limits[1]-self.limits[0]))

    def wheelEvent(self,event):
        lo,hi=self.limits;c=self._time_at(event.position().x());factor=.8 if event.angleDelta().y()>0 else 1.25
        self.set_range(c+(lo-c)*factor,c+(hi-c)*factor);event.accept()

    def mousePressEvent(self,event):
        if event.button()==Qt.MouseButton.LeftButton:
            self._drag=(event.position().x(),self.limits);event.accept()
        else: super().mousePressEvent(event)

    def mouseMoveEvent(self,event):
        if self._drag is not None:
            start,(lo,hi)=self._drag
            delta=(start-event.position().x())/self._rect().width()*(hi-lo)
            if abs(start-event.position().x())>3: self.set_range(lo+delta,hi+delta)
            event.accept()
        else: super().mouseMoveEvent(event)

    def mouseReleaseEvent(self,event):
        if self._drag is not None:
            start,_=self._drag;self._drag=None
            if abs(start-event.position().x())<=3: self.time_selected.emit(self._time_at(event.position().x()))
            event.accept()
        else: super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self,event):
        end=max((float(v.time[-1]) for v in self.traces.values() if len(v.time)),default=1.)
        self.set_range(0,max(end,1e-12));event.accept()
