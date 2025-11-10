import cv2
import numpy as np
import tensorflow as tf
from keras.models import model_from_json, Sequential
from keras.layers import Dense, Dropout, Flatten, Conv2D, MaxPooling2D
from keras.utils import to_categorical
from pathlib import Path

# Modern TensorFlow defaults to channels_last
IMG_HEIGHT, IMG_WIDTH = 28, 28


def get_available_gpus() -> list[str]:
    """Return a list of GPU device names available in TensorFlow."""
    return [x.name for x in tf.config.list_physical_devices('GPU')]


# Load model from JSON + H5 weights
def load_model_from_files(json_path: str, weights_path: str) -> Sequential:
    if not Path(json_path).exists() or not Path(weights_path).exists():
        raise FileNotFoundError("Model JSON or H5 weights file not found.")

    with open(json_path, 'r') as file:
        model_json = file.read()

    model = model_from_json(
        model_json,
        custom_objects={
            'Sequential': Sequential,
            'Dense': Dense,
            'Dropout': Dropout,
            'Flatten': Flatten,
            'Conv2D': Conv2D,
            'MaxPooling2D': MaxPooling2D
        }
    )
    model.load_weights(weights_path)
    return model


loaded_model = load_model_from_files('model_final.json', 'model_final.weights.h5')


def identify_and_evaluate(img_path: str) -> str:
    """Identify characters in an image and evaluate the resulting expression."""
    img = cv2.imread(img_path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise ValueError(f"Image not found: {img_path}")

    # Resize image to 60% for faster processing
    scale_percent = 60
    width = int(img.shape[1] * scale_percent / 100)
    height = int(img.shape[0] * scale_percent / 100)
    resized = cv2.resize(img, (width, height), interpolation=cv2.INTER_AREA)

    # Preprocess image
    blur = cv2.GaussianBlur(resized, (25, 25), 0)
    _, thresh = cv2.threshold(blur, 70, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

    # Find and sort contours left-to-right
    contours, _ = cv2.findContours(thresh, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    contours = sorted(contours, key=lambda c: cv2.boundingRect(c)[0])

    rects = [cv2.boundingRect(c) for c in contours]

    # Remove overlapping rectangles (keep larger)
    filtered_rects = []
    for i, r1 in enumerate(rects):
        keep = True
        for j, r2 in enumerate(rects):
            if i == j:
                continue
            if r1[0] < r2[0] + r2[2] + 10 and r2[0] < r1[0] + r1[2] + 10 \
               and r1[1] < r2[1] + r2[3] + 10 and r2[1] < r1[1] + r1[3] + 10:
                if (r1[2] * r1[3]) < (r2[2] * r2[3]):
                    keep = False
        if keep:
            filtered_rects.append(r1)

    train_data = []
    for x, y, w, h in filtered_rects:
        im_crop = thresh[y:y+h+24, x:x+w+24]
        im_resized = cv2.resize(im_crop, (IMG_WIDTH, IMG_HEIGHT))
        im_resized = im_resized.astype('float32') / 255.0
        # Expand dims to (1, height, width, 1) for channels_last
        train_data.append(np.expand_dims(im_resized, axis=(0, -1)))

    final_res = ''
    final_str = ''

    for img_array in train_data:
        prediction = loaded_model.predict(img_array, verbose=0)
        result = int(np.argmax(prediction, axis=-1)[0])

        if result < 10:
            final_res += str(result)
            final_str += str(result)
        elif result == 10:
            final_res += '-'
            final_str += '-'
        elif result == 11:
            final_res += '+'
            final_str += '+'
        elif result == 12:
            final_res += '*'
            final_str += '*'

    try:
        evaluated = eval(final_res)
    except Exception:
        evaluated = "Error"

    return f"{final_str} = {evaluated}"


if __name__ == "__main__":
    img_file = ".\\test_images\\4p3.jpg"
    print(identify_and_evaluate(img_file))
