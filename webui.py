from flask import Flask, jsonify, render_template, request
from camera_api import CameraAPI
import main as cli

# --- Constants ---
CAMERA_IP = cli.CAMERA_IP
CAMERA_MODEL = cli.CAMERA_MODEL
CGI_BASE_URL = cli.CGI_BASE_URL
FILE_BASE_URL = cli.FILE_BASE_URL

# --- Flask App Initialization ---
app = Flask(__name__)

# --- Camera API Initialization ---
# It's good practice to have a single, shared instance of the API client.
camera_api = CameraAPI(CGI_BASE_URL, FILE_BASE_URL)

# --- HTML Routes ---
@app.route('/')
def index():
    """Serves the main HTML page for the web UI."""
    return render_template('index.html')

# --- API Routes ---

@app.route('/api/record/start', methods=['POST'])
def start_recording():
    """API endpoint to start video recording."""
    response = camera_api.send_command("record.cgi?&-cmd=start")
    if response:
        return jsonify({"status": "success", "message": "Recording started.", "data": response})
    return jsonify({"status": "error", "message": "Failed to start recording."}), 500

@app.route('/api/record/stop', methods=['POST'])
def stop_recording():
    """API endpoint to stop video recording."""
    response = camera_api.send_command("record.cgi?&-cmd=stop")
    if response:
        return jsonify({"status": "success", "message": "Recording stopped.", "data": response})
    return jsonify({"status": "error", "message": "Failed to stop recording."}), 500

@app.route('/api/photo/take', methods=['POST'])
def take_picture():
    """API endpoint to take a single photo."""
    response = camera_api.send_command("photo.cgi?&-type=photo")
    if response:
        return jsonify({"status": "success", "message": "Picture taken.", "data": response})
    return jsonify({"status": "error", "message": "Failed to take picture."}), 500

# --- Settings API Routes ---

@app.route('/api/settings/workmodes', methods=['GET'])
def get_all_workmodes():
    """Gets all available work modes from the camera."""
    response = camera_api.send_command("getallworkmode.cgi")
    if response:
        # The response is like {'photo': 'Normal,Burst', 'video': 'Normal,Loop'}
        # We'll combine them into a single list.
        all_modes = []
        for mode_list in response.values():
            all_modes.extend(mode_list.split(','))
        return jsonify({"status": "success", "workmodes": all_modes})
    return jsonify({"status": "error", "message": "Failed to get workmodes."}), 500

@app.route('/api/settings/current_workmode', methods=['GET'])
def get_current_workmode():
    """Gets the camera's current work mode."""
    response = camera_api.send_command("getcurworkmode.cgi")
    if response and 'workmode' in response:
        return jsonify({"status": "success", "workmode": response['workmode']})
    return jsonify({"status": "error", "message": "Failed to get current workmode."}), 500

@app.route('/api/settings/set_workmode', methods=['POST'])
def set_workmode():
    """Sets the camera's work mode."""
    data = request.json
    mode = data.get('workmode')
    if not mode:
        return jsonify({"status": "error", "message": "Workmode not provided."}), 400

    response = camera_api.send_command(f"setcurworkmode.cgi?-workmode={mode}")
    if response:
        return jsonify({"status": "success", "message": f"Workmode set to {mode}."})
    return jsonify({"status": "error", "message": "Failed to set workmode."}), 500

@app.route('/api/settings/menu/<workmode>', methods=['GET'])
def get_primary_menu(workmode):
    """Gets the primary menu items and their current values for a given workmode."""
    endpoint = f"getprimarymenuitem.cgi?-workmode={workmode}"
    response = camera_api.send_command(endpoint)
    if response:
        items = response.get('item', '').split(',')
        current_values = response.get('cur', '').split(',')

        if not items or items == ['']:
            return jsonify({"status": "success", "menu": []})

        menu = []
        for i, item in enumerate(items):
            menu.append({
                "name": item,
                "current_value": current_values[i] if i < len(current_values) else 'N/A'
            })
        return jsonify({"status": "success", "menu": menu})
    return jsonify({"status": "error", "message": f"Failed to retrieve menu for {workmode}."}), 500

@app.route('/api/settings/options/<workmode>/<setting_name>', methods=['GET'])
def get_secondary_menu(workmode, setting_name):
    """Gets all available options for a specific setting within a workmode."""
    from urllib.parse import quote
    encoded_name = quote(setting_name)
    endpoint = f"getsecondmenuitem.cgi?-workmode={workmode}&-name={encoded_name}"
    response = camera_api.send_command(endpoint)
    if response:
        options = response.get('item', '').split(',')
        current_value = response.get('value', 'N/A')
        return jsonify({
            "status": "success",
            "options": options,
            "current_value": current_value
        })
    return jsonify({"status": "error", "message": f"Failed to retrieve options for '{setting_name}'."}), 500

