import os
import socket
import subprocess
import random
import threading
import time
import json
import html
from datetime import datetime
from pathlib import Path
import math

import requests
from bs4 import BeautifulSoup
from PyQt5 import QtCore, QtGui, QtWidgets

links = {
                         "https://webcam-binnenvaart.nl/pages/cam-furka.php":"https://gps-webcam-binnenvaart.nl/gps-furka",\
                         "https://webcam-binnenvaart.nl/pages/cam-strick.php":"https://gps-webcam-binnenvaart.nl/gps-strick/",\
                         "https://webcam-binnenvaart.nl/pages/cam-famke.php":"https://www.vesselfinder.com/aismap?zoom=12&lat=52.4600&lon=4.5200&width=100%25&height=500&names=false&mmsi=244630496&track=false&fleet=&fleet_name=false&fleet_hide_old_positions=false&clicktoact=false&store_pos=true&default_maptype=2&ra=https%3A%2F%2Fwebcam-binnenvaart.nl%2Fpages%2Fextras%2Fais-famke.php"\
                         "https://www.vesselfinder.com/aismap?zoom=undefined&lat=undefined&lon=undefined&width=100%&height=500&names=false&mmsi=244630496&track=false&fleet=false&fleet_name=false&fleet_hide_old_positions=false&clicktoact=false&store_pos=true&default_maptype=2&ra=https%3A%2F%2Fwebcam-binnenvaart.nl%2Fpages%2Fextras%2Fais-famke.php",\
                         "https://webcam-binnenvaart.nl/pages/cam-lauwerszee.php":"https://www.gps-webcam-binnenvaart.nl/gps-lauwerszee",\
                         "https://webcam-binnenvaart.nl/pages/cam-everingen.php":"https://www.gps-webcam-binnenvaart.nl/gps-everingen",\
                         "https://webcam-binnenvaart.nl/pages/cam-mi-vida.php":"https://www.gps-webcam-binnenvaart.nl/gps-mivida",\
                         "https://webcam-binnenvaart.nl/pages/cam-red-fox.php":"https://www.gps-webcam-binnenvaart.nl/gps-redfox",\
                         "https://webcam-binnenvaart.nl/pages/cam-survivor.php":"https://www.vesselfinder.com/aismap?zoom=undefined&lat=undefined&lon=undefined&width=100%&height=500&names=false&mmsi=244670966&track=false&fleet=false&fleet_name=false&fleet_hide_old_positions=false&clicktoact=false&store_pos=true&default_maptype=2&ra=https%3A%2F%2Fwebcam-binnenvaart.nl%2Fpages%2Fextras%2Fais-survivor.php",\
                         "https://webcam-binnenvaart.nl/pages/cam-carisma.php":"https://www.gps-webcam-binnenvaart.nl/gps-rhenusc",\
                         "https://webcam-binnenvaart.nl/pages/cam-salamanca.php":"https://gps-webcam-binnenvaart.nl/gps-salamanca/",\
                         "https://webcam-binnenvaart.nl/pages/cam-sayonara.php":"https://www.gps-webcam-binnenvaart.nl/gps-sayonara",\
                         "https://webcam-binnenvaart.nl/pages/cam-bernina.php":"https://gps-webcam-binnenvaart.nl/gps-bernina",\
                         "https://webcam-binnenvaart.nl/pages/cam-mejuri.php":"https://www.vesselfinder.com/nl/?mmsi=244219047",\
                         "https://webcam-binnenvaart.nl/pages/cam-sakura.php":"https://gps-webcam-binnenvaart.nl/gps-sakura",\
                         "https://webcam-binnenvaart.nl/pages/cam-yaris.php":"https://www.gps-webcam-binnenvaart.nl/gps-yaris",\
                         ## "https://webcam-binnenvaart.nl/pages/cam-anne.php":"https://www.gps-webcam-binnenvaart.nl/gps-anne",\
                         "https://webcam-binnenvaart.nl/pages/cam-emelie-d.php":"https://gps-webcam-binnenvaart.nl/gps-emelied",\
                         "https://webcam-binnenvaart.nl/pages/cam-Mi-Mundo.php":"https://gps-webcam-binnenvaart.nl/gps-mimundo/",\
                         "https://webcam-binnenvaart.nl/pages/cam-challenger.php":"https://gps-webcam-binnenvaart.nl/gps-challenger/",\

                             }


