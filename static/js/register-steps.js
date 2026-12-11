(() => {
    const form = document.querySelector("[data-registration-form]");
    if (!(form instanceof HTMLFormElement)) {
        return;
    }

    const panels = Array.from(form.querySelectorAll("[data-auth-step]"));
    const indicators = Array.from(document.querySelectorAll("[data-step-indicator]"));
    const nextButton = form.querySelector("[data-step-next]");
    const backButton = form.querySelector("[data-step-back]");

    const setStep = (step) => {
        panels.forEach((panel) => {
            const active = Number(panel.dataset.authStep) === step;
            panel.hidden = !active;
            panel.setAttribute("aria-hidden", String(!active));
            panel.querySelectorAll("input, select, textarea").forEach((field) => {
                if (field.dataset.originallyRequired === undefined) {
                    field.dataset.originallyRequired = String(field.required);
                }
                field.required = active && field.dataset.originallyRequired === "true";
            });
        });

        indicators.forEach((indicator) => {
            const indicatorStep = Number(indicator.dataset.stepIndicator);
            indicator.classList.toggle("is-active", indicatorStep === step);
            indicator.classList.toggle("is-complete", indicatorStep < step);
        });

        form.dataset.currentStep = String(step);
    };

    setStep(Number(form.dataset.initialStep) === 2 ? 2 : 1);

    nextButton.addEventListener("click", () => {
        const firstStep = form.querySelector('[data-auth-step="1"]');
        const invalidField = firstStep.querySelector(":invalid");
        if (invalidField) {
            invalidField.reportValidity();
            return;
        }
        setStep(2);
        form.querySelector("#id_password1").focus();
    });

    backButton.addEventListener("click", () => {
        setStep(1);
        form.querySelector("#id_email").focus();
    });
})();
