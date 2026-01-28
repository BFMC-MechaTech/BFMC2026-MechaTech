from ultralytics import YOLO

model = YOLO("src/ANN/runs/detect_yolo_v26/finetune/weights/best.pt")
model.export(format="engine")