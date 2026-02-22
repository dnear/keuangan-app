// MoneyTrack App JavaScript

document.addEventListener('DOMContentLoaded', function() {
    // Initialize all components
    initMobileMenu();
    initModal();
    initFormTransaksi();
    setDefaultDate();
    loadSelectOptions();
});

// Mobile Menu Toggle
function initMobileMenu() {
    const mobileMenuBtn = document.getElementById('mobileMenuBtn');
    const navLinks = document.getElementById('navLinks');
    
    if (mobileMenuBtn && navLinks) {
        mobileMenuBtn.addEventListener('click', function() {
            navLinks.classList.toggle('active');
            const icon = this.querySelector('i');
            if (navLinks.classList.contains('active')) {
                icon.classList.remove('fa-bars');
                icon.classList.add('fa-times');
            } else {
                icon.classList.remove('fa-times');
                icon.classList.add('fa-bars');
            }
        });
    }
}

// Modal Functions
function initModal() {
    const modal = document.getElementById('transaksiModal');
    
    // Close modal when clicking outside
    if (modal) {
        modal.addEventListener('click', function(e) {
            if (e.target === modal) {
                closeModal();
            }
        });
        
        // Close modal with Escape key
        document.addEventListener('keydown', function(e) {
            if (e.key === 'Escape' && modal.classList.contains('active')) {
                closeModal();
            }
        });
    }
}

function openModal() {
    const modal = document.getElementById('transaksiModal');
    if (modal) {
        modal.classList.add('active');
        document.body.style.overflow = 'hidden';
        
        // Reset form
        const form = document.getElementById('formTransaksi');
        if (form) {
            form.reset();
            setDefaultDate();
        }
        
        // Load fresh options
        loadSelectOptions();
    }
}

function closeModal() {
    const modal = document.getElementById('transaksiModal');
    if (modal) {
        modal.classList.remove('active');
        document.body.style.overflow = '';
    }
}

function closeDompetModal() {
    const modal = document.getElementById('dompetModal');
    if (modal) {
        modal.classList.remove('active');
        document.body.style.overflow = '';
    }
}

function closeBudgetModal() {
    const modal = document.getElementById('budgetModal');
    if (modal) {
        modal.classList.remove('active');
        document.body.style.overflow = '';
    }
}

// Set default date to today
function setDefaultDate() {
    const tanggalInput = document.getElementById('tanggalInput');
    if (tanggalInput) {
        const today = new Date().toISOString().split('T')[0];
        tanggalInput.value = today;
    }
}

// Load select options dynamically
function loadSelectOptions() {
    loadKategoriOptions();
    loadDompetOptions();
}

// Load Kategori Options
function loadKategoriOptions() {
    const kategoriSelect = document.getElementById('kategoriSelect');
    if (!kategoriSelect) return;
    
    // Get current tipe
    const tipeRadios = document.querySelectorAll('input[name="tipe"]');
    let selectedTipe = 'pemasukan';
    tipeRadios.forEach(radio => {
        if (radio.checked) {
            selectedTipe = radio.value;
        }
    });
    
    // Fetch kategori from API
    fetch('/api/kategori?tipe=' + selectedTipe)
        .then(response => response.json())
        .then(data => {
            kategoriSelect.innerHTML = '<option value="">Pilih Kategori</option>';
            data.forEach(k => {
                const option = document.createElement('option');
                option.value = k.id;
                option.textContent = `${k.icon} ${k.nama}`;
                kategoriSelect.appendChild(option);
            });
        })
        .catch(error => {
            console.error('Error loading kategori:', error);
        });
}

// Load Dompet Options
function loadDompetOptions() {
    const dompetSelect = document.getElementById('dompetSelect');
    if (!dompetSelect) return;
    
    fetch('/api/dompet')
        .then(response => response.json())
        .then(data => {
            dompetSelect.innerHTML = '<option value="">Pilih Dompet</option>';
            data.forEach(d => {
                const option = document.createElement('option');
                option.value = d.id;
                option.textContent = `${d.icon} ${d.nama} (Rp ${d.saldo.toLocaleString()})`;
                dompetSelect.appendChild(option);
            });
        })
        .catch(error => {
            console.error('Error loading dompet:', error);
        });
}

