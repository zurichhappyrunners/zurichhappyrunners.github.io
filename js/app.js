(() => {
    'use strict';

    let activeYear = null;
    let defaultUpdateDate = '';
    let activeController = null;

    /**
     * Parse RFC-4180 CSV text into an array of rows (each row is an array of strings).
     * Handles quoted fields with commas, escaped quotes (""), and CRLF/LF/CR line endings.
     */
    function parseCSV(text) {
        const rows = [];
        let row = [];
        let field = '';
        let inQuotes = false;

        for (let i = 0; i < text.length; i++) {
            const ch = text[i];

            if (inQuotes) {
                if (ch === '"') {
                    if (text[i + 1] === '"') {
                        field += '"';
                        i++;
                    } else {
                        inQuotes = false;
                    }
                } else {
                    field += ch;
                }
            } else if (ch === '"') {
                inQuotes = true;
            } else if (ch === ',') {
                row.push(field);
                field = '';
            } else if (ch === '\r' || ch === '\n') {
                if (ch === '\r' && text[i + 1] === '\n') {
                    i++;
                }
                row.push(field);
                if (row.some((cell) => cell.trim() !== '')) {
                    rows.push(row);
                }
                row = [];
                field = '';
            } else {
                field += ch;
            }
        }

        if (field !== '' || row.length > 0) {
            row.push(field);
            if (row.some((cell) => cell.trim() !== '')) {
                rows.push(row);
            }
        }

        return rows;
    }

    function setStatus(message, isError) {
        const statusEl = document.getElementById('table-status');
        if (!statusEl) return;

        statusEl.textContent = message;
        statusEl.hidden = !message;
        statusEl.classList.toggle('status-error', Boolean(isError));
        if (isError) {
            statusEl.setAttribute('role', 'alert');
        } else {
            statusEl.removeAttribute('role');
        }
    }

    function renderTable(csvText, isOverall, label) {
        const table = document.getElementById('displayTable');
        const tbody = table.tBodies[0];
        const caption = document.getElementById('table-caption');
        if (caption) {
            caption.textContent = `${label} Hall of Fame rankings`;
        }

        const rows = parseCSV(csvText);
        const fragment = document.createDocumentFragment();

        let previousRuns = -1;
        let lastPosition = 1;
        let displayedRank = 0;
        let top10SplitAdded = false;

        // Skip header row (index 0)
        for (let i = 1; i < rows.length; i++) {
            const name = (rows[i][0] || '').trim();
            const runs = Number.parseInt(rows[i][1], 10);

            if (!Number.isFinite(runs) || runs < 1) {
                continue;
            }

            displayedRank++;
            const position = runs === previousRuns ? lastPosition : displayedRank;
            if (runs !== previousRuns) {
                lastPosition = displayedRank;
            }

            const tr = document.createElement('tr');
            if (isOverall) {
                if (previousRuns !== -1 && Math.floor(runs / 100) < Math.floor(previousRuns / 100)) {
                    tr.className = 'section-divider';
                }
            } else if (!top10SplitAdded && position > 10) {
                tr.className = 'section-divider';
                top10SplitAdded = true;
            }

            const values = [String(displayedRank), String(position), name, String(runs)];
            for (const value of values) {
                const td = document.createElement('td');
                td.textContent = value;
                tr.appendChild(td);
            }

            fragment.appendChild(tr);
            previousRuns = runs;
        }

        tbody.replaceChildren(fragment);
    }

    function updateButtonStates(selectedYear) {
        const buttons = document.querySelectorAll('.button-group .button[data-year]');
        for (const btn of buttons) {
            const isActive = btn.dataset.year === selectedYear;
            btn.classList.toggle('active', isActive);
            btn.setAttribute('aria-pressed', String(isActive));
        }
    }

    async function loadTable(year, updDate, label) {
        if (activeController) {
            activeController.abort();
        }
        const controller = new AbortController();
        activeController = controller;

        const fileUrl = `csv_data/Ranking-${year}-${updDate}.csv`;
        setStatus('Loading rankings…', false);

        try {
            const response = await fetch(fileUrl, { signal: controller.signal });
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}`);
            }
            const csvText = await response.text();
            if (controller.signal.aborted) {
                return;
            }
            renderTable(csvText, year === 'Global', label);
            setStatus('', false);
        } catch (err) {
            if (err && err.name === 'AbortError') {
                return;
            }
            const tbody = document.getElementById('displayTable').tBodies[0];
            tbody.replaceChildren();
            setStatus('Unable to load rankings right now. Please try again later.', true);
        } finally {
            if (activeController === controller) {
                activeController = null;
            }
        }
    }

    function selectYear(year, customDate) {
        if (activeYear === year) {
            return;
        }
        activeYear = year;
        updateButtonStates(year);

        const btn = document.getElementById(`button_${year}`);
        const label = btn ? btn.textContent.trim() : year;
        loadTable(year, customDate || defaultUpdateDate, label);
    }

    function bindYearButtons() {
        const buttons = document.querySelectorAll('.button-group .button[data-year]');
        for (const btn of buttons) {
            btn.addEventListener('click', () => {
                selectYear(btn.dataset.year, btn.dataset.date || '');
            });
        }
    }

    function loadAllTables(date) {
        defaultUpdateDate = date;

        const parts = date.split('-');
        const parsedDate = new Date(
            Number.parseInt(parts[0], 10),
            Number.parseInt(parts[1], 10) - 1,
            Number.parseInt(parts[2], 10)
        );
        const dateEl = document.getElementById('dateupdated');
        if (dateEl && !Number.isNaN(parsedDate.getTime())) {
            dateEl.textContent = parsedDate.toDateString();
        }

        bindYearButtons();
        selectYear('2026', '');
    }

    window.loadAllTables = loadAllTables;
})();
