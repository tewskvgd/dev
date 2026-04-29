from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path
import shutil
import uuid
import cv2
import mediapipe as mp
import math
import os
from sqlalchemy.orm import Session
from db import SessionLocal, engine, Base
from models import User, AnalysisResult
from fastapi import Depends, HTTPException
from db import get_db
from schems import UserCreate, UserLogin, TokenResponse
from auth import  create_access_token, get_current_user
#指定fps
n_fps = 30
app = FastAPI()

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "outputs"

UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

app.mount("/outputs", StaticFiles(directory=OUTPUT_DIR), name="outputs")
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

mp_pose = mp.solutions.pose
mp_drawing = mp.solutions.drawing_utils


@app.get("/")
def read_root():
    return {"message": "API is running"}

@app.post("/register")
def register(user: UserCreate, db: Session = Depends(get_db)):
    existing_user = db.query(User).filter(User.email == user.email).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")

    user_obj = User(
        email=user.email,
        password_hash=hash_password(user.password)
    )
    db.add(user_obj)
    db.commit()
    db.refresh(user_obj)

    return {"message": "ユーザ登録完了",
            "user_id": user_obj.id}

@app.post("/login",response_model=TokenResponse)
def login(user:UserLogin,db: Session = Depends(get_db)):
    db_user = db.query(User).filter(User.email == user.email).first()
    app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")
    if not db_user:
        raise HTTPException(status_code=401, detail="メールアドレスまたはパスワードが違います")

    if not verify_password(user.password, db_user.password_hash):
        raise HTTPException(status_code=401, detail="メールアドレスまたはパスワードが違います")

    token = create_access_token({
        "user_id": db_user.id
    })

    return {
        "access_token": token,
        "token_type": "bearer"
    }

def get_user_dirs(user_id:int):
    upload_dir = UPLOAD_DIR / f"user_{user_id}"
    output_dir = OUTPUT_DIR / f"user_{user_id}"

    os.makedirs(upload_dir, exist_ok=True)
    os.makedirs(output_dir, exist_ok=True)
    return upload_dir , output_dir

def get_pixel_corrds(landmarks,index,width,height):
    lm = landmarks[index]
    return int(lm.x * width) , int(lm.y * height)

def make_extended_line_from_wrists(landmarks,width,height,extended_length=600):
    left_wrist = get_pixel_corrds(
        landmarks,
        mp_pose.PoseLandmark.LEFT_WRIST.value,
        width,
        height
    )
    right_wrist = get_pixel_corrds(
        landmarks,
        mp_pose.PoseLandmark.RIGHT_WRIST.value,
        width,
        height
    )
    x1 , y1 = left_wrist
    x2 , y2 = right_wrist

    dx = x2 - x1
    dy = y2 - y1
    norm = math.sqrt(dx * dx + dy * dy)

    if norm ==0 :
        return None

    ux = dx / norm
    uy = dy / norm

    #rot_x = - ux
    rot_y = -uy

    mid_x = (x1 + x2) //2
    mid_y = (y1 + y2) //2

    start_x = int(mid_x - ux * extended_length)
    start_y = int(mid_y - rot_y * extended_length)
    end_x = int(mid_x + ux * extended_length)
    end_y = int(mid_y + rot_y * extended_length)
    return (start_x , start_y) , (end_x , end_y)


def draw_reference_line(frame, line_points, color, text):
    if line_points is None:
        return

    (x1, y1), (x2, y2) = line_points
    cv2.line(frame, (x1, y1), (x2, y2), color, 3)
    cv2.putText(
        frame,
        text,
        (x1 + 10, max(30, y1 - 10)),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        color,
        2,
        cv2.LINE_AA,
    )


@app.post("/analyze_video")
async def analyze_video(
    video: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    file_id = str(uuid.uuid4())
    input_path = UPLOAD_DIR / f"{file_id}_{video.filename}"
    output_path = OUTPUT_DIR / f"{file_id}_pose.mp4"
    slow_output_path = OUTPUT_DIR / f"{file_id}_pose_slow.mp4"

    with open(input_path, "wb") as buffer:
        shutil.copyfileobj(video.file, buffer)

    cap = cv2.VideoCapture(str(input_path))
    if not cap.isOpened():
        return {"message": "動画ファイルを開けませんでした。"}

    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps <= 0:
        fps = 30

    slow_fps = fps /8
    if slow_fps <= 0:
        slow_fps = 5
    
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    slow_writer = cv2.VideoWriter(str(slow_output_path),fourcc, slow_fps,(width,height))

    # アドレス線とトップ線を決める
    address_line = None
    address_search_frames = 20
    frame_index = 0

    with mp_pose.Pose(
        static_image_mode=False,
        model_complexity=2,
        enable_segmentation=False,
        min_detection_confidence=0.5,
        min_tracking_confidence=0.5,
    ) as pose:
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            frame_index += 1

            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = pose.process(rgb_frame)

            if results.pose_landmarks:
                landmarks = results.pose_landmarks.landmark

                if frame_index < address_search_frames and address_line is None:
                    address_line = make_extended_line_from_wrists(landmarks, width, height)

                mp_drawing.draw_landmarks(
                    frame,
                    results.pose_landmarks,
                    mp_pose.POSE_CONNECTIONS
                )
            draw_reference_line(frame, address_line, (0, 255, 0), "Address Shaft Line")
            slow_writer.write(frame)
    cap.release()
    slow_writer.release()

    db.add(result)
    db.commit()
    db.refresh(result)

    result = AnalysisResult(
    user_id=current_user.id,
    original_filename=video.filename,
    video_path=str(input_path),
    result_image_path=str(output_path),
    message="解析完了"
)

    return {
        "message": f"{video.filename} の骨格付き動画とシャフト基準線付き動画を生成しました。",
        "video_url": f"http://127.0.0.1:8000/outputs/{output_path.name}",
        "slow_video_url": f"http://127.0.0.1:8000/outputs/{slow_output_path.name}",
    }

@app.get("/history")

@app.get("/history")
def get_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    results = (
        db.query(AnalysisResult)
        .filter(AnalysisResult.user_id == current_user.id)
        .order_by(AnalysisResult.created_at.desc())
        .all()
    )

    return [
        {
            "id": r.id,
            "original_filename": r.original_filename,
            "message": r.message,
            "frame_url": f"http://127.0.0.1:8000/{r.result_image_path}",
            "created_at": r.created_at
        }
        for r in results
    ]
