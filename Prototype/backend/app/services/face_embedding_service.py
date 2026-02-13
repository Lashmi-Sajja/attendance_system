# app/services/face_embedding_service.py
import face_recognition
from typing import List, Union
import numpy as np
import io
from PIL import Image

def generate_embedding_from_image(image_bytes: bytes) -> Union[List[float], None]:
    """
    Generates a 128-dimensional face embedding from image bytes.
    Returns a list of floats or None if no face is found.
    """
    try:
        # Load the image from bytes using Pillow
        image = Image.open(io.BytesIO(image_bytes))
        # Convert to RGB if not already (face_recognition expects RGB)
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        # Convert PIL Image to numpy array (H, W, C)
        face_image_np = np.array(image)

        # Find all the faces in the image
        face_locations = face_recognition.face_locations(face_image_np)

        if not face_locations:
            print("No faces found in the image.")
            return None

        # Assume only one face for enrollment for simplicity or take the first one
        # If multiple faces are expected, more complex logic is needed
        face_encoding = face_recognition.face_encodings(face_image_np, known_face_locations=face_locations)[0]

        return face_encoding.tolist()

    except Exception as e:
        print(f"Error generating embedding: {e}")
        return None

# Example of how this might be used (for testing purposes, not part of the service itself)
if __name__ == "__main__":
    # Create a dummy image in memory for testing
    from PIL import Image, ImageDraw
    img = Image.new('RGB', (60, 30), color = 'red')
    d = ImageDraw.Draw(img)
    d.text((10,10), "Hello", fill=(255,255,0))
    
    img_byte_arr = io.BytesIO()
    img.save(img_byte_arr, format='PNG')
    img_byte_arr = img_byte_arr.getvalue()

    embedding = generate_embedding_from_image(img_byte_arr)
    if embedding:
        print(f"Generated embedding (first 5 values): {embedding[:5]}")
        print(f"Embedding dimension: {len(embedding)}")
    else:
        print("Failed to generate embedding.")
