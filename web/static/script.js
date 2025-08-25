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
                fileItem.dataset.filepath = file.path;

                const fileName = file.path.split('/').pop();
                const isMedia = fileName.toLowerCase().endsWith('.mp4') || fileName.toLowerCase().endsWith('.jpg');

                let thumbnailHtml = `<div class="thumbnail-placeholder">No Preview</div>`;
                if (isMedia) {
                    thumbnailHtml = `<img src="/api/files/thumbnail/${file.path}" alt="Thumbnail for ${fileName}" onerror="this.parentElement.innerHTML = '<div class=\\'thumbnail-placeholder\\'>No Preview</div>';">`;
                }

                fileItem.innerHTML = `
                    <div class="thumbnail-container">
                        ${thumbnailHtml}
                    </div>
                    <div class="file-info">
                        <p><strong>${fileName}</strong></p>
                        <p>Size: ${(file.size / (1024*1024)).toFixed(2)} MB</p>
                    </div>
                    <div class="file-actions">
                        <button class="download-btn">Download</button>
                        <button class="delete-btn">Delete</button>
                    </div>
                `;
                fileListContainer.appendChild(fileItem);
            });
        } catch (error) {
            console.error('Error fetching files:', error);
            fileListContainer.innerHTML = '<p>Error loading files.</p>';
        }
    };

    // --- File Actions Event Delegation ---
    fileListContainer.addEventListener('click', async (e) => {
        const target = e.target;
        const fileItem = target.closest('.file-item');
        if (!fileItem) return;

        const filepath = fileItem.dataset.filepath;

        if (target.classList.contains('download-btn')) {
            // Trigger download
            window.location.href = `/api/files/download/${filepath}`;
        }

        if (target.classList.contains('delete-btn')) {
            if (confirm(`Are you sure you want to delete ${filepath}?`)) {
                try {
                    const response = await fetch('/api/files/delete', {
                        method: 'DELETE',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ path: filepath })
                    });
                    if (!response.ok) throw new Error('Failed to delete file.');

                    // Remove the file item from the UI
                    fileItem.remove();
                    console.log(`File ${filepath} deleted.`);
                } catch (error) {
                    console.error('Error deleting file:', error);
                    alert('Error deleting file.');
                }
            }
        }
    });

    // --- Interactive Settings Tree ---
    const buildSettingsTree = async () => {
        settingsTreeContainer.innerHTML = '<h3>Loading Settings...</h3>';
        try {
            // Get current work mode
            const statusRes = await fetch(`${API_BASE_URL}/api/status`);
            const statusData = await statusRes.json();
            let currentWorkMode = statusData.work_mode.workmode;

            // Get all workmodes
            const workmodesRes = await fetch(`${API_BASE_URL}/api/settings/workmodes`);
            const workmodesData = await workmodesRes.json();
            const allModes = [...workmodesData.photo.split(','), ...workmodesData.video.split(',')];

            // Create Work Mode Selector
            const workmodeSelect = document.createElement('select');
            workmodeSelect.id = 'workmode-select';
            allModes.forEach(mode => {
                const option = document.createElement('option');
                option.value = mode;
                option.textContent = mode;
                if (mode === currentWorkMode) option.selected = true;
                workmodeSelect.appendChild(option);
            });

            const primaryMenuContainer = document.createElement('div');
            primaryMenuContainer.id = 'primary-menu-container';

            settingsTreeContainer.innerHTML = '<h3>Work Mode</h3>';
            settingsTreeContainer.appendChild(workmodeSelect);
            settingsTreeContainer.appendChild(primaryMenuContainer);

            // Function to render the settings for a given workmode
            const renderSettingsForMode = async (workmode) => {
                primaryMenuContainer.innerHTML = '<h4>Loading...</h4>';
                const primaryMenuRes = await fetch(`${API_BASE_URL}/api/settings/primary_menu/${workmode}`);
                const primaryMenuData = await primaryMenuRes.json();
                primaryMenuContainer.innerHTML = ''; // Clear loading indicator

                if (!primaryMenuData.item) return;

                const items = primaryMenuData.item.split(',');

                for (const item of items) {
                    const settingDiv = document.createElement('div');
                    settingDiv.className = 'setting-item';

                    const label = document.createElement('label');
                    label.textContent = item;

                    const select = document.createElement('select');
                    select.dataset.workmode = workmode;
                    select.dataset.name = item;

                    // Fetch secondary menu for options
                    const secondaryMenuRes = await fetch(`${API_BASE_URL}/api/settings/secondary_menu/${workmode}/${item}`);
                    const secondaryMenuData = await secondaryMenuRes.json();

                    if (secondaryMenuData.item) {
                        const options = secondaryMenuData.item.split(',');
                        options.forEach(opt => {
                            const optionEl = document.createElement('option');
                            optionEl.value = opt;
                            optionEl.textContent = opt;
                            if (opt === secondaryMenuData.value) optionEl.selected = true;
                            select.appendChild(optionEl);
                        });
                    }

                    settingDiv.appendChild(label);
                    settingDiv.appendChild(select);
                    primaryMenuContainer.appendChild(settingDiv);
                }
            };

            // Initial render
            await renderSettingsForMode(currentWorkMode);

            // Event listener for work mode changes
            workmodeSelect.addEventListener('change', async (e) => {
                const newMode = e.target.value;
                try {
                    await fetch('/api/settings/set_workmode', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ mode: newMode })
                    });
                    currentWorkMode = newMode;
                    await renderSettingsForMode(currentWorkMode);
                    fetchStatus(); // Update status panel
                } catch (error) {
                    console.error('Error setting work mode:', error);
                    alert('Failed to set work mode.');
                }
            });

            // Event listener for individual setting changes (delegated)
            primaryMenuContainer.addEventListener('change', async (e) => {
                if (e.target.tagName === 'SELECT') {
                    const select = e.target;
                    const { workmode, name } = select.dataset;
                    const value = select.value;

                    try {
                        await fetch('/api/settings/set', {
                            method: 'POST',
                            headers: { 'Content-Type': 'application/json' },
                            body: JSON.stringify({ workmode, name, value })
                        });
                        console.log(`Set ${name} to ${value}`);
                    } catch (error) {
                        console.error('Error setting parameter:', error);
                        alert(`Failed to set ${name}.`);
                        // Re-render to show correct state
                        await renderSettingsForMode(currentWorkMode);
                    }
                }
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