on = True
selection_lock = threading.Lock()


def ship_label_from_url(url):
    try:
        fragment = url.split("/")[4]
        label = fragment.replace("cam-", "").replace(".php", "")
    except Exception:
        label = url
    return label


CONFIG_PATH = Path(__file__).with_name("link_selection.json")


def load_enabled_links():
    if CONFIG_PATH.exists():
        try:
            raw = json.loads(CONFIG_PATH.read_text())
            return {url for url in raw if url in links}
        except Exception:
            pass
    return set(links.keys())


enabled_links = load_enabled_links()


def persist_enabled_links():
    CONFIG_PATH.write_text(json.dumps(sorted(enabled_links), indent=2))


def set_link_enabled(url, enabled):
    with selection_lock:
        if enabled:
            enabled_links.add(url)
        else:
            enabled_links.discard(url)
        persist_enabled_links()


def current_choices():
    with selection_lock:
        active = [url for url in enabled_links if url in links]
    return active


class StreamStatus(QtCore.QObject):
    changed = QtCore.pyqtSignal(str)
    next_webcam_finished = QtCore.pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self._current = ""
        self._lock = threading.Lock()

    def set(self, url: str | None):
        with self._lock:
            self._current = url or ""
        self.changed.emit(self._current)

    def get(self):
        with self._lock:
            return self._current


