(() => {
    const tableBody = document.getElementById("student-table-body");
    const searchInput = document.getElementById("student-search");
    const riskFilter = document.getElementById("risk-filter");
    const errorEl = document.getElementById("student-list-error");
    const summaryCount = document.getElementById("student-count");
    const chartCanvas = document.getElementById("risk-chart");
    let chart;
    let debounceTimer;

    function addCell(row, value) {
        const cell = document.createElement("td");
        cell.textContent = value;
        row.appendChild(cell);
        return cell;
    }

    function renderStudents(students) {
        tableBody.replaceChildren();
        if (!students.length) {
            const row = document.createElement("tr");
            const cell = addCell(row, "No matching assigned students.");
            cell.colSpan = 5;
            cell.className = "text-secondary";
            tableBody.appendChild(row);
            return;
        }

        students.forEach((student) => {
            const row = document.createElement("tr");
            addCell(row, `${student.name} (${student.student_id})`);
            addCell(row, student.company);
            addCell(row, `${Number(student.approved_hours).toFixed(2)} / ${Number(student.required_hours).toFixed(2)}`);
            const progressCell = document.createElement("td");
            const progress = document.createElement("div");
            progress.className = "progress";
            progress.setAttribute("role", "progressbar");
            progress.setAttribute("aria-label", `${student.name} completion`);
            progress.setAttribute("aria-valuenow", student.progress_percent);
            progress.setAttribute("aria-valuemin", "0");
            progress.setAttribute("aria-valuemax", "100");
            const bar = document.createElement("div");
            bar.className = "progress-bar";
            bar.style.width = `${student.progress_percent}%`;
            progress.appendChild(bar);
            progressCell.appendChild(progress);
            const label = document.createElement("small");
            label.className = "text-secondary";
            label.textContent = `${student.progress_percent}%`;
            progressCell.appendChild(label);
            row.appendChild(progressCell);
            const riskCell = addCell(row, student.risk);
            riskCell.className = student.risk === "At risk" ? "text-danger fw-semibold" : "text-success";
            tableBody.appendChild(row);
        });
    }

    async function loadStudents() {
        const url = new URL(window.facultyStudentsUrl, window.location.origin);
        url.searchParams.set("q", searchInput.value);
        url.searchParams.set("risk", riskFilter.value);
        errorEl.textContent = "";
        try {
            const response = await fetch(url, {
                headers: { "Accept": "application/json" },
                credentials: "same-origin",
            });
            if (!response.ok) {
                throw new Error("Unable to load assigned students.");
            }
            const data = await response.json();
            summaryCount.textContent = String(data.students.length);
            renderStudents(data.students);
            if (chart) {
                chart.data.datasets[0].data = [data.summary.on_track, data.summary.at_risk];
                chart.update();
            } else {
                chart = new Chart(chartCanvas, {
                    type: "doughnut",
                    data: {
                        labels: ["On track", "At risk"],
                        datasets: [{
                            data: [data.summary.on_track, data.summary.at_risk],
                            backgroundColor: ["#21875a", "#d14343"],
                        }],
                    },
                    options: { responsive: true, maintainAspectRatio: false },
                });
            }
        } catch (error) {
            errorEl.textContent = error.message;
        }
    }

    searchInput.addEventListener("input", () => {
        window.clearTimeout(debounceTimer);
        debounceTimer = window.setTimeout(loadStudents, 200);
    });
    riskFilter.addEventListener("change", loadStudents);
    loadStudents();
})();
