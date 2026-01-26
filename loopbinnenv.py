import os
import subprocess
import time
import random
import threading
import json
import html
from datetime import datetime
from pathlib import Path
import math
import tempfile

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
browsernr = 0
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


class GpsLinkTracker(QtCore.QObject):
    changed = QtCore.pyqtSignal(str)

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
    def __init__(self, gps_tracker: GpsLinkTracker):
        super().__init__()
        self.gps_tracker = gps_tracker
        self.setWindowFlags(QtCore.Qt.Popup | QtCore.Qt.FramelessWindowHint)
        self.setAttribute(QtCore.Qt.WA_TranslucentBackground, False)
        self.setMinimumWidth(400)
        layout = QtWidgets.QVBoxLayout()

        info = QtWidgets.QLabel("Toggle which links are eligible. Applies on the next loop start.")
        info.setWordWrap(True)
        layout.addWidget(info)

        self.checkboxes = {}
        for url in links:
            label = f"{ship_label_from_url(url)} — {url}"
            cb = QtWidgets.QCheckBox(label)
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
        layout.addWidget(self.status_label)
        play_all_btn = QtWidgets.QPushButton("Play all webcams (grid)")
        play_all_btn.clicked.connect(self._play_all_enabled)
        layout.addWidget(play_all_btn)
        layout.addStretch()
        self.setLayout(layout)
        self.gps_tracker.changed.connect(self._update_current_link)
        self._update_current_link(self.gps_tracker.get())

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

    def focusOutEvent(self, event):
        super().focusOutEvent(event)
        self.hide()

    def show_above(self, pos: QtCore.QPoint):
        self.adjustSize()
        width = self.frameGeometry().width()
        height = self.frameGeometry().height()
        x = max(0, pos.x() - width // 2)
        y = max(0, pos.y() - height - 10)
        self.move(x, y)
        self.show()
        self.raise_()
        self.activateWindow()

    def _update_current_link(self, url: str):
        if url:
            safe_url = html.escape(url)
            self.current_link_label.setText(f'Current GPS map: <a href="{safe_url}">{safe_url}</a>')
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
    page = requests.get(infoStringUrl)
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
     json_data = requests.get(json_URL).json()
     with open('/home/heopd/projects/binnenv/'+shipname+"/"+now+".json", 'w') as json_file:
         json.dump(json_data, json_file)
     print(json_data)
     # subprocess.Popen(["curl", "-o", savepath, json_URL])

def launch_chromium(appcommand, browsernr):
    profile_dir = tempfile.mkdtemp(prefix=f"browser-{browsernr}-")

    chrome = subprocess.Popen([
        "chromium",
        appcommand,
        "--window-position=0,774",
        "--window-size=544,306",
        f"--user-data-dir={profile_dir}",
        "--no-first-run",
        "--no-default-browser-check",
        "--password-store=basic",
    ])

    return chrome, profile_dir

# usage
  

def camrun(vid,title,browsernr, ais_url=None):

     cam = subprocess.Popen(["mpv", "--geometry=544x306+0-0", "--screen=1", vid, "--title="+title])
     # command = [
     #      "vlc",
     #      "--no-qt-fs-controller",
     #      "--qt-minimal-view",
     #      "--video-x=0",
     #      "--video-y=0",
     #      # "--screen=1",
     #      "http://localhost:9090/detection?video_url="+vid,  # Replace this with your actual video file path
     #      # "--title="+title
     #      ]

     # cam = subprocess.Popen(command)
     chrome = None
     if ais_url:
          appcommand = "--app="+ais_url
          browsernr += 1
          chrome, profile_dir = launch_chromium(appcommand, browsernr)   
     time.sleep(600)
     cam.terminate()
     if chrome:
          chrome.terminate()
     return browsernr

def play_vimeo(vimeoUrls):
     #get first line of vimeoUrls.txt as string
     vimeo_url = open(vimeoUrls, "r").readline()
     #append to windows_urls_archive.txt
     with open("/home/heopd/projects/binnenv/windows_urls_archive.txt", "a") as f:
          f.write(vimeo_url+"\n")
     title = "window"
     cam = subprocess.Popen(["mpv", "--screen=1", "--fs", "--geometry=544x306+0-0", "--no-audio", vimeo_url, "--title="+title])
     time.sleep(600)
     cam.terminate()


force_new = False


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


def playback_loop(stop_event, gps_tracker: GpsLinkTracker):
     global browsernr
     while not stop_event.is_set():
          choices = current_choices()
          if not choices:
               print("No links enabled; waiting 10 seconds before retrying.")
               time.sleep(10)
               continue

          vid = random.choice(choices)
          ais = links[vid]
          gps_tracker.set(ais)
          archive = "/home/heopd/projects/binnenv/windows_urls_archive.txt"
          #archive to list of lines
          with open(archive, "r") as f:
               #strip each line of the \n character
               archive_set = set([line.strip() for line in f.readlines()])

          if vid.startswith(("https://youtu.be", "https://www.youtube.com")):
               title = "train"
               browsernr = camrun(vid,title,browsernr)



          elif vid.startswith("window"):
               new = False
               
               if force_new == True:
                    try_nr = 0
                    while new == False:
                         try_nr += 1
                         subprocess.Popen(["node", "/home/heopd/projects/binnenv/script_pupeteer.js"])
                         time.sleep(5) #give it time to write the urls to the file
                         if "vimeoUrls.txt" in os.listdir("/home/heopd/binnenv/"):
                              vimeo_url = open("./vimeoUrls.txt", "r").readline()
                              if vimeo_url not in archive_set:
                                   new = True
                                   play_vimeo("./vimeoUrls.txt")
                              else:
                                   #get the index of the url in the archive_set
                                   index = list(archive_set).index(vimeo_url)
                                   print(f"sadly, this url {vimeo_url}, index {index} was already played, trying again")
                         else:
                              print("vimeoUrls.txt not found")
               else:
                    subprocess.Popen(["node", "/home/heopd/projects/binnenv/script_pupeteer.js"])
                    vimeo_url = open("./vimeoUrls.txt", "r").readline()
                    play_vimeo("./vimeoUrls.txt")

                    
          else:
               shipname = vid.split("/")[4].strip("cam-").strip(".php").replace("-","")
               try:
                    saveGpsTrack(ais, shipname)
               except:
                    pass
               title = getTitle(vid,shipname)
               browsernr = camrun(vid,title,browsernr, ais)


def main():
     app = QtWidgets.QApplication([])
     app.setQuitOnLastWindowClosed(False)
     gps_tracker = GpsLinkTracker()
     selector = LinkSelector(gps_tracker)

     stop_event = threading.Event()
     worker = threading.Thread(target=playback_loop, args=(stop_event, gps_tracker), daemon=True)
     worker.start()

     # tray icon setup
     icon_path = "/home/heopd/projects/binnenv/row-boat-emoji-icon.png"
     tray_icon = QtGui.QIcon(icon_path)
     if tray_icon.isNull():
          tray_icon = app.style().standardIcon(QtWidgets.QStyle.SP_ComputerIcon)
     tray = QtWidgets.QSystemTrayIcon(tray_icon, app)
     tray.setToolTip("Binnenvaart link selector")

     menu = QtWidgets.QMenu()
     open_action = menu.addAction("Select links")
     quit_action = menu.addAction("Quit")
     tray.setContextMenu(menu)

     def show_selector():
          if selector.isVisible():
               selector.hide()
          else:
               selector.show_above(QtGui.QCursor.pos())

     open_action.triggered.connect(show_selector)

     def on_tray_activated(reason):
          if reason in (
               QtWidgets.QSystemTrayIcon.Trigger,
               QtWidgets.QSystemTrayIcon.DoubleClick,
               QtWidgets.QSystemTrayIcon.MiddleClick,
          ):
               show_selector()

     tray.activated.connect(on_tray_activated)

     def _stop():
          stop_event.set()
          tray.hide()
     app.aboutToQuit.connect(_stop)
     quit_action.triggered.connect(app.quit)

     tray.show()
     app.exec_()


if __name__ == "__main__":
     main()
