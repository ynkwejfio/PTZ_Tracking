from models.tracking_obj import TrackObj
from dataclasses import dataclass
from prediction.kalman_filter import KalmanFilter
from scipy.optimize import linear_sum_assignment

@dataclass
class Track:
    track_id: int
    class_id: int
    class_name: str
    confidence: float
    bbox: tuple[int, int, int, int]
    kalman_filter: KalmanFilter
    hits: int=1
    missed_frames: int=0
    predicted_bbox: tuple[float, float, float, float] | None=None

class ObjTracker:
    def __init__(self, detector, max_age=10):
        self.detector=detector
        self.max_age=max_age #макс кол-во кадров до обнаружения
        self.tracks: dict[int, Track] = {}
        self.next_track_id=1

    def _create_track(self, detection):
        track_id = self.next_track_id
        self.next_track_id+=1
        bbox=detection['bbox']
        kalman_filter = KalmanFilter(bbox)
        track = Track(
            track_id=track_id,
            class_id=detection['class_id'],
            class_name=detection['class_name'],
            confidence=detection['confidence'],
            bbox=bbox,
            kalman_filter=kalman_filter,
            predicted_bbox = tuple(map(float, bbox))
        )
        self.tracks[track_id]=track
        return track

    @staticmethod
    def _calc_iou(box1, box2):
        x1 = max(box1[0], box2[0])
        y1 = max(box1[1], box2[1])
        x2 = min(box1[2], box2[2])
        y2 = min(box1[3], box2[3])
        inters_w = max(0, x2-x1)
        inters_h = max(0, y2-y1)
        intersection = inters_w*inters_h
        area1 = ((box1[2]-box1[0])*(box1[3]-box1[1]))
        area2 = ((box2[2]-box2[0])*(box2[3]-box2[1]))
        union = area1+area2-intersection
        if union<=0: return 0.0
        return intersection/union

    def _associate_detections(self, detections):
        '''сравнение существующих с новыми'''
        if not self.tracks or not detections:
            return [], list(self.tracks.keys()), list(range(len(detections)))
        tracks_id=list(self.tracks.keys())
        cost=[]
        for track_id in tracks_id:
            track=self.tracks[track_id]
            row=[]
            for detection in detections:
                if track.class_id!=detection['class_id']:
                    row.append(1e6)
                    continue
                ref_bbox=track.predicted_bbox or track.bbox
                iou=self._calc_iou(ref_bbox, detection['bbox'])
                row.append(1.0-iou)
            cost.append(row)
        row_indices, col_indices = linear_sum_assignment(cost)
        matches=[]
        unmatched_tracks=set(tracks_id)
        unmatched_detections=set(range(len(detections)))
        for row, col in zip(row_indices, col_indices):
            track_id = tracks_id[row]
            detection=detections[col]
            ref_bbox=track.predicted_bbox or track.bbox
            iou=self._calc_iou(ref_bbox, detection['bbox'])
            if iou>=0.3:
                matches.append((track_id, col))
                unmatched_tracks.discard(track_id)
                unmatched_detections.discard(col)
        return(matches, list(unmatched_tracks), list(unmatched_detections))
