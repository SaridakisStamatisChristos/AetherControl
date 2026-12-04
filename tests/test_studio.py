import os
import time
import pytest
import numpy as np

@pytest.mark.studio
def test_desktop_edit_and_run(tmp_path):
    if os.environ.get("AETHER_STUDIO_REQUIRED")!="1":
        pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication,QTableWidgetItem
    from aethercontrol.studio import Studio
    from aethercontrol import simulate,load_project,save_project
    from aethercontrol.experiments import example
    app=QApplication.instance() or QApplication([])
    p=example("first_order_loop")
    w=Studio(p);w.resize(1024,768);w.show();app.processEvents()
    w.select_block("c");w.inspector.setPlainText('{"gain":[[3]],"input_unit":"1","output_unit":"1"}');w.apply_inspector()
    assert w.project.digest!=p.digest
    w.undo();assert w.project.digest==p.digest
    old=w.project.digest
    w.connect_ports("c.out","c.in")
    assert w.project.digest==old
    w.matrices["A"].setItem(0,0,QTableWidgetItem("-2"));w.apply_matrices()
    assert w.project.digest!=old
    path=tmp_path/"test project.json";save_project(w.project,path);assert load_project(path).digest==w.project.digest
    w.run();deadline=time.monotonic()+15
    while w.worker is not None and time.monotonic()<deadline:
        app.processEvents();time.sleep(.01)
    assert w.worker is None and w.result is not None and w.result.complete
    expected=simulate(w.project)
    np.testing.assert_array_equal(w.result.arrays["p.out"],expected.arrays["p.out"])
    w.timeline.setValue(100);assert w.cursor.value()==pytest.approx(w.result.time_s[100])
    screenshot=tmp_path/"studio.png";assert w.grab().save(str(screenshot));assert screenshot.stat().st_size>10000
    w.close();app.processEvents()
