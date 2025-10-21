import base64
from cv2 import imencode, IMWRITE_WEBP_QUALITY, INTER_AREA, resize


class ImagePreparer:
    FRAME_WIDTH = 640
    FRAME_HEIGHT = 360
    WEBP = ".webp"
    JPEG = ".jpg"

    @staticmethod
    def resize_for_send(frame):
        return resize(frame,
                      (ImagePreparer.FRAME_WIDTH, ImagePreparer.FRAME_HEIGHT),
                      interpolation=INTER_AREA)

    @staticmethod
    def convert_image_with_jpeg(frame):
        _, buffer = imencode(ImagePreparer.JPEG, frame)
        encoded_image = base64.b64encode(buffer.tobytes()).decode('utf-8')
        return encoded_image
    
    @staticmethod
    def convert_image_to_bytes_with_webp(frame, quality = 80):
        encode_param = [IMWRITE_WEBP_QUALITY, quality]
        _, buffer = imencode(ImagePreparer.WEBP, frame, encode_param)
        encoded_image = base64.b64encode(buffer.tobytes()).decode('utf-8')
        return encoded_image
