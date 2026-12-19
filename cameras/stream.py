import cv2
import threading
import time

class VideoStream:
    def __init__(self, rtsp_url, width=704, height=576):
        self.rtsp_url=rtsp_url
        self.width=width
        self.height=height
        self.capture=None
        self.latest_frame=None
        self.running=False
        self.thread=None
        self.lock=threading.Lock()

    def start(self):
        '''открыть видеопоток, чтение кадров'''
        self.capture = cv2.VideoCapture(
            self.rtsp_url,
            cv2.CAP_FFMPEG
        )
        self.capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        if not self.capture.isOpened(): raise RuntimeError('не подкл')
        self.running = True
        self.thread = threading.Thread(
            target=self._update,
            daemon=True
        )
        self.thread.start()
        return self

    def _update(self):
        '''непрерывное получение кадров'''
        while self.running:
            ret, frame = self.capture.read()
            if not ret:
                time.sleep(0.001)
                continue
            frame=cv2.resize(
                frame,
                (self.width, self.height)
            )
            with self.lock:
                self.latest_frame=frame

    def read(self):
        '''последний доступный кадр'''
        with self.lock:
            if self.latest_frame is None: return False, None
        return True, self.latest_frame.copy()

    def stop(self):
        '''остановка получения видеопотока'''
        self.running = False
        if self.thread is not None: self.thread.join(timeout=2)
        if self.capture is not None:
            self.capture.release()
            self.capture = None
        with self.lock:
            self.latest_frame = None
        self.thread = None

    def is_opened(self):
        '''состояние видеопотока'''
        return(
            self.capture is not None
            and self.capture.isOpened()
        )