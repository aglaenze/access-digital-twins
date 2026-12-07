"""The NICOS window of the twins: the main window of the ESS fork of NICOS (nicos_ess.gui.mainwindow.MainWindow, the
GUI of the real instruments), with two small additions. The panels are those of ESS, unchanged (guiconfig.py of each
instrument: a copy of nicos_ess/<instrument>/guiconfig.py).

1. Small screens: the window is kept within the free part of the screen at its first showing (the instrument
   computers at ESS have large screens; the ESS window can open taller than a laptop screen).
2. Test mode (GitHub Actions, container/desktop_test.sh; or by hand):
   * NICOS_TWIN_SHOW_TAB="Instrument interaction,Detector Image": opens these tabs once connected;
   * NICOS_TWIN_SCREENSHOT=<file.png>: saves a picture of the window a few seconds after the tabs are shown (also with
     QT_QPA_PLATFORM=offscreen, where nothing is shown on the screen).

Before 2026-11-30 the twins ran the NICOS of MLZ and its "flowui" window; this module then also held a workaround for a
crash of that window and layout changes, not needed with the ESS fork.
"""
import os

from nicos.guisupport.qt import QApplication, QTabWidget, QTimer
from nicos_ess.gui.mainwindow import MainWindow as EssMainWindow


def _larger_proposal_dialog():
    """3. The list of "Find my proposal" (Experiment tab) opens larger: the dialog of NICOS is 400 x 300 pixels, too small
    to read the titles of the proposals (her request of 2026-12-07). Done here, the sources of NICOS unchanged: the
    function that makes the dialogs of the Experiment panel is wrapped, and only this dialog is resized."""
    from nicos_ess.gui.panels import exp_panel
    make = exp_panel.dialogFromUi
    if getattr(make, "_twin", False):
        return

    def dialog(parent, uiname, *a, **k):
        dlg = make(parent, uiname, *a, **k)
        if uiname.endswith("setup_exp_proposal.ui"):
            screen = QApplication.primaryScreen()
            avail = screen.availableGeometry() if screen is not None else None
            w, h = 1000, 600
            if avail is not None:
                w, h = min(w, int(avail.width() * 0.9)), min(h, int(avail.height() * 0.8))
            dlg.resize(w, h)
            dlg.setWindowTitle("Find my proposal: choose it, then OK")
        return dlg
    dialog._twin = True
    exp_panel.dialogFromUi = dialog


_larger_proposal_dialog()


class MainWindow(EssMainWindow):

    def __init__(self, *args, **kwargs):
        EssMainWindow.__init__(self, *args, **kwargs)
        self._fitted = False

    def showEvent(self, event):
        EssMainWindow.showEvent(self, event)
        if not self._fitted:            # once: never larger than the free part of the screen
            self._fitted = True
            screen = self.screen() if hasattr(self, "screen") else QApplication.primaryScreen()
            if screen is None:
                return
            avail = screen.availableGeometry()
            frame = self.frameGeometry().height() - self.geometry().height()
            w, h = min(self.width(), avail.width()), min(self.height(), avail.height() - frame)
            if (w, h) != (self.width(), self.height()):
                self.resize(w, h)
                self.move(avail.x() + (avail.width() - w) // 2, avail.y())

    def on_client_connected(self):
        EssMainWindow.on_client_connected(self)
        if os.environ.get("NICOS_TWIN_SHOW_TAB") or os.environ.get("NICOS_TWIN_SCREENSHOT"):
            QTimer.singleShot(3000, self._show_tabs)

    def _show_tabs(self):
        wanted = [t.strip() for t in os.environ.get("NICOS_TWIN_SHOW_TAB", "").split(",") if t.strip()]
        for name in wanted:                  # outer tabs first (the order given)
            for tw in self.findChildren(QTabWidget):
                for i in range(tw.count()):
                    if tw.tabText(i).strip() == name:
                        tw.setCurrentIndex(i)
        if os.environ.get("NICOS_TWIN_SCREENSHOT"):
            QTimer.singleShot(4000, self._screenshot)

    def _screenshot(self):
        path = os.environ["NICOS_TWIN_SCREENSHOT"]
        ok = self.grab().save(path)
        self.log.info("screenshot of the window %s: %s", "saved" if ok else "NOT saved", path)
