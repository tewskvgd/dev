# ml/extract_pose.py
import cv2
import mediapipe as mp
import json
from pathlib import Path

mp_pose = mp.solutions.pose

def extract_pose(video_path, output_path):
    cap = cv2.VideoCapture(video_path)

    pose_data = []

    with mp_pose.Pose(static_image_mode=False, model_complexity=1) as pose:
        frame_index = 0

        while True:
            ret, frame = cap.read()
            if not ret:
                break

            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = pose.process(rgb)

            if results.pose_landmarks:
                landmarks = results.pose_landmarks.landmark

                frame_data = []
                for lm in landmarks:
                    frame_data.append([lm.x, lm.y])

                pose_data.append(frame_data)

            frame_index += 1

    cap.release()

    with open(output_path, "w") as f:
        json.dump(pose_data, f)
