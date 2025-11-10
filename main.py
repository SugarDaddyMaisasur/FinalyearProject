import os
from tkinter import Tk, Canvas, messagebox
from tkinter.ttk import Style, Button
from PIL import Image, ImageDraw
import numpy as np
import cv2
from keras.models import model_from_json

# ---------------- Lazy Load Model ---------------- #
model = None  # placeholder for global model

def load_trained_model(json_path="model_final.json", weights_path="model_final.weights.h5"):
    if not os.path.exists(json_path) or not os.path.exists(weights_path):
        raise FileNotFoundError("Model JSON or weights not found.")
    with open(json_path, "r") as f:
        model_json = f.read()
    mdl = model_from_json(model_json)
    mdl.load_weights(weights_path)
    mdl.compile(loss='categorical_crossentropy', optimizer='adam', metrics=['accuracy'])
    return mdl

def get_model():
    """Load model on first use and cache it."""
    global model
    if model is None:
        model = load_trained_model()
    return model

# ---------------- Label Map ---------------- #
LABEL_MAP = {
    0: '0', 1: '1', 2: '2', 3: '3', 4: '4',
    5: '5', 6: '6', 7: '7', 8: '8', 9: '9',
    10: '-', 11: '+', 12: '*'
}

# ---------------- Preprocess & Segment ---------------- #
def preprocess_and_segment(image_path):
    """Return list of preprocessed character images from a handwritten expression."""
    img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise ValueError("Failed to read the image.")

    # Invert colors like training
    img = cv2.bitwise_not(img)

    # Threshold and find contours
    _, thresh = cv2.threshold(img, 127, 255, cv2.THRESH_BINARY)
    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    # Sort contours left to right
    contours = sorted(contours, key=lambda ctr: cv2.boundingRect(ctr)[0])

    chars = []
    for ctr in contours:
        x, y, w, h = cv2.boundingRect(ctr)
        pad = 5
        im_crop = thresh[max(y-pad,0):y+h+pad, max(x-pad,0):x+w+pad]
        im_resize = cv2.resize(im_crop, (28, 28))
        im_resize = im_resize.astype('float32') / 255.0
        im_resize = im_resize.reshape(1, 1, 28, 28)  # channels_first
        chars.append(im_resize)
    return chars

# ---------------- Identify & Evaluate ---------------- #
def identify_and_evaluate(image_path):
    chars = preprocess_and_segment(image_path)
    if not chars:
        return "No characters detected"

    expression = ""
    mdl = get_model()  # ✅ load model only when needed

    for char_img in chars:
        pred = mdl.predict(char_img, verbose=0)
        label = np.argmax(pred, axis=1)[0]
        expression += LABEL_MAP.get(label, "")

    try:
        result = eval(expression)
    except Exception:
        result = "Invalid Expression"
    return expression, result

# ---------------- Tkinter Canvas ---------------- #
class PaintCanvas:
    def __init__(self, window: Tk):
        self.window = window
        self.old_x = None
        self.old_y = None
        self.pen_width = 10
        self.pen_color = 'black'
        self.fg_color = (0, 0, 0)
        self.bg_color = (255, 255, 255)
        self.canvas_width = 800
        self.canvas_height = 256

        self.image = Image.new("RGB", (self.canvas_width, self.canvas_height), self.bg_color)
        self.draw = ImageDraw.Draw(self.image)

        self.create_widgets()

    def paint(self, event):
        if self.old_x is not None and self.old_y is not None:
            self.canvas.create_line(
                self.old_x, self.old_y, event.x, event.y,
                width=self.pen_width, fill=self.pen_color,
                capstyle="round", smooth=True
            )
            self.draw.line([self.old_x, self.old_y, event.x, event.y], self.fg_color, width=self.pen_width)
        self.old_x = event.x
        self.old_y = event.y

    def reset(self, event):
        self.old_x = None
        self.old_y = None

    def create_widgets(self):
        Button(self.window, text="Pen", command=self.select_pen).place(x=100, y=100)
        Button(self.window, text="Eraser", command=self.select_eraser).place(x=200, y=100)
        Button(self.window, text="Clear", command=self.select_clear).place(x=300, y=100)
        Button(self.window, text="Evaluate", command=self.save_image).place(x=400, y=100)

        self.canvas = Canvas(self.window, width=self.canvas_width, height=self.canvas_height, bg='white')
        self.canvas.place(x=100, y=150)

        self.canvas.bind('<B1-Motion>', self.paint)
        self.canvas.bind('<ButtonRelease-1>', self.reset)

    def select_clear(self):
        self.canvas.delete("all")
        self.image = Image.new("RGB", (self.canvas_width, self.canvas_height), self.bg_color)
        self.draw = ImageDraw.Draw(self.image)

    def select_pen(self):
        self.pen_width = 10
        self.pen_color = "black"
        self.fg_color = (0, 0, 0)

    def select_eraser(self):
        self.pen_width = 30
        self.pen_color = "white"
        self.fg_color = (255, 255, 255)

    def save_image(self):
        data_dir = os.path.join(os.getcwd(), 'data')
        os.makedirs(data_dir, exist_ok=True)
        filename = os.path.join(data_dir, "expression.jpg")
        self.image.save(filename)

        try:
            expression, result = identify_and_evaluate(filename)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to evaluate expression:\n{e}")
            return

        messagebox.showinfo("Result", f"Expression: {expression}\nAnswer: {result}")
        self.select_clear()

# ---------------- Main ---------------- #
def main():
    window = Tk()
    window.geometry('1000x600+200+50')
    window.title("Handwritten Expression Evaluator")

    style = Style()
    style.configure('TButton', font=('Calibri', 13, 'bold'), foreground='black', borderwidth=4)

    PaintCanvas(window)
    window.mainloop()

if __name__ == "__main__":
    main()
