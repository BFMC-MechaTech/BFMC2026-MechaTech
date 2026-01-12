import cv2


class LightColorDetector:
    FRAME_DIM = 60
    EDGE_OFFSET = FRAME_DIM // 12
    THRESHOLD = 5
    LOW_LIM = 210
    LOW_LIM_RED = 192
    UP_LIM = 255

    REGION_HEIGHT = (FRAME_DIM - EDGE_OFFSET) // 3
    REGION_WIDTH = FRAME_DIM // 4

    def __init__(self):
        self.reset()

    def getColor(self) -> str:
        return self.__last_color

    def reset(self):
        self.__last_color = None

    def updateColor(self, frame):
        frame = cv2.resize(frame, (self.FRAME_DIM, self.FRAME_DIM))
        roi_frame = frame[self.EDGE_OFFSET:, self.REGION_WIDTH:self.REGION_WIDTH * 3]
        gray_frame = cv2.cvtColor(roi_frame, cv2.COLOR_BGR2GRAY)
        areas = self.__detectRegions(gray_frame)
        self.__getColorFromAreas(areas)

    def __detectRegions(self, gray_frame) -> dict:
        red_part = gray_frame[0:self.REGION_HEIGHT, :]
        yellow_part = gray_frame[self.REGION_HEIGHT:self.REGION_HEIGHT * 2, :]
        green_part = gray_frame[self.REGION_HEIGHT * 2:self.REGION_HEIGHT * 3, :]

        red_mask = cv2.inRange(red_part, self.LOW_LIM_RED, self.UP_LIM)
        yellow_mask = cv2.inRange(yellow_part, self.LOW_LIM, self.UP_LIM)
        green_mask = cv2.inRange(green_part, self.LOW_LIM, self.UP_LIM)
        return {
            'Red': cv2.countNonZero(red_mask),
            'Yellow': cv2.countNonZero(yellow_mask),
            'Green': cv2.countNonZero(green_mask)
        }

    def __getColorFromAreas(self, areas):
        max_color = max(areas, key=areas.get)
        if areas[max_color] > self.THRESHOLD:
            self.__last_color = max_color