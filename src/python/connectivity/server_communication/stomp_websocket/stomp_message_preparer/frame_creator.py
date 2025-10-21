class StompFrameCreator:
    @staticmethod
    def create_frame(command: str, headers: dict, payload: str = "") -> str:
        headers = "\n".join(f"{key}:{value}" for key, value in headers.items())
        return f"{command}\n{headers}\n\n{payload}\x00"
