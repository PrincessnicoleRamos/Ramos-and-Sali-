(() => {
    document.querySelectorAll(".review-form, .milestone-review-form").forEach((form) => {
        form.addEventListener("submit", async (event) => {
            event.preventDefault();
            const message = form.querySelector(".review-message");
            const statusBadge = form.closest("article").querySelector(".log-status, .review-status");
            message.textContent = "Saving review…";
            message.className = "review-message small mb-0 text-secondary";
            try {
                const csrfToken = form.querySelector("[name=csrfmiddlewaretoken]").value;
                const response = await fetch(form.dataset.reviewUrl, {
                    method: "POST",
                    body: new FormData(form),
                    headers: {
                        "Accept": "application/json",
                        "X-CSRFToken": csrfToken,
                    },
                    credentials: "same-origin",
                });
                const result = await response.json();
                if (!response.ok) {
                    throw new Error(result.error || "Review could not be saved.");
                }
                statusBadge.textContent = result.status;
                message.textContent = "Review saved.";
                message.className = "review-message small mb-0 text-success";
            } catch (error) {
                message.textContent = error.message;
                message.className = "review-message small mb-0 text-danger";
            }
        });
    });
})();
