import sys
from PySide6.QtCore import QThread, Signal, QUrl
from PySide6.QtGui import QDesktopServices, QTextCursor
from PySide6.QtWidgets import (
    QApplication, QWidget, QGridLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QComboBox, QPlainTextEdit, QFileDialog, QMessageBox,
    QInputDialog,
)
from autopush import push
from deploy import analyze, run as deploy_run

MODES = {
    "Simple (sirf push)": dict(readme=False, auto=False),
    "README only": dict(readme=True, auto=False),
    "Auto (README + description + topics)": dict(readme=True, auto=True),
}


class Stream:
    def __init__(self, signal, buf):
        self.signal, self.buf = signal, buf

    def write(self, s):
        if s:
            self.buf.append(s)
            self.signal.emit(s)

    def flush(self):
        pass


class Job(QThread):
    log = Signal(str)

    def __init__(self, fn, *a, **kw):
        super().__init__()
        self.fn, self.a, self.kw = fn, a, kw
        self.text, self.ret = "", None

    def run(self):
        old, buf = sys.stdout, []
        sys.stdout = Stream(self.log, buf)
        try:
            self.ret = self.fn(*self.a, **self.kw)
        except SystemExit:
            pass  # script ne error khud print kar diya
        except Exception as e:
            print("Error:", e)
        finally:
            sys.stdout = old
            self.text = "".join(buf)


class App(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Auto GitHub Push")
        self.resize(720, 620)
        g = QGridLayout(self)

        self.path = QLineEdit()
        self.path.setPlaceholderText("Project folder ka path")
        browse = QPushButton("Browse")
        browse.clicked.connect(self.browse)

        self.mode = QComboBox()
        self.mode.addItems(MODES.keys())
        self.mode.setCurrentIndex(2)
        self.vis = QComboBox()
        self.vis.addItems(["Public", "Private"])

        self.desc = QLineEdit()
        self.desc.setPlaceholderText("Optional (khali chhodo toh Auto mode LLM se banayega)")
        self.topics = QLineEdit()
        self.topics.setPlaceholderText("Optional, comma se alag: python,machine-learning")

        self.btn = QPushButton("Push to GitHub")
        self.btn.setDefault(True)
        self.btn.clicked.connect(self.run)

        self.out = QPlainTextEdit()
        self.out.setReadOnly(True)

        # link box (deploy ke baad dikhega)
        self.linkbox = QWidget()
        lr = QHBoxLayout(self.linkbox)
        lr.setContentsMargins(0, 0, 0, 0)
        lr.addWidget(QLabel("Deploy link"))
        self.link = QLineEdit()
        self.link.setReadOnly(True)
        open_btn = QPushButton("Open")
        open_btn.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl(self.link.text())))
        copy_btn = QPushButton("Copy")
        copy_btn.clicked.connect(
            lambda: QApplication.clipboard().setText(self.link.text()))
        lr.addWidget(self.link, 1)
        lr.addWidget(open_btn)
        lr.addWidget(copy_btn)
        self.linkbox.hide()

        g.addWidget(QLabel("Folder"), 0, 0)
        g.addWidget(self.path, 0, 1)
        g.addWidget(browse, 0, 2)
        g.addWidget(QLabel("Mode"), 1, 0)
        g.addWidget(self.mode, 1, 1, 1, 2)
        g.addWidget(QLabel("Visibility"), 2, 0)
        g.addWidget(self.vis, 2, 1, 1, 2)
        g.addWidget(QLabel("Description"), 3, 0)
        g.addWidget(self.desc, 3, 1, 1, 2)
        g.addWidget(QLabel("Topics"), 4, 0)
        g.addWidget(self.topics, 4, 1, 1, 2)
        g.addWidget(self.btn, 5, 0, 1, 3)
        g.addWidget(self.out, 6, 0, 1, 3)
        g.addWidget(self.linkbox, 7, 0, 1, 3)
        g.setRowStretch(6, 1)

        for f in (self.path, self.desc, self.topics):
            f.returnPressed.connect(self.run)

    def browse(self):
        p = QFileDialog.getExistingDirectory(self, "Project folder chuno")
        if p:
            self.path.setText(p)

    def add_log(self, s):
        self.out.moveCursor(QTextCursor.MoveOperation.End)
        self.out.insertPlainText(s)
        self.out.moveCursor(QTextCursor.MoveOperation.End)

    def end(self):
        self.btn.setEnabled(True)

    # ---------- push ----------
    def run(self):
        if not self.btn.isEnabled():
            return
        path = self.path.text().strip().strip('"')
        if not path:
            self.out.setPlainText("Pehle folder chuno")
            return
        self.cur_path = path
        topics = [t.strip() for t in self.topics.text().split(",") if t.strip()]
        kwargs = dict(
            private=self.vis.currentText() == "Private",
            desc=self.desc.text().strip(),
            topics=topics,
            **MODES[self.mode.currentText()],
        )
        self.out.clear()
        self.linkbox.hide()
        self.btn.setEnabled(False)
        self.job = Job(push, path, **kwargs)
        self.job.log.connect(self.add_log)
        self.job.finished.connect(self.push_done)
        self.job.start()

    # ---------- deploy ----------
    def push_done(self):
        self.add_log("\n--- push khatam ---\n")
        if "Done!" not in self.job.text:
            self.add_log("Push poora nahi hua, isliye deploy ka sawal nahi.\n")
            self.end()
            return
        opts = analyze(self.cur_path)["options"]
        if not opts:
            self.add_log("Deploy: koi web app/static site nahi mila "
                         "(Streamlit, Flask, FastAPI ya index.html chahiye)\n")
            self.end()
            return
        ans = QMessageBox.question(self, "Deploy", "Push ho gaya. Deploy bhi karu?")
        if ans != QMessageBox.StandardButton.Yes:
            self.end()
            return
        chosen = opts[0]
        if len(opts) > 1:
            labels = [o["label"] for o in opts]
            item, ok = QInputDialog.getItem(
                self, "Platform", "Kahan deploy karu?", labels, 0, False)
            if not ok:
                self.end()
                return
            chosen = opts[labels.index(item)]
        self.add_log(f"\nDeploy: {chosen['label']}\n")
        self.job = Job(deploy_run, self.cur_path, chosen["id"])
        self.job.log.connect(self.add_log)
        self.job.finished.connect(self.deploy_done)
        self.job.start()

    def deploy_done(self):
        url = self.job.ret
        if url:
            self.link.setText(url)
            self.linkbox.show()
            self.add_log("\nLink neeche box mein hai.\n")
        else:
            self.add_log("\nDeploy link nahi ban paya.\n")
        self.end()


app = QApplication(sys.argv)
app.setStyle("Fusion")
w = App()
w.show()
sys.exit(app.exec())