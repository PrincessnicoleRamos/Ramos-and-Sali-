(() => {
    const errorEl = document.getElementById("metrics-error");
    const progressBar = document.getElementById("progress-bar");
    const progressLabel = document.getElementById("progress-label");
    const approvedHours = document.getElementById("approved-hours");
    const canvas = document.getElementById("student-hours-chart");

    async function loadMetrics() {
        try {
            const response = await fetch("/api/student/metrics/", {
                headers: { "Accept": "application/json" },
                credentials: "same-origin",
            });
            if (!response.ok) {
                throw new Error("Unable to load progress metrics.");
            }
            const metrics = await response.json();
            approvedHours.textContent = Number(metrics.approved_hours).toFixed(2);
            progressLabel.textContent = `${metrics.progress_percent}%`;
            progressBar.style.width = `${metrics.progress_percent}%`;
            progressBar.parentElement.setAttribute("aria-valuenow", metrics.progress_percent);
            new Chart(canvas, {
                type: "bar",
                data: {
                    labels: metrics.labels,
                    datasets: [{
                        label: "Approved hours",
                        data: metrics.daily_hours,
                        backgroundColor: "#3b82c4",
                        borderRadius: 6,
                    }],
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    scales: { y: { beginAtZero: true, title: { display: true, text: "Hours" } } },
                    plugins: { legend: { display: false } },
                },
            });
        } catch (error) {
            errorEl.textContent = error.message;
        }
    }

    loadMetrics();
})();
