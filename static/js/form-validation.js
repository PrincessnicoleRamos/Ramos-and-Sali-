(() => {
    document.addEventListener("submit", (event) => {
        const form = event.target;
        if (!(form instanceof HTMLFormElement) || !form.matches("[data-validate]")) {
            return;
        }

        form.classList.add("was-validated");
        const activeStep = form.matches("[data-registration-form]")
            ? form.querySelector(`[data-auth-step="${form.dataset.currentStep}"]`)
            : null;
        const validationScope = activeStep || form;
        if (!validationScope.checkValidity()) {
            event.preventDefault();
            event.stopPropagation();
        }
    }, true);

    document.addEventListener("input", (event) => {
        const field = event.target;
        if (!(field instanceof HTMLInputElement || field instanceof HTMLSelectElement || field instanceof HTMLTextAreaElement)) {
            return;
        }
        const form = field.form;
        if (form && form.matches("[data-validate]") && form.classList.contains("was-validated")) {
            field.classList.toggle("is-invalid", !field.checkValidity());
            field.classList.toggle("is-valid", field.checkValidity());
        }
    });
})();
