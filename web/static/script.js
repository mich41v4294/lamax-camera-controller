document.addEventListener('DOMContentLoaded', () => {
    const videoStream = document.getElementById('video-stream');
    const toggleStreamBtn = document.getElementById('toggle-stream-btn');
    const startRecBtn = document.getElementById('start-rec-btn');
    const stopRecBtn = document.getElementById('stop-rec-btn');
    const takePicBtn = document.getElementById('take-pic-btn');

    const batteryStatusSpan = document.getElementById('battery-status');
    const sdCardStatusSpan = document.getElementById('sd-card-status');
    const workModeStatusSpan = document.getElementById('work-mode-status');

    const fileListContainer = document.getElementById('file-list');
    const settingsTreeContainer = document.getElementById('settings-tree');

    const API_BASE_URL = window.location.origin;

    // --- Stream Control ---
    let isStreamPaused = false;
    const streamUrl = `${API_BASE_URL}/video_feed`;

    toggleStreamBtn.addEventListener('click', () => {
        isStreamPaused = !isStreamPaused;
        if (isStreamPaused) {
            videoStream.src = '';
            toggleStreamBtn.textContent = 'Resume Stream';
            toggleStreamBtn.classList.add('paused');
        } else {
            videoStream.src = streamUrl;
            toggleStreamBtn.textContent = 'Pause Stream';
            toggleStreamBtn.classList.remove('paused');
        }
    });

    // --- Action Controls ---
    const performAction = async (action) => {
        try {
            const response = await fetch(`${API_BASE_URL}/api/actions/${action}`, { method: 'POST' });
            if (!response.ok) {
                throw new Error(`Action ${action} failed`);
            }
            console.log(`Action ${action} successful`);
            // Optionally update status after an action
            fetchStatus();
        } catch (error) {
            console.error('Error performing action:', error);
            alert(`Error: ${error.message}`);
        }
    };

    startRecBtn.addEventListener('click', () => performAction('start_recording'));
    stopRecBtn.addEventListener('click', () => performAction('stop_recording'));
    takePicBtn.addEventListener('click', () => performAction('take_picture'));

    // --- Status Updates ---
    const fetchStatus = async () => {
        try {
            const response = await fetch(`${API_BASE_URL}/api/status`);
            const data = await response.json();

            // Battery
            if (data.battery && data.battery.capacity) {
                batteryStatusSpan.textContent = `${data.battery.capacity}% ${data.battery.charge === '1' ? '(Charging)' : ''}`;
            }
            // SD Card
            if (data.sd_card && data.sd_card.sdstate) {
                sdCardStatusSpan.textContent = `${data.sd_card.sdstate} (${data.sd_card.used} / ${data.sd_card.total})`;
            }
            // Work Mode
            if (data.work_mode && data.work_mode.workmode) {
                workModeStatusSpan.textContent = data.work_mode.workmode;
            }
        } catch (error) {
            console.error('Error fetching status:', error);
        }
    };

    // --- File Browser ---
    const fetchFiles = async () => {
        try {
            const response = await fetch(`${API_BASE_URL}/api/files`);
            const files = await response.json();
            fileListContainer.innerHTML = ''; // Clear existing list

            if (files.length === 0) {
                fileListContainer.innerHTML = '<p>No files on SD card.</p>';
                return;
            }

            files.forEach(file => {
                const fileItem = document.createElement('div');
                fileItem.className = 'file-item';

                const fileName = file.path.split('/').pop();

                fileItem.innerHTML = `
                    <p><strong>${fileName}</strong></p>
                    <p>Size: ${(file.size / (1024*1024)).toFixed(2)} MB</p>
                    <p>Created: ${file.create}</p>
                `;
                fileListContainer.appendChild(fileItem);
            });
        } catch (error) {
            console.error('Error fetching files:', error);
            fileListContainer.innerHTML = '<p>Error loading files.</p>';
        }
    };

    // --- Settings Tree ---
    // This is a simplified implementation. A more robust solution would be a recursive function.
    const buildSettingsTree = async () => {
        try {
            // 1. Get current work mode to select it by default
            const statusRes = await fetch(`${API_BASE_URL}/api/status`);
            const statusData = await statusRes.json();
            const currentWorkMode = statusData.work_mode.workmode;

            // 2. Get all workmodes to build the selector
            const workmodesRes = await fetch(`${API_BASE_URL}/api/settings/workmodes`);
            const workmodesData = await workmodesRes.json();
            const allModes = [...workmodesData.photo.split(','), ...workmodesData.video.split(',')];

            const workmodeSelect = document.createElement('select');
            allModes.forEach(mode => {
                const option = document.createElement('option');
                option.value = mode;
                option.textContent = mode;
                if (mode === currentWorkMode) {
                    option.selected = true;
                }
                workmodeSelect.appendChild(option);
            });

            const primaryMenuContainer = document.createElement('div');
            settingsTreeContainer.innerHTML = '<h3>Work Mode</h3>';
            settingsTreeContainer.appendChild(workmodeSelect);
            settingsTreeContainer.appendChild(primaryMenuContainer);

            // 3. Function to load primary menu based on selected workmode
            const loadPrimaryMenu = async (workmode) => {
                const primaryMenuRes = await fetch(`${API_BASE_URL}/api/settings/primary_menu/${workmode}`);
                const primaryMenuData = await primaryMenuRes.json();

                primaryMenuContainer.innerHTML = '<h3>Settings</h3>';
                const items = primaryMenuData.item.split(',');
                const curValues = primaryMenuData.cur.split(',');

                items.forEach((item, index) => {
                    const settingDiv = document.createElement('div');
                    settingDiv.innerHTML = `<strong>${item}:</strong> <span>${curValues[index]}</span>`;
                    primaryMenuContainer.appendChild(settingDiv);
                });
            }

            // 4. Load initial menu and add event listener
            loadPrimaryMenu(currentWorkMode);
            workmodeSelect.addEventListener('change', () => {
                loadPrimaryMenu(workmodeSelect.value);
            });

        } catch (error) {
            console.error('Error building settings tree:', error);
            settingsTreeContainer.innerHTML = '<p>Error loading settings.</p>';
        }
    };


    // --- Initial Load ---
    fetchStatus();
    fetchFiles();
    buildSettingsTree();
    setInterval(fetchStatus, 10000); // Refresh status every 10 seconds
});
