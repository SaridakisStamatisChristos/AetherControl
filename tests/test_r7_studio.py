import os
import time
import faulthandler
import numpy as np
import pytest
from aethercontrol.inspection import minmax_indices,uncertainty
from aethercontrol import simulate
from aethercontrol.experiments import example

def test_peak_and_uncertainty():
    y=np.zeros(100_000);y[12345]=37;y[54321]=-12
    i=minmax_indices(y,200);assert 12345 in i and 54321 in i and len(i)<=402
    lo,hi=uncertainty(np.array([[2.]]),np.array([[.25]]))
    np.testing.assert_equal(lo,[[1.5]]);np.testing.assert_equal(hi,[[2.5]])

@pytest.fixture
def bounded_gui_test():
    faulthandler.dump_traceback_later(60,exit=True)
    try: yield
    finally: faulthandler.cancel_dump_traceback_later()

@pytest.mark.studio
def test_r7_graph_and_worker(tmp_path,monkeypatch,bounded_gui_test):
    if os.environ.get("AETHER_STUDIO_REQUIRED")!="1": pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication,QFileDialog
    from PySide6.QtCore import QTimer
    import aethercontrol.studio as gui
    app=QApplication.instance() or QApplication([])
    p=example("first_order_loop");w=gui.Studio(p);w.resize(1024,768);w.show();app.processEvents()
    w.move_nodes({"r":[0,0],"e":[240,0],"c":[480,0],"p":[720,0]})
    assert w.project.digest==p.digest and w.project.file_digest!=p.file_digest
    w.delete_block("c");assert all("c." not in e["from"] and "c." not in e["to"] for e in w.project.as_dict()["graph"]["edges"])
    w.undo();assert w.project.digest==p.digest
    monkeypatch.setattr(QFileDialog,"getOpenFileName",lambda *a:("",""))
    old=w.project.file_digest;w.open();assert w.project.file_digest==old
    w.result=simulate(p);w.redraw_plots();w.timeline.setRange(0,500);w.timeline.setValue(100)
    # Redraws must preserve cursor, curve and legend ownership.
    curves=dict(w.trace_items)
    for _ in range(10):
        w.redraw_plots();app.processEvents()
        assert all(w.trace_items[key] is item for key,item in curves.items())
        assert len(w.plot.legend_labels)==len(curves)
    assert w.cursor is w.plot and w.plot.parent() is not None
    w.plot.set_range(.25,1.25);app.processEvents()
    np.testing.assert_allclose(w.detail_plot.limits,[.25,1.25],atol=1e-10)
    w.detail_plot.set_range(.5,2.);app.processEvents()
    np.testing.assert_allclose(w.plot.limits,[.5,2.],atol=1e-10)
    w.previous=w.result;w.compare.setChecked(True);app.processEvents()
    assert len(w.plot.legend_labels)==2*len(curves)
    w.compare.setChecked(False);app.processEvents()
    assert len(w.plot.legend_labels)==len(curves)
    w.result=simulate(example("noisy_kalman"));w.redraw_plots();app.processEvents()
    assert w.detail_plot.bands
    w.result=simulate(p);w.redraw_plots();app.processEvents()
    assert not w.detail_plot.bands and len(w.plot.legend_labels)==len(curves)
    assert w.detail_cursor.value()==pytest.approx(1)
    from PySide6.QtTest import QTest
    from PySide6.QtCore import QPoint,Qt
    box=w.plot._rect();x=round(box.left()+box.width()/2);y=round(box.center().y())
    QTest.mouseClick(w.plot,Qt.MouseButton.LeftButton,pos=QPoint(x,y));app.processEvents()
    assert w.cursor.value()==pytest.approx(1.25,abs=.03)
    assert w.detail_cursor.value()==w.cursor.value()
    w.editor.insertPlainText(" ");assert "STALE" in w.freshness.text()
    monkeypatch.setattr(QFileDialog,"getSaveFileName",lambda *a:("",""))
    dirty=w.editor.toPlainText();w.save();assert w.editor_dirty and w.editor.toPlainText()==dirty
    w.refresh()
    # Slow bounded chunk uses real simulator. Timer activity and cancellation use the actual worker.
    ticks=[];timer=QTimer();timer.timeout.connect(lambda:ticks.append(time.monotonic()));timer.start(5)
    def slow(plan,progress=None,cancel=None):
        def check(): time.sleep(.002);return cancel()
        return simulate(plan,progress=progress,cancel=check)
    monkeypatch.setattr(gui,"simulate",slow)
    def pump_until(done,limit):
        deadline=time.monotonic()+limit
        while not done() and time.monotonic()<deadline: app.processEvents();time.sleep(.001)
        assert done()
    try:
        for _ in range(20):
            before=len(ticks);w.run();pump_until(lambda:len(ticks)>before,1)
            start=time.monotonic();w.cancel()
            pump_until(lambda:w.worker is None,2)
            assert time.monotonic()-start<.25
            assert w.result is not None and not w.result.complete
            assert len(w.plot.legend_labels)==len(curves)
            assert all(np.array_equal(item.time,w.result.time_s) for item in w.trace_items.values())
        assert len(ticks)>1
    finally:
        timer.stop()
        w.cancel()
        if w.worker is not None:
            w.worker.wait(2000)
            app.processEvents()
    w.worker_result(simulate(example("sampled_delay")),w.request)
    assert w.status.text()=="Discarded stale run"
    screenshot=tmp_path/"r7-studio.png";assert w.grab().save(str(screenshot))
    evidence=os.environ.get("AETHER_SCREENSHOT_DIR")
    if evidence:
        from pathlib import Path
        d=Path(evidence);d.mkdir(parents=True,exist_ok=True);assert w.grab().save(str(d/"studio.png"))
    w.close();app.processEvents()

@pytest.mark.studio
def test_native_trace_peak_and_gap():
    if os.environ.get("AETHER_STUDIO_REQUIRED")!="1": pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication
    from aethercontrol.traceview import TraceView,visible_samples
    app=QApplication.instance() or QApplication([])
    t=np.arange(100_000)*.001;y=np.zeros(len(t));y[12345]=37;y[54321]=-12;y[40000:40010]=np.nan
    parts=visible_samples(t,y,(0,100),200)
    assert len(parts)==2 and 12345 in parts[0] and 54321 in parts[1]
    assert sum(map(len,parts))<=410
    w=TraceView("Peak and gap");w.resize(640,180);w.set_series({"a":(t,y,"A (1)","#55d4e4",False)})
    w.set_range(0,100);w.show();app.processEvents()
    assert not w.grab().isNull()
    assert w.legend_labels==("A (1)",)
    w.close();app.processEvents()