class LinkSelector(QtWidgets.QWidget):
    def __init__(self, stream_status: StreamStatus, next_stream_event: threading.Event):
        super().__init__()
        self.next_stream_event = next_stream_event
        self.setWindowTitle("Select links")
        self.setWindowFlags(QtCore.Qt.Popup | QtCore.Qt.FramelessWindowHint)
        self.setAttribute(QtCore.Qt.WA_TranslucentBackground, False)
        content = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(content)

        info = QtWidgets.QLabel("Toggle which links are eligible. Applies on the next loop start.")
        info.setWordWrap(True)
        layout.addWidget(info)

        self.checkboxes = {}
        for url in links:
            cb = QtWidgets.QCheckBox(ship_label_from_url(url))
            cb.setToolTip(url)
            cb.setChecked(url in enabled_links)
            cb.stateChanged.connect(lambda state, u=url: self._toggle(u, state))
            self.checkboxes[url] = cb
            layout.addWidget(cb)

        button_row = QtWidgets.QHBoxLayout()
        select_all_btn = QtWidgets.QPushButton("Select all")
        unselect_all_btn = QtWidgets.QPushButton("Unselect all")
        select_all_btn.clicked.connect(lambda: self._set_all(True))
        unselect_all_btn.clicked.connect(lambda: self._set_all(False))
        button_row.addWidget(select_all_btn)
        button_row.addWidget(unselect_all_btn)
        layout.addLayout(button_row)

        self.current_link_label = QtWidgets.QLabel("")
        self.current_link_label.setTextInteractionFlags(QtCore.Qt.TextBrowserInteraction)
        self.current_link_label.setOpenExternalLinks(True)
        layout.addWidget(self.current_link_label)

        self.status_label = QtWidgets.QLabel("")
        self.status_label.setWordWrap(True)
        self.status_label.setMinimumHeight(self.status_label.fontMetrics().height())
        layout.addWidget(self.status_label)
        playback_buttons = QtWidgets.QHBoxLayout()
        self.next_webcam_btn = QtWidgets.QPushButton("Next webcam")
        self.next_webcam_btn.clicked.connect(self._next_webcam)
        self.spinner_frame = 0
        self.spinner_timer = QtCore.QTimer(self)
        self.spinner_timer.setInterval(125)
        self.spinner_timer.timeout.connect(self._spin)
        play_all_btn = QtWidgets.QPushButton("Play all (grid)")
        play_all_btn.clicked.connect(self._play_all_enabled)
        playback_buttons.addWidget(self.next_webcam_btn)
        playback_buttons.addWidget(play_all_btn)
        layout.addLayout(playback_buttons)
        quit_btn = QtWidgets.QPushButton("Quit")
        quit_btn.clicked.connect(QtWidgets.QApplication.instance().quit)
        layout.addWidget(quit_btn, alignment=QtCore.Qt.AlignRight)
        layout.addStretch()

        self.scroll = QtWidgets.QScrollArea()
        self.scroll.setFrameShape(QtWidgets.QFrame.NoFrame)
        self.scroll.setWidgetResizable(True)
        self.scroll.setWidget(content)
        popup_layout = QtWidgets.QVBoxLayout(self)
        popup_layout.setContentsMargins(0, 0, 0, 0)
        popup_layout.addWidget(self.scroll)
        stream_status.changed.connect(self._update_current_link)
        stream_status.next_webcam_finished.connect(self._finish_next_webcam)
        self._update_current_link(stream_status.get())

    def _next_webcam(self):
        if not current_choices():
            self.status_label.setText("Enable at least one webcam to play.")
            return
        self.status_label.clear()
        self.next_webcam_btn.setEnabled(False)
        self.spinner_frame = 0
        self._spin()
        self.spinner_timer.start()
        self.next_stream_event.set()

    def _spin(self):
        frames = ("◐", "◓", "◑", "◒")
        self.next_webcam_btn.setText(f"{frames[self.spinner_frame]} Loading…")
        self.spinner_frame = (self.spinner_frame + 1) % len(frames)

    def _finish_next_webcam(self, error):
        self.spinner_timer.stop()
        self.next_webcam_btn.setText("Next webcam")
        self.next_webcam_btn.setEnabled(True)
        self.status_label.setText(error)

    def _toggle(self, url, state):
        set_link_enabled(url, state == QtCore.Qt.Checked)
        active = len(current_choices())
        self.status_label.setText(f"{active} link(s) enabled.")

    def _set_all(self, enabled: bool):
        with selection_lock:
            if enabled:
                enabled_links.update(links.keys())
            else:
                enabled_links.clear()
            persist_enabled_links()
        for url, cb in self.checkboxes.items():
            cb.blockSignals(True)
            cb.setChecked(enabled)
            cb.blockSignals(False)
        self.status_label.setText(f"{len(current_choices())} link(s) enabled.")

    def show_near(self, anchor: QtCore.QRect):
        screen = QtGui.QGuiApplication.screenAt(anchor.center()) or self.screen()
        bounds = screen.availableGeometry()
        size = self.scroll.widget().sizeHint()
        if size.height() > bounds.height():
            size.setWidth(size.width() + self.scroll.verticalScrollBar().sizeHint().width())
        self.resize(size.boundedTo(bounds.size()))

        x = anchor.center().x() - self.width() // 2
        space_above = anchor.top() - bounds.top()
        space_below = bounds.bottom() - anchor.bottom()
        if space_above >= self.height() or space_above >= space_below:
            y = anchor.top() - self.height()
        else:
            y = anchor.bottom() + 1
        x = max(bounds.left(), min(x, bounds.right() - self.width() + 1))
        y = max(bounds.top(), min(y, bounds.bottom() - self.height() + 1))
        self.move(x, y)
        self.show()
        self.raise_()
        self.activateWindow()

    def _update_current_link(self, url: str):
        if url:
            safe_url = html.escape(url)
            self.current_link_label.setText(f'Current GPS map: <a href="{safe_url}">Open map</a>')
        else:
            self.current_link_label.setText("Current GPS map: —")

    def _play_all_enabled(self):
        urls = current_choices()
        if not urls:
            QtWidgets.QMessageBox.information(self, "No webcams enabled", "Enable at least one webcam to play.")
            return
        launch_all_streams_in_grid(urls)
        self.status_label.setText(f"Started {len(urls)} webcam window(s).")


def getTitle(vid,shipname):
    names_with_a = ["nne", "riel"]
    if shipname in names_with_a:
         shipname = "a"+shipname
    infoStringUrl="https://webcam-binnenvaart.nl/bestemming/"+shipname+".php"
    page = requests.get(infoStringUrl, timeout=6)
    soup = BeautifulSoup(page.content, "html.parser")
