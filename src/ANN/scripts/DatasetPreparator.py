import os
import cv2
import numpy as np
import random


NEW_SIZE = (1280, 720)
NOISE_PERCENTAGE = 0.25
BRIGHTNESS_PERCENTAGE = 0.65
BRIGHTNESS_RANGE = (0.8, 1.5)  # Brightness factor
NOISE_MEAN_RANGE = (0, 20)  # Mean of Gaussian noise
NOISE_SIGMA_RANGE = (20, 50)  # Sigma of Gaussian noise
SRC_FOLDER = "src\ANN\dataset_raw"
DEST_FOLDER = "src\ANN\dataset_prepared"


def adjust_brightness(image, brightness_factor):
    adjusted_image = cv2.convertScaleAbs(image, alpha=brightness_factor, beta=0)
    return adjusted_image


def add_gaussian_noise(image, mean, sigma):
    noise = np.random.normal(mean, sigma, image.shape).astype(np.float32)
    noisy_image = image.astype(np.float32) + noise
    noisy_image = np.clip(noisy_image, 0, 255).astype(np.uint8)
    return noisy_image


def rotate_image(image, angle):
    (h, w) = image.shape[:2]
    center = (w // 2, h // 2)
    M = cv2.getRotationMatrix2D(center, angle, 1.0)
    rotated = cv2.warpAffine(image, M, (w, h))
    return rotated


def apply_augmentations(dest_folder):
    images = [f for f in os.listdir(dest_folder) if f.startswith('img_') and f.endswith('.jpg')]

    noise_count = int(NOISE_PERCENTAGE * len(images))
    brightness_count = int(BRIGHTNESS_PERCENTAGE * len(images))

    noise_indices = random.sample(range(len(images)), noise_count)
    brightness_indices = random.sample(range(len(images)), brightness_count)

    print(f"Applying Gaussian noise to {noise_count} images.")
    print(f"Adjusting brightness for {brightness_count} images.")

    for i, img_name in enumerate(images):
        img_path = os.path.join(dest_folder, img_name)
        img = cv2.imread(img_path)

        if img is not None:
            if i in noise_indices:
                mean = round(random.uniform(*NOISE_MEAN_RANGE))
                sigma = round(random.uniform(*NOISE_SIGMA_RANGE))
                img = add_gaussian_noise(img, mean, sigma)
                print(f"Added Gaussian noise to {img_name} (mean: {mean}, sigma: {sigma}).")

            if i in brightness_indices:
                brightness_factor = round(random.uniform(*BRIGHTNESS_RANGE), 1)
                img = adjust_brightness(img, brightness_factor)
                print(f"Adjusted brightness for {img_name} (factor: {brightness_factor}).")

            cv2.imwrite(img_path, img)


def preparate_images():
    if not os.path.exists(DEST_FOLDER):
        os.makedirs(DEST_FOLDER)

    success_count = 0
    fail_count = 0
    img_counter = 1

    print("Resizing and rotating images...")

    for filename in os.listdir(SRC_FOLDER):
        if filename.lower().endswith(('.png', '.jpg', '.jpeg')):
            img_path = os.path.join(SRC_FOLDER, filename)
            img = cv2.imread(img_path)

            if img is not None:
                resized_img = cv2.resize(img, NEW_SIZE)
                
                new_filename = f"img_{img_counter}.jpg"
                dest_path = os.path.join(DEST_FOLDER, new_filename)
                
                if cv2.imwrite(dest_path, resized_img):
                    success_count += 1
                    img_counter += 1
                else:
                    fail_count += 1
                    print(f"Failed to save resized image {new_filename}.")

                rotated_img = rotate_image(resized_img, 180)
                rotated_filename = f"img_{img_counter}.jpg"
                rotated_dest_path = os.path.join(DEST_FOLDER, rotated_filename)
                
                if cv2.imwrite(rotated_dest_path, rotated_img):
                    success_count += 1
                    img_counter += 1
                else:
                    fail_count += 1
                    print(f"Failed to save rotated image {rotated_filename}.")
            else:
                fail_count += 1
                print(f"Failed to load image {filename}.")

    apply_augmentations(DEST_FOLDER)

    print(f"Total successfully prepared images: {success_count}")
    print(f"Total failed operations: {fail_count}")

preparate_images()