// Initialize Form Transaksi
function initFormTransaksi() {
    const form = document.getElementById('formTransaksi');
    if (!form) return;
    
    // Update kategori when tipe changes
    const tipeRadios = form.querySelectorAll('input[name="tipe"]');
    tipeRadios.forEach(radio => {
        radio.addEventListener('change', function() {
            loadKategoriOptions();
        });
    });
    
    // Form submission
    form.addEventListener('submit', function(e) {
        e.preventDefault();
        
        const formData = new FormData(form);
        const data = Object.fromEntries(formData);
        
        // Validate
        if (!data.kategori_id || !data.dompet_id || !data.jumlah) {
            showNotification('Mohon lengkapi semua field yang diperlukan', 'error');
            return;
        }
        
        // Submit data
        fetch('/api/transaksi', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(data)
        })
        .then(response => response.json())
        .then(result => {
            if (result.success) {
                showNotification('Transaksi berhasil ditambahkan!', 'success');
                closeModal();
                
                // Reload page after short delay
                setTimeout(() => {
                    window.location.reload();
                }, 1000);
            } else {
                showNotification('Gagal menambah transaksi: ' + result.error, 'error');
            }
        })
        .catch(error => {
            showNotification('Terjadi kesalahan: ' + error.message, 'error');
        });
    });
}

// Notification System
function showNotification(message, type = 'info') {
    // Create notification element
    const notification = document.createElement('div');
    notification.className = `flash flash-${type}`;
    notification.innerHTML = `
        ${message}
        <button class="flash-close" onclick="this.parentElement.remove()">
            <i class="fas fa-times"></i>
        </button>
    `;
    
    // Add to flash messages container or create one
    let container = document.querySelector('.flash-messages');
    if (!container) {
        container = document.createElement('div');
        container.className = 'flash-messages';
        document.body.appendChild(container);
    }
    
    container.appendChild(notification);
    
    // Auto remove after 5 seconds
    setTimeout(() => {
        notification.style.opacity = '0';
        notification.style.transform = 'translateX(100%)';
        setTimeout(() => notification.remove(), 300);
    }, 5000);
}

// Format currency input
function formatCurrency(input) {
    let value = input.value.replace(/[^\\d]/g, '');
    if (value) {
        value = parseInt(value).toLocaleString('id-ID');
        input.value = value;
    }
}

// Confirm delete
function confirmDelete(message = 'Apakah Anda yakin ingin menghapus item ini?') {
    return confirm(message);
}

// Toggle password visibility
function togglePassword(button) {
    const input = button.parentElement.querySelector('input');
    const icon = button.querySelector('i');
    
    if (input.type === 'password') {
        input.type = 'text';
        icon.classList.remove('fa-eye');
        icon.classList.add('fa-eye-slash');
    } else {
        input.type = 'password';
        icon.classList.remove('fa-eye-slash');
        icon.classList.add('fa-eye');
    }
}

// Chart loading indicator
function showChartLoading() {
    const chartImg = document.getElementById('chartBulanan') || document.getElementById('chartLaporan');
    if (chartImg) {
        chartImg.style.opacity = '0.5';
    }
}

function hideChartLoading() {
    const chartImg = document.getElementById('chartBulanan') || document.getElementById('chartLaporan');
    if (chartImg) {
        chartImg.style.opacity = '1';
    }
}

// Export functions
function exportToPDF(bulan, tahun) {
    window.location.href = `/export/pdf?bulan=${bulan}&tahun=${tahun}`;
}

function exportToExcel(bulan, tahun) {
    window.location.href = `/export/excel?bulan=${bulan}&tahun=${tahun}`;
}

// Smooth scroll
function scrollToElement(elementId) {
    const element = document.getElementById(elementId);
    if (element) {
        element.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
}

// Debounce function for search inputs
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

// Animate numbers
function animateNumber(element, target, duration = 1000) {
    const start = 0;
    const increment = target / (duration / 16);
    let current = start;
    
    const timer = setInterval(() => {
        current += increment;
        if (current >= target) {
            current = target;
            clearInterval(timer);
        }
        element.textContent = 'Rp ' + Math.floor(current).toLocaleString('id-ID');
    }, 16);
}

// Initialize animations when elements come into view
function initScrollAnimations() {
    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.style.opacity = '1';
                entry.target.style.transform = 'translateY(0)';
            }
        });
    }, { threshold: 0.1 });
    
    document.querySelectorAll('.card, .wallet-card, .budget-card').forEach(el => {
        el.style.opacity = '0';
        el.style.transform = 'translateY(20px)';
        el.style.transition = 'opacity 0.4s ease, transform 0.4s ease';
        observer.observe(el);
    });
}

// Run scroll animations if IntersectionObserver is supported
if ('IntersectionObserver' in window) {
    document.addEventListener('DOMContentLoaded', initScrollAnimations);
}