#     import ipdb; ipdb.set_trace()


    title = str(soup).strip()
    if len(title)==0:
        title = vid
    return title

def nowStamp():
    now = datetime.now()
    date_time = now.strftime("%m_%d_%YT%H-%M-%S")
    date_time_corr = date_time.split("T")[0]+"T"+str(int(date_time.split("T")[1].split("-")[0])+2)+"-"+"-".join(date_time.split("T")[1].split("-")[1:]) #ridiculous oneliner to correct the time because google server is somewhere else XD (2 hours back) - non robust
    return date_time_corr



def saveGpsTrack(ais, shipname):
     now = nowStamp()
     if shipname in os.listdir("/home/heopd/projects/binnenv"):
          pass
     else:
        os.mkdir("/home/heopd/projects/binnenv/"+shipname)
        print("made shipdir")
     json_URL = ais+"/index.php?a=points"
     json_data = requests.get(json_URL, timeout=6).json()
     with open('/home/heopd/projects/binnenv/'+shipname+"/"+now+".json", 'w') as json_file:
         json.dump(json_data, json_file)
     print(json_data)
     # subprocess.Popen(["curl", "-o", savepath, json_URL])

def monitor_playback(connection, next_stream_event, rotation_end, on_loaded):
    connection.settimeout(0.2)
    startup_end = time.monotonic() + 40
    pending = b""
    started = False

    while not next_stream_event.is_set() and time.monotonic() < rotation_end:
        if not started and time.monotonic() >= startup_end:
            return "Webcam took too long to load."
        try:
            data = connection.recv(4096)
        except TimeoutError:
            continue
        except ConnectionError:
            break
        if not data:
            break
        if not started:
            *messages, pending = (pending + data).split(b"\n")
            for message in messages:
                event = json.loads(message)
                if event.get("event") == "playback-restart":
                    started = True
                    on_loaded()
                    break
                if event.get("event") == "end-file" and event.get("reason") == "error":
                    return "Could not load webcam."

    if not started and not next_stream_event.is_set():
        return "Could not load webcam."


def camrun(vid, title, next_stream_event: threading.Event, on_loaded):
    rotation_end = time.monotonic() + 600
    connection, player = socket.socketpair()
    with connection, player:
        fd = player.fileno()
        command = [
            "mpv", "--geometry=544x306+0-0", "--screen=1",
            f"--input-ipc-client=fd://{fd}", "--title=" + title, vid,
        ]
        try:
            cam = subprocess.Popen(command, pass_fds=(fd,))
        except OSError as error:
            return f"Could not start mpv: {error}"
        player.close()
        try:
            error = monitor_playback(connection, next_stream_event, rotation_end, on_loaded)
        finally:
            cam.terminate()
            try:
                cam.wait(timeout=2)
            except subprocess.TimeoutExpired:
                cam.kill()
                cam.wait()
    if error:
        return error
    next_stream_event.wait(max(0, rotation_end - time.monotonic()))


