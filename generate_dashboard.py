import json
import base64
import os
import subprocess

def img_to_base64(path):
    if path and os.path.exists(path):
        with open(path, "rb") as f:
            return base64.b64encode(f.read()).decode()
    return ""

with open("violations/violations.json") as f:
    report = json.load(f)

cards_html = ""
for tid, v in report.items():
    crop_b64   = img_to_base64(v.get("crop_path", ""))
    img_tag    = (f'<img src="data:image/jpeg;base64,{crop_b64}" '
                  f'onclick="openLight(this.src)">'
                  if crop_b64 else '<div class="no-img">No Image</div>')
    offences_html = "".join(
        f'<span class="badge">&#9888; {o}</span>' for o in v["offences"])
    speed_str  = f'{v["speed"]} km/h' if v["speed"] else "N/A"
    plate_str  = v["plate_text"] if v["plate_text"] else "Undetected"

    cards_html += f"""
    <div class="card">
        <div class="card-img">{img_tag}</div>
        <div class="card-body">
            <div class="vehicle-id">Vehicle ID #{tid}</div>
            <div class="offences">{offences_html}</div>
            <table class="info-table">
                <tr><td>Type</td><td>{v["vehicle_type"].title()}</td></tr>
                <tr><td>Speed</td><td>{speed_str}</td></tr>
                <tr><td>Plate</td><td>{plate_str}</td></tr>
            </table>
        </div>
    </div>"""

total_v   = len(report)
overspeed = sum(1 for v in report.values()
                if any("Overspeeding" in o for o in v["offences"]))
helmet    = sum(1 for v in report.values()
                if any("Helmet" in o for o in v["offences"]))

# Convert video to H264 for browser compatibility
video_tag = '<p style="color:#888;padding:20px">No video found</p>'
raw_path  = "output/result.mp4"
h264_path = "output/result_h264.mp4"

if os.path.exists(raw_path):
    print("Converting video to H264...")
    subprocess.run([
        "ffmpeg", "-y", "-i", raw_path,
        "-vcodec", "libx264", "-acodec", "aac",
        "-loglevel", "quiet", h264_path
    ])
    print("Converting done.")

if os.path.exists(h264_path):
    print("Embedding video...")
    with open(h264_path, "rb") as f:
        video_b64 = base64.b64encode(f.read()).decode()
    video_tag = f'<video width="100%" controls><source src="data:video/mp4;base64,{video_b64}" type="video/mp4"></video>'
    print("Video embedded.")
elif os.path.exists(raw_path):
    print("Embedding original video...")
    with open(raw_path, "rb") as f:
        video_b64 = base64.b64encode(f.read()).decode()
    video_tag = f'<video width="100%" controls><source src="data:video/mp4;base64,{video_b64}" type="video/mp4"></video>'
    print("Video embedded.")

