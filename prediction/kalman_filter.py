import numpy as np
import cv2

class KalmanFilter:
    def __init__(self, bbox):
        self.kalman=cv2.KalmanFilter(8,4) #8 переменных состояния (cx, cy, w, h, vx, vy, vw, vh), Х
                                          #4 переменных измерений (от йоло cx, cy, w, h), Z
        cx, cy, w, h = self._bbox_to_measurement(bbox)
        self.kalman.statePost = np.array([
            [cx], [cy], [w], [h],
            [0], [0], [0], [0]
        ], np.float32) #состояние после коррекции измерениями (уже есть bbox)
        self.kalman.measurementMatrix = np.array(
            [[1, 0, 0, 0, 0, 0, 0, 0],
            [0, 1, 0, 0, 0, 0, 0, 0],
            [0, 0, 1, 0, 0, 0, 0, 0],
            [0, 0, 0, 1, 0, 0, 0, 0]], np.float32
        )
        '''матрица измерений (H), сопоставляет вектор состояния с наблюдаемыми измерениями
        какие параметры мы можем непосредственно измерить
        Z = HX
        '''
        self.kalman.processNoiseCov = np.eye(8, dtype=np.float32)*0.03
        '''матрица ковариации процессного шума отражает неопределенность в нашей модели
        движенияи влияет на то, как фильтр Калмана предсказывает следующее состояние, Q
        '''
        self.kalman.measurementNoiseCov = np.diag([9, 9, 16, 16]).astype(np.float32)
        '''ковариация шума измерений, описывает неопределенность измерений от йоло, R'''
        self.kalman.errorCovPost = np.diag([10, 10, 10, 10,
                                            400, 400, 100, 100]).astype(np.float32)
        '''начальная ковариация ошибки, описывает неопределенность текщей оценки состояния, P'''
        self.acceleration_variance = [25, 25, 4, 4] #дисперсии случайного ускорения

    @staticmethod
    def _bbox_to_measurement(bbox):
        x1, y1, x2, y2 = bbox
        cx = (x1+x2)/2
        cy = (y1+y2)/2
        w = max(x2-x1, 1)
        h = max(y2-y1, 1)
        return cx, cy, w, h

    @staticmethod
    def _state_to_bbox(state):
        cx, cy, w, h = state[:4]
        return (
            float(cx-w/2), float(cy-h/2),
            float(cx+w/2), float(cy+h/2)
        )

    def _update_matrices(self, dt):
        self.kalman.transitionMatrix = np.array([
            [1, 0, 0, 0, dt, 0, 0, 0],  # c'x=cx+vx*dt
            [0, 1, 0, 0, 0, dt, 0, 0],  # c'y=cy+vy*dt
            [0, 0, 1, 0, 0, 0, dt, 0],  # w'=w+vw*dt
            [0, 0, 0, 1, 0, 0, 0, dt],  # h'=h+vh*dt
            [0, 0, 0, 0, 1, 0, 0, 0],
            [0, 0, 0, 0, 0, 1, 0, 0],
            [0, 0, 0, 0, 0, 0, 1, 0],
            [0, 0, 0, 0, 0, 0, 0, 1]
        ], np.float32)
        '''матрица перехода состояния, определяет, как векторы состояний эволюционируют
        от временного шага t до t+1 на основе линейной модели движения, где объекты движутся
        линейно с постоянной скоростью. Первые две строки сопоставляют оценки положения с
        будущими оценками положения (положение должно продвигаться по текущим значениям скорости), 
        а последние две строки сохраняют неизменные прогнозы скоростей'''
        Q = np.zeros((8, 8), dtype=np.float32)  #матрица процессорного шума
        for i, q in enumerate(self.acceleration_variance):
            pos = i
            velocity = i+4
            Q[pos, pos] = q*dt**4/4
            Q[pos, velocity] = q*dt**3/2
            Q[velocity, pos] = q*dt**3/2
            Q[velocity, velocity] = q*dt**2
        self.kalman.processNoiseCov = Q

    def predict(self, dt):
        '''где будет в след момент'''
        if dt<=0: raise ValueError('должен быть положительным')
        self._update_matrices(dt)
        prediction = self.kalman.predict()
        return self._state_to_bbox(prediction.flatten())

    def correct(self, bbox):
        '''сравнение предсказ калмана с предсказ йоло,
        коррекция оценки положения и скорости'''
        measurement = np.array(
            self._bbox_to_measurement(bbox), np.float32
        ).reshape(4, 1)
        corrected = self.kalman.correct(measurement)
        return self._state_to_bbox(corrected.flatten())