@app.route('/api/settings/set', methods=['POST'])
def set_parameter():
    """Sets the value for a specific setting within a workmode."""
    from urllib.parse import quote
    data = request.json
    workmode = data.get('workmode')
    name = data.get('name')
    value = data.get('value')

    if not all([workmode, name, value]):
        return jsonify({"status": "error", "message": "Missing parameters."}), 400

    encoded_name = quote(name)
    encoded_value = quote(value)
    endpoint = f"setcurparameter.cgi?-workmode={workmode}&-name={encoded_name}&-value={encoded_value}"
    response = camera_api.send_command(endpoint)
    if response:
        return jsonify({"status": "success", "message": f"Set '{name}' to '{value}'."})
    return jsonify({"status": "error", "message": f"Failed to set parameter '{name}'."}), 500

# --- Status API Route ---

@app.route('/api/status', methods=['GET'])
def get_status():
    """Gets a combined status update from the camera."""
    # Note: This makes multiple requests to the camera.
    # This is acceptable for a simple UI, but for high-frequency polling,
    # a single endpoint on the camera would be better if one existed.

    battery_response = camera_api.send_command("getbatterycapacity.cgi")
    sdcard_response = camera_api.send_command("getsdstate.cgi")
    workmode_response = camera_api.send_command("getcurworkmode.cgi")

    # We can still return a partial status even if some calls fail
    status_data = {
        "battery": battery_response or {},
        "sd_card": sdcard_response or {},
        "workmode": workmode_response or {}
    }

    return jsonify({"status": "success", "data": status_data})

# --- File Management API Routes ---
from flask import send_file
import io

@app.route('/api/files', methods=['GET'])
def get_file_list():
    """
    Gets the list of files from the camera.
    To get all files, we first need to get the count, then get the list.
    """
    count_response = camera_api.send_command("getfilecount.cgi")
    if not count_response or 'count' not in count_response:
        return jsonify({"status": "error", "message": "Failed to get file count."}), 500

    count = int(count_response['count'])
    if count == 0:
        return jsonify({"status": "success", "files": []})

    list_response = camera_api.send_command(f"getfilelistinfoios.cgi?&-start=1&-end={count}")
    if list_response and 'data' in list_response:
        return jsonify({"status": "success", "files": list_response['data']})

    return jsonify({"status": "error", "message": "Failed to get file list."}), 500

@app.route('/api/thumbnail/<path:remote_path>', methods=['GET'])
def get_thumbnail(remote_path):
    """Gets a thumbnail for a given media file."""
    # Thumbnails are typically .THM files with the same base name.
    import os
    base, ext = os.path.splitext(remote_path)
    if ext.upper() in ['.MP4', '.JPG']:
        thumb_path = f"{base}.THM"
        # The download_file method in camera_api returns bytes now
        thumb_bytes = camera_api.download_file(thumb_path)
        if thumb_bytes:
            return send_file(io.BytesIO(thumb_bytes), mimetype='image/jpeg')
    return jsonify({"status": "error", "message": "Thumbnail not found or invalid file type."}), 404

@app.route('/api/download/<path:remote_path>', methods=['GET'])
def download_file_proxy(remote_path):
    """Downloads the full resolution file from the camera and streams it to the client."""
    import os
    file_bytes = camera_api.download_file(remote_path)
    if file_bytes:
        return send_file(
            io.BytesIO(file_bytes),
            as_attachment=True,
            download_name=os.path.basename(remote_path)
        )
    return jsonify({"status": "error", "message": "File not found."}), 404

@app.route('/api/delete', methods=['POST'])
def delete_file():
    """Deletes a file from the camera."""
    data = request.json
    path = data.get('path')
    if not path:
        return jsonify({"status": "error", "message": "File path not provided."}), 400

    response = camera_api.send_command(f"deletefile.cgi?&-name={path}")
    if response:
        return jsonify({"status": "success", "message": f"File '{path}' deleted."})
    return jsonify({"status": "error", "message": f"Failed to delete file '{path}'."}), 500


# --- Main Execution ---
if __name__ == '__main__':
    # Setting debug=True enables auto-reloading and provides helpful error messages.
    # The host '0.0.0.0' makes the server accessible from other devices on the same network.
    # use_reloader=False is added to prevent issues with the sandboxed environment.
    app.run(host='0.0.0.0', port=5000, debug=True, use_reloader=False)
