// Liveness Detection for Anti-Spoofing
console.log("liveness.js loaded.");

class LivenessDetector {
    constructor() {
        this.eyeAspectRatioThreshold = 0.25;
        this.blinkFrames = 0;
        this.blinkDetected = false;
        this.headMovementThreshold = 15;
        this.initialNosePosition = null;
        this.movementDetected = false;
        this.minFaceSize = 120;
    }

    calculateEAR(eye) {
        const vertical1 = this.distance(eye[1], eye[5]);
        const vertical2 = this.distance(eye[2], eye[4]);
        const horizontal = this.distance(eye[0], eye[3]);
        return (vertical1 + vertical2) / (2.0 * horizontal);
    }

    distance(point1, point2) {
        return Math.sqrt(Math.pow(point1.x - point2.x, 2) + Math.pow(point1.y - point2.y, 2));
    }

    checkZoom(detection) {
        const box = detection.detection.box;
        return box.width >= this.minFaceSize && box.height >= this.minFaceSize;
    }

    detectBlink(landmarks) {
        const leftEye = landmarks.getLeftEye();
        const rightEye = landmarks.getRightEye();

        const leftEAR = this.calculateEAR(leftEye);
        const rightEAR = this.calculateEAR(rightEye);
        const avgEAR = (leftEAR + rightEAR) / 2.0;

        if (avgEAR < this.eyeAspectRatioThreshold) {
            this.blinkFrames++;
            if (this.blinkFrames >= 2) {
                this.blinkDetected = true;
            }
        } else {
            this.blinkFrames = 0;
        }

        return this.blinkDetected;
    }

    detectHeadMovement(landmarks) {
        const nose = landmarks.getNose()[3];

        if (!this.initialNosePosition) {
            this.initialNosePosition = { x: nose.x, y: nose.y };
            return false;
        }

        const movement = Math.sqrt(
            Math.pow(nose.x - this.initialNosePosition.x, 2) +
            Math.pow(nose.y - this.initialNosePosition.y, 2)
        );

        if (movement > this.headMovementThreshold) {
            this.movementDetected = true;
        }

        return this.movementDetected;
    }

    isLivenessVerified() {
        return this.blinkDetected || this.movementDetected;
    }

    reset() {
        this.blinkFrames = 0;
        this.blinkDetected = false;
        this.initialNosePosition = null;
        this.movementDetected = false;
    }
}