html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Traffic Violation Detection System</title>
<style>
  *{{margin:0;padding:0;box-sizing:border-box}}
  body{{font-family:'Segoe UI',sans-serif;background:#0f1117;color:#e0e0e0}}
  header{{background:#1a1d27;padding:20px 40px;border-bottom:2px solid #e53935;display:flex;align-items:center;gap:16px}}
  header .logo{{font-size:28px}}
  header h1{{font-size:22px;font-weight:600;color:#fff}}
  header p{{font-size:13px;color:#888;margin-top:2px}}
  .stats{{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;padding:24px 40px}}
  .stat-card{{background:#1a1d27;border-radius:10px;padding:20px;text-align:center;border:1px solid #2a2d3a}}
  .stat-card .number{{font-size:42px;font-weight:700;color:#e53935}}
  .stat-card .label{{font-size:13px;color:#888;margin-top:4px}}
  .section-title{{font-size:16px;font-weight:600;color:#fff;padding:0 40px 16px;border-bottom:1px solid #2a2d3a;margin-bottom:24px}}
  .cards-grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(340px,1fr));gap:20px;padding:0 40px 40px}}
  .card{{background:#1a1d27;border-radius:12px;overflow:hidden;border:1px solid #2a2d3a;transition:border-color 0.2s}}
  .card:hover{{border-color:#e53935}}
  .card-img img{{width:100%;height:200px;object-fit:cover;display:block;cursor:zoom-in;transition:opacity 0.2s}}
  .card-img img:hover{{opacity:0.85}}
  .no-img{{width:100%;height:200px;background:#252836;display:flex;align-items:center;justify-content:center;color:#555;font-size:13px}}
  .card-body{{padding:16px}}
  .vehicle-id{{font-size:18px;font-weight:700;color:#fff;margin-bottom:10px}}
  .offences{{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:14px}}
  .badge{{background:#e5393520;color:#e53935;border:1px solid #e5393550;border-radius:20px;padding:4px 10px;font-size:12px;font-weight:500}}
  .info-table{{width:100%;border-collapse:collapse;font-size:13px}}
  .info-table td{{padding:6px 0;border-bottom:1px solid #2a2d3a}}
  .info-table td:first-child{{color:#888;width:80px}}
  .info-table td:last-child{{color:#fff;font-weight:500}}
  .info-table tr:last-child td{{border-bottom:none}}
  .video-wrap{{padding:0 40px 40px}}
  .video-wrap video{{width:100%;border-radius:12px;border:1px solid #2a2d3a;background:#000}}
  #lightbox{{display:none;position:fixed;inset:0;background:rgba(0,0,0,0.95);z-index:9999;align-items:center;justify-content:center;flex-direction:column}}
  #lightbox.active{{display:flex}}
  #lightbox img{{
    max-width:92vw;
    max-height:88vh;
    min-width:400px;
    width:auto;
    height:auto;
    border-radius:8px;
    border:2px solid #e53935;
    object-fit:contain;
    box-shadow:0 0 60px rgba(229,57,53,0.4);
  }}
  #lightbox .hint{{margin-top:16px;color:#666;font-size:13px}}
  #lb-close{{
    position:fixed;top:20px;right:28px;
    font-size:32px;color:#fff;cursor:pointer;
    background:none;border:none;line-height:1;
    opacity:0.7;
  }}
  #lb-close:hover{{opacity:1}}
  footer{{text-align:center;padding:20px;color:#444;font-size:12px;border-top:1px solid #2a2d3a}}
</style>
</head>
<body>

<div id="lightbox" onclick="closeLight()">
  <button id="lb-close" onclick="closeLight()">&#x2715;</button>
  <img id="lbimg" src="" alt="Enlarged offender image" onclick="event.stopPropagation()">
  <div class="hint">Click outside image or press Esc to close</div>
</div>

<header>
  <div class="logo">&#128678;</div>
  <div>
    <h1>Traffic Violation Detection System</h1>
    <p>AI-powered vehicle monitoring</p>
  </div>
</header>

<div class="stats">
  <div class="stat-card">
    <div class="number">{total_v}</div>
    <div class="label">Total Violations</div>
  </div>
  <div class="stat-card">
    <div class="number">{overspeed}</div>
    <div class="label">Overspeeding</div>
  </div>
  <div class="stat-card">
    <div class="number">{helmet}</div>
    <div class="label">No Helmet</div>
  </div>
</div>

<div class="section-title">Violation Records</div>
<div class="cards-grid">{cards_html}</div>

<div class="section-title" style="padding-top:8px">Processed Video</div>
<div class="video-wrap">{video_tag}</div>

<footer>Traffic Violation Detection System &nbsp;|&nbsp; YOLO11 + ByteTrack + EasyOCR</footer>

<script>
  function openLight(src) {{
    var img = document.getElementById('lbimg');
    img.src = src;
    document.getElementById('lightbox').classList.add('active');
    document.body.style.overflow = 'hidden';
  }}
  function closeLight() {{
    document.getElementById('lightbox').classList.remove('active');
    document.getElementById('lbimg').src = '';
    document.body.style.overflow = '';
  }}
  document.addEventListener('keydown', function(e) {{
    if (e.key === 'Escape') closeLight();
  }});
</script>

</body>
</html>"""

with open("output/dashboard8.html", "w", encoding="utf-8") as f:
    f.write(html)

print("Dashboard saved to output/dashboard8.html")
print(f"File size: {round(os.path.getsize('output/dashboard8.html') / (1024*1024), 1)} MB")