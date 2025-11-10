import pandas as pd
import numpy as np
from keras.models import Sequential
from keras.layers import Dense, Dropout, Flatten, Conv2D, MaxPooling2D
from keras.utils import to_categorical
from keras import backend as K

# -----------------------------
# Settings
# -----------------------------
np.random.seed(1212)
K.set_image_data_format('channels_first')  # equivalent to 'th'

# -----------------------------
# Load dataset
# -----------------------------
df_train = pd.read_csv('train_final.csv', index_col=False)

# Labels are in last column (784)
labels = df_train.iloc[:, -1].values.astype(int)
df_train = df_train.iloc[:, :-1]

# Convert to NumPy array and normalize
X = df_train.to_numpy().astype('float32') / 255.0
X = X.reshape(-1, 1, 28, 28)  # (samples, channels, height, width)
y = to_categorical(labels, num_classes=13)

print("Sample one-hot label:", y[0])
print("Training data shape:", X.shape)

# -----------------------------
# Build model
# -----------------------------
model = Sequential([
    Conv2D(30, (5, 5), activation='relu', input_shape=(1, 28, 28)),
    MaxPooling2D(pool_size=(2, 2)),
    Conv2D(15, (3, 3), activation='relu'),
    MaxPooling2D(pool_size=(2, 2)),
    Dropout(0.2),
    Flatten(),
    Dense(128, activation='relu'),
    Dense(50, activation='relu'),
    Dense(13, activation='softmax')
])

# -----------------------------
# Compile
# -----------------------------
model.compile(loss='categorical_crossentropy', optimizer='adam', metrics=['accuracy'])

# -----------------------------
# Train
# -----------------------------
model.fit(X, y, epochs=10, batch_size=200, shuffle=True, verbose=1)

# -----------------------------
# Save model
# -----------------------------
# Save architecture
model_json = model.to_json()
with open("model_final.json", "w") as json_file:
    json_file.write(model_json)

# Save weights
model.save_weights("model_final.weights.h5")
print("Model architecture saved as model_final.json")
print("Model weights saved as model_final.weights.h5")
