from dataclasses import dataclass

@dataclass
class TrackObj:
    track_id: int
    class_id: int
    class_name: str
    confidence: float
    bbox: tuple[int, int, int, int]

    @property
    def center(self) -> tuple[float, float]:
        '''координаты центра объекта'''
        x1, y1, x2, y2 = self.bbox
        center_x=(x1+x2)/2
        center_y=(y1+y2)/2
        return center_x, center_y

    @property
    def width(self) -> int:
        '''ширина объекта'''
        return self.bbox[2]-self.bbox[0]

    @property
    def height(self) -> int:
        '''высота объекта'''
        return self.bbox[3]-self.bbox[1]

    @property
    def area(self) -> int:
        '''площадь огр объекта'''
        return self.width*self.height