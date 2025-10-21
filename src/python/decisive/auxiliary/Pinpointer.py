import cv2
import json


WINDOW_WIDTH = 960
REAL_WIDTH = 20.696
REAL_HEIGHT = 13.786
CAR_SHIFT = 0.39
img = cv2.imread(r'src/python/decisive/auxiliary/MainTrack.jpg')

orig_height, orig_width = img.shape[:2]
resize_scale = WINDOW_WIDTH / orig_width
resized_img = cv2.resize(img, (WINDOW_WIDTH, int(orig_height * resize_scale)))
resized_height, resized_width = resized_img.shape[:2]

scale_x = REAL_WIDTH / resized_width
scale_y = REAL_HEIGHT / resized_height
clicked_points = []
pending_point = None


def handleEvent(event, x, y, flags, param):
    if event == cv2.EVENT_LBUTTONDOWN and pending_point is None:
        handleClick(x, y)
    elif event == cv2.EVENT_MOUSEMOVE:
        handleMove(x, y)

def handleClick(x, y):
    global pending_point
    cv2.circle(resized_img, (x, y), 5, (0, 0, 255), -1)
    cv2.imshow("Track", resized_img)
    pending_point = (x, y)

def handleMove(x, y):
    x1, y1 = x - 30, y - 30
    x2, y2 = x + 30, y + 30

    pad_left = max(0, -x1)
    pad_top = max(0, -y1)
    pad_right = max(0, x2 - resized_width)
    pad_bottom = max(0, y2 - resized_height)

    x1 = max(0, x1)
    y1 = max(0, y1)
    x2 = min(resized_width, x2)
    y2 = min(resized_height, y2)

    roi = resized_img[y1:y2, x1:x2]
    if pad_left or pad_top or pad_right or pad_bottom:
        roi = cv2.copyMakeBorder(
            roi, pad_top, pad_bottom, pad_left, pad_right,
            borderType=cv2.BORDER_CONSTANT, value=(0, 0, 0)
        )
    drawCross(roi)

def drawCross(roi):
    zoomed = cv2.resize(roi, (5 * roi.shape[1], 5 * roi.shape[0]),
                        interpolation=cv2.INTER_NEAREST)
    zh, zw = zoomed.shape[:2]
    cx, cy = zw // 2, zh // 2
    cv2.line(zoomed, (cx - 25, cy), (cx + 25, cy), (255, 0, 0), 1)
    cv2.line(zoomed, (cx, cy - 25), (cx, cy + 25), (255, 0, 0), 1)
    cv2.imshow("Zoom", zoomed)

def directionToEnum(d):
    return {
        'w': 'SOUTH',
        'd': 'WEST',
        's': 'NORTH',
        'a': 'EAST'
    }[d]

def handleDirection(direction):
    global pending_point
    if pending_point is None:
        return

    x, y = pending_point
    x_m = x * scale_x
    y_m = (resized_height - y) * scale_y
    print(f'Point with coordiates {round(x_m, 2), round(y_m, 2)} marked')
    if direction == 'w':
        clicked_points.append((x, y, x_m, y_m + CAR_SHIFT, direction))
        cv2.line(resized_img, (x, y), (x, y - 15), (0, 0, 255), 2)
    elif direction == 's':
        clicked_points.append((x, y, x_m, y_m - CAR_SHIFT, direction))
        cv2.line(resized_img, (x, y), (x, y + 15), (0, 0, 255), 2)
    elif direction == 'a':
        clicked_points.append((x, y, x_m - CAR_SHIFT, y_m, direction))
        cv2.line(resized_img, (x, y), (x - 15, y), (0, 0, 255), 2)
    elif direction == 'd':
        clicked_points.append((x, y, x_m + CAR_SHIFT, y_m, direction))
        cv2.line(resized_img, (x, y), (x + 15, y), (0, 0, 255), 2)

    cv2.imshow("Track", resized_img)
    pending_point = None

def exportMap():
    global img
    print('Exporting map...')
    img[:] = 255 - img
    for idx, (x, y, x_m_shifted, y_m_shifted, _) in enumerate(clicked_points):
        x_orig = int(x / resize_scale)
        y_orig = int(y / resize_scale)
        x_shift_orig = int(x_m_shifted / (REAL_WIDTH / orig_width))
        y_shift_orig = int(orig_height - (y_m_shifted / (REAL_HEIGHT / orig_height)))

        cv2.line(img, (x_orig, y_orig), (x_shift_orig, y_shift_orig), (0, 200, 0), 5)
        cv2.circle(img, (x_orig, y_orig), 25, (255, 0, 0), -1)
        cv2.circle(img, (x_shift_orig, y_shift_orig), 15, (0, 200, 0), -1)

        cv2.putText(img, str(idx), (x_orig + 30, y_orig - 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 3.5, (0, 50, 255), 8)
        cv2.putText(img, f"({x_m_shifted:.2f}, {y_m_shifted:.2f})", (x_orig + 30, y_orig + 90),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    2.5, (255, 0, 0), 5)
    cv2.imwrite(r'src\python\decisive\auxiliary\StopLines.jpg', img)

def exportJSON():
    print('Exporting JSON...')
    json_data = {}
    for idx, (_, _, x_m_shifted, y_m_shifted, direction) in enumerate(clicked_points):
        json_data[str(idx)] = {
            "position": [round(x_m_shifted, 3), round(y_m_shifted, 3)],
            "approach": directionToEnum(direction)
        }
    with open(r'src\python\decisive\auxiliary\StopLines.json', 'w') as f:
        json.dump(json_data, f, indent=4)


if __name__ == '__main__':
    cv2.imshow("Track", resized_img)
    cv2.moveWindow("Track", 320, 0)
    cv2.setMouseCallback("Track", handleEvent)

    while True:
        key = cv2.waitKey(1)
        if key != -1:
            key_char = chr(key & 0xFF).lower()
            if key_char in ['w', 'a', 's', 'd']:
                handleDirection(key_char)
            else:
                cv2.destroyAllWindows()
                break

    # exportMap()
    exportJSON()