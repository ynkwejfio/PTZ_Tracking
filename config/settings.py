import os
from dataclasses import dataclass

@dataclass
class CameraSettings:
    camera_id: str
    name: str
    host: str
    onvif_port: str
    username: str
    password: str
    stream_selection: str = 'sub' #выбор потока (основной, доп)
    rtsp_url: str | None=None

@dataclass
class VideoSettings:
    frame_width: int=640
    frame_height: int=480
    target_fps: int=15

@dataclass
class AppSettings:
    video: VideoSettings
    cameras: tuple[CameraSettings, ...]

def load_settings() -> AppSettings:
    camera = CameraSettings(
        camera_id = 'camera_1',
        name = 'Hikvision',
        host = os.getenv('CAMERA_HOST', '192.168.1.64'),
        onvif_port = int(os.getenv('CAMERA_ONVIF_PORT', '80')),
        username = os.getenv('CAMERA_USERNAME', 'admin'),
        password = os.getenv('CAMERA_PASSWORD', 'qwerty123'),
        rtsp_url = os.getenv('CAMERA_RTSP_URL', f'rtsp://admin:qwerty123@192.168.1.64:554/Streaming/Channels/102')
    )
    return AppSettings(
        video = VideoSettings(),
        cameras = (camera,)
    )

settings=load_settings()