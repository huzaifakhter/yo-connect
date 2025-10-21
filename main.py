from flask import Flask, request, send_from_directory, render_template_string, redirect, url_for
import os

app = Flask(__name__)

# Upload folder
UPLOAD_FOLDER = os.path.join(os.getcwd(), "uploads", "share")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# HTML template
html = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>File & Folder Explorer</title>
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css" rel="stylesheet">
<style>
body { background-color: #f8f9fa; padding: 30px; }
.upload-card { padding: 25px; background-color: #fff; border-radius: 12px; box-shadow: 0 4px 12px rgba(0,0,0,0.1); margin-bottom: 30px; }
.explorer { display: grid; grid-template-columns: repeat(auto-fill, minmax(140px, 1fr)); gap: 20px; }
.tile { display: flex; flex-direction: column; align-items: center; padding: 20px; background-color: #fff; border-radius: 12px; box-shadow: 0 3px 8px rgba(0,0,0,0.08); transition: 0.2s; cursor: pointer; text-align: center; }
.tile:hover { transform: translateY(-3px); box-shadow: 0 6px 16px rgba(0,0,0,0.15); }
.tile-icon { font-size: 48px; margin-bottom: 10px; }
.tile-name { word-break: break-word; }
.breadcrumb { background-color: transparent; padding: 0; margin-bottom: 20px; }
.progress { height: 20px; display: none; }
.status { margin-top: 10px; }
@media(max-width: 576px) { .tile-icon { font-size: 36px; } .tile { padding: 15px; } }
</style>
</head>
<body>
<div class="container">

    <!-- Upload Section -->
    <div class="upload-card mx-auto" style="max-width:600px;">
        <h4 class="text-center mb-3">Upload Files / Folders</h4>
        <input class="form-control mb-2" type="file" id="fileInput" multiple webkitdirectory directory>
        <button class="btn btn-primary w-100" onclick="uploadFiles()">Upload</button>

        <div class="progress mt-2">
            <div id="progressBar" class="progress-bar" role="progressbar" style="width:0%">0%</div>
        </div>

        <div class="status">
            <p id="currentFile">Current file: -</p>
            <p id="fileCount">Uploaded: 0 / 0</p>
            <p id="remainingFiles">Remaining: 0</p>
        </div>
    </div>

    <!-- Breadcrumb Navigation -->
    <nav aria-label="breadcrumb">
        <ol class="breadcrumb">
            {% for name, link in breadcrumbs %}
                <li class="breadcrumb-item"><a href="{{ link }}">{{ name }}</a></li>
            {% endfor %}
        </ol>
    </nav>

    <!-- Explorer Grid -->
    <div class="explorer">
        {% for folder in folders %}
        <a href="{{ url_for('browse', path=current_path + '/' + folder if current_path else folder) }}">
            <div class="tile">
                <div class="tile-icon">📁</div>
                <div class="tile-name">{{ folder }}</div>
            </div>
        </a>
        {% endfor %}

        {% for file in files %}
        <a href="{{ url_for('download', filename=(current_path + '/' + file if current_path else file)) }}">
            <div class="tile">
                <div class="tile-icon">📄</div>
                <div class="tile-name">{{ file }}</div>
            </div>
        </a>
        {% endfor %}
    </div>

</div>

<script>
let uploading = false;

async function uploadFiles() {
    const files = document.getElementById('fileInput').files;
    if (!files.length) return alert("Select files first");

    uploading = true;
    window.onbeforeunload = function() {
        if (uploading) return "Files are being uploaded. Are you sure you want to leave?";
    };

    const progressBar = document.getElementById('progressBar');
    const currentFileText = document.getElementById('currentFile');
    const fileCountText = document.getElementById('fileCount');
    const remainingFilesText = document.getElementById('remainingFiles');

    const totalFiles = files.length;
    let uploadedCount = 0;

    document.querySelector('.progress').style.display = 'block';

    for (const file of files) {
        currentFileText.innerText = "Current file: " + file.name;
        fileCountText.innerText = `Uploaded: ${uploadedCount} / ${totalFiles}`;
        remainingFilesText.innerText = `Remaining: ${totalFiles - uploadedCount}`;

        const formData = new FormData();
        formData.append('file', file);
        formData.append('relativePath', file.webkitRelativePath);

        await new Promise((resolve, reject) => {
            const xhr = new XMLHttpRequest();
            xhr.open('POST', '/upload_file');

            xhr.upload.onprogress = (event) => {
                if (event.lengthComputable) {
                    const percent = Math.round(event.loaded / event.total * 100);
                    progressBar.style.width = percent + '%';
                    progressBar.innerText = percent + '%';
                }
            };

            xhr.onload = () => {
                uploadedCount++;
                resolve();
            };
            xhr.onerror = () => reject('Upload failed');
            xhr.send(formData);
        });

        // Update overall progress
        const overallPercent = Math.round((uploadedCount / totalFiles) * 100);
        progressBar.style.width = overallPercent + '%';
        progressBar.innerText = overallPercent + '%';
        fileCountText.innerText = `Uploaded: ${uploadedCount} / ${totalFiles}`;
        remainingFilesText.innerText = `Remaining: ${totalFiles - uploadedCount}`;
    }

    uploading = false;
    window.onbeforeunload = null;

    progressBar.style.width = '100%';
    progressBar.innerText = '100%';
    currentFileText.innerText = "All files uploaded!";
    remainingFilesText.innerText = "Remaining: 0";

    setTimeout(() => location.reload(), 500);
}
</script>

</body>
</html>
"""

def get_breadcrumbs(path):
    parts = path.split("/") if path else []
    crumbs = [("Home", url_for('index'))]
    current = ""
    for part in parts:
        current = f"{current}/{part}" if current else part
        crumbs.append((part, url_for('browse', path=current)))
    return crumbs

@app.route("/", methods=["GET"])
def index():
    folders, files = [], []
    for item in sorted(os.listdir(UPLOAD_FOLDER)):
        if os.path.isdir(os.path.join(UPLOAD_FOLDER, item)):
            folders.append(item)
        else:
            files.append(item)
    return render_template_string(html, folders=folders, files=files, current_path="", breadcrumbs=[("Home", url_for('index'))])

@app.route("/browse/<path:path>", methods=["GET"])
def browse(path):
    abs_path = os.path.join(UPLOAD_FOLDER, path)
    if not os.path.exists(abs_path):
        return redirect(url_for('index'))

    folders, files = [], []
    for item in sorted(os.listdir(abs_path)):
        if os.path.isdir(os.path.join(abs_path, item)):
            folders.append(item)
        else:
            files.append(item)

    breadcrumbs = get_breadcrumbs(path)
    return render_template_string(html, folders=folders, files=files, current_path=path, breadcrumbs=breadcrumbs)

@app.route("/files/<path:filename>")
def download(filename):
    return send_from_directory(UPLOAD_FOLDER, filename, as_attachment=True)

@app.route("/upload_file", methods=["POST"])
def upload_file():
    file = request.files['file']
    rel_path = request.form['relativePath'].replace("/", os.sep)
    full_path = os.path.join(UPLOAD_FOLDER, rel_path)
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    file.save(full_path)
    return "ok", 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
