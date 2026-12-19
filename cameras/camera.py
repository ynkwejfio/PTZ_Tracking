from cameras.ptz_controller import PTZController
from cameras.stream import VideoStream

class Camera:
    def __init__(self, camera_settings, video_settings):
        self.camera_id = camera_settings.camera_id
        self.name = camera_settings.name
        self.ptz = PTZController(
            host=camera_settings.host,
            port=camera_settings.onvif_port,
            username=camera_settings.username,
            password=camera_settings.password,
            stream_selection=camera_settings.stream_selection,
            rtsp_url=camera_settings.rtsp_url
        )
        self.stream = VideoStream(
            rtsp_url=self.ptz.rtsp_url,
            width=video_settings.frame_width,
            height=video_settings.frame_height
        )

    def start(self):
        self.stream.start()
        return self

    def read(self):
        return self.stream.read()

    def get_status(self):
        return self.ptz.get_status()

    def stop(self):
        self.ptz.stop()

    def close(self):
        try: self.stream.stop()
        finally: self.ptz.close()

    def is_opened(self):
        return self.stream.is_opened()