/* webapp/static/js/app.js */

// Utilitário para exibir Toasts (Notificações)
function showToast(message, type = 'info') {
    const toastContainer = document.querySelector('.toast-container');
    
    // Mapeia os tipos de aviso para classes do Bootstrap e ícones
    const types = {
        'success': { bg: 'bg-success', icon: 'bi-check-circle' },
        'danger': { bg: 'bg-danger', icon: 'bi-x-circle' },
        'warning': { bg: 'bg-warning text-dark', icon: 'bi-exclamation-triangle' },
        'info': { bg: 'bg-info', icon: 'bi-info-circle' }
    };
    
    const style = types[type] || types['info'];
    
    const toastEl = document.createElement('div');
    toastEl.className = `toast align-items-center text-white ${style.bg} border-0`;
    toastEl.setAttribute('role', 'alert');
    toastEl.setAttribute('aria-live', 'assertive');
    toastEl.setAttribute('aria-atomic', 'true');
    
    toastEl.innerHTML = `
        <div class="d-flex">
            <div class="toast-body">
                <i class="bi ${style.icon} me-2"></i> ${message}
            </div>
            <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Close"></button>
        </div>
    `;
    
    toastContainer.appendChild(toastEl);
    const toast = new bootstrap.Toast(toastEl, { delay: 3000 });
    toast.show();
    
    // Remove do DOM após fechar
    toastEl.addEventListener('hidden.bs.toast', () => {
        toastEl.remove();
    });
}

// Marcar link ativo na sidebar com base na URL atual
document.addEventListener("DOMContentLoaded", () => {
    const path = window.location.pathname;
    const links = document.querySelectorAll('.sidebar .nav-link');
    
    links.forEach(link => {
        const href = link.getAttribute('href');
        // Tratar root path
        if (href === '/' && path === '/') {
            link.classList.add('active');
        } 
        // Tratar sub-paths, exceto root
        else if (href !== '/' && path.startsWith(href)) {
            link.classList.add('active');
        }
    });
});
