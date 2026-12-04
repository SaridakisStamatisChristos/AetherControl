# R7 E5 failure and repair

Observed failure at bddd2b4: both Ubuntu qualification jobs failed at the 60 s GUI watchdog during the 20-cycle worker adversary. Qt repeatedly emitted QGraphicsItem::itemTransform null-pointer warnings; the traceback reached pyqtgraph LegendItem.paint from QApplication.processEvents. Windows jobs were cancelled by fail-fast; they are not passing observations.

Root-cause hypothesis: destructive plot clearing/reparenting across repeated worker results invalidates scene/legend ownership. Repair: keep named curves and cursor attached, update arrays in place, remove obsolete fills before curves and use PlotItem removal for obsolete legend entries. Explicit queued worker delivery preserves GUI thread ownership. Regression: repeat redraw, toggle comparisons, switch Kalman uncertainty bands, and retain the same 20 start/cancel cycles and 250 ms budget. No acceptance gate weakened. Reverification pending on repair revision.
