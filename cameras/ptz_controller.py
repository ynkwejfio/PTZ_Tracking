from onvif import ONVIFCamera

class PTZController:
    '''управление камерой через onvif'''
    def __init__(self, host, port, username, password, stream_selection='sub', rtsp_url=None, stream_profile_token='Profile_2'):
        self.camera = ONVIFCamera(host, port, username, password)
        self.media_service = self.camera.create_media_service()
        self.ptz_service = self.camera.create_ptz_service()
        self.profiles = self.media_service.GetProfiles()
        self.stream_selection = stream_selection
        self.sel_rtsp_url = rtsp_url
        self.stream_profile_token = stream_profile_token

        if not self.profiles: raise RuntimeError('нет профилей')
        self.video_profile = self._select_video_profile()
        self.ptz_profile = self._select_ptz_profile()
        self.profile_token = self.ptz_profile.token

        self.configuration_options = (
            self.ptz_service.GetConfigurationOptions({
                'ConfigurationToken': self.ptz_profile.PTZConfiguration.token
            })
        )
        if self.sel_rtsp_url: self.rtsp_url=self.sel_rtsp_url
        else: self.rtsp_url=self._get_stream_uri()

    def _get_resolution(self, profile):
        '''разрешение видеопрофиля'''
        encoder=getattr(
            profile,
            'VideoEncoderConfiguration',
            None
        )
        if encoder is None or encoder.Resolution is None: return 0
        return(encoder.Resolution.Width*encoder.Resolution.Height)

    def _select_video_profile(self):
        '''выбор профиля видеопотока'''
        if self.stream_selection not in ('main', 'sub', 'auto'):
            raise ValueError('доступные потоки: main, sub, auto')
        profiles_with_video = [
            profile for profile in self.profiles
            if getattr(profile, 'VideoEncoderConfiguration', None) is not None
        ]
        if not profiles_with_video: raise RuntimeError('нет профилей с видеокодированием')
        profiles_with_video.sort(key=self._get_resolution)
        if self.stream_selection=='main': return profiles_with_video[-1]
        return profiles_with_video[0]

    def _select_ptz_profile(self):
        for profile in self.profiles:
            if getattr(profile, 'PTZConfiguration', None):
                return profile
        raise RuntimeError('нет профилей с ptz')

    def _get_stream_uri(self):
        '''rtsp адрес выбранного профиля'''
        response = self.media_service.GetStreamUri({
            'StreamSetup': {
                'Stream': 'RTP-Unicast',
                'Transport': {
                    'Protocol': 'RTSP'
                }
            },
            'ProfileToken': self.video_profile.token
        })
        return response.Uri

    def get_profiles_info(self):
        res = []
        for profile in self.profiles:
            encoder = getattr(
                profile,
                'VideoEncoderConfiguration',
                None
            )
            if encoder is not None:
                resolution = encoder.Resolution
                width = resolution.Width
                height = resolution.Height
                encoding = encoder.Encoding
            else:
                width = None
                height = None
                encoding = None
            res.append({
                'token': profile.token,
                'name': profile.Name,
                'width': width,
                'height': height,
                'encoding': encoding,
                'has_ptz': getattr(profile, 'PTZConfiguration', None) is not None
            })
        return res

    def get_status(self):
        '''текущее положение камеры'''
        return self.ptz_service.GetStatus({
            'ProfileToken': self.profile_token
        })

    def get_configuration_options(self):
        '''допустимые параметры движения'''
        return self.configuration_options

    def move(self, pan: float=0.0, tilt: float=0.0, zoom: float=0.0, duration: float=0.5):
        '''перемещение ContinuousMove'''
        if not all(-1.0 <= i <= 1.0 for i in (pan, tilt, zoom)):
            raise ValueError('допустимый интервал [-1; 1]')
        request=self.ptz_service.create_type('ContinuousMove')
        request.ProfileToken = self.profile_token
        request.Velocity = {
            'PanTilt': {
                'x': pan,
                'y': tilt
            },
            'Zoom': {
                'x': zoom
            }
        }
        request.Timeout = f'PT{duration}S'
        self.ptz_service.ContinuousMove(request)

    def stop(self):
        '''остановка движения камеры'''
        self.ptz_service.Stop({
            'ProfileToken': self.profile_token,
            'PanTilt': True,
            'Zoom': True
        })

    def close(self):
        self.stop()
