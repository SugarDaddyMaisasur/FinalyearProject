import os
import cv2
import numpy as np
import pandas as pd

def load_images_from_folder(folder):
    """Load all images from a folder, invert, threshold, find largest contour, resize to 28x28."""
    train_data = []

    for filename in os.listdir(folder):
        file_path = os.path.join(folder, filename)
        img = cv2.imread(file_path, cv2.IMREAD_GRAYSCALE)

        if img is None:
            print(f"Warning: Could not read image {file_path}")
            continue

        # Invert the image
        img = cv2.bitwise_not(img)

        # Threshold the image
        _, thresh = cv2.threshold(img, 127, 255, cv2.THRESH_BINARY)

        # Find contours
        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        if not contours:
            continue

        # Take the largest contour
        largest = max(contours, key=cv2.contourArea)
        x, y, w, h = cv2.boundingRect(largest)

        # Crop and resize
        crop = thresh[y:y+h+10, x:x+w+10]
        resized = cv2.resize(crop, (28, 28))
        flattened = resized.reshape(784, 1)  # 1D column vector
        train_data.append(flattened)

    return train_data

def add_label(data_list, label):
    """Append label to each image data row."""
    for i in range(len(data_list)):
        data_list[i] = np.append(data_list[i], [str(label)])
    return data_list

def main(dataset_dir="extracted_images", output_csv="train_final.csv"):
    all_data = []

    # Map operators to numeric labels
    label_map = {'-': 10, '+': 11, 'times': 12}

    for subfolder in sorted(os.listdir(dataset_dir)):
        folder_path = os.path.join(dataset_dir, subfolder)
        if os.path.isdir(folder_path):
            print(f"Processing folder: {subfolder}")
            images = load_images_from_folder(folder_path)

            # Convert folder name to numeric label
            label = label_map.get(subfolder, subfolder)  # default: folder name
            images = add_label(images, label)

            all_data.extend(images)
            print(f"Total images so far: {len(all_data)}")

    # Save to CSV
    df = pd.DataFrame(all_data)
    df.to_csv(output_csv, index=False)
    print(f"Dataset saved to {output_csv}")

if __name__ == "__main__":
    main()
