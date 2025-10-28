// static/js/main.js

console.log("Printing Management System JS loaded.");

// --- 1. Enhanced Quota Gauges (Customer Dashboard) ---
// This attempts to fix the inline style issue in customer/dashboard.html
function initializeQuotaGauges() {
    console.log("Initializing quota gauges...");
    const gaugeContainers = document.querySelectorAll('.gauge-container');
    gaugeContainers.forEach(container => {
        // Find progress bars within the container
        const bwBar = container.querySelector('.progress-bar:not(.bg-success)');
        const colorBar = container.querySelector('.progress-bar.bg-success');

        if (bwBar) {
            // Get values from data attributes or text content
            const textContent = bwBar.textContent.trim();
            if (textContent.includes('/')) {
                const [used, total] = textContent.split('/').map(Number);
                if (!isNaN(used) && !isNaN(total) && total > 0) {
                    const percent = (used / total) * 100;
                    bwBar.style.width = `${Math.min(percent, 100)}%`;
                    // Color coding based on percentage
                    if (percent > 90) {
                        bwBar.classList.remove('bg-primary');
                        bwBar.classList.add('bg-danger');
                    } else if (percent > 75) {
                        bwBar.classList.remove('bg-primary');
                        bwBar.classList.add('bg-warning');
                    }
                }
            }
        }

        if (colorBar) {
            // Get values from data attributes or text content
            const textContent = colorBar.textContent.trim();
            if (textContent.includes('/')) {
                const [used, total] = textContent.split('/').map(Number);
                if (!isNaN(used) && !isNaN(total) && total > 0) {
                    const percent = (used / total) * 100;
                    colorBar.style.width = `${Math.min(percent, 100)}%`;
                    // Color coding based on percentage
                    if (percent > 90) {
                        colorBar.classList.remove('bg-success');
                        colorBar.classList.add('bg-danger');
                    } else if (percent > 75) {
                        colorBar.classList.remove('bg-success');
                        colorBar.classList.add('bg-warning');
                    }
                }
            }
        }
    });
}

// --- 2. Improved Form Validation ---
function setupFormValidation() {
    console.log("Setting up form validation...");
    // Example: Validate place order form
    const placeOrderForms = document.querySelectorAll('form[action*="place_order"]');
    placeOrderForms.forEach(form => {
        form.addEventListener('submit', function(event) {
            const numCopiesInput = form.querySelector('input[name="num_copies"]');
            const fileInput = form.querySelector('input[name="file"]');
            
            let isValid = true;
            const numCopies = parseInt(numCopiesInput?.value, 10);

            // Clear previous errors for this form
            form.querySelectorAll('.is-invalid').forEach(el => el.classList.remove('is-invalid'));
            form.querySelectorAll('.invalid-feedback').forEach(el => el.remove());

            if (isNaN(numCopies) || numCopies <= 0) {
                isValid = false;
                if (numCopiesInput) {
                    numCopiesInput.classList.add('is-invalid');
                    const errorDiv = document.createElement('div');
                    errorDiv.classList.add('invalid-feedback');
                    errorDiv.textContent = 'Please enter a valid number of copies (greater than 0).';
                    numCopiesInput.parentNode.appendChild(errorDiv);
                }
            }

            // Example: Require file upload (optional based on your rules)
            // Uncomment the following lines if you want to enforce file uploads
            /*
            if (fileInput && fileInput.files.length === 0) {
                isValid = false;
                fileInput.classList.add('is-invalid');
                const errorDiv = document.createElement('div');
                errorDiv.classList.add('invalid-feedback');
                errorDiv.textContent = 'Please select a file.';
                fileInput.parentNode.appendChild(errorDiv);
            }
            */

            if (!isValid) {
                event.preventDefault();
                console.log("Form validation failed.");
            } else {
                console.log("Form validation passed.");
            }
        });
    });
}

// --- 3. Generic Confirmation Dialogs ---
function setupConfirmationDialogs() {
    console.log("Setting up confirmation dialogs...");
    // Add confirmation to buttons/links with a specific class or data attribute
    document.body.addEventListener('click', function(event) {
        // Example: Add data-confirm="Are you sure?" to buttons/links
        const confirmMessage = event.target.closest('[data-confirm]')?.getAttribute('data-confirm');
        if (confirmMessage && !confirm(confirmMessage)) {
            event.preventDefault();
            console.log("Action cancelled by user.");
        }
    });
}

// --- 4. Dynamic Table Row Highlighting (Optional Enhancement) ---
function highlightTableRowsOnHover() {
    const tableRows = document.querySelectorAll('tbody tr');
    tableRows.forEach(row => {
        row.addEventListener('mouseenter', () => {
            row.classList.add('table-active'); // Uses Bootstrap's table-active class
        });
        row.addEventListener('mouseleave', () => {
            row.classList.remove('table-active');
        });
    });
}

// --- 5. Initialize everything when the DOM is fully loaded ---
document.addEventListener('DOMContentLoaded', function() {
    console.log("DOM fully loaded. Initializing components...");
    
    initializeQuotaGauges();
    setupFormValidation();
    setupConfirmationDialogs();
    highlightTableRowsOnHover();

    // --- 6. Handle Flash Messages Dismissal ---
    const flashMessages = document.querySelectorAll('.alert-dismissible');
    flashMessages.forEach(msg => {
        const btnClose = msg.querySelector('.btn-close');
        if (btnClose) {
            btnClose.addEventListener('click', () => {
                msg.classList.remove('show');
                setTimeout(() => msg.remove(), 150); // Remove after fade out
            });
        }
    });

});

// --- Helper Functions for Potential Features ---

// Function to display a notification (could be enhanced with toast libraries)
function showNotification(message, category = 'info') {
    // Simple alert for now, can be replaced with Bootstrap Toasts or similar
    alert(`[${category.toUpperCase()}] ${message}`);
}

// --- End of main.js ---