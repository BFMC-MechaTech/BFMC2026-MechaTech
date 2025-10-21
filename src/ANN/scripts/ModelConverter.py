from ultralytics import YOLO

model = YOLO("src/ANN/runs/detect/train_nano/weights/best.pt")
model.export(format="engine")