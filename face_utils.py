import insightface
from insightface.app import FaceAnalysis
import cv2

# Initialize InsightFace app
app = FaceAnalysis(providers=['CPUExecutionProvider'])  # Use 'CUDAExecutionProvider' if you have a CUDA-enabled GPU
app.prepare(ctx_id=0, det_size=(640, 640))  # Load model with default settings

def get_face_embedding(image_path):
    # Read image from file
    img = cv2.imread(image_path)
    if img is None:
        print("Image not found or cannot be opened.")
        return None

    # Detect face(s) and extract embedding
    faces = app.get(img)
    if len(faces) == 0:
        print("No face detected.")
        return None

    embedding = faces[0].embedding  # Only use the first detected face
    return embedding

if __name__ == "__main__":
    test_image_path = "test.jpg"  # 👈 Replace with your image file name if different
    embedding = get_face_embedding(test_image_path)
    
    if embedding is not None:
        print(f"Embedding shape: {embedding.shape}")
        print(embedding)  # This is a 512-length vector
