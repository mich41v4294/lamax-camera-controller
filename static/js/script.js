document.addEventListener('DOMContentLoaded', () => {
    // --- Element References ---
    const startRecordBtn = document.getElementById('start-record-btn');
    const stopRecordBtn = document.getElementById('stop-record-btn');
    const takePhotoBtn = document.getElementById('take-photo-btn');
    const responseMessage = document.getElementById('response-message');
    const settingsResponseMessage = document.getElementById('settings-response-message');

    const workmodeSelect = document.getElementById('workmode-select');
    const dynamicSettingsContainer = document.getElementById('dynamic-settings-container');

    // --- Generic API Request Functions ---
    async function postRequest(url, body, successMessage, messageElement) {
        try {
            const response = await fetch(url, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(body),
            });
            const data = await response.json();

            if (response.ok) {
                console.log(successMessage, data);
                messageElement.textContent = data.message || successMessage;
                messageElement.style.color = '#27ae60';
            } else {
                console.error('API Error:', data);
                messageElement.textContent = data.message || 'An error occurred.';
                messageElement.style.color = '#c0392b';
            }
            return data;
        } catch (error) {
            console.error('Fetch Error:', error);
            messageElement.textContent = 'Failed to connect to the server.';
            messageElement.style.color = '#c0392b';
        }
    }

    async function getRequest(url) {
        try {
            const response = await fetch(url);
            if (!response.ok) {
                console.error(`GET request to ${url} failed with status ${response.status}`);
                return null;
            }
            return await response.json();
        } catch (error) {
            console.error('Fetch Error:', error);
            return null;
        }
    }


    // --- Core Controls ---
    startRecordBtn.addEventListener('click', () => {
        postRequest('/api/record/start', {}, 'Recording started successfully.', responseMessage);
    });

    stopRecordBtn.addEventListener('click', () => {
        postRequest('/api/record/stop', {}, 'Recording stopped successfully.', responseMessage);
    });

    takePhotoBtn.addEventListener('click', () => {
        postRequest('/api/photo/take', {}, 'Photo taken successfully.', responseMessage);
    });

    // --- Settings Logic ---

    // 1. Load Dynamic Settings for the current workmode
    async function loadDynamicSettings(workmode) {
        dynamicSettingsContainer.innerHTML = 'Loading settings...';
        const menuData = await getRequest(`/api/settings/menu/${workmode}`);

        if (!menuData || menuData.status !== 'success') {
            dynamicSettingsContainer.innerHTML = 'Failed to load settings.';
            return;
        }

        dynamicSettingsContainer.innerHTML = ''; // Clear loading message

        for (const setting of menuData.menu) {
            const settingItem = document.createElement('div');
            settingItem.className = 'setting-item';

            const label = document.createElement('label');
            label.setAttribute('for', `setting-${setting.name}`);
            label.textContent = setting.name;

            const select = document.createElement('select');
            select.id = `setting-${setting.name}`;

            // Fetch options for this specific setting
            const optionsData = await getRequest(`/api/settings/options/${workmode}/${setting.name}`);
            if (optionsData && optionsData.status === 'success') {
                optionsData.options.forEach(option => {
                    const optionEl = document.createElement('option');
                    optionEl.value = option;
                    optionEl.textContent = option;
                    if (option === optionsData.current_value) {
                        optionEl.selected = true;
                    }
                });
                select.innerHTML = optionsData.options.map(opt =>
                    `<option value="${opt}" ${opt === optionsData.current_value ? 'selected' : ''}>${opt}</option>`
                ).join('');
            }

            select.addEventListener('change', (e) => {
                const newValue = e.target.value;
                postRequest('/api/settings/set', {
                    workmode: workmode,
                    name: setting.name,
                    value: newValue
                }, `Set ${setting.name} to ${newValue}`, settingsResponseMessage);
            });

            settingItem.appendChild(label);
            settingItem.appendChild(select);
            dynamicSettingsContainer.appendChild(settingItem);
        }
    }

    // 2. Initialize Workmodes and Load Initial Settings
    async function initializeSettings() {
        const [workmodesData, currentWorkmodeData] = await Promise.all([
            getRequest('/api/settings/workmodes'),
            getRequest('/api/settings/current_workmode')
        ]);

        if (workmodesData && workmodesData.status === 'success') {
            workmodeSelect.innerHTML = workmodesData.workmodes.map(mode =>
                `<option value="${mode}">${mode}</option>`
            ).join('');

            if (currentWorkmodeData && currentWorkmodeData.status === 'success') {
                workmodeSelect.value = currentWorkmodeData.workmode;
                // Load settings for the initially active workmode
                loadDynamicSettings(currentWorkmodeData.workmode);
            }
        }
    }

    // 3. Add event listener for workmode changes
    workmodeSelect.addEventListener('change', async (e) => {
        const newWorkmode = e.target.value;
        await postRequest('/api/settings/set_workmode', { workmode: newWorkmode }, `Set workmode to ${newWorkmode}`, settingsResponseMessage);
        // After setting the new workmode, reload the dynamic settings
        loadDynamicSettings(newWorkmode);
    });

    // Initial load
    initializeSettings();

    // --- Status Panel Logic ---
    const batteryStatusEl = document.querySelector('#status-battery span');
    const sdStatusEl = document.querySelector('#status-sd span');
    const workmodeStatusEl = document.querySelector('#status-workmode span');
    const statusToggle = document.getElementById('status-toggle-checkbox');

    let statusIntervalId = null;

    async function updateStatus() {
        const statusData = await getRequest('/api/status');
        if (statusData && statusData.status === 'success') {
            const { battery, sd_card, workmode } = statusData.data;

            // Battery
            if (battery.capacity) {
                const isCharging = battery.charge === '1';
                batteryStatusEl.textContent = `${battery.capacity}% ${isCharging ? '(Charging)' : ''}`;
            } else {
                batteryStatusEl.textContent = 'N/A';
            }

            // SD Card
            if (sd_card.sdstate === 'SDOK') {
                sdStatusEl.textContent = `${sd_card.used} / ${sd_card.total}`;
            } else {
                sdStatusEl.textContent = sd_card.sdstate || 'Unknown';
            }

            // Workmode
            if (workmode.workmode) {
                workmodeStatusEl.textContent = workmode.workmode;
            } else {
                workmodeStatusEl.textContent = 'N/A';
            }
        }
    }

    function startStatusUpdates() {
        if (statusIntervalId) clearInterval(statusIntervalId);
        updateStatus(); // Run once immediately
        statusIntervalId = setInterval(updateStatus, 5000); // Update every 5 seconds
    }

    function stopStatusUpdates() {
        if (statusIntervalId) clearInterval(statusIntervalId);
        statusIntervalId = null;
    }

    statusToggle.addEventListener('change', () => {
        if (statusToggle.checked) {
            startStatusUpdates();
        } else {
            stopStatusUpdates();
        }
    });

    // Initial load for status
    if (statusToggle.checked) {
        startStatusUpdates();
    }

    // --- File Browser Logic ---
    const fileBrowserContainer = document.getElementById('file-browser-container');
    const refreshFilesBtn = document.getElementById('refresh-files-btn');
    const filesResponseMessage = document.getElementById('files-response-message');

    function renderFile(file) {
        const fileName = file.path.split('/').pop();
        const isMedia = ['.MP4', '.JPG'].some(ext => fileName.toUpperCase().endsWith(ext));

        // Calculate size in MB
        const sizeInMb = (parseInt(file.size, 10) / (1024 * 1024)).toFixed(2);

        return `
            <div class="file-item" data-path="${file.path}">
                <img src="${isMedia ? `/api/thumbnail/${file.path}` : ''}" alt="${fileName}"
                     onerror="this.onerror=null;this.src='data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7';">
                <div class="filename">${fileName}</div>
                <div class="file-info">${sizeInMb} MB</div>
                <div class="file-actions">
                    <a href="/api/download/${file.path}" download>
                        <button class="download-btn">DL</button>
                    </a>
                    <button class="delete-btn">Del</button>
                </div>
            </div>
        `;
    }

    async function loadFileBrowser() {
        fileBrowserContainer.innerHTML = 'Loading files...';
        const filesData = await getRequest('/api/files');

        if (filesData && filesData.status === 'success') {
            if (filesData.files.length === 0) {
                fileBrowserContainer.innerHTML = 'No files found on the SD card.';
                return;
            }
            fileBrowserContainer.innerHTML = filesData.files.map(renderFile).join('');
        } else {
            fileBrowserContainer.innerHTML = 'Failed to load files.';
        }
    }

    refreshFilesBtn.addEventListener('click', loadFileBrowser);

    fileBrowserContainer.addEventListener('click', (e) => {
        if (e.target.classList.contains('delete-btn')) {
            const fileItem = e.target.closest('.file-item');
            const path = fileItem.dataset.path;
            if (confirm(`Are you sure you want to delete ${path}?`)) {
                postRequest('/api/delete', { path }, `Deleted ${path}`, filesResponseMessage)
                    .then(() => {
                        // Refresh the file list after deletion
                        loadFileBrowser();
                    });
            }
        }
    });

    // Initial load for file browser
    loadFileBrowser();
});
