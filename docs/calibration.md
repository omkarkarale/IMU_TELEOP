# IMU Calibration & Coordinate Reference Guide

## 1. Neutral Pose Calibration
1. Hold the phone comfortably in portrait orientation facing the operator.
2. Tap **Calibrate Neutral** in the Android app.
3. The app samples `Sensor.TYPE_ROTATION_VECTOR` and establishes the reference quaternion $q_{\text{ref}}$.

## 2. Relative Orientation Math
For subsequent sensor samples $q_{\text{current}}$, the relative orientation quaternion is computed as:
$$q_{\text{rel}} = q_{\text{ref}}^{-1} \otimes q_{\text{current}}$$
This eliminates absolute yaw drift and references all motion commands directly to the operator's initial hand pose.
