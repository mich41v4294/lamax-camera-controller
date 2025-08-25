import sys
import os
import requests
from urllib.parse import quote
from flask import Flask, jsonify, render_template, Response, request

# Add the parent directory to the Python path to find camera_api and actions
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from camera_api import CameraAPI
from actions import *

# --- Camera Configuration ---
CAMERA_IP = "192.168.0.1"
CAMERA_MODEL = "hi3510"
CGI_BASE_URL = f"http://{CAMERA_IP}/cgi-bin/{CAMERA_MODEL}/"
FILE_BASE_URL = f"http://{CAMERA_IP}/"
RTSP_URL = f"rtsp://{CAMERA_IP}:554/livestream/12"

# --- Flask App Initialization ---
app = Flask(__name__)
camera_api = CameraAPI(CGI_BASE_URL, FILE_BASE_URL)

# --- Web UI Routes ---
@app.route('/')
def index():
    """Serves the main HTML page for the web UI."""
    return render_template('index.html')

# --- API Routes ---
@app.route('/api/status')
def get_status():
    """Gets a consolidated status update from the camera."""
    try:
        battery_status = camera_api.send_command("getbatterycapacity.cgi")
        sd_card_status = camera_api.send_command("getsdstate.cgi")
        work_mode = camera_api.send_command("getcurworkmode.cgi")

        status = {
            "battery": battery_status,
            "sd_card": sd_card_status,
            "work_mode": work_mode,
        }
        return jsonify(status)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/actions/<action>', methods=['POST'])
def perform_action(action):
    """Performs a simple action like starting/stopping recording."""
    endpoint = None
    if action == 'start_recording':
        endpoint = "record.cgi?&-cmd=start"
    elif action == 'stop_recording':
        endpoint = "record.cgi?&-cmd=stop"
    elif action == 'take_picture':
        endpoint = "photo.cgi?&-type=photo"

    if endpoint:
        try:
            response = camera_api.send_command(endpoint)
            return jsonify(response or {"status": "success"})
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    else:
        return jsonify({"error": "Unknown action"}), 404

# --- File and Settings API Routes ---

@app.route('/api/files/download/<path:filepath>')
def download_file(filepath):
    """Streams a file from the camera for download."""
    url = f"{FILE_BASE_URL}{filepath}"
    try:
        r = requests.get(url, stream=True)
        r.raise_for_status()
        return Response(r.iter_content(chunk_size=4096),
                        content_type=r.headers['Content-Type'],
                        headers={"Content-Disposition": f"attachment; filename={os.path.basename(filepath)}"})
    except requests.exceptions.RequestException as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/files/thumbnail/<path:filepath>')
def get_thumbnail(filepath):
    """Gets the thumbnail for a given media file."""
    # Thumbnails are .THM files with the same base name
    base, _ = os.path.splitext(filepath)
    thumb_path = f"{base}.THM"
    url = f"{FILE_BASE_URL}{thumb_path}"

    try:
        r = requests.get(url, stream=True)
        r.raise_for_status()
        return Response(r.iter_content(chunk_size=4096), content_type=r.headers['Content-Type'])
    except requests.exceptions.RequestException:
        # If thumbnail doesn't exist, return a placeholder or a 404
        # For simplicity, we'll return a 404
        return "", 404


@app.route('/api/files')
def get_files():
    """Gets the list of files from the SD card."""
    try:
        # First get the total file count
        count_response = camera_api.send_command("getfilecount.cgi")
        if not count_response or 'count' not in count_response:
            return jsonify({"error": "Could not get file count"}), 500

        count = int(count_response['count'])
        if count == 0:
            return jsonify([])

        # Now get the full list
        endpoint = f"getfilelistinfoios.cgi?&-start=1&-end={count}"
        file_list = camera_api.send_command(endpoint)

        return jsonify(file_list.get('data', []))
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/settings/workmodes')
def get_workmodes():
    """Gets all available workmodes."""
    try:
        response = camera_api.send_command("getallworkmode.cgi")
        return jsonify(response)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/settings/primary_menu/<workmode>')
def get_primary_menu(workmode):
    """Gets the primary settings menu for a given workmode."""
    try:
        endpoint = f"getprimarymenuitem.cgi?-workmode={workmode}"
        response = camera_api.send_command(endpoint)
        return jsonify(response)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/settings/secondary_menu/<workmode>/<name>')
def get_secondary_menu(workmode, name):
    """Gets the options for a specific setting."""
    try:
        encoded_name = quote(name)
        endpoint = f"getsecondmenuitem.cgi?-workmode={workmode}&-name={encoded_name}"
        response = camera_api.send_command(endpoint)
        return jsonify(response)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/files/delete', methods=['DELETE'])
def delete_file():
    """Deletes a file from the SD card."""
    try:
        data = request.json
        path = data.get('path')
        if not path:
            return jsonify({"error": "File path not provided"}), 400

        endpoint = f"deletefile.cgi?&-name={path}"
        response = camera_api.send_command(endpoint)
        return jsonify(response or {"status": "success"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/settings/set_workmode', methods=['POST'])
def set_work_mode():
    """Sets the camera's work mode."""
    try:
        data = request.json
        mode = data.get('mode')
        if not mode:
            return jsonify({"error": "Work mode not provided"}), 400

        endpoint = f"setcurworkmode.cgi?-workmode={mode}"
        response = camera_api.send_command(endpoint)
        return jsonify(response or {"status": "success"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/settings/set', methods=['POST'])
def set_parameter():
    """Sets a camera parameter."""
    try:
        data = request.json
        workmode = data['workmode']
        name = data['name']
        value = data['value']

        encoded_name = quote(name)
        encoded_value = quote(value)

        endpoint = f"setcurparameter.cgi?-workmode={workmode}&-name={encoded_name}&-value={encoded_value}"
        response = camera_api.send_command(endpoint)
        return jsonify(response or {"status": "success"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

import cv2

# --- Video Streaming ---

def stream_video():
    """Video streaming generator function."""
    # Attempt to connect to the RTSP stream
    cap = cv2.VideoCapture(RTSP_URL, cv2.CAP_FFMPEG)
    if not cap.isOpened():
        print(f"Error: Could not open RTSP stream at {RTSP_URL}")
        # Yield a placeholder image or error message
        # For simplicity, we'll just stop here. In a real app, you'd yield an error frame.
        return

    print("RTSP stream opened successfully.")
    while True:
        success, frame = cap.read()
        if not success:
            print("Error: Failed to grab frame from stream.")
            # Attempt to reconnect or simply break
            break
        else:
            # Encode the frame as JPEG
            ret, buffer = cv2.imencode('.jpg', frame)
            if not ret:
                print("Error: Failed to encode frame.")
                continue

            frame_bytes = buffer.tobytes()
            # Yield the frame in the format required for multipart response
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')

@app.route('/video_feed')
def video_feed():
    """Video streaming route. Responds with a multipart stream."""
    return Response(stream_video(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
