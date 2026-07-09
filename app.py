from turtle import color

from networkx import radius

from networkx import radius

from processor import process_video
from fastapi import FastAPI, UploadFile, File
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
import shutil
import json
import os

app = FastAPI()
app.mount("/output", StaticFiles(directory="output"), name="output")
app.mount(
    "/violations",
    StaticFiles(
        directory="violations/crops"
    ),
    name="violations"
)

UPLOAD_DIR = "input"

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs("output", exist_ok=True)
def build_violation_cards():

    json_path = "violations/violations.json"

    if not os.path.exists(json_path):
        return "<p>No violations found.</p>"

    with open(json_path, "r") as f:
        data = json.load(f)

    html = ""

    for tid, v in data.items():

        image_path = v.get("crop_path", "")
        
        image_name = os.path.basename(image_path)

        plate = v["plate_text"] or "Not Detected"

        offence_color = "#ff4444"

        html += f"""
        <div style="
            border:1px solid #333;
            background:#1e1e1e;
            padding:15px;
            border-radius:10px;
            width:350px;
            box-sizing:border-box;
        ">

            <h3>Vehicle ID #{tid}</h3>

            <img
                src="/violations/{image_name}"
                width="320"
                style="
                    border-radius:8px;
                    cursor:pointer;
                "
                onclick="
                    openImage(
                        '/violations/{image_name}'
                    )
                "
            >

            <p><b>Vehicle:</b> {v["vehicle_type"]}</p>

            <p><b>Speed:</b> {
                str(v["speed"]) + " km/h"
                if v["speed"] is not None
                else "N/A"
            }</p>
            <p>
                <b>Plate:</b>
                <span style="
                    color:{'#00ff88' if plate != 'Not Detected' else '#ffcc00'};
                ">
                    {plate}
                </span>
            </p>

            <p style="color:#ff4444;">
                <b>Offences:</b>
            </p>

            <ul>
                {
                    "".join(
                        f"<li>{o}</li>"
                        for o in v["offences"]
                    )
                }
            </ul>

        </div>
        """

    return html


def build_stats():

    json_path = "violations/violations.json"

    if not os.path.exists(json_path):
        return ""

    with open(json_path, "r") as f:
        data = json.load(f)

    total = len(data)

    overspeed = 0
    helmet = 0

    for v in data.values():

        for offence in v["offences"]:

            if "Overspeeding" in offence:
                overspeed += 1

            if "Helmet" in offence:
                helmet += 1

    return f"""
    <div style="
        display:flex;
        gap:20px;
        margin:20px 0;
    ">

        <div style="
            padding:20px;
            border:1px solid #333;
            background:#1e1e1e;
            border-radius:10px;
            min-width:180px;
            text-align:center;
        ">
            <h1>{total}</h1>
            <p>Total Violations</p>
        </div>

        <div style="
            padding:20px;
            border:1px solid #333;
            background:#1e1e1e;
            border-radius:10px;
            min-width:180px;
            text-align:center;
        ">
            <h1>{overspeed}</h1>
            <p>Overspeeding</p>
        </div>

        <div style="
            padding:20px;
            border:1px solid #333;
            background:#1e1e1e;
            border-radius:10px;
            min-width:180px;
            text-align:center;
        ">
            <h1>{helmet}</h1>
            <p>No Helmet</p>
        </div>

    </div>
    """

@app.get("/", response_class=HTMLResponse)
async def home():
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Traffic Violation Detection</title>
    </head>
    <body style="
        background:#121212;
        color:white;
        font-family:Arial;
    ">

        <div style="
            width:600px;
            margin:100px auto;
            text-align:center;
            background:#1e1e1e;
            padding:40px;
            border-radius:15px;
            box-shadow:0 0 20px rgba(0,0,0,0.4);
        ">

            <h1>🚦 Traffic Violation Detection</h1>

            <p>
                Upload CCTV footage and generate a violation report.
            </p>

            <form
                action="/upload"
                method="post"
                enctype="multipart/form-data"
                onsubmit="showLoading()"
            >

                <input
                    type="file"
                    name="video"
                    accept=".mp4,.avi,.mov"
                    style="
                        margin:20px;
                        color:white;
                    "
                >

                <br>

                <button
                    type="submit"
                    style="
                        padding:12px 30px;
                        background:#00b894;
                        color:white;
                        border:none;
                        border-radius:8px;
                        font-size:16px;
                        cursor:pointer;
                    "
                >
                    Upload & Process Video
                </button>

            </form>

        </div>
    <div
        id="loading"
        style="
            display:none;
            position:fixed;
            top:0;
            left:0;
            width:100%;
            height:100%;
            background:rgba(0,0,0,0.85);
            color:white;
            z-index:9999;
            text-align:center;
            padding-top:250px;
            font-size:32px;
        "
   >
        Processing Video...
        <br><br>
        Please wait
    </div>

    <script>

    function showLoading()
   {
        document.getElementById(
            "loading"
        ).style.display = "block";
    }

    </script>
    </body>
    </html>
    """

@app.post("/upload", response_class=HTMLResponse)
async def upload_video(video: UploadFile = File(...)):

    save_path = os.path.join(
        UPLOAD_DIR,
        video.filename
    )

    with open(save_path, "wb") as buffer:
        shutil.copyfileobj(
            video.file,
            buffer
        )

    output_path = "output/result.mp4"

    process_video(
        save_path,
        output_path
    )
    cards = build_violation_cards()
    stats = build_stats()
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Traffic Violation Dashboard</title>

        <style>

            body{{
                background:#121212;
                color:white;
                font-family:Arial,sans-serif;
                margin:20px;
           }}

            h1,h2,h3{{
                color:white;
            }}

            a{{
                color:#4da6ff;
            }}

            video{{
                border-radius:10px;
                border:1px solid #333;
           }}

        </style>

    </head>
    <body>

        <h1>Processing Complete</h1>

        {stats}

        <video width="1200" controls
               style="
                   max-width:100%;
                   border-radius:12px;
                ">
            <source src="/output/result_h264.mp4" type="video/mp4">
        </video>

        <br><br>

        <h2>Violations</h2>

        <div style="
            display:flex;
            flex-wrap:wrap;
            gap:20px;
       ">
    
            {cards}
        </div>

        <br>

        <a href="/" style="
            display:inline-block;
            padding:12px 24px;
            background:#00b894;
            color:white;
            text-decoration:none;
            border-radius:8px;
            font-weight:bold;
        ">
            Upload Another Video
        </a>
        <div
            id="imageModal"
            style="
                display:none;
                position:fixed;
                top:0;
                left:0;
                width:100%;
                height:100%;
                background:rgba(0,0,0,0.92);

                justify-content:center;
                align-items:center;

                z-index:9999;
            "
            onclick="closeImage()"
        >
            <img
                id="modalImg"
                onclick="event.stopPropagation()"
                style="
                    max-width:95%;
                    max-height:95vh;
                    border-radius:10px;
                    box-shadow:0 0 30px rgba(0,0,0,0.8);
                "
            >

        </div>

        <script>

        function openImage(src)
        {{
            document.getElementById(
                "modalImg"
            ).src = src;

            document.getElementById(
                "imageModal"
            ).style.display = "flex";
        }}

        function closeImage()
        {{
            document.getElementById(
                "imageModal"
            ).style.display = "none";
        }}

        </script>
        
        </body>
        </html>
        """