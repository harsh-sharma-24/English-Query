document.addEventListener('DOMContentLoaded', () => {
    // --- CREDENTIALS & PAGE SETUP ---
    const userId = sessionStorage.getItem('user_id');
    const password = sessionStorage.getItem('password');

    if (!userId || !password) {
        window.location.href = '/';
        return;
    }

    // --- STATE MANAGEMENT ---
    let currentQueryContext = { type: null, id: null };

    // --- ELEMENT REFERENCES (No changes) ---
    const logoutBtn = document.getElementById('logout-btn');
    const querySection = document.getElementById('query-section');
    const queryForm = document.getElementById('query-form');
    const sourceNameDisplay = document.getElementById('source-name-display');
    const resultsContainer = document.getElementById('results-container');
    const queryLoader = document.getElementById('query-loader');
    const uploadCsvForm = document.getElementById('upload-csv-form');
    const uploadCsvMessage = document.getElementById('upload-csv-message');
    const tableListDiv = document.getElementById('table-list');
    const tableListLoader = document.getElementById('table-list-loader');
    const addConnectionForm = document.getElementById('add-connection-form');
    const addConnectionMessage = document.getElementById('add-connection-message');
    const connectionListDiv = document.getElementById('connection-list');
    const connectionListLoader = document.getElementById('connection-list-loader');
    const tabButtons = document.querySelectorAll('.tab-button');
    const tabContents = document.querySelectorAll('.tab-content');

    // --- TAB HANDLING LOGIC (No changes) ---
    tabButtons.forEach(button => {
        button.addEventListener('click', () => {
            tabButtons.forEach(btn => btn.classList.remove('active'));
            button.classList.add('active');
            tabContents.forEach(content => {
                content.classList.remove('active');
                if (content.id === `${button.dataset.tab}-tab`) {
                    content.classList.add('active');
                }
            });
        });
    });

    // --- DATA FETCHING & DISPLAY (No changes) ---
    const fetchUserTables = async () => {
        toggleLoader(tableListLoader, true);
        try {
            const response = await fetch('/api/get_tables', { method: 'POST', body: createAuthFormData() });
            const tables = await response.json();
            renderList(tableListDiv, tables, 'csv', 'file_name', 'table_name');
        } catch (error) { showMessage(tableListDiv, 'Could not fetch tables.', true); }
        finally { toggleLoader(tableListLoader, false); }
    };

    const fetchUserConnections = async () => {
        toggleLoader(connectionListLoader, true);
        try {
            const response = await fetch('/api/get_connections', { method: 'POST', body: createAuthFormData() });
            const connections = await response.json();
            renderList(connectionListDiv, connections, 'db', 'connection_name', 'connection_id');
        } catch (error) { showMessage(connectionListDiv, 'Could not fetch connections.', true); }
        finally { toggleLoader(connectionListLoader, false); }
    };

    function renderList(container, items, type, nameKey, idKey) {
        container.innerHTML = '';
        if (items && items.length > 0) {
            items.forEach(item => {
                const listItem = document.createElement('div');
                listItem.className = 'list-item';
                listItem.innerHTML = `<strong>${item[nameKey]}</strong><small>${type === 'csv' ? item[idKey] : `ID: ${item[idKey]}`}</small>`;
                listItem.addEventListener('click', () => selectDataSource(type, item[idKey], listItem, item[nameKey]));
                container.appendChild(listItem);
            });
        } else {
            container.innerHTML = `<p style="font-size: 14px; text-align: center; color: #aaa;">No ${type === 'csv' ? 'tables' : 'connections'} found.</p>`;
        }
    }

    function selectDataSource(type, id, element, name) {
        currentQueryContext = { type, id };
        document.querySelectorAll('.list-item').forEach(item => item.classList.remove('selected'));
        element.classList.add('selected');
        sourceNameDisplay.textContent = name;
        querySection.style.display = 'block';
        resultsContainer.innerHTML = '';
        document.getElementById('english-query').value = '';
    }

    // --- FORM SUBMISSIONS ---
    uploadCsvForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fileInput = document.getElementById('csv-file');
        if (fileInput.files.length === 0) return;
        const formData = createAuthFormData();
        formData.append('file', fileInput.files[0]);
        showMessage(uploadCsvMessage, '');
        try {
            const response = await fetch('/upload_csv', { method: 'POST', body: formData });
            const data = await response.json();
            if (response.ok) {
                showMessage(uploadCsvMessage, data.message, false);
                await fetchUserTables();
            } else {
                showMessage(uploadCsvMessage, data.error || 'Upload failed!', true);
            }
        } catch (error) { showMessage(uploadCsvMessage, 'An error occurred.', true); }
        finally { uploadCsvForm.reset(); }
    });

    addConnectionForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const formData = createAuthFormData();
        
        formData.append('connection_name', document.getElementById('connection_name').value);
        formData.append('DB_HOST', document.getElementById('db_host').value);
        formData.append('DB_USER', document.getElementById('db_user').value);
        formData.append('DB_PASSWORD', document.getElementById('db_password').value);
        formData.append('DB_NAME', document.getElementById('db_name').value);
        
        showMessage(addConnectionMessage, '');
        try {
            const response = await fetch('/upload_database', { method: 'POST', body: formData });
            const data = await response.json();
            if (response.ok) {
                showMessage(addConnectionMessage, data.message, false);
                await fetchUserConnections();
            } else {
                showMessage(addConnectionMessage, data.error || 'Failed to save!', true);
            }
        } catch (error) { showMessage(addConnectionMessage, 'An error occurred.', true); }
        finally { addConnectionForm.reset(); }
    });

    queryForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const englishQuery = document.getElementById('english-query').value;
        if (!englishQuery || !currentQueryContext.type) return;
        const formData = createAuthFormData();
        formData.append('english_query', englishQuery);
        let endpoint = '';
        if (currentQueryContext.type === 'csv') {
            formData.append('table_name', currentQueryContext.id);
            endpoint = '/query_sql_table';   // ✅ FIXED
        } else if (currentQueryContext.type === 'db') {
        formData.append('connection_id', currentQueryContext.id);
        endpoint = '/query_sql_database';
        }
        toggleLoader(queryLoader, true);
        resultsContainer.innerHTML = '';
        try {
            const response = await fetch(endpoint, { method: 'POST', body: formData });
            const data = await response.json();

            // ======================= THE DEBUGGING FIX IS HERE =======================
            // This will print the exact response from the backend to your browser's console (F12)
            console.log("Response from backend:", data); 
            // ===================== END OF FIX =======================

            displayResults(data, response.ok);
        } catch (error) {
            displayResults({ error: 'A network error occurred.' }, false);
        } finally {
            toggleLoader(queryLoader, false);
        }
    });

    // --- UTILITY FUNCTIONS (No changes) ---
    function createAuthFormData() {
        const formData = new FormData();
        formData.append('user_id', userId);
        formData.append('password', password);
        return formData;
    }

    function showMessage(element, text, isError = false) {
        element.innerHTML = text;
        element.className = isError ? 'message-error' : 'message-success';
    }

    function toggleLoader(loaderElement, show) {
        if (loaderElement) loaderElement.style.display = show ? 'block' : 'none';
    }

    function displayResults(data, isSuccess) {
        if (!isSuccess) {
            resultsContainer.innerHTML = `<p class="message-error">${data.error || 'Query failed!'}</p>`;
            return;
        }

        // ======================= THE ROBUSTNESS FIX IS HERE =======================
        // Check if the expected data exists before trying to display it.
        const sqlQuery = data.sql_query;
        const resultData = data.result;

        if (sqlQuery === undefined || resultData === undefined) {
            resultsContainer.innerHTML = `<p class="message-error">Error: The backend returned a successful but unexpected response format.</p>`;
            return;
        }
        // ===================== END OF FIX =======================

        const sqlDisplay = `<p>Generated SQL:</p><pre id="sql-query-display"><code>${sqlQuery}</code></pre>`;
        let tableHTML = '<h3>Results:</h3>';
        if (resultData && resultData.length > 0) {
            const headers = Object.keys(resultData[0]);
            tableHTML += '<table><thead><tr>';
            headers.forEach(header => { tableHTML += `<th>${header}</th>`; });
            tableHTML += '</tr></thead><tbody>';
            resultData.forEach(row => {
                tableHTML += '<tr>';
                headers.forEach(header => { tableHTML += `<td>${row[header] === null ? 'NULL' : row[header]}</td>`; });
                tableHTML += '</tr>';
            });
            tableHTML += '</tbody></table>';
        } else {
            tableHTML += '<p>The query returned no results.</p>';
        }
        resultsContainer.innerHTML = sqlDisplay + tableHTML;
    }

    document.getElementById('logout-btn').addEventListener('click', () => {
        sessionStorage.clear();
        window.location.href = '/';
    });

    // --- INITIALIZATION ---
    fetchUserTables();
    fetchUserConnections();
});

