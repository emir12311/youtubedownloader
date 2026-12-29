from PyQt5.QtWidgets import QApplication, QMainWindow, QMessageBox, QLabel
from PyQt5.QtGui import QPixmap
from PyQt5.QtCore import Qt, QThread
from yt_dlp import YoutubeDL
from youtubedownloader_ui import Ui_MainWindow
from html import unescape
import sys, os, requests, qtmodern.styles

KEY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "api_key.txt") # gotta be a youtube data api v3 key

def get_api_key():
    try:
        with open(KEY_FILE, "r", encoding="utf-8-sig") as f:
            return f.read().strip()
    except (OSError, UnicodeDecodeError):
        return ""

class DownloadThread(QThread):
    def __init__(self, ydl_opts, videoid):
        super().__init__()
        self.ydl_opts = ydl_opts
        self.videoid = videoid
        self.error = None

    def run(self):
        self.ydl_opts["color"] = "never" # or else the error message has color codes in it
        try:
            YoutubeDL(self.ydl_opts).download([f"https://www.youtube.com/watch?v={self.videoid}"])
        except Exception as e:
            self.error = str(e)

class DownloaderWindow(QMainWindow, Ui_MainWindow):
    def __init__(self):
        super().__init__()
        self.u = Ui_MainWindow()
        self.u.setupUi(self)
        self.labels = [self.u.thumbnail1, self.u.thumbnail2, self.u.thumbnail3, self.u.thumbnail4]
        self.label_buttons = [self.u.thumbnail1download, self.u.thumbnail2download, self.u.thumbnail3download, self.u.thumbnail4download]
        self.label_texts = [self.u.label_5, self.u.label_6, self.u.label_7, self.u.label_8]
        self.file_action_list = [self.u.actionOnly_Video, self.u.actionOnly_Audio, self.u.actionVideo_Audio]
        self.format_menu_list = [self.u.menuVideo, self.u.menuAudio, self.u.menuVideo_Audio]
        self.video_menu_subaction_list = [self.u.action_mp4, self.u.action_webm]
        self.audio_menu_subaction_list = [self.u.action_mp3, self.u.action_opus]
        self.video_audio_menu_subaction_list = [self.u.action_mp4_2, self.u.action_webm_2]
        self.video_ids = []
        self.download_thread = None
        self.setupui()

    def setupui(self):
        for button in self.label_buttons:
            button.hide()
        self.status_label = QLabel()
        self.u.statusbar.addWidget(self.status_label)
        self.u.searchbutton.pressed.connect(self.search_videos)
        self.u.thumbnail1download.pressed.connect(self.download_video)
        self.u.thumbnail2download.pressed.connect(self.download_video)
        self.u.thumbnail3download.pressed.connect(self.download_video)
        self.u.thumbnail4download.pressed.connect(self.download_video)
        self.u.actionOnly_Audio.triggered.connect(self.keep_action_and_menu_in_check)
        self.u.actionOnly_Video.triggered.connect(self.keep_action_and_menu_in_check)
        self.u.actionVideo_Audio.triggered.connect(self.keep_action_and_menu_in_check)
        self.u.action_mp4.triggered.connect(self.keep_subaction_in_check)
        self.u.action_mp3.triggered.connect(self.keep_subaction_in_check)
        self.u.action_mp4_2.triggered.connect(self.keep_subaction_in_check)
        self.u.action_webm.triggered.connect(self.keep_subaction_in_check)
        self.u.action_webm_2.triggered.connect(self.keep_subaction_in_check)
        self.u.action_opus.triggered.connect(self.keep_subaction_in_check)
    

    def search_videos(self):
        api_key = get_api_key()
        if api_key == "":
            QMessageBox.warning(self, "Error", "Couldnt find an API key, put yours in api_key.txt next to the app")
            return
        self.query = self.u.searchbar.text()
        url = "https://www.googleapis.com/youtube/v3/search"
        params = {"part": "snippet", "type": "video", "maxResults": 4, "q": self.query, "key": api_key}
        try:
            self.response = requests.get(url, params=params, timeout=5).json()
        except:
            QMessageBox.warning(self, "Error", "Couldnt get response")
            return
        if "error" in self.response:
            QMessageBox.warning(self, "Error", self.response["error"]["message"])
            return
        self.videos = []
        for item in self.response.get("items", []):
            vid_id = item["id"]["videoId"]
            title = unescape(item["snippet"]["title"]) # youtube sends & as &amp;
            thumb_url = item["snippet"]["thumbnails"]["medium"]["url"]
            self.videos.append((vid_id, title, thumb_url))
        self.display_videos(self.videos)

    def display_videos(self, videos):
        self.video_ids = []
        for label, label_text, button in zip(self.labels, self.label_texts, self.label_buttons):
            label.clear()
            label_text.clear()
            button.hide()
        for label, label_text, button, video in zip(self.labels, self.label_texts, self.label_buttons, videos):
            vid_id, title, thumb_url = video
            try:
                self.r = requests.get(thumb_url, timeout=5)
                pixmap = QPixmap()
                pixmap.loadFromData(self.r.content)
                label.setPixmap(pixmap.scaled(label.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
            except:
                label.setText("No image")
            self.video_ids.append(vid_id)
            label_text.setText(title)
            button.show()
    
    def download_video(self):
        for index, menu in enumerate(self.format_menu_list):
            if menu.isEnabled():
                self.chosen_menu = index
                break
        if self.chosen_menu == 0:
            ydl_opts = {
                "format": "bestvideo",
                "quiet": True,
                "no_warnings": True,
            }
            for subaction in self.video_menu_subaction_list:
                if subaction.isChecked():
                    ydl_opts["format"] = f"bestvideo[ext={subaction.text().split(".")[1]}]"
        elif self.chosen_menu == 1:
            ydl_opts = {
                "format": "bestaudio/best",
                "quiet": True,
                "no_warnings": True,
                "postprocessors": [{
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3"
                }, {
                    "key": "EmbedThumbnail"
                }],
                "writethumbnail": True
            }
            for subaction in self.audio_menu_subaction_list:
                if subaction.isChecked():
                    ydl_opts["postprocessors"][0]["preferredcodec"] = subaction.text().split(".")[1]
        else:
            ydl_opts = {
                "format": "bestvideo+bestaudio/best",
                "quiet": True,
                "no_warnings": True,
                "merge_output_format": "mp4",
                "keepvideo": False,
                "postprocessor_args": ["-y"]
            }
            for subaction in self.video_audio_menu_subaction_list:
                if subaction.isChecked():
                    ydl_opts["merge_output_format"] = subaction.text().split(".")[1]
        
        def download(videoid):
            for button in self.label_buttons:
                button.setEnabled(False)
            self.status_label.setText("Downloading..")
            self.download_thread = DownloadThread(ydl_opts, videoid)
            self.download_thread.finished.connect(self.download_finished)
            self.download_thread.start()
  
        self.sender_button = self.sender()
        if self.sender_button == self.u.thumbnail1download:
            download(self.video_ids[0])
        elif self.sender_button == self.u.thumbnail2download:
            download(self.video_ids[1])
        elif self.sender_button == self.u.thumbnail3download:
            download(self.video_ids[2])
        else:
            download(self.video_ids[3])

    def download_finished(self):
        for button in self.label_buttons:
            button.setEnabled(True)
        if self.download_thread.error:
            self.status_label.setText("Download failed")
            QMessageBox.warning(self, "Error", self.download_thread.error)
        else:
            self.status_label.setText("Download finished")

    def keep_action_and_menu_in_check(self):
        self.sender_action_file = self.sender()
        self.sender_action_file.setChecked(True) # clicking the selected one shouldnt unselect it
        self.nonsender_index_numbers = []
        self.all_index_numbers = []
        for index, file_action in enumerate(self.file_action_list):  
            if self.sender_action_file.isChecked():
                if file_action != self.sender_action_file:
                    file_action.setChecked(False)
                    self.nonsender_index_numbers.append(index)
        for index in range(0, len(self.format_menu_list)):
            self.all_index_numbers.append(index)
        for index in self.nonsender_index_numbers:
            self.format_menu_list[index].setEnabled(False)
        for index in list(set(self.all_index_numbers) - set(self.nonsender_index_numbers)):
            self.format_menu_list[index].setEnabled(True)

    def keep_subaction_in_check(self):
        self.subaction_sender = self.sender()
        for subaction_list in [self.video_menu_subaction_list, self.audio_menu_subaction_list, self.video_audio_menu_subaction_list]:    
            if self.subaction_sender in subaction_list:
                for action in subaction_list:
                    if action == self.subaction_sender:
                        action.setChecked(True)
                    else:
                        action.setChecked(False)

    def closeEvent(self, event):
        if self.download_thread is not None and self.download_thread.isRunning():
            answer = QMessageBox.question(self, "Quit", "A download is still running, quit anyway?")
            if answer != QMessageBox.Yes:
                event.ignore()
                return
        super().closeEvent(event)

app = QApplication(sys.argv)
qtmodern.styles.dark(app)
window = DownloaderWindow()
window.show()
sys.exit(app.exec_())