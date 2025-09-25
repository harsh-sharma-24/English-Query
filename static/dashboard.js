document.addEventListener('DOMContentLoaded', () => {
    // --- CREDENTIALS & PAGE SETUP ---
    const userId = sessionStorage.getItem('user_id');
    const password = sessionStorage.getItem('password');

    if (!userId || !password) {
        window.location.href = '/'; // Redirect to login if not authenticated
        return;
    }

    // --- ELEMENT REFERENCES ---
    const uploadForm = document.getElementById('upload-form');
    const querySection = document.getElementById('query-section');
    const queryForm = document.getElementById('query-form');
    const logoutBtn = document.getElementById('logout-btn');
    const tableNameDisplay = document.getElementById('table-name-display');
    const resultsContainer = document.getElementById('results-container');
    const uploadMessage = document.getElementById('upload-message');
    const tableListDiv = document.getElementById('table-list');
    const tableListLoader = document.getElementById('table-list-loader');
    
    let currentTableName = '';

    // --- CORE FUNCTIONS ---

    /**
     * Fetches and displays the user's existing tables from the backend.
     */
    const fetchUserTables = async () => {
        toggleLoader(tableListLoader, true);
        tableListDiv.innerHTML = '';
        
        const formData = new FormData();
        formData.append('user_id', userId);
        formData.append('password', password);

        try {
            const response = await fetch('/api/get_tables', { method: 'POST', body: formData });
            const tables = await response.json();

            if (response.ok) {
                if (tables.length > 0) {
                    tables.forEach(table => {
                        const tableItem = document.createElement('div');
                        tableItem.className = 'table-item';
                        tableItem.dataset.tableName = table.table_name;
                        tableItem.innerHTML = `<strong>${table.file_name}</strong><small>${table.table_name}</small>`;
                        tableItem.addEventListener('click', () => selectTable(table.table_name, tableItem));
                        tableListDiv.appendChild(tableItem);
                    });
                } else {
                    tableListDiv.innerHTML = '<p>No tables found. Upload a CSV to get started!</p>';
                }
            } else {
                showMessage(tableListDiv, tables.error || 'Could not load tables.', true);
            }
        } catch (error) {
            showMessage(tableListDiv, 'An error occurred while fetching tables.', true);
        } finally {
            toggleLoader(tableListLoader, false);
        }
    };

    /**
     * Handles the logic when a table is selected from the list.
     * @param {string} tableName - The name of the table to query.
     * @param {HTMLElement} element - The DOM element that was clicked.
     */
    const selectTable = (tableName, element) => {
        currentTableName = tableName;
        
        // Update UI to show selection
        document.querySelectorAll('.table-item').forEach(item => item.classList.remove('selected'));
        if (element) {
            element.classList.add('selected');
        }
        
        tableNameDisplay.textContent = currentTableName;
        querySection.style.display = 'block';
        resultsContainer.innerHTML = ''; // Clear old results
        document.getElementById('english-query').value = ''; // Clear old query
    };

    // --- EVENT LISTENERS ---

    // Handle CSV Upload
    uploadForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fileInput = document.getElementById('csv-file');
        if (fileInput.files.length === 0) {
            showMessage(uploadMessage, 'Please select a file.', true);
            return;
        }
        const formData = new FormData();
        formData.append('user_id', userId);
        formData.append('password', password);
        formData.append('file', fileInput.files[0]);
        const loader = document.getElementById('upload-loader');
        toggleLoader(loader, true);
        showMessage(uploadMessage, '');
        try {
            const response = await fetch('/upload_csv', { method: 'POST', body: formData });
            const data = await response.json();
            if (response.ok) {
                showMessage(uploadMessage, data.message, false);
                await fetchUserTables(); // Refresh the table list
                // Find and programmatically click the new table to select it
                const newItem = document.querySelector(`[data-table-name="${data.table_name}"]`);
                if (newItem) newItem.click();
            } else {
                showMessage(uploadMessage, data.error || 'Upload failed!', true);
            }
        } catch (error) {
            showMessage(uploadMessage, 'An error occurred during upload.', true);
        } finally {
            toggleLoader(loader, false);
            uploadForm.reset();
        }
    });

    // Handle SQL Query
    queryForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const englishQuery = document.getElementById('english-query').value;
        if (!englishQuery || !currentTableName) return;
        
        const formData = new FormData();
        formData.append('user_id', userId);
        formData.append('password', password);
        formData.append('table_name', currentTableName);
        formData.append('english_query', englishQuery);

        const loader = document.getElementById('query-loader');
        toggleLoader(loader, true);
        resultsContainer.innerHTML = '';
        try {
            const response = await fetch('/query_sql', { method: 'POST', body: formData });
            const data = await response.json();
            if (response.ok) {
                displayResults(data);
            } else {
                 resultsContainer.innerHTML = `<p class="message-error">${data.error || 'Query failed!'}</p>`;
            }
        } catch (error) {
             resultsContainer.innerHTML = `<p class="message-error">An error occurred while fetching results.</p>`;
        } finally {
            toggleLoader(loader, false);
        }
    });

    // Handle Logout
    logoutBtn.addEventListener('click', () => {
        sessionStorage.clear();
        window.location.href = '/';
    });

    // --- HELPER FUNCTIONS ---
    
    function showMessage(element, text, isError = false) {
        element.innerHTML = text;
        element.className = isError ? 'message-error' : 'message-success';
    }

    function toggleLoader(loaderElement, show) {
        loaderElement.style.display = show ? 'block' : 'none';
    }

    function displayResults({ sql_query, result }) {
        const sqlDisplay = `<p>Generated SQL:</p><pre id="sql-query-display"><code>${sql_query}</code></pre>`;
        let tableHTML = '<h3>Results:</h3>';
        if (result && result.length > 0) {
            const headers = Object.keys(result[0]);
            tableHTML += '<table><thead><tr>';
            headers.forEach(header => { tableHTML += `<th>${header}</th>`; });
            tableHTML += '</tr></thead><tbody>';
            result.forEach(row => {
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

    // --- INITIALIZATION ---
    fetchUserTables(); // Load user tables when the dashboard first loads
});