def launch_all_streams_in_grid(urls):
     """Launch mpv for each url in a simple grid to avoid overlap."""
     screen = QtWidgets.QApplication.primaryScreen()
     if screen is None:
          print("No screen detected; cannot launch grid.")
          return []
     rect = screen.availableGeometry()
     cols = math.ceil(math.sqrt(len(urls)))
     rows = math.ceil(len(urls) / cols)
     width = max(320, rect.width() // cols)
     height = max(240, rect.height() // rows)
     processes = []
     for idx, url in enumerate(urls):
          row = idx // cols
          col = idx % cols
          x = rect.x() + col * width
          y = rect.y() + row * height
          geometry = f"{width}x{height}+{x}+{y}"
          title = ship_label_from_url(url)
          cmd = ["mpv", f"--geometry={geometry}", f"--title={title}", url]
          processes.append(subprocess.Popen(cmd))
     return processes


def playback_loop(stop_event, next_stream_event: threading.Event, stream_status: StreamStatus):
     previous_url = None
     skip_requested = False
     failed = set()
     while not stop_event.is_set():
          if next_stream_event.is_set():
               next_stream_event.clear()
               skip_requested = True
               failed.clear()
          if stop_event.is_set():
               return

          choices = current_choices()
          if not choices:
               if skip_requested:
                    stream_status.next_webcam_finished.emit("Enable at least one webcam to play.")
               skip_requested = False
               failed.clear()
               print("No links enabled; waiting 10 seconds before retrying.")
               next_stream_event.wait(10)
               continue

          choices = [url for url in choices if url not in failed]
          if not choices:
               message = "No enabled webcam could load. Retrying in 30 seconds."
               stream_status.set(None)
               if skip_requested:
                    stream_status.next_webcam_finished.emit(message)
               print(message, flush=True)
               skip_requested = False
               failed.clear()
               next_stream_event.wait(30)
               continue

          if skip_requested and len(choices) > 1 and previous_url in choices:
               choices.remove(previous_url)
          vid = random.choice(choices)
          ais = links[vid]
          def on_loaded():
               stream_status.set(ais)
               if skip_requested:
                    stream_status.next_webcam_finished.emit("")

          if vid.startswith(("https://youtu.be", "https://www.youtube.com")):
               title = "train"
          else:
               shipname = vid.split("/")[4].strip("cam-").strip(".php").replace("-","")
               try:
                    saveGpsTrack(ais, shipname)
               except:
                    pass
               try:
                    title = getTitle(vid, shipname)
               except requests.RequestException:
                    title = ship_label_from_url(vid)
          error = camrun(vid, title, next_stream_event, on_loaded)
          if error:
               failed.add(vid)
               print(f"Skipping {ship_label_from_url(vid)}. {error}", flush=True)
          else:
               previous_url = vid
               skip_requested = False
               failed.clear()


def create_tray_icon(icon, app):
    desktops = os.environ.get("XDG_CURRENT_DESKTOP", "").upper().split(":")
    if app.platformName() != "xcb" or "MATE" not in desktops:
        return QtWidgets.QSystemTrayIcon(icon, app)

    # MATE's indicator applet opens a menu on left-click. Use its X11 tray
    # so the icon receives the click directly.
    bus_variable = "DBUS_SESSION_BUS_ADDRESS"
    bus_address = os.environ.get(bus_variable)
    os.environ[bus_variable] = "disabled:"
    try:
        return QtWidgets.QSystemTrayIcon(icon, app)
    finally:
        if bus_address is None:
            os.environ.pop(bus_variable)
        else:
            os.environ[bus_variable] = bus_address


def main():
     app = QtWidgets.QApplication([])
     app.setQuitOnLastWindowClosed(False)
     stream_status = StreamStatus()
     stop_event = threading.Event()
     next_stream_event = threading.Event()
     selector = LinkSelector(stream_status, next_stream_event)
     worker = threading.Thread(target=playback_loop, args=(stop_event, next_stream_event, stream_status), daemon=True)

     # tray icon setup
     icon_path = "/home/heopd/projects/binnenv/row-boat-emoji-icon.png"
     tray_icon = QtGui.QIcon(icon_path)
     if tray_icon.isNull():
          tray_icon = app.style().standardIcon(QtWidgets.QStyle.SP_ComputerIcon)
     tray = create_tray_icon(tray_icon, app)
     tray.setToolTip("Binnenvaart link selector")

     def on_tray_activated(reason):
          if reason != QtWidgets.QSystemTrayIcon.Trigger:
               return
          if selector.isVisible():
               selector.hide()
          else:
               anchor = tray.geometry()
               if not anchor.isValid():
                    anchor = QtCore.QRect(QtGui.QCursor.pos(), QtCore.QSize(1, 1))
               selector.show_near(anchor)

     tray.activated.connect(on_tray_activated)

     def _stop():
          stop_event.set()
          next_stream_event.set()
          tray.hide()
     app.aboutToQuit.connect(_stop)

     tray.show()
     worker.start()
     app.exec_()


if __name__ == "__main__":
     main()
