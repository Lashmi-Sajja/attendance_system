# Face-API.js Model Download Guide

Due to internal tool limitations, please follow these steps to manually download the required Face-API.js models using your web browser.

## 1. Create the Models Directory

If it doesn't already exist, manually create the following folder on your system:

```
/home/gnanika/Downloads/team_3_attendance_system/Prototype/frontend/static/models
```

## 2. Download Model Files using Your Browser

For each file listed below:

*   **Click on the provided link.** Your browser will open the raw content of the file.
*   **Save the file:** Right-click on the page (or use your browser's "File > Save Page As..." option) and save the file into the directory you created in Step 1.
*   **Important:** Ensure you save the file with its **original filename** (e.g., `tiny_face_detector_model-weights_manifest.json`, not `tiny_face_detector_model-weights_manifest.json.txt`).

### a. tinyFaceDetector models

*   [tiny_face_detector_model-weights_manifest.json](https://raw.githubusercontent.com/justadudewhohacks/face-api.js-models/master/tiny_face_detector/tiny_face_detector_model-weights_manifest.json)
*   [tiny_face_detector_model-shard1](https://raw.githubusercontent.com/justadudewhohacks/face-api.js-models/master/weights/tiny_face_detector_model-shard1)

### b. faceLandmark68Net models

*   [face_landmark_68_model-weights_manifest.json](https://raw.githubusercontent.com/justadudewhohacks/face-api.js-models/master/face_landmark_68_model/face_landmark_68_model-weights_manifest.json)
*   [face_landmark_68_model-shard1](https://raw.githubusercontent.com/justadudewhohacks/face-api.js-models/master/weights/face_landmark_68_model-shard1)

### c. faceRecognitionNet models

*   [face_recognition_model-weights_manifest.json](https://raw.githubusercontent.com/justadudewhohacks/face-api.js-models/master/face_recognition_model/face_recognition_model-weights_manifest.json)
*   [face_recognition_model-shard1](https://raw.githubusercontent.com/justadudewhohacks/face-api.js-models/master/weights/face_recognition_model-shard1)
*   [face_recognition_model-shard2](https://raw.githubusercontent.com/justadudewhohacks/face-api.js-models/master/weights/face_recognition_model-shard2)

## 3. Confirm Download

After saving all files, navigate to the `/home/gnanika/Downloads/team_3_attendance_system/Prototype/frontend/static/models` directory on your system and confirm that all 7 files are present.

Once you have successfully downloaded all these files, please let me know, and I will proceed with integrating the `face-api.js` library and logic into the HTML and JavaScript